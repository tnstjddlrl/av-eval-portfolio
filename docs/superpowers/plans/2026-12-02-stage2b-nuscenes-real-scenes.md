# 2B단계: nuScenes 실제 도로 장면 평가 — 구현 계획

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** nuScenes 실제 도로 장면(개발용 150·시험용 150, 고정 규칙으로 선정)을 MetaDrive에서 재생하며 참고선·실제 운전자·v1·v2를 평가하고, 성적표·첫 화면·실패 분석에 실제 장면 숫자를 싣는다(궤적·지도 공개는 약관 확인 뒤).

**Architecture:** 변환은 별도 uv 프로젝트(`sim/tools/nuscenes/`, ScenarioNet + nuscenes-devkit)에서 한 번 하고, 평가 러너는 변환된 장면 DB를 MetaDrive `ScenarioEnv`로 연다. 운전자 코드는 그대로 두고 `sim/avp/sim/extract.py`의 환경 연결 함수들이 실제 장면이면 "기록 경로를 기준선으로, 모든 주변 물체를 장애물로" 쓰도록 갈라진다. 실제 장면은 `density="real"` 묶음으로 기존 결과 형식·성적표에 그대로 들어간다.

**Tech Stack:** 2A와 같음 + `ScenarioEnv`(MetaDrive 0.4.3), ScenarioNet(커밋 `d4acdb5f5a844744fc85cb2dc3880d7d4a6eb170`), nuscenes-devkit 1.2.0(변환 도구 프로젝트에만)

**Spec:** `docs/superpowers/specs/2026-12-01-av-portfolio-design.md` (3장 데이터 라이선스, 5.2 참고선, 5.5 평가 세트·지표, 5.6 첫 화면, 7장 2단계). 사전 시험 결과(2026-12-02, 이 계획의 근거):
- 변환 3장면 1초 미만, 메타데이터 읽기 27초, 장면당 약 2MB.
- 실제 장면에서 `env.agent.lane`은 지도 차선이 아니라 기록 경로(폭 2m `PointLane`, index None)이고 `navigation.checkpoints`는 좌표다. nuScenes 변환 지도에는 차선 연결·이웃 정보가 없다.
- 실선 기준 종료(`relax_out_of_road_done=False`)는 실제 운전자 기록도 이탈시킨다(scene-0001, 47% 지점). MetaDrive 기본 규칙(기록 경로에서 4m 초과 = 이탈)을 쓴다.
- `TrajectoryIDMPolicy`는 MetaDrive가 기록 경로를 자동으로 넘겨줘 그대로 쓸 수 있다. 기록 경로 2m 미만 장면은 시작하자마자 "도착"이 된다.
- 기록대로 움직이는 주변 차는 내 차에 반응하지 않는다(멈춰 있으면 뒤에서 받힘).
- v1 제어를 기록 경로 기준으로 붙이면 옆 오차 0.03m 이내로 따라간다(내장 예제 6장면 중 4장면 도착, 2장면은 기록 종료 시점에 87%·94%).

## Global Constraints

- MetaDrive 0.4.3·Python 3.11·numpy 2.4.6 고정. `sim/pyproject.toml`에 nuscenes-devkit·ScenarioNet을 넣지 않는다(변환 도구 프로젝트에만). CI는 바뀌지 않은 `uv sync --frozen`으로 돈다.
- **nuScenes 데이터와 가공물(변환 DB, 결과 궤적·지도)은 git에 넣지 않는다**(`/data/`는 이미 제외). 원본은 `~/datasets/nuscenes`(v1.0-trainval 메타데이터, 지도 확장 v1.3, CAN bus).
- **공개 범위**: 기본은 숫자만(`publish --real numbers`). 실제 장면 궤적·지도를 공개 묶음에 넣으려면 `docs/gates/nuscenes-license.md`에 `공개 확인: 예` 줄이 있어야 하고, 없으면 `release-check`가 막는다. Motional 로고·상표를 쓰지 않고 후원·승인을 암시하지 않는다.
- 출처 표기 문구(사이트에 그대로): `실제 도로 장면: nuScenes (Motional AD Inc.), CC BY-NC-SA 4.0. 이 사이트의 실제 장면 결과는 nuScenes를 가공한 것이며 같은 라이선스를 따릅니다. Motional은 이 사이트를 후원하거나 승인하지 않았습니다.`
- **개발용/시험용**: 개발용 = nuScenes 공식 train 700장면에서 `random.Random(20261202)`로 150개, 시험용 = 공식 val 150장면 전부. 조정·원인 분석은 개발용만. 시험용은 2B 확정 뒤 운전자마다 한 번(`--confirm-final`).
- **테스트·회귀 시험은 MetaDrive 내장 예제 장면 중 mini_train만** 쓴다. 내장 예제의 `scene-0103`, `scene-0916`은 공식 val(= 시험용)이라 동작 테스트에 쓰지 않는다.
- **v1 1.0.0·v2 1.0.0은 고정**: 알고리즘 파라미터를 바꾸지 않는다. 바꾸는 것은 환경 연결 코드뿐이고, 자체 생성 지도 결과는 기존 회귀 기준값과 **완전히 같아야** 한다(맥에서 `python -m avp nrt`의 v1·v2 숫자가 `sim/nrt/baseline.json`과 일치).
- 실제 장면 종료 규칙: 충돌(차량·물체·보행자) 즉시 종료, 기록 경로에서 4m 초과 = 이탈(MetaDrive 기본), 시간 한도 = 기록 길이(기록이 끝나면 `timeout`).
- 코드 식별자 영어, 주석·문서·커밋·화면 문구 한국어. 커밋 끝에 `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. 작업 브랜치 `stage2b`.

## Review Focus

1. **내 차가 거의 움직이지 않는 장면**(기록 경로 2m 미만이면 MetaDrive가 즉시 "도착") → 이동 20m 미만 장면은 평가 세트에서 규칙으로 빠지고, 빠진 수가 성적표에 나온다. (Task 2: `test_static_scenes_are_excluded`)
2. **좌측통행 도시(싱가포르)** → 기록 경로를 따라가므로 통행 방향과 무관하게 경로를 지킨다. (Task 4: `test_v1_follows_route_on_left_hand_traffic_scene`)
3. **기록 재생 차량이 뒤에서 들이받은 충돌** → 운전자 실패와 구분되는 유형 "뒤차 추돌(기록 재생 차량은 반응하지 않음)"로 분류된다. (Task 3: `test_real_rear_end_is_marked_as_log_replay_artifact`)
4. **보행자·물체가 가장 가까운데 차량과 충돌한 경우** → 충돌 상대는 결과 종류(차량/물체)에 맞는 물체 중 가장 가까운 것으로 고른다. (Task 3: `test_crash_partner_matches_outcome_kind`)
5. **숫자만 공개 모드에서 실제 장면 궤적·지도가 공개 묶음에 섞이는 것** → 묶음에 실제 장면 에피소드·지도가 없고, 있으면 공개 전 검사가 막는다. (Task 7: `test_numbers_mode_keeps_real_trajectories_out`, `test_release_blocks_real_trajectories_without_license_record`)

---

## File Structure

```
sim/tools/nuscenes/pyproject.toml, uv.lock   # 변환 전용 uv 프로젝트 (package=false)
sim/tools/nuscenes/convert.py                # 장면 선정 + ScenarioNet 변환 → data/nuscenes/<분할>/db
sim/tools/nuscenes/test_select.py
sim/avp/sim/real.py                          # 실제 장면 DB 목록·제외 규칙·ScenarioEnv 생성
sim/avp/sim/extract.py                       # 환경 연결: 실제 장면 분기 추가
sim/avp/frames.py                            # Agent.kind, EpisodeMeta.location/source_scene
sim/avp/failure.py                           # 실제 장면 실패 유형
sim/avp/drivers/human_replay.py              # 실제 운전자(기록 재생)
sim/avp/drivers/reference_idm.py, base.py, v2_frenet.py, __init__.py
sim/avp/runner.py, nrt.py, publish.py, release.py, fixtures.py, __main__.py
sim/tests/test_real.py, test_real_adapter.py (+ test_failure, test_frames, test_runner, test_nrt, test_publish, test_release)
web/src/data/types.ts, labels.ts, pose.ts
web/src/pages/Scorecard.tsx, Home.tsx, SceneView.tsx, Scenes.tsx, Failures.tsx, About.tsx
web/src/player/Scene3D.tsx, web/src/i18n/ko.ts, web/src/index.css
web/src/content/ko/real-scenes.md (새), limitations.md, evaluation-method.md
web/e2e/site.spec.ts, web/e2e/fixtures/data (재생성)
docs/decisions/0008-nuscenes-real-scenes.md, docs/gates/stage2b-release.md, docs/gates/nuscenes-license.md
```

---

### Task 1: 변환 도구와 평가 세트 고정

**Files:**
- Create: `sim/tools/nuscenes/pyproject.toml`, `sim/tools/nuscenes/convert.py`, `sim/tools/nuscenes/test_select.py`, `sim/tools/nuscenes/uv.lock`(생성)

**Interfaces:**
- Produces: `data/nuscenes/{dev,test}/db/`(ScenarioNet DB: `dataset_summary.pkl`, `dataset_mapping.pkl`, `sd_nuscenes_v1.0-trainval_scene-XXXX.pkl`), `data/nuscenes/{dev,test}/selection.json` = `{"split", "rule", "names": [...]}`
- `select_scenes(split: str, train: list[str], val: list[str]) -> list[str]`, 상수 `DEV_SEED = 20261202`, `DEV_COUNT = 150`

- [ ] **Step 1: 도구 프로젝트 만들기.** `pyproject.toml`은 사전 시험에서 해석·설치가 확인된 내용 그대로:

```toml
[project]
name = "avp-nuscenes-convert"
version = "0.1.0"
requires-python = ">=3.11,<3.12"
dependencies = [
    "metadrive-simulator==0.4.3",
    "numpy==2.4.6",
    "nuscenes-devkit==1.2.0",
    "scenarionet @ git+https://github.com/metadriverse/scenarionet@d4acdb5f5a844744fc85cb2dc3880d7d4a6eb170",
    "geopandas>=1.0",
    "scikit-learn",
]

[dependency-groups]
dev = ["pytest"]

[tool.uv]
package = false
# nuscenes-devkit 1.2.0은 numpy<2·Shapely~=2.0.3을, ScenarioNet은 geopandas<1.0을 요구하지만
# 변환 경로는 numpy 2.4.6·Shapely 2.2·geopandas 1.x에서 동작함을 확인(2026-12-02 사전 시험)
override-dependencies = ["numpy==2.4.6", "shapely==2.2.0", "matplotlib>=3.6", "geopandas>=1.0"]
```

- [ ] **Step 2: 실패하는 테스트 작성** (`test_select.py`, devkit 없이 돌도록 `convert.select_scenes`만 import)

```python
from convert import DEV_COUNT, select_scenes

TRAIN = [f"scene-{i:04d}" for i in range(1, 701)]
VAL = [f"scene-{i:04d}" for i in range(2001, 2151)]

def test_dev_selection_is_fixed_and_from_train():
    a = select_scenes("dev", TRAIN, VAL)
    assert a == select_scenes("dev", list(reversed(TRAIN)), VAL)  # 입력 순서와 무관
    assert len(a) == DEV_COUNT == 150 and len(set(a)) == 150
    assert set(a) <= set(TRAIN) and a == sorted(a)

def test_test_selection_is_all_val():
    assert select_scenes("test", TRAIN, VAL) == sorted(VAL)
```

- [ ] **Step 3:** `cd sim/tools/nuscenes && uv run pytest -q` → Expected: FAIL (`No module named 'convert'`)
- [ ] **Step 4: `convert.py` 구현.** `select_scenes`: dev → `sorted(random.Random(DEV_SEED).sample(sorted(train), DEV_COUNT))`, test → `sorted(val)`. `main(argv)`: `--split {dev,test}`(필수), `--dataroot`(기본 `~/datasets/nuscenes`), `--out`(기본 저장소 루트의 `data/nuscenes`). `NuScenes("v1.0-trainval", dataroot)` → `create_splits_scenes()`로 train·val → 고른 이름의 scene 레코드만 `write_to_directory_single_worker(convert_nuscenes_scenario, scenes, out/split/"db", "v1.0-trainval", "nuscenes", overwrite=True, nuscenes=nusc)` → `selection.json` 쓰고 `변환 {n}장면 → {경로}` 출력. 무거운 import(devkit·ScenarioNet)는 `main` 안에서만. macOS 다중 프로세스 때문에 `if __name__ == "__main__":` 필수.
- [ ] **Step 5:** `uv run pytest -q` → Expected: `2 passed`
- [ ] **Step 6: 변환 실행.** `uv run python convert.py --split dev` 와 `--split test` → Expected: 각각 `변환 150장면`, `data/nuscenes/<분할>/db`에 `sd_*.pkl` 150개.
- [ ] **Step 7: Commit** (`sim/tools/nuscenes/` 세 파일 + uv.lock; 데이터는 git에 안 들어감을 `git status`로 확인) — `feat(sim): nuScenes 변환 도구와 개발용·시험용 장면 고정`

### Task 2: 실제 장면 목록과 제외 규칙

**Files:**
- Create: `sim/avp/sim/real.py`, `sim/tests/test_real.py`
- Modify: `sim/avp/__main__.py`(명령 `real-scenes`)

**Interfaces:**
- Produces (`avp.sim.real`):
  - `MIN_PATH_M = 20.0`, `MINI_VAL = ("scene-0103", "scene-0916")`
  - `REAL_ENV_CONFIG = dict(use_render=False, log_level=50, crash_vehicle_done=True, crash_object_done=True, crash_human_done=True)` (이탈 규칙·`max_lateral_dist=4`는 MetaDrive 기본)
  - `sample_db() -> Path` — `AssetLoader.file_path("nuscenes", unix_style=False)`
  - `scene_number(name: str) -> int`, `real_scene_id(split: str, number: int) -> str` (`"dev-real-00061"`)
  - `list_scenes(db: Path) -> list[dict]` — ScenarioEnv가 쓰는 순서(`metadrive.scenario.utils.read_dataset_summary(db)`의 lookup)대로 `{"index", "name", "number", "location", "steps", "path_m"}`. `path_m` = 기록 속 내 차(`metadata["sdc_id"]`) 위치 중 valid한 점들의 이동 거리 합
  - `build_scene_list(split: str, db: Path, exclude_names: tuple[str, ...] = ()) -> dict` — `{"split", "db": str(db.resolve()), "min_path_m", "scenes": [entry + "scene_id", "included", "reason"]}` (db는 절대 경로 — 실행 위치와 무관하게 열리도록). 제외 사유: `f"내 차 이동 거리 {path_m:.0f}m < 20m (정지 장면)"`, `exclude_names`면 `"nuScenes 검증 세트(시험용)라 개발·테스트에 쓰지 않음"`
  - `sample_scene_list() -> dict` = `build_scene_list("dev", sample_db(), exclude_names=MINI_VAL)`
  - `write_scene_list(real_dir: Path, data: dict) -> Path`(→ `real_dir/<split>/scenes.json`), `load_scene_list(real_dir: Path, split: str) -> dict`
  - `make_real_env(db: Path, extra_config: dict | None = None)` — `ScenarioEnv(REAL_ENV_CONFIG + data_directory + num_scenarios=len(list) + extra)`

- [ ] **Step 1: 실패하는 테스트 작성** (`test_real.py`; MetaDrive가 필요한 것은 `@pytest.mark.metadrive`)

```python
def test_scene_number_and_id():
    assert scene_number("scene-0103") == 103 and real_scene_id("dev", 103) == "dev-real-00103"

@pytest.mark.metadrive
def test_static_scenes_are_excluded():  # Review Focus 1
    sc = {s["name"]: s for s in sample_scene_list()["scenes"]}
    assert not sc["scene-0553"]["included"] and "정지 장면" in sc["scene-0553"]["reason"]
    assert not sc["scene-1100"]["included"]
    assert not sc["scene-0103"]["included"] and "시험용" in sc["scene-0103"]["reason"]
    assert sc["scene-0061"]["included"] and abs(sc["scene-0061"]["path_m"] - 91) < 3
    assert sc["scene-0061"]["location"] == "singapore-onenorth"
    assert sum(s["included"] for s in sc.values()) == 6

@pytest.mark.metadrive
def test_list_scenes_follows_env_order():
    entries = list_scenes(sample_db())
    for e in (entries[0], entries[5]):
        env = make_real_env(sample_db())
        try:
            env.reset(seed=e["index"])
            assert env.engine.data_manager.current_scenario["id"] == e["name"]
        finally:
            env.close()

@pytest.mark.metadrive
def test_real_env_ends_on_any_crash():
    env = make_real_env(sample_db())
    try:
        c = env.config
        assert c["crash_vehicle_done"] and c["crash_object_done"] and c["crash_human_done"]
        assert c["relax_out_of_road_done"] and c["max_lateral_dist"] == 4
    finally:
        env.close()
```

- [ ] **Step 2:** `cd sim && uv run pytest tests/test_real.py -q` → Expected: FAIL (`ModuleNotFoundError: avp.sim.real`)
- [ ] **Step 3: `real.py` 구현.** 시나리오 파일은 `metadrive.scenario.utils.read_scenario_data(path)`로 읽는다(무거운 import는 함수 안에서).
- [ ] **Step 4:** `uv run pytest tests/test_real.py -q` → Expected: `4 passed`
- [ ] **Step 5: CLI `real-scenes --split {dev,test} [--real-dir ../data/nuscenes]`** → `real_dir/<split>/db`로 `build_scene_list` → `write_scene_list` → `포함 {n} · 제외 {m} → {경로}` 출력. 실행: `uv run python -m avp real-scenes --split dev`와 `--split test` → Expected: 두 분할 모두 포함 수가 출력되고 `scenes.json` 생김(수는 Task 9에서 기록).
- [ ] **Step 6: Commit** — `feat(sim): 실제 장면 목록과 정지 장면 제외 규칙`

### Task 3: 주변 물체 종류와 실제 장면 실패 유형

**Files:**
- Modify: `sim/avp/frames.py`, `sim/avp/failure.py`
- Test: `sim/tests/test_frames.py`, `sim/tests/test_failure.py`

**Interfaces:**
- Produces:
  - `Agent.kind: Literal["vehicle", "pedestrian", "cyclist", "object"] = "vehicle"`, `KIND_CODE = {"vehicle": 0, "pedestrian": 1, "cyclist": 2, "object": 3}`. JSON 행은 차량이면 지금과 같은 7개, 아니면 8번째에 `KIND_CODE[kind]`.
  - `Density`에 `"real"` 추가. `EpisodeMeta.location: str | None = None`, `EpisodeMeta.source_scene: str | None = None` — `episode_to_json`은 None이면 이 두 키를 쓰지 않는다(자체 생성 지도 기록은 글자 하나 다르지 않게).
  - `classify_failure(..., *, end_segment=None, blocked=(), real: bool = False) -> dict | None` — `real`이면 `block`은 `None`.
  - 실제 장면 유형 문자열(그대로): `"뒤차 추돌(기록 재생 차량은 반응하지 않음)"`, `"보행자 충돌"`, `"자전거 충돌"`, `"정지 물체(콘·차단봉 등) 충돌"`, `"기록 경로에서 4m 넘게 벗어남"`, `"기록이 끝날 때까지 도착 못 함(멈춤)"`, `"기록이 끝날 때까지 도착 못 함(진행 느림)"`. 실제 장면의 앞·측면·교차·마주 오는 차 충돌 문구는 자체 생성 지도와 같다.
  - 충돌 상대 고르기(두 환경 공통): `crash_vehicle`은 `kind == "vehicle"` 중, `crash_object`는 그 밖의 물체 중 가장 가까운 것. 후보가 없으면 지금 문구(`"차량 충돌(상대 위치 불명)"` / `"물체 충돌"`).

- [ ] **Step 1: 실패하는 테스트 작성**

```python
# test_frames.py
def test_vehicle_row_is_unchanged_and_others_carry_kind():
    ep = _one_frame_episode(others=(Agent(0, 1, 2, 0, 4.5, 1.9, 3), Agent(1, 5, 2, 0, 0.7, 0.7, 1.2, kind="pedestrian")))
    rows = episode_to_json(ep)["frames"]["others"][0]
    assert len(rows[0]) == 7 and rows[1][7] == 1

def test_optional_meta_is_omitted_when_none():
    meta = episode_to_json(_one_frame_episode())["meta"]
    assert "location" not in meta and "source_scene" not in meta

# test_failure.py
EGO = Ego(x=0, y=0, heading=0, speed=0.0, steer=0, throttle=0)

def test_real_rear_end_is_marked_as_log_replay_artifact():  # Review Focus 3
    f = classify_failure("crash_vehicle", EGO, [Agent(1, -4.5, 0, 0, 4.5, 1.9, 6)], None, 0.0, real=True)
    assert f == {"kind": "뒤차 추돌(기록 재생 차량은 반응하지 않음)", "block": None}

def test_crash_partner_matches_outcome_kind():  # Review Focus 4
    ped = Agent(1, 1.5, 0, 0, 0.7, 0.7, 1, kind="pedestrian")
    car = Agent(2, 4.0, 0, 0, 4.5, 1.9, 5)
    assert classify_failure("crash_vehicle", EGO, [ped, car], None, 0.0, real=True)["kind"] == "앞차 추돌"
    assert classify_failure("crash_object", EGO, [ped, car], None, 0.0, real=True)["kind"] == "보행자 충돌"

def test_real_out_of_road_and_timeouts():
    assert classify_failure("out_of_road", EGO, [], None, 0.0, real=True)["kind"] == "기록 경로에서 4m 넘게 벗어남"
    assert classify_failure("timeout", EGO, [], None, 0.0, real=True)["kind"] == "기록이 끝날 때까지 도착 못 함(멈춤)"
    moving = Ego(x=0, y=0, heading=0, speed=3.0, steer=0, throttle=0)
    assert "진행 느림" in classify_failure("timeout", moving, [], None, 0.0, real=True)["kind"]
```

(`_one_frame_episode`는 test_frames.py 안의 작은 도우미: 프레임 1개, 기본 meta.)

- [ ] **Step 2:** `uv run pytest tests/test_frames.py tests/test_failure.py -q` → Expected: FAIL (`unexpected keyword argument 'kind'` 등)
- [ ] **Step 3: 구현** (`frames.py`, `failure.py`).
- [ ] **Step 4:** `uv run pytest -q` → Expected: 전체 통과(기존 분류 테스트 포함 — 자체 생성 지도 문구는 그대로)
- [ ] **Step 5: Commit** — `feat(sim): 주변 물체 종류와 실제 장면 실패 유형`

### Task 4: 환경 연결(실제 장면 분기)

**Files:**
- Modify: `sim/avp/sim/extract.py`, `sim/avp/drivers/v2_frenet.py`
- Create: `sim/tests/test_real_adapter.py`

**Interfaces:**
- Consumes: `avp.sim.real.sample_scene_list`, `make_real_env`, `sample_db`; `Agent.kind`(Task 3)
- Produces (`avp.sim.extract`):
  - `is_real(env) -> bool` — `hasattr(env.agent.navigation, "reference_trajectory")`
  - `REAL_HALF_WIDTH = 1.75`, `REAL_MAP_MARGIN_M = 80.0`
  - `REAL_KIND = {"VEHICLE": "vehicle", "PEDESTRIAN": "pedestrian", "CYCLIST": "cyclist", "TRAFFIC_CONE": "object", "TRAFFIC_BARRIER": "object", "TRAFFIC_OBJECT": "object"}`; `agent_kind(obj) -> str`(자체 생성 지도는 늘 `"vehicle"`)
  - `_others(env)`: 실제 장면이면 `env.engine.get_objects().values()` 중 내 차가 아니고 `str(o.metadrive_type)`이 `REAL_KIND`에 있는 것(삽입 순서 그대로). 자체 생성 지도는 지금 그대로.
  - `reference_path(env, ahead_m=60.0, step_m=1.0)`: 실제 장면이면 `navigation.reference_trajectory`를 내 위치의 종방향 위치 s0(0~길이로 자름)부터 `min(s0+ahead_m, 길이)`까지 step_m 간격으로. 점이 2개 미만이면 경로 끝 2m의 두 점.
  - `lead_in_lane`: 반폭 = 실제 장면이면 `REAL_HALF_WIDTH`, 아니면 지금처럼 차선 폭/2.
  - `lane_options(env, path)`: 실제 장면이면 `[(0.0, 0)]`(차선 변경 없음 — 4m 이탈 규칙 때문, 결정 기록 0008). `current_lane_no(env) -> int`: 실제 장면 0, 아니면 `env.agent.lane.index[2]`.
  - `planning_solid_points(env) -> np.ndarray`: 실제 장면이면 `np.empty((0, 2))`(종료 규칙이 실선이 아님), 아니면 `avp.sim.mapcheck.physical_solid_points(env)`(함수 안에서 import).
  - `extract_frame`: `Agent(..., kind=agent_kind(v))`.
  - `extract_map(env)`: 실제 장면이면 `env.engine.data_manager.current_scenario["map_features"]`에서 `ROAD_LINE_SOLID_*`→solid, `ROAD_LINE_BROKEN_*`→broken, `ROAD_EDGE_*`→edge, 그 밖은 버림. 기록 경로를 5m 간격으로 뽑은 점 중 하나에서 `REAL_MAP_MARGIN_M` 안에 점이 있는 선만, `polyline[:, :2]`.
- `v2_frenet.py`: `env.agent.lane.index[2]` → `current_lane_no(env)`, `physical_solid_points(env)` → `planning_solid_points(env)`. 버전 문자열은 `"1.0.0"` 그대로(자체 생성 지도 동작이 같음을 Step 6이 증명).

- [ ] **Step 1: 실패하는 테스트 작성** (`test_real_adapter.py`, 모두 `@pytest.mark.metadrive`; 장면은 `sample_scene_list()`에서 이름으로 index를 찾는 도우미 `_open(name)`로 연다)

```python
def test_real_reference_path_follows_logged_route():  # scene-0061, 기록 경로 약 91m
    env = _open("scene-0061")
    p = reference_path(env)
    assert is_real(env) and len(p) >= 50
    assert np.hypot(*(p[0] - env.agent.position)) < 1.0
    assert np.allclose(np.hypot(*np.diff(p, axis=0).T)[:-1], 1.0, atol=0.05)

def test_real_others_have_kinds_and_exclude_ego():
    env = _open("scene-0061")
    kinds = {agent_kind(o) for o in _others(env)}
    assert "vehicle" in kinds and kinds <= {"vehicle", "pedestrian", "cyclist", "object"}
    assert env.agent not in _others(env)

def test_real_planning_is_route_only():
    env = _open("scene-0061")
    assert lane_options(env, reference_path(env)) == [(0.0, 0)] and current_lane_no(env) == 0
    assert planning_solid_points(env).shape == (0, 2)

def test_real_map_lines_are_near_route():
    env = _open("scene-0061")
    lines = extract_map(env).lines
    assert lines and {ln.kind for ln in lines} <= {"solid", "broken", "edge"}

def test_v1_follows_route_on_left_hand_traffic_scene():  # Review Focus 2: scene-0796 싱가포르
    env = _open("scene-0796")
    drv = V1LaneKeep(); drv.reset(env)
    for _ in range(100):
        action, _ = drv.act(env)
        *_, term, trunc, info = env.step(action)
        assert abs(env.agent.navigation.current_lateral) < 1.0 and not info.get("out_of_road")
        if term or trunc:
            break

def test_v2_drives_real_scene_without_error():
    env = _open("scene-0655")
    drv = V2Frenet(); drv.reset(env)
    for _ in range(50):
        action, plan = drv.act(env)
        assert plan is not None
        *_, term, trunc, _ = env.step(action)
        if term or trunc:
            break
```

- [ ] **Step 2:** `uv run pytest tests/test_real_adapter.py -q` → Expected: FAIL (`cannot import name 'is_real'`)
- [ ] **Step 3: 구현** (`extract.py`, `v2_frenet.py`)
- [ ] **Step 4:** `uv run pytest -q` → Expected: 전체 통과
- [ ] **Step 5: 고정 확인.** `uv run python -m avp nrt` → Expected: `통과`, 그리고 출력된 v1·v2 숫자가 `sim/nrt/baseline.json`과 **완전히 같음**(다르면 멈추고 원인부터 찾는다 — 연결 코드가 자체 생성 지도 동작을 바꾼 것).
- [ ] **Step 6: Commit** — `feat(sim): 실제 장면 환경 연결(기록 경로 기준선, 모든 주변 물체)`

### Task 5: 러너·운전자·실행 명령

**Files:**
- Modify: `sim/avp/drivers/base.py`, `reference_idm.py`, `v1_lane_keep.py`, `v2_frenet.py`, `__init__.py`, `sim/avp/runner.py`, `sim/avp/__main__.py`
- Create: `sim/avp/drivers/human_replay.py`
- Test: `sim/tests/test_runner.py`, `sim/tests/test_drivers.py`

**Interfaces:**
- Consumes: Task 2 `load_scene_list`, `make_real_env`; Task 3 `classify_failure(real=)`, meta 필드; Task 4 `is_real`
- Produces:
  - `Driver.env_config(self, real: bool = False) -> dict` (모든 운전자). `ReferenceIDM`: real이면 `{"agent_policy": TrajectoryIDMPolicy}`, 아니면 지금처럼 `IDMPolicy`. 버전 `"metadrive-0.4.3-idm"` 그대로.
  - `HumanReplay`: `name="human"`, `version="nuscenes-log"`, `measures_act_time=False`, `env_config(real)`은 real이 아니면 `ValueError("human(실제 운전자)은 실제 장면에서만 돌릴 수 있습니다")`, real이면 `{"agent_policy": ReplayEgoCarPolicy}`. `act`는 `([0.0, 0.0], None)`. `DRIVERS["human"]`.
  - `run_episode(driver, env, split, density, seed, *, reset_seed: int | None = None, horizon: int = HORIZON, location: str | None = None, source_scene: str | None = None)` — 실제 장면이면 `blocked=()`, `classify_failure(..., real=True)`, 루프 상한 `horizon`.
  - `run_real_suite(driver_name: str, split: str, real_dir: Path, out_dir: Path, workers: int = 6, limit: int | None = None) -> list[Path]` — `scenes.json`의 포함 장면만(앞에서 limit개), 장면마다 새 env(`make_real_env(real_dir/split/"db", driver.env_config(real=True))`), `run_episode(..., "real", e["number"], reset_seed=e["index"], horizon=e["steps"] - 1, location=e["location"], source_scene=e["name"])`, 파일은 `runs/<운전자>/<scene_id>.json.gz`·`maps/<scene_id>.json.gz`.
  - CLI: `run --density real [--real-dir ../data/nuscenes]` → `run_real_suite`. `real`을 다른 교통량과 섞으면 `parser.error("real은 다른 교통량과 함께 쓸 수 없습니다")`. 시험용은 지금처럼 `--confirm-final` 필요. `--v1` 실험 설정은 실제 장면에서도 그대로 허용.

- [ ] **Step 1: 실패하는 테스트 작성**

```python
def test_reference_uses_trajectory_idm_on_real_scenes():
    from metadrive.policy.idm_policy import IDMPolicy, TrajectoryIDMPolicy
    assert ReferenceIDM().env_config(real=True)["agent_policy"] is TrajectoryIDMPolicy
    assert ReferenceIDM().env_config()["agent_policy"] is IDMPolicy

def test_human_is_rejected_on_generated_maps():
    with pytest.raises(ValueError, match="실제 장면에서만"):
        HumanReplay().env_config()

@pytest.mark.metadrive
def test_real_episode_meta_and_horizon():
    e = _entry("scene-0061")  # sample_scene_list에서
    env = make_real_env(sample_db(), V1LaneKeep().env_config(real=True))
    try:
        ep, geo = run_episode(V1LaneKeep(), env, "dev", "real", e["number"], reset_seed=e["index"],
                              horizon=e["steps"] - 1, location=e["location"], source_scene=e["name"])
    finally:
        env.close()
    m = ep.meta
    assert (m.scene_id, m.density, m.seed, m.location, m.source_scene) == \
        ("dev-real-00061", "real", 61, "singapore-onenorth", "scene-0061")
    assert len(ep.frames) <= e["steps"] + 1 and geo.lines
    assert ep.failure is None or ep.failure["block"] is None

@pytest.mark.metadrive
def test_human_replay_arrives_and_suite_writes_only_included(tmp_path):
    write_scene_list(tmp_path / "nuscenes", {**sample_scene_list(), "db": str(sample_db())})
    paths = run_real_suite("human", "dev", tmp_path / "nuscenes", tmp_path, workers=2, limit=2)
    assert [p.name for p in paths] == ["dev-real-00061.json.gz", "dev-real-00655.json.gz"]
    assert all(read_gz_json(p)["outcome"] == "arrived" for p in paths)
    assert (tmp_path / "maps" / "dev-real-00061.json.gz").exists()
```

(`run_real_suite`는 `scenes.json`의 `db`가 있으면 그 경로를, 없으면 `real_dir/<split>/db`를 연다 — 테스트가 내장 예제 DB를 가리키게 하려는 것.)

- [ ] **Step 2:** `uv run pytest tests/test_runner.py tests/test_drivers.py -q` → Expected: FAIL
- [ ] **Step 3: 구현.**
- [ ] **Step 4:** `uv run pytest -q` → Expected: 전체 통과. 이어서 `uv run python -m avp nrt` → Expected: `통과`, v1·v2 숫자가 기준값과 완전히 같음.
- [ ] **Step 5: Commit** — `feat(sim): 실제 장면 러너, 실제 운전자(기록 재생), 기록 경로 IDM 참고선`

### Task 6: 회귀 시험에 실제 장면 표본

**Files:**
- Modify: `sim/avp/nrt.py`, `sim/nrt/baseline.json`
- Test: `sim/tests/test_nrt.py`

**Interfaces:**
- Consumes: `run_real_suite`, `sample_scene_list`, `write_scene_list`, `sample_db`
- Produces: `run_nrt(drivers=("v1", "v2"), limit=10, workers=4, real: bool = True) -> dict` — 지금 결과에 더해 `"<운전자>-real"` 키(내장 mini_train 중 포함 6장면, 같은 요약 항목). `compare`는 바꾸지 않는다(키마다 같은 규칙).

- [ ] **Step 1: 실패하는 테스트 작성**

```python
def test_baseline_has_real_sample_for_each_driver():
    b = load_baseline()
    assert b["v1-real"]["n"] == 6 and b["v2-real"]["n"] == 6

def test_run_nrt_adds_real_keys(monkeypatch, tmp_path):
    import avp.nrt as nrt
    monkeypatch.setattr("avp.runner.run_suite", lambda *a, **k: [])
    monkeypatch.setattr("avp.runner.run_real_suite", lambda *a, **k: [])
    out = nrt.run_nrt(drivers=("v1",), real=True)
    assert set(out) == {"v1", "v1-real"}
```

- [ ] **Step 2:** `uv run pytest tests/test_nrt.py -q` → Expected: FAIL (`KeyError: 'v1-real'`)
- [ ] **Step 3: 구현** (`run_nrt`이 임시 폴더에 `sample_scene_list()`를 `db=str(sample_db())`와 함께 써서 `run_real_suite`를 부른다).
- [ ] **Step 4: 기준값 갱신.** `uv run python -m avp nrt --update` 뒤 `git diff sim/nrt/baseline.json` → Expected: `v1`·`v2` 항목은 **그대로**, `v1-real`·`v2-real`만 추가.
- [ ] **Step 5:** `uv run pytest -q` 와 `uv run python -m avp nrt` → Expected: 전체 통과, `통과`.
- [ ] **Step 6: Commit** — `test(sim): 회귀 시험에 실제 장면 표본(내장 nuScenes mini_train 6장면)`. 푸시 뒤 GitHub Actions의 sim 작업 통과 확인(`gh run watch`), 리눅스 차이로 허용 오차를 넘으면 2A 결정 기록 0007의 방식(허용 오차, 기준값은 맥)대로 판단하고 Ruling으로 남긴다.

### Task 7: 공개 묶음(숫자만/전체)과 공개 전 검사

**Files:**
- Modify: `sim/avp/metrics.py`, `sim/avp/publish.py`, `sim/avp/release.py`, `sim/avp/__main__.py`
- Test: `sim/tests/test_publish.py`, `sim/tests/test_metrics.py`, `sim/tests/test_release.py`

**Interfaces:**
- Consumes: 실제 장면 에피소드(`density="real"`, meta `location`·`source_scene`), `data/nuscenes/<분할>/scenes.json`
- Produces:
  - `aggregate(rows)`: `"all"` 그룹은 `density != "real"` 행만으로. 실제 장면은 `density="real"` 그룹 하나.
  - `improvements(rows)`: 항목에 `"suite": "pg" | "real"` — 묶음마다 따로 계산.
  - `build_site_data(data_dir, out_dir, others_hz=None, real_mode: Literal["numbers", "full"] = "numbers")`
    - 실제 장면 행은 늘 성적표에 들어간다.
    - `real_mode="full"`일 때만 실제 장면 에피소드·지도를 복사하고 `index.scenes`에 넣는다(장면 항목에 `location`, `source_scene` 추가).
    - `scorecard["real"] = {"mode", "splits": {분할: {"included", "excluded", "human_not_arrived"}}, "failure_kinds": {운전자: {유형: 수}}}` — `failure_kinds`는 개발용만, `splits`는 `data_dir/"nuscenes"/분할/"scenes.json"`이 있는 분할만, 실제 장면 결과가 하나도 없으면 키 자체를 넣지 않는다.
  - `LABELS["reference"] = "참고선 (MetaDrive 내장 IDM · 실제 장면에서는 기록 경로를 따라감 · 내 버전 아님)"`, `LABELS["human"] = "실제 운전자 (nuScenes 기록 재생 · 참고용)"`
  - CLI `publish --real {numbers,full}`(기본 numbers)
  - `release_problems`: 공개 묶음에 `episodes/*/*-real-*.json.gz` 또는 `maps/*-real-*.json.gz`가 있거나 `index.json` 장면 중 `density == "real"`이 있는데 `docs/gates/nuscenes-license.md`에 `^공개 확인:\s*예` 줄이 없으면 문제 `"nuScenes 실제 장면 궤적·지도가 공개 묶음에 있음 — 약관 확인 기록(docs/gates/nuscenes-license.md '공개 확인: 예') 없이 배포 불가"`.

- [ ] **Step 1: 실패하는 테스트 작성** (실제 장면 에피소드는 테스트 안에서 합성 — nuScenes 데이터 아님)

```python
def test_all_group_excludes_real_scenes():
    rows = [_row("v2", "dev", "mid", "arrived"), _row("v2", "dev", "real", "crash_vehicle")]
    g = {x["density"]: x for x in aggregate(rows)["groups"]}
    assert g["all"]["n"] == 1 and g["real"]["n"] == 1

def test_numbers_mode_keeps_real_trajectories_out(tmp_path):  # Review Focus 5
    data = _data_with_real(tmp_path)  # pg 1장면 + real 1장면(human·v2) + nuscenes/dev/scenes.json(포함 1, 제외 2)
    build_site_data(data, tmp_path / "site")
    site = tmp_path / "site"
    assert not list(site.glob("episodes/*/*-real-*")) and not list(site.glob("maps/*-real-*"))
    idx = json.loads((site / "index.json").read_text())
    assert all(s["density"] != "real" for s in idx["scenes"])
    sc = json.loads((site / "scorecard.json").read_text())
    assert any(g["density"] == "real" for g in sc["groups"])
    assert sc["real"]["mode"] == "numbers" and sc["real"]["splits"]["dev"] == {"included": 1, "excluded": 2, "human_not_arrived": 0}

def test_full_mode_publishes_real_scenes_with_location(tmp_path):
    data = _data_with_real(tmp_path)
    build_site_data(data, tmp_path / "site", real_mode="full")
    idx = json.loads((tmp_path / "site" / "index.json").read_text())
    real = [s for s in idx["scenes"] if s["density"] == "real"]
    assert real and real[0]["location"] == "singapore-onenorth" and real[0]["source_scene"]

def test_release_blocks_real_trajectories_without_license_record(tmp_path):  # Review Focus 5
    repo = make_repo(tmp_path)  # 기존 도우미
    _add_real_episode(repo)  # web/public/data/episodes/v2/test-real-00001.json.gz 를 만든다
    assert any("nuScenes 실제 장면" in p for p in release_problems(repo))
    (repo / "docs/gates/nuscenes-license.md").write_text("공개 확인: 예 (2026-12-10, 메일 답변)\n", "utf-8")
    assert not any("nuScenes 실제 장면" in p for p in release_problems(repo))
```

- [ ] **Step 2:** `uv run pytest tests/test_publish.py tests/test_metrics.py tests/test_release.py -q` → Expected: FAIL
- [ ] **Step 3: 구현.**
- [ ] **Step 4:** `uv run pytest -q` → Expected: 전체 통과
- [ ] **Step 5: Commit** — `feat(sim): 실제 장면 성적표 묶음(숫자만/전체)과 약관 확인 없는 궤적 공개 차단`

### Task 8: 웹 — 실제 장면 성적표·첫 화면·재생·출처 표기

**Files:**
- Modify: `web/src/data/types.ts`, `labels.ts`, `pose.ts`, `web/src/pages/Scorecard.tsx`, `Home.tsx`, `SceneView.tsx`, `Scenes.tsx`, `Failures.tsx`, `About.tsx`, `web/src/player/Scene3D.tsx`, `web/src/i18n/ko.ts`, `web/src/index.css`, `sim/avp/fixtures.py`, `web/e2e/site.spec.ts`
- Create: `web/src/content/ko/real-scenes.md`, `web/src/data/labels.test.ts`(없으면), `web/src/data/pose.test.ts`에 추가

**Interfaces:**
- Consumes: Task 7 JSON(`density: "real"`, `scorecard.real`, `improvements[].suite`, 장면 `location`·`source_scene`, 에이전트 행 8번째 값)
- Produces (웹 안):
  - `types.ts`: `Density = 'low' | 'mid' | 'high' | 'real'`; `AgentRow`는 7개 또는 8개(마지막 = 종류 코드); `FailureInfo.block: string | null`; `EpisodeMetaJson`·장면 항목에 `location?`, `source_scene?`; `Improvement.suite?: 'pg' | 'real'`; `ScorecardJson.real?: { mode: 'numbers' | 'full'; splits: Partial<Record<Split, { included: number; excluded: number; human_not_arrived: number }>>; failure_kinds: Record<string, Record<string, number>> }`
  - `labels.ts`: `DENSITY_LABEL.real = '실제 도로 장면'`; `DRIVER_ORDER = ['v2', 'v1', 'reference', 'human']`; `LOCATION_LABEL = { 'boston-seaport': '보스턴 시포트', 'singapore-onenorth': '싱가포르 원노스', 'singapore-queenstown': '싱가포르 퀸스타운', 'singapore-hollandvillage': '싱가포르 홀랜드빌리지' }`; `REAL_OUT_OF_ROAD = '경로 이탈(기록 경로에서 4m)'`; `latestGroup`은 `'human'`도 건너뜀; `latestRealGroup(sc): ScoreGroup | undefined` — `latestGroup`과 같은 우선순위(내 최신 버전, 시험용 우선)로 `density === 'real'` 그룹
  - `pose.ts`: `AgentPose.kind: number` = 행[7] ?? 0, 보간해도 유지
  - CSS 변수: `--person: #0b4f4a`, `--object: #3f3f3a`(배경 `--map-bg` #9ca19b 대비 3:1 이상 — 3.58, 4.03), 차량은 기존 `--vehicle`

- [ ] **Step 1: 실패하는 단위 테스트 작성** (vitest)

```ts
// labels.test.ts
it('latestRealGroup은 v2 시험용 실제 장면 그룹을 고른다', () => {
  const sc = { groups: [g('v2', 'dev', 'real'), g('v2', 'test', 'real'), g('human', 'test', 'real'), g('v2', 'test', 'all')], improvements: [] }
  expect(latestRealGroup(sc)).toMatchObject({ driver: 'v2', split: 'test', density: 'real' })
  expect(latestGroup(sc)).toMatchObject({ density: 'all' })
})
// pose.test.ts
it('주변 물체 종류 코드를 보간 뒤에도 유지한다', () => {
  const ep = episodeWithOthers([[[1, 0, 0, 0, 0.7, 0.7, 1, 1]], null, [[1, 2, 0, 0, 0.7, 0.7, 1, 1]]])
  expect(poseAt(ep, 0.1).others[0].kind).toBe(1)
})
```

(`g`, `episodeWithOthers`는 각 테스트 파일의 작은 도우미. `poseAt(ep, t)`는 `pose.ts`의 기존 공개 함수.)

- [ ] **Step 2:** `cd web && pnpm vitest run` → Expected: FAIL (`latestRealGroup is not exported`)
- [ ] **Step 3: 구현.**
  - **성적표:** 분할마다 기존 표(실제 장면 그룹 제외) 아래에 실제 장면 그룹이 있으면 `<h3>실제 도로 장면 (nuScenes · 기록 재생)</h3>`, 안내 `t('scorecard.realNote')` = `"주변 차·보행자는 기록대로 움직이며 내 차에 반응하지 않습니다. 경로는 실제 운전자가 달린 길이고, 시간 한도는 기록 길이(약 20초)입니다."`, 장면 수 줄 `"포함 {included}장면 · 정지 장면 {excluded}개 제외 · 실제 운전자 기록 재생이 도착하지 못한 장면 {human_not_arrived}개"`, 그리고 같은 표(이탈 열 머리글만 `REAL_OUT_OF_ROAD`, 운전자 순서 `DRIVER_ORDER`).
  - **첫 화면 핵심 숫자 3개:** `latestRealGroup`이 있으면 둘째 칸을 실제 장면으로 바꾼다 — 큰 숫자 = 그 그룹 충돌률, 이름 = `"실제 도로 장면 충돌률"`, 설명 = `"{운전자 라벨} · nuScenes {분할 라벨} 장면 {n}개 · 95% 구간 {lo}~{hi} · 경로 진행률 {평균 완주율}"`. 이때 기존 완주율·지도 결함 문구는 첫째 칸 설명 끝에 `" · 완주율 {값}"`과 지도 결함 문구를 붙인다. 실제 장면 그룹이 없으면 지금 그대로.
  - **재생:** `Others`가 인스턴스마다 색을 칠한다(종류 0 `--vehicle`, 1·2 `--person`, 3 `--object`). 에피소드에 차량 아닌 물체가 있으면 재생기 아래 범례 `"■ 보행자·자전거  ■ 정지 물체"`(각 ■는 해당 색).
  - **장면 화면:** `scene.density === 'real'`이면 머리말 `"{분할 라벨} · 실제 도로 장면 · {LOCATION_LABEL[location]} · nuScenes {source_scene}"`와 안내 `t('scene.realNote')`(성적표 안내와 같은 문장) + 출처 표기 문구(Global Constraints). 실패 줄의 위치는 `block`이 null이면 생략.
  - **장면 목록:** 교통량 선택지에 `real`은 실제 장면이 목록에 있을 때만. 실제 장면 행은 `"{분할} · 실제 도로 장면 · {위치}"`.
  - **실패 분석:** 기존 표는 실제 장면을 뺀 장면으로만. `sc.real?.failure_kinds`가 있으면 `<h2>실제 도로 장면 (개발용)</h2>` + 행=유형, 열=운전자(`DRIVER_ORDER`) 표.
  - **소개(About):** 섹션 `"실제 도로 장면 평가"`(real-scenes.md)와 `"데이터 출처"`(출처 표기 문구 + nuScenes 논문 인용 한 줄: `Caesar et al., "nuScenes: A multimodal dataset for autonomous driving", CVPR 2020`).
  - **`real-scenes.md` 초안**(숫자는 Task 9에서 채움): 무엇을 재생하나(기록 경로·반응 없는 주변 물체), 장면 선정 규칙(공식 train에서 시드 20261202로 150 / 공식 val 150 전부), 제외 규칙(이동 20m 미만), 종료 규칙(충돌 즉시, 4m 이탈, 기록 길이), 운전자 넷의 차이, v2가 실제 장면에서 차선을 바꾸지 않는 이유, 좌측통행 도시, 공개 범위(숫자만, 약관 확인 뒤 재생 공개).
  - **`fixtures.py`:** 합성 실제 장면 1개(`fixture-dev-real-00001`, 운전자 human·v2, `location="singapore-onenorth"`, `source_scene="fixture-scene"`, 주변에 보행자 1명 포함)와 그 `nuscenes/dev/scenes.json`(포함 1, 제외 1)을 만들고 `real_mode="full"`로 묶는다(합성 데이터라 nuScenes 가공물 아님 — 파일 머리 주석에 명시). `uv run python -m avp fixture`로 `web/e2e/fixtures/data` 재생성.
- [ ] **Step 4:** `pnpm vitest run` → Expected: 전체 통과
- [ ] **Step 5: 브라우저 테스트 추가** (`site.spec.ts`)

```ts
test('성적표에 실제 도로 장면 표와 실제 운전자', async ({ page }) => {
  await page.goto('/scorecard')
  await expect(page.getByRole('heading', { name: /실제 도로 장면/ }).first()).toBeVisible()
  await expect(page.getByText('실제 운전자 (nuScenes 기록 재생 · 참고용)').first()).toBeVisible()
})
test('실제 장면 재생: 위치·출처 표기', async ({ page }) => {
  await page.goto('/scenes/fixture-dev-real-00001')
  await expect(page.getByText(/싱가포르 원노스/)).toBeVisible()
  await expect(page.getByText(/CC BY-NC-SA 4.0/)).toBeVisible()
})
test('소개에 nuScenes 출처와 비승인 문구', async ({ page }) => {
  await page.goto('/about')
  await expect(page.getByText(/Motional은 이 사이트를 후원하거나 승인하지 않았습니다/)).toBeVisible()
})
```

- [ ] **Step 6:** `pnpm build && pnpm exec playwright test` → Expected: 기존 12개 + 새 3개 통과. 화면을 직접 열어(`pnpm dev`) 성적표·첫 화면·합성 실제 장면 재생을 데스크톱·모바일 폭에서 확인.
- [ ] **Step 7: Commit** — `feat(web): 실제 도로 장면 성적표·첫 화면 숫자·재생(물체 종류)·출처 표기`

### Task 9: 실행·확정·공개

**Files:**
- Create: `docs/decisions/0008-nuscenes-real-scenes.md`, `docs/gates/stage2b-release.md`, `docs/gates/nuscenes-license.md`
- Modify: `web/src/content/ko/real-scenes.md`, `limitations.md`, `evaluation-method.md`, `web/src/i18n/ko.ts`(결정 기록 목록에 0008), `README.md`

- [ ] **Step 1: 개발용 실행.** `cd sim && for d in reference human v1 v2; do uv run python -m avp run --driver $d --split dev --density real; done` → Expected: 운전자마다 `{포함 수}개 장면 완료`. `uv run python -m avp summary` 저장.
- [ ] **Step 2: 개발용 점검(연결 코드만).**
  - human 도착률을 확인한다. 도착하지 못한 장면은 하나씩 원인을 기록한다(기록 오류, 변환 문제, 충돌 판정).
  - v1·v2 실패를 유형별로 세고, 그중 연결 코드 결함(기준선·주변 물체·지도 추출)으로 보이는 것을 장면을 열어 확인한다.
  - 결함이면 실패 테스트부터 쓰고(RED→GREEN) 고친다. 고칠 때마다 `Ruling:`으로 남기고, 개발용을 다시 돌리고, `nrt`가 기존 숫자와 같은지 확인한다.
  - v1·v2 알고리즘 파라미터는 바꾸지 않는다. 바꿔야 할 것 같은 근거는 "다음 버전 과제"로 0008에 적는다.
- [ ] **Step 3: 확정.** 깨끗한 작업 트리에서 커밋하고, `docs/gates/stage2b-release.md`에 다음을 적는다.
  - 확정 커밋
  - 개발용 결과 표
  - 제외 장면 수
  - "시험용은 이 커밋에서 운전자마다 한 번"
- [ ] **Step 4: 시험용 단 한 번.** 작업 중 파일을 고치지 않는다(기록이 `-dirty`가 되지 않게). `for d in reference human v1 v2; do uv run python -m avp run --driver $d --split test --density real --confirm-final; done` → Expected: 모두 완료, 모든 기록의 `code_commit`이 확정 커밋과 같음(`-dirty` 없음).
- [ ] **Step 5: 약관 기록.** `docs/gates/nuscenes-license.md`를 쓴다.
  - 약관 확인일(2026-12-02, 2021-11-16 판)
  - 핵심 조항 요약: CC BY-NC-SA 4.0 + 추가 조항, 가공 데이터에도 적용, 로고·승인 암시 금지
  - 미결 사항: 취업용 포트폴리오가 비상업인지 Motional에 문의 중
  - `공개 확인: 아니오 (숫자만 공개)` 줄
- [ ] **Step 6: 글 채우기.**
  - `real-scenes.md`·`limitations.md`·`evaluation-method.md`·`README.md`를 채운다.
  - 시험용 숫자는 성적표 숫자로만 쓴다. 원인 설명은 개발용 근거로만 쓴다.
  - 0008에 다음을 기록한다: 무엇을 정했나, 대안, 비용. 다룰 내용은 기록 경로 기준선, 4m 이탈 규칙과 차선 변경 없음, 반응 없는 교통, 제외 규칙, 숫자만 공개.
- [ ] **Step 7: 공개 묶음과 검사.**
  - `uv run python -m avp publish --others-hz 2.5`(기본 `--real numbers`)
  - `uv run python -m avp release-check --repo ..` → Expected: 문제 없음
  - `du -sh ../web/public/data` → Expected: 80MB 이하
  - `cd ../web && pnpm vitest run && pnpm build && pnpm exec playwright test` → Expected: 전체 통과
- [ ] **Step 8: 배포·확인.**
  - `vercel build --prod` → `vercel deploy --prebuilt --prod`
  - 공개 주소에서 다음을 확인한다: 성적표 실제 장면 표, 첫 화면 둘째 숫자, 소개의 출처 문구, 실제 장면 궤적 파일이 없음(`/data/episodes/v2/test-real-*`가 404)
  - 배포본에 브라우저 테스트(`BASE_URL`)를 돌린다
- [ ] **Step 9: Commit·push** — `docs: 2B 실제 도로 장면 결과·결정 기록 0008·약관 기록`, `git push -u origin stage2b`
