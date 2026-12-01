# 1단계: 평가 러너 + v1 차선 유지 + 웹 재생·성적표 + 공개 배포 — 구현 계획

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** MetaDrive 합성 장면 600개에서 참고선(내장 IDM)과 v1(Pure Pursuit + IDM 차간 유지)을 돌려 정직한 지표를 만들고, 그 결과를 재생·성적표로 보여주는 한국어 정적 사이트를 공개 링크로 배포한다.

**Architecture:** `sim/`(Python)이 운전자 → 평가 러너 → 프레임 형식의 결과 파일(gzip JSON) → 사이트용 데이터 묶음을 만든다. `web/`(React + Vite)은 서버 없이 그 파일만 읽어 브라우저에서 위에서 본 3D 재생, 그래프, 성적표를 그린다. 결과 파일은 git에 넣지 않고 빌드 때 `web/public/data`로 복사해 Vercel 정적 배포에 실린다.

**Tech Stack:** Python 3.11, uv(hatchling 빌드), metadrive-simulator==0.4.3, numpy==2.4.6, pytest / Node 26, pnpm, create-vite 9(Vite 8), React, TypeScript, react-router-dom, three, @react-three/fiber, @react-three/drei, marked, vitest, jsdom, @testing-library/react, @playwright/test / Vercel CLI

**Spec:** `docs/superpowers/specs/2026-12-01-av-portfolio-design.md` (이 계획은 7장 1단계를 구현한다. 2.1·3·5.2·5.5·5.6·5.7·6장을 함께 읽을 것)

## Global Constraints

- MetaDrive **0.4.3 고정**, Python 3.11, `uv.lock`·`pnpm-lock.yaml` 커밋. 1단계는 화면 없는 시뮬레이션만 쓰므로 맥 렌더링 우회(부록 A)는 넣지 않는다.
- 1단계 장면은 **MetaDrive 자체 생성 지도만**(nuScenes·Waymo 없음).
- 평가 세트 고정: 교통량 `low=0.05`, `mid=0.15`, `high=0.30` × 분할 `dev` 시드 `0..99`, `test` 시드 `10000..10099` (교통량마다 200개 = 스펙의 "각 수백 개", 전체 600장면).
- **튜닝은 개발용(dev)만.** 시험용(test)은 버전 확정 때 한 번. 사이트의 시험용 장면에 "시험용 — 튜닝·학습에 사용 안 함".
- **재현성 범위:** 같은 버전 + 같은 시드 = 같은 결과·프레임·지표. 단 계산 시간 지표(`act_ms_*`)는 실행 환경에 따라 달라지므로 제외.
- 결과 파일 예산: 에피소드 파일(gzip) **장면당 1MB 이하**, 공개 데이터 묶음 전체 **80MB 이하**(Vercel 무료 플랜 CLI 업로드 한도 100MB). 첫 화면 로딩 **2초 이내**, 재생 **초당 60프레임 목표**.
- 어떤 화면도 데이터·네트워크·WebGL 문제로 **비거나 깨지거나 로딩만 돌지 않는다** — 한국어 안내를 보여준다.
- 사이트 문구는 **한국어 먼저**: 모든 화면 문구는 `web/src/i18n/ko.ts`, 설명 글은 `web/src/content/ko/*.md`.
- 1단계에는 v1만 있으므로 "개선 폭" 대신 참고선을 **"참고선(MetaDrive 내장 IDM, 내 버전 아님)"**으로 나란히 보여준다.
- AI 사용 공개 문구(사이트·README): "코드는 AI 코딩 도구(Claude Code)로 작성했고, 설계 결정과 검증, 설명 글은 본인이 했습니다."
- "자율주행 경력"이라는 표현을 쓰지 않는다(스펙 1장 포지셔닝).
- 코드 식별자는 영어, 주석·문서·커밋 메시지·화면 문구는 한국어. 작업은 `main`이 아닌 브랜치에서. 커밋 메시지 끝에 `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- **이해·설명 관문**(스펙 2.1)은 사용자가 직접 통과한다. Claude가 대신 쓰거나 대답하지 않는다.
- MetaDrive 엔진은 **프로세스당 하나**: 테스트와 워커는 env를 반드시 `try/finally`로 닫는다.

## Review Focus

1. **데이터 파일이 없거나(404, 또는 호스팅이 HTML로 대신 응답) 깨졌거나 응답이 멈출 때** → 빈 화면·무한 로딩이 아니라 한국어 안내와 "다시 시도" 버튼. (Task 11, Task 13)
2. **시작 직후 충돌해 프레임이 1~2개뿐인 에피소드** → 지표가 NaN 없이 계산되고 재생기·그래프가 한 점짜리로 그려진다. (Task 3, Task 12)
3. **내 차가 멈춰서 시간 제한까지 못 가는 장면** → `timeout`으로 분류되고 평균 속도 0 근처로 정직하게 집계. (Task 3, Task 4)
4. **주변 차량이 0대인 장면** → 앞차 탐지 `None`, v1이 목표 속도로 달리고 재생기가 빈 목록을 그린다. (Task 2, Task 5, Task 12)
5. **휴대폰 세로 화면(390×844), WebGL이 안 되는 기기** → 가로 스크롤 없음, 재생 버튼 동작, WebGL 실패 시 3D 대신 한국어 안내(나머지 화면은 정상). (Task 12, Task 13)

---

## File Structure

```
.gitignore                    # /data/, /data-exp/, web/public/data/, sim/.venv/, __pycache__/, .pytest_cache/,
                              # web/dist*/, web/test-results/, web/playwright-report/, .playwright-mcp/, .DS_Store
sim/
  pyproject.toml, uv.lock
  avp/__init__.py
  avp/frames.py            # 프레임·지도·에피소드 자료형과 gzip JSON 직렬화 (형식 하나 — 이후 스트림·MCAP도 이 형식)
  avp/control.py           # MetaDrive 없는 순수 함수: Pure Pursuit, IDM, 앞차 찾기, 행동 변환
  avp/metrics.py           # 에피소드 지표, Wilson 구간, 부트스트랩, 집계
  avp/sim/__init__.py
  avp/sim/env.py           # 평가 세트 정의, MetaDrive 환경 생성, scene_id
  avp/sim/extract.py       # MetaDrive → 지도·프레임·기준 경로·앞차·결과 분류 (MetaDrive 의존은 여기로 모음)
  avp/drivers/__init__.py  # DRIVERS 레지스트리
  avp/drivers/base.py, reference_idm.py, v1_lane_keep.py
  avp/runner.py            # run_episode, run_suite, summarize
  avp/publish.py           # 사이트 데이터 묶음
  avp/fixtures.py          # MetaDrive 없는 합성 데이터(웹 테스트용)
  avp/__main__.py          # CLI: run / summary / publish / fixture
  tests/conftest.py        # metadrive env 픽스처(try/finally)
  tests/test_*.py
web/                         # Task 11에서 생성 (그 전에 web/ 아래 파일이 생겨도 병합)
  src/data/types.ts, load.ts, pose.ts
  src/i18n/ko.ts, index.ts
  src/player/usePlayback.ts, Scene3D.tsx, WebGLBoundary.tsx, Timeline.tsx, LineChart.tsx, Player.tsx
  src/pages/Home.tsx, Scorecard.tsx, Scenes.tsx, SceneView.tsx, About.tsx
  src/ui/ErrorState.tsx, Loading.tsx, Layout.tsx
  src/content/ko/*.md
  e2e/site.spec.ts, e2e/fixtures/data/...   # 합성 픽스처(커밋)
docs/decisions/000N-*.md, docs/gates/stage1-*.md
```

---

### Task 1: Python 뼈대와 프레임·지도·에피소드 형식

**Files:**
- Create: `.gitignore`(위 목록으로 교체), `sim/pyproject.toml`, `sim/avp/__init__.py`, `sim/avp/frames.py`, `sim/tests/test_frames.py`, `docs/decisions/0001-frame-format.md`

**Interfaces:**
- Produces (모두 `avp.frames`):
  - `Outcome = Literal["arrived", "crash_vehicle", "crash_object", "out_of_road", "timeout"]`
  - `@dataclass(frozen=True) Ego(x, y, heading, speed, steer, throttle: float)` — speed m/s, steer·throttle은 차량이 실제 적용한 값(-1..1)
  - `@dataclass(frozen=True) Agent(id: int, x, y, heading, length, width, speed: float)`
  - `@dataclass(frozen=True) Frame(t: float, ego: Ego, others: tuple[Agent, ...], plan: tuple[tuple[float, float], ...] | None)`
  - `@dataclass(frozen=True) Line(kind: Literal["solid", "broken", "edge"], pts: tuple[tuple[float, float], ...])`
  - `@dataclass(frozen=True) MapGeometry(lines: tuple[Line, ...])`
  - `@dataclass(frozen=True) EpisodeMeta(scene_id: str, split: Literal["dev", "test"], density: Literal["low", "mid", "high"], seed: int, driver: str, driver_version: str, dt: float, metadrive_version: str, code_commit: str)`
  - `@dataclass(frozen=True) Episode(meta: EpisodeMeta, frames: tuple[Frame, ...], outcome: Outcome, metrics: dict[str, float])`
  - `SCHEMA_EPISODE = "avp.episode/1"`, `SCHEMA_MAP = "avp.map/1"`
  - `episode_to_json(ep: Episode) -> dict`, `map_to_json(m: MapGeometry) -> dict`, `write_gz_json(obj: dict, path: Path) -> int`(쓴 바이트 수, 상위 폴더 생성), `read_gz_json(path: Path) -> dict`
- JSON 배치(웹이 이대로 읽는다, 열 단위로 묶어 용량 절약):
  ```
  episode: {"schema","meta":{...EpisodeMeta},"outcome","metrics":{...},
            "frames":{"t":[...], "ego":[[x,y,h,v,steer,thr],...],
                      "others":[[[id,x,y,h,len,wid,v],...],...], "plan":[[[x,y],...] | null, ...]}}
  map:     {"schema","lines":[{"kind","pts":[[x,y],...]}, ...]}
  ```
  반올림: 위치·길이 소수 2자리, heading 3자리, 속도·steer·throttle 2자리. `plan`은 프레임당 최대 20점(처음·끝 포함 균등 선택).

- [ ] **Step 1: `sim/pyproject.toml` 작성, 환경 만들기**
  `[build-system]` hatchling, `[tool.hatch.build.targets.wheel] packages = ["avp"]`, `requires-python = ">=3.11,<3.12"`, 의존성 `metadrive-simulator==0.4.3`, `numpy==2.4.6`, dev 그룹 `pytest`. `[tool.pytest.ini_options]`에 마커 `metadrive: MetaDrive가 필요한 느린 테스트` 등록.
  Run: `cd sim && uv sync && uv run python -c "import avp, importlib.metadata as m; print(m.version('metadrive-simulator'))"` → Expected: `0.4.3`

- [ ] **Step 2: 실패하는 테스트 작성** (`sim/tests/test_frames.py`, `make_episode`는 이 파일 안의 헬퍼)

```python
def test_roundtrip_keeps_values_rounded(tmp_path):
    ep = make_episode(n_frames=3, n_others=2)
    n = write_gz_json(episode_to_json(ep), tmp_path / "a" / "e.json.gz")
    d = read_gz_json(tmp_path / "a" / "e.json.gz")
    e0 = ep.frames[0].ego
    assert d["schema"] == "avp.episode/1" and n > 0 and len(d["frames"]["t"]) == 3
    assert d["frames"]["ego"][0] == [round(e0.x, 2), round(e0.y, 2), round(e0.heading, 3),
                                     round(e0.speed, 2), round(e0.steer, 2), round(e0.throttle, 2)]

def test_same_input_same_bytes(tmp_path):
    ep = make_episode(n_frames=5, n_others=3)
    write_gz_json(episode_to_json(ep), tmp_path / "1.gz"); write_gz_json(episode_to_json(ep), tmp_path / "2.gz")
    assert (tmp_path / "1.gz").read_bytes() == (tmp_path / "2.gz").read_bytes()

def test_plan_is_capped_at_20_points():
    assert len(episode_to_json(make_episode(n_frames=1, n_others=0, plan_points=80))["frames"]["plan"][0]) == 20

def test_none_plan_and_empty_others_serialize():
    d = episode_to_json(make_episode(n_frames=2, n_others=0, plan_points=None))
    assert d["frames"]["plan"] == [None, None] and d["frames"]["others"] == [[], []]

def test_long_dense_episode_fits_1mb_budget(tmp_path):
    ep = make_episode(n_frames=1000, n_others=40, plan_points=20, smooth=True)   # 100초, 주변 차 40대
    assert write_gz_json(episode_to_json(ep), tmp_path / "big.json.gz") <= 1_000_000
```

- [ ] **Step 3: 실패 확인** — Run: `cd sim && uv run pytest tests/test_frames.py -q` → Expected: FAIL(ImportError)
- [ ] **Step 4: `avp/frames.py` 구현** — gzip은 `gzip.compress(json.dumps(obj, separators=(",", ":"), ensure_ascii=False).encode(), mtime=0)`.
- [ ] **Step 5: 통과 확인** — Run: `cd sim && uv run pytest tests/test_frames.py -q` → Expected: 5 passed
- [ ] **Step 6: 결정 기록 `docs/decisions/0001-frame-format.md`** — 무엇(열 단위 gzip JSON, 반올림 자릿수, 주변 차 정수 id — MetaDrive 차량 이름은 36자라 용량 낭비), 왜(장면당 1MB·전체 80MB 예산, 웹·스트림·MCAP이 같은 프레임 형식 공유), 대안(프레임별 객체 JSON: 용량 3~4배 / 바이너리: 디버깅 어려움).
- [ ] **Step 7: 커밋** — `git add .gitignore sim docs/decisions && git commit -m "feat(sim): 프레임·지도·에피소드 형식과 gzip 직렬화"`

---

### Task 2: 제어 순수 함수 (Pure Pursuit, IDM, 앞차 찾기)

**Files:** Create `sim/avp/control.py`, `sim/tests/test_control.py`, `docs/decisions/0002-v1-pure-pursuit.md`

**Interfaces:**
- Produces (`avp.control`, MetaDrive 의존 없음):
  - `pure_pursuit(x, y, heading, speed: float, path: np.ndarray, wheelbase=2.5, k_lookahead=0.8, min_lookahead=5.0) -> float` — 앞바퀴 조향각(rad), **양수 = 왼쪽(반시계)**. 경로가 비었거나 차 앞쪽(차 좌표계 x>0) 점이 없으면 `0.0`. 앞쪽 점은 있지만 Ld 이상 떨어진 점이 없으면(경로 끝) 가장 먼 앞쪽 점을 목표로.
  - `idm_accel(v, v0: float, gap: float | None, lead_speed: float | None, a_max=1.5, b=3.0, s0=2.0, T=1.5, delta=4.0) -> float` — `gap is None`이면 자유 주행 항만. gap은 `max(gap, 0.1)`로 막는다.
  - `find_lead(ego_s: float, others: Sequence[tuple[float, float, float]], half_width: float, ego_length=4.5, max_range=100.0) -> tuple[float, float] | None` — others는 내 차선 기준 (s, d, speed). |d| < half_width이고 0 < Δs ≤ max_range인 차 중 가장 가까운 것의 (Δs − ego_length, speed).
  - `accel_to_throttle(a: float, a_max=1.5, b=3.0) -> float` — a≥0 → a/a_max, a<0 → a/b, [-1,1]로 자름.
  - `steer_to_action(delta: float, max_steer_rad: float, sign: int) -> float` — `clip(sign * delta / max_steer_rad, -1, 1)`.

- [ ] **Step 1: 실패하는 테스트 작성**

```python
STRAIGHT = np.array([[x, 0.0] for x in range(0, 60)], dtype=float)

def test_pp_straight_path_zero_steer():
    assert abs(pure_pursuit(0, 0, 0.0, 10.0, STRAIGHT)) < 1e-6
def test_pp_target_on_left_steers_left():
    path = np.array([[x, 0.05 * x * x] for x in np.linspace(0, 30, 60)])
    assert pure_pursuit(0, 0, 0.0, 10.0, path) > 0
def test_pp_heading_left_of_path_steers_right():
    assert pure_pursuit(0, 0, 0.1, 10.0, STRAIGHT) < 0
def test_pp_empty_or_behind_path_returns_zero():
    assert pure_pursuit(0, 0, 0.0, 10.0, np.zeros((0, 2))) == 0.0
    assert pure_pursuit(100, 0, 0.0, 10.0, STRAIGHT) == 0.0
def test_pp_route_end_uses_last_point_ahead():
    short = np.array([[1.0, 0.0], [2.0, 1.0]])               # 모두 Ld(=8m)보다 가까움
    assert pure_pursuit(0, 0, 0.0, 10.0, short) > 0
def test_idm_free_road_from_rest_is_a_max():
    assert idm_accel(0.0, 14.0, None, None) == pytest.approx(1.5)
def test_idm_at_target_speed_free_road_is_zero():
    assert idm_accel(14.0, 14.0, None, None) == pytest.approx(0.0, abs=1e-9)
def test_idm_close_slow_lead_brakes_hard():
    assert idm_accel(14.0, 14.0, gap=3.0, lead_speed=0.0) <= -3.0
def test_idm_overlapping_gap_is_finite():
    assert math.isfinite(idm_accel(5.0, 14.0, gap=-1.0, lead_speed=0.0))
def test_find_lead_none_when_no_others():
    assert find_lead(0.0, [], half_width=1.75) is None
def test_find_lead_picks_nearest_ahead_same_lane():
    others = [(30.0, 0.2, 8.0), (15.0, 3.5, 5.0), (-10.0, 0.0, 9.0), (20.0, -0.5, 7.0)]
    assert find_lead(0.0, others, half_width=1.75) == pytest.approx((15.5, 7.0))
def test_action_mapping_clips():
    assert accel_to_throttle(10.0) == 1.0 and accel_to_throttle(-1.5) == pytest.approx(-0.5)
    assert steer_to_action(1.0, max_steer_rad=0.5, sign=1) == 1.0
    assert steer_to_action(0.1, max_steer_rad=0.5, sign=-1) == pytest.approx(-0.2)
```

- [ ] **Step 2: 실패 확인** — Run: `cd sim && uv run pytest tests/test_control.py -q` → FAIL
- [ ] **Step 3: 구현** — Pure Pursuit: Ld = max(min_lookahead, k·v), 목표점의 차 좌표 (xl, yl), α = atan2(yl, xl), δ = atan(2·L·sin α / Ld). IDM: `a_max·(1 − (v/v0)^δ − (s*/gap)²)`, `s* = max(0, s0 + v·T + v·(v − lead_speed)/(2√(a_max·b)))`.
- [ ] **Step 4: 통과 확인** — Expected: 12 passed
- [ ] **Step 5: 결정 기록 `docs/decisions/0002-v1-pure-pursuit.md`** — Pure Pursuit을 고른 이유(기하학적이라 설명·디버깅이 쉬움, "한계를 아는" 기준선), Stanley와의 비교(저속 정밀도 → 실패 분석에서 문제가 되면 v3 후보), IDM 차간 유지와 기본 파라미터.
- [ ] **Step 6: 커밋** — `git commit -m "feat(sim): Pure Pursuit·IDM·앞차 찾기 순수 함수"`

---

### Task 3: 지표와 신뢰구간

**Files:** Create `sim/avp/metrics.py`, `sim/tests/test_metrics.py`

**Interfaces:**
- Consumes: `Frame`, `Outcome` (Task 1)
- Produces (`avp.metrics`):
  - `episode_metrics(frames: Sequence[Frame], route_completion: float, act_ms: Sequence[float] | None, dt: float) -> dict[str, float]` — 키: `route_completion`; `avg_speed_kmh`(ego.speed 평균 × 3.6); `duration_s`(= 프레임 수 × dt); `max_abs_lat_acc`(v·yaw rate, heading 차이는 [-π, π]로 감음, 프레임 2개 이상일 때, 아니면 0.0); `max_abs_jerk`(속도 2차 차분/dt², 프레임 3개 이상일 때, 아니면 0.0); `act_ms`가 None이 아니면 `act_ms_mean`, `act_ms_p95` (None이면 키를 넣지 않음 — 참고선은 정책이 `env.step` 안에서 돌아 측정 불가). 모든 값 유한수.
  - `wilson_interval(k: int, n: int, z=1.96) -> tuple[float, float]` — n=0이면 `(0.0, 1.0)`.
  - `bootstrap_mean_ci(values: Sequence[float], n_boot=2000, seed=0) -> tuple[float, float]` — 0개면 `(0.0, 0.0)`, 1개면 `(v, v)`.
  - `CRASH_OUTCOMES = ("crash_vehicle", "crash_object")`
  - `aggregate(rows: Sequence[dict]) -> dict` — 입력 행: `{"scene_id","driver","split","density","outcome", **metrics}`. 출력: `{"groups": [{"driver","split","density"(교통량별 + "all"),"n", "rates": {o: {"value","lo","hi"} for o in Outcome} | {"crash": 충돌 두 종류 합의 Wilson}, "means": {k: {"value","lo","hi"} for k in ["route_completion","avg_speed_kmh","duration_s","max_abs_jerk","max_abs_lat_acc","act_ms_mean"] if 그 그룹에 값이 있는 키}}]}`.

- [ ] **Step 1: 실패하는 테스트 작성**

```python
def test_constant_speed_straight_has_zero_jerk_and_lat():
    m = episode_metrics(straight_frames(n=50, v=10.0, dt=0.1), 1.0, [1.0] * 50, 0.1)
    assert m["max_abs_jerk"] == pytest.approx(0.0, abs=1e-6) and m["max_abs_lat_acc"] == pytest.approx(0.0, abs=1e-6)
    assert m["avg_speed_kmh"] == pytest.approx(36.0)
def test_constant_turn_lat_acc_is_v_times_yaw_rate():
    m = episode_metrics(turn_frames(n=50, v=10.0, yaw_rate=0.1, dt=0.1), 1.0, None, 0.1)
    assert m["max_abs_lat_acc"] == pytest.approx(1.0, rel=1e-3)
def test_heading_wraparound_is_not_a_spike():
    assert episode_metrics(frames_crossing_pi(v=10.0, dt=0.1), 1.0, None, 0.1)["max_abs_lat_acc"] < 5.0
@pytest.mark.parametrize("n", [1, 2])                          # Review Focus 2
def test_tiny_episode_is_finite(n):
    m = episode_metrics(straight_frames(n=n, v=3.0, dt=0.1), 0.0, [0.5] * n, 0.1)
    assert all(math.isfinite(v) for v in m.values())
def test_stuck_car_has_near_zero_avg_speed():                   # Review Focus 3
    m = episode_metrics(straight_frames(n=1000, v=0.0, dt=0.1), 0.02, [1.0] * 1000, 0.1)
    assert m["avg_speed_kmh"] == pytest.approx(0.0) and m["duration_s"] == pytest.approx(100.0)
def test_no_act_times_means_no_act_keys():
    assert "act_ms_mean" not in episode_metrics(straight_frames(n=5, v=1.0, dt=0.1), 1.0, None, 0.1)
def test_wilson_5_of_100():
    lo, hi = wilson_interval(5, 100)
    assert lo == pytest.approx(0.0215, abs=1e-3) and hi == pytest.approx(0.1118, abs=1e-3)
def test_wilson_empty():
    assert wilson_interval(0, 0) == (0.0, 1.0)
def test_bootstrap_is_seeded_and_brackets_mean():
    vals = [1.0, 2.0, 3.0, 4.0, 5.0]
    assert bootstrap_mean_ci(vals) == bootstrap_mean_ci(vals)
    lo, hi = bootstrap_mean_ci(vals); assert lo <= 3.0 <= hi
def test_aggregate_groups_and_crash_rate():
    out = aggregate(sample_rows())   # v1/dev: low 2행(arrived, crash_object), mid 1행(crash_vehicle)
    g = {(x["driver"], x["split"], x["density"]): x for x in out["groups"]}
    assert {("v1", "dev", "low"), ("v1", "dev", "mid"), ("v1", "dev", "all")} <= set(g)
    assert g[("v1", "dev", "all")]["rates"]["crash"]["value"] == pytest.approx(2 / 3)
    assert "duration_s" in g[("v1", "dev", "all")]["means"]
```

- [ ] **Step 2: 실패 확인** — Run: `cd sim && uv run pytest tests/test_metrics.py -q` → FAIL
- [ ] **Step 3: 구현** — numpy 벡터 연산, 부트스트랩 `np.random.default_rng(seed)`.
- [ ] **Step 4: 통과 확인** — Expected: 11 passed
- [ ] **Step 5: 커밋** — `git commit -m "feat(sim): 에피소드 지표와 Wilson·부트스트랩 신뢰구간"`

---

### Task 4: MetaDrive 연결 (평가 세트 환경과 추출)

> MetaDrive 0.4.3에서 확인된 사실(2026-12-01): `env.agent.max_steering == 40.0`(도), `env.agent.steering`·`throttle_brake`는 실제 적용 값(IDM 정책 운전 중에도 채워짐), 조향 +0.5 → heading 증가(왼쪽), `navigation.next_ref_lanes`·`navigation.route_completion` 존재, `env.current_map.road_network.get_all_lanes()` 동작, 차선 `line_types` 값은 `ROAD_LINE_SOLID_SINGLE_WHITE`·`ROAD_LINE_BROKEN_SINGLE_WHITE`·`ROAD_EDGE_BOUNDARY`, 차선 폭 3.5m, 차선 메서드 `position`·`local_coordinates`·`heading_theta_at`·`width_at`·`get_polyline`, `info` 키에 `crash_vehicle`·`crash_object`·`crash_building`·`crash_human`·`crash_sidewalk`·`out_of_road`·`arrive_dest`·`route_completion`, `traffic_density=0.0`이면 주변 차 0대, `agent_policy=IDMPolicy`면 입력 행동 무시하고 정책이 운전.

**Files:** Create `sim/avp/sim/__init__.py`, `sim/avp/sim/env.py`, `sim/avp/sim/extract.py`, `sim/tests/conftest.py`, `sim/tests/test_env_extract.py`

**Interfaces:**
- Consumes: `Frame`, `Ego`, `Agent`, `MapGeometry`, `Line`, `Outcome` (Task 1), `control.find_lead` (Task 2)
- Produces:
  - `avp.sim.env`: `DENSITY = {"low": 0.05, "mid": 0.15, "high": 0.30}`, `SPLIT_SEEDS = {"dev": range(0, 100), "test": range(10_000, 10_100)}`, `DT = 0.1`, `HORIZON = 1000`, `scene_id(split, density, seed) -> str` (`f"{split}-{density}-{seed:05d}"`), `make_env(split: str, density: str, extra_config: dict | None = None) -> MetaDriveEnv` (`use_render=False`, `map=3`, `horizon=HORIZON`, `traffic_density=DENSITY[density]`, `start_seed=SPLIT_SEEDS[split].start`, `num_scenarios=100`, `log_level=50`; extra_config가 덮어씀)
  - `avp.sim.extract`:
    - `STEER_SIGN = 1` (측정: 조향 +0.5 → 왼쪽)
    - `max_steer_rad(env) -> float` — `np.deg2rad(env.agent.max_steering)`
    - `extract_map(env) -> MapGeometry` — 모든 차선의 양쪽 경계를 1m 간격으로 샘플(`lane.position(s, ±width/2)`), `line_types` 매핑 `SOLID→"solid"`, `BROKEN→"broken"`, `ROAD_EDGE_BOUNDARY→"edge"`, 그 밖(NONE 등)은 버림. 같은 경계 중복 제거(양 끝점 좌표 반올림 기준).
    - `extract_frame(env, t: float, plan, id_map: dict[str, int], radius: float = 80.0) -> Frame` — 주변 차는 내 차 반경 `radius` m 안만(용량 예산), 처음 본 순서대로 정수 id. ego steer·throttle은 `env.agent.steering`, `env.agent.throttle_brake`.
    - `reference_path(env, ahead_m=60.0, step_m=1.0) -> np.ndarray` — 현재 차선에서 내 위치의 s부터 끝까지, 이어서 `navigation.next_ref_lanes`(현재 차선 번호와 같은 번호, 없으면 가장 가까운 번호)로 이어지는 중심선 점
    - `lead_in_lane(env, max_range=100.0) -> tuple[float, float] | None` — 주변 차를 현재 차선 `local_coordinates`로 (s, d) 변환, `half_width = lane.width_at(s)/2`로 `find_lead`
    - `route_completion(env) -> float`
    - `outcome_from_info(info: dict, truncated: bool) -> Outcome` — 우선순위: `crash_vehicle` > `crash_object`(info의 `crash_object`·`crash_building`·`crash_human` 중 하나) > `out_of_road`(`out_of_road` 또는 `crash_sidewalk`) > `arrived`(`arrive_dest`) > `timeout`(truncated 또는 그 밖)
- `tests/conftest.py`: `@pytest.fixture md_env` — 호출하면 env를 만드는 객체: `md_env(split, density, extra=None) -> MetaDriveEnv`, `md_env.close_all() -> None`(지금까지 만든 env를 모두 닫음). 테스트가 끝나면 `finally`로 `close_all()`.

- [ ] **Step 1: 실패하는 테스트 작성**

```python
@pytest.mark.metadrive
def test_env_can_be_recreated_in_one_process(md_env):
    md_env("dev", "low").reset(seed=0)
    md_env.close_all(); md_env("dev", "low").reset(seed=1)          # 엔진 싱글턴 누수 없음

@pytest.mark.metadrive
def test_steer_sign_and_max_steer(md_env):
    env = md_env("dev", "low"); env.reset(seed=0); h0 = env.agent.heading_theta
    for _ in range(30): env.step([0.5, 0.5])
    assert np.sign(wrap(env.agent.heading_theta - h0)) == STEER_SIGN
    assert max_steer_rad(env) == pytest.approx(np.deg2rad(40.0))

@pytest.mark.metadrive
def test_map_frame_and_path(md_env):
    env = md_env("dev", "mid"); env.reset(seed=0)
    m = extract_map(env)
    assert len(m.lines) > 0 and {l.kind for l in m.lines} <= {"solid", "broken", "edge"}
    path = reference_path(env)
    assert np.hypot(*(path[0] - np.array(env.agent.position))) < 2.0 and len(path) >= 40
    f = extract_frame(env, 0.0, None, {})
    assert f.ego.speed >= 0 and all(np.hypot(a.x - f.ego.x, a.y - f.ego.y) <= 80.0 for a in f.others)

@pytest.mark.metadrive
def test_zero_traffic_scene_has_no_lead(md_env):                   # Review Focus 4
    env = md_env("dev", "low", {"traffic_density": 0.0}); env.reset(seed=0)
    assert lead_in_lane(env) is None and extract_frame(env, 0.0, None, {}).others == ()

@pytest.mark.parametrize("info,trunc,expected", [
    ({"crash_vehicle": True, "out_of_road": True}, False, "crash_vehicle"),
    ({"crash_building": True}, False, "crash_object"),
    ({"crash_sidewalk": True}, False, "out_of_road"),
    ({"arrive_dest": True}, False, "arrived"),
    ({}, True, "timeout"),                                          # Review Focus 3
])
def test_outcome_priority(info, trunc, expected):
    assert outcome_from_info(info, trunc) == expected
```

- [ ] **Step 2: 실패 확인** — Run: `cd sim && uv run pytest tests/test_env_extract.py -q` → FAIL
- [ ] **Step 3: 구현** — MetaDrive 속성 이름이 다르면 이 파일 안에서만 맞춘다.
- [ ] **Step 4: 통과 확인** — Expected: 9 passed
- [ ] **Step 5: 커밋** — `git commit -m "feat(sim): 평가 세트 환경과 MetaDrive 추출 계층"`

---

### Task 5: 운전자 — 참고선(내장 IDM)과 v1

**Files:** Create `sim/avp/drivers/__init__.py`, `base.py`, `reference_idm.py`, `v1_lane_keep.py`, `sim/tests/test_drivers.py`

**Interfaces:**
- Consumes: `control.*` (Task 2), `extract.*`, `md_env` 픽스처 (Task 4)
- Produces:
  - `avp.drivers.base.Driver` (Protocol): `name: str`, `version: str`, `measures_act_time: bool`, `env_config(self) -> dict`, `reset(self, env) -> None`, `act(self, env) -> tuple[list[float], tuple[tuple[float, float], ...] | None]`
  - `ReferenceIDM` — `name="reference"`, `version="metadrive-0.4.3-idm"`, `measures_act_time=False`, `env_config() -> {"agent_policy": IDMPolicy}`(`metadrive.policy.idm_policy`), `act -> ([0.0, 0.0], None)`
  - `V1Params` dataclass: `v0=13.9`(m/s = 50km/h), `k_lookahead=0.8`, `min_lookahead=5.0`, `wheelbase=2.5`, `a_max=1.5`, `b=3.0`, `s0=2.0`, `T=1.5`
  - `V1LaneKeep(params: V1Params = V1Params())` — `name="v1"`, `version="1.0.0-dev"`(Task 15에서 `"1.0.0"`), `measures_act_time=True`, `env_config() -> {}`. `act`: `reference_path` → `pure_pursuit` → `steer_to_action(δ, max_steer_rad(env), STEER_SIGN)`; `lead_in_lane` → `idm_accel` → `accel_to_throttle`; 계획 경로로 `reference_path`의 앞 20점.
  - `avp.drivers.DRIVERS: dict[str, Callable[[], Driver]] = {"reference": ReferenceIDM, "v1": V1LaneKeep}`

- [ ] **Step 1: 실패하는 테스트 작성** (`@pytest.mark.metadrive`)

```python
def drive(md_env, driver, steps, extra=None, seed=0):
    env = md_env("dev", "low", {**driver.env_config(), **(extra or {})}); env.reset(seed=seed); driver.reset(env)
    p0 = np.array(env.agent.position); info = {}
    for _ in range(steps):
        action, _ = driver.act(env); _, _, term, trunc, info = env.step(action)
        if term or trunc: break
    return env, float(np.hypot(*(np.array(env.agent.position) - p0))), info

def test_reference_idm_moves_forward(md_env):
    _, dist, _ = drive(md_env, ReferenceIDM(), 100); assert dist > 20.0
def test_v1_drives_without_leaving_road(md_env):
    _, dist, info = drive(md_env, V1LaneKeep(), 300)
    assert dist > 50.0 and not info.get("out_of_road", False)
def test_v1_reaches_target_speed_with_no_traffic(md_env):           # Review Focus 4
    env, _, _ = drive(md_env, V1LaneKeep(), 150, extra={"traffic_density": 0.0})
    assert abs(env.agent.speed_km_h - 50.0) < 8.0
def test_v1_returns_plan_points(md_env):
    env = md_env("dev", "low"); env.reset(seed=0); d = V1LaneKeep(); d.reset(env)
    _, plan = d.act(env); assert plan is not None and 2 <= len(plan) <= 20
```

- [ ] **Step 2: 실패 확인** — Run: `cd sim && uv run pytest tests/test_drivers.py -q` → FAIL
- [ ] **Step 3: 구현**
- [ ] **Step 4: 통과 확인** — Expected: 4 passed. 실패하면 파라미터를 바꾸기 전에 원인(조향 부호, 경로 시작점, 단위)부터 찾는다.
- [ ] **Step 5: 커밋** — `git commit -m "feat(sim): 참고선 IDM과 v1 차선 유지 운전자"`

---

### Task 6: 평가 러너와 CLI (시험용 세트 보호, 요약)

**Files:** Create `sim/avp/runner.py`, `sim/avp/__main__.py`, `sim/tests/test_runner.py`

**Interfaces:**
- Consumes: Task 1~5
- Produces:
  - `code_version() -> str` — `git describe --always --dirty`(실패 시 `"unknown"`)
  - `run_episode(driver: Driver, env, split: str, density: str, seed: int) -> tuple[Episode, MapGeometry]` — 이미 만든 env로 `reset(seed)` → 종료(term/trunc)까지, 최대 `HORIZON + 1` 스텝. `measures_act_time`이면 매 스텝 `act` 시간(ms) 측정. 프레임 기록 → `outcome_from_info` → `episode_metrics`.
  - `run_suite(driver_name: str, split: str, densities: Sequence[str], out_dir: Path, workers: int = 6, limit: int | None = None) -> list[Path]` — `limit`은 **(split, density) 조합마다** 앞에서 N개 시드. 시드 목록을 워커 수만큼 덩어리로 나눠 `multiprocessing.get_context("spawn").Pool(workers, maxtasksperchild=1)`에 배분(워커 함수는 `avp.runner` 안의 최상위 함수). **덩어리마다 env 하나를 만들고 시드마다 reset, 끝나면 `finally`로 close.** 출력: `out_dir/runs/{driver}/{scene_id}.json.gz`, `out_dir/maps/{scene_id}.json.gz`(없을 때만).
  - `summarize(data_dir: Path) -> str` — 운전자·분할·교통량별 결과 개수와 평균 경로 완주율 표(텍스트)
  - CLI(`python -m avp`, 작업 폴더 `sim/`):
    - `run --driver {reference|v1} --split {dev|test} [--density low,mid,high] [--limit N] [--workers N] [--confirm-final] [--out ../data]` — `--split test`인데 `--confirm-final`이 없으면 `parser.error`(종료 코드 2): `시험용 세트는 버전 확정 때만 실행합니다. 확정했다면 --confirm-final을 붙이세요.`
    - `summary --data ../data`

- [ ] **Step 1: 실패하는 테스트 작성**

```python
def comparable(ep):
    return ep.outcome, len(ep.frames), {k: v for k, v in ep.metrics.items() if not k.startswith("act_ms")}, \
           [f.ego for f in ep.frames]

@pytest.mark.metadrive
def test_same_seed_same_result(md_env):
    a, _ = run_episode(V1LaneKeep(), md_env("dev", "mid"), "dev", "mid", 3)
    md_env.close_all()
    b, _ = run_episode(V1LaneKeep(), md_env("dev", "mid"), "dev", "mid", 3)
    assert comparable(a) == comparable(b)

@pytest.mark.metadrive
def test_reused_env_matches_fresh_env(md_env):                      # 결과가 워커 수에 따라 달라지지 않음
    env = md_env("dev", "mid"); run_episode(V1LaneKeep(), env, "dev", "mid", 2)
    a, _ = run_episode(V1LaneKeep(), env, "dev", "mid", 3); md_env.close_all()
    b, _ = run_episode(V1LaneKeep(), md_env("dev", "mid"), "dev", "mid", 3)
    assert comparable(a) == comparable(b)

@pytest.mark.metadrive
def test_suite_writes_episode_and_map_files(tmp_path):
    paths = run_suite("v1", "dev", ["low"], tmp_path, workers=2, limit=2)
    assert len(paths) == 2 and (tmp_path / "maps" / "dev-low-00000.json.gz").exists()
    d = read_gz_json(paths[0]); assert d["meta"]["driver"] == "v1" and d["meta"]["metadrive_version"] == "0.4.3"

def test_cli_refuses_test_split_without_confirm():
    r = subprocess.run([sys.executable, "-m", "avp", "run", "--driver", "v1", "--split", "test"],
                       capture_output=True, text=True, cwd=SIM_DIR)
    assert r.returncode == 2 and "--confirm-final" in r.stderr
```

- [ ] **Step 2: 실패 확인** — Run: `cd sim && uv run pytest tests/test_runner.py -q` → FAIL
- [ ] **Step 3: 구현**
- [ ] **Step 4: 통과 확인** — Expected: 4 passed. 두 결정성 테스트 중 하나라도 실패하면 원인(시드 처리, 재사용 env의 잔여 상태)을 찾아 고치기 전에는 다음으로 넘어가지 않는다.
- [ ] **Step 5: 속도·용량 측정** — Run: `cd sim && time uv run python -m avp run --driver v1 --split dev --density low,mid,high --limit 4 --workers 6 --out ../data-exp/probe && du -sh ../data-exp/probe/runs ../data-exp/probe/maps` → 12장면 시간과 용량으로 전체(600장면 × 운전자 2) 시간과 용량을 추정해 기록. **예상 공개 용량이 80MB를 넘으면** 다음 순서로 줄이고 결정 기록 0001에 덧붙인다: ① `extract_frame` 반경 80→60m ② 공개용 묶음에서 주변 차를 5Hz로 솎기(`publish --others-hz 5`).
- [ ] **Step 6: 커밋** — `git commit -m "feat(sim): 평가 러너·CLI, 시험용 세트 보호와 요약"`

---

### Task 7: [관문 G1 — 사용자] v1 알고리즘 이해·설명 + 개발용 세트 첫 평가

> 사용자가 직접 한다. Claude는 자료 준비, 피드백, 질문만 한다.

**Files:** Create `docs/gates/stage1-g1-v1.md`, `web/src/content/ko/v1-lane-keeping.md`(사용자 글)

- [ ] **Step 1: 개발용 세트 전체 실행** — Run: `cd sim && uv run python -m avp run --driver reference --split dev --out ../data && uv run python -m avp run --driver v1 --split dev --out ../data && uv run python -m avp summary --data ../data` → Expected: 운전자마다 300개, 요약 표 출력
- [ ] **Step 2: Claude가 원리 자료 작성** — `docs/gates/stage1-g1-v1.md` 상단: Pure Pursuit 그림(목표점·Ld·α), IDM 식과 각 항의 의미, 코드 위치(`avp/control.py`), 개발용 요약 표.
- [ ] **Step 3: 사용자가 자기 말로 설명 글** — `web/src/content/ko/v1-lane-keeping.md`: 원리, 왜 골랐는지, 알려진 한계. Claude는 틀린 곳만 짚는다.
- [ ] **Step 4: 예상 면접 질문 5개와 답** — 문서에 기록. 막힌 질문은 다시 설명하고 다시 묻는다.
- [ ] **Step 5: AI 없이 즉석 수정** — 사용자가 AI 없이 `V1Params.k_lookahead`를 바꿔 `--density mid --limit 30 --out ../data-exp/k-<값>`으로 돌리고(원래 결과는 덮어쓰지 않음), `summary`로 비교한 값·해석을 기록. 실험 후 코드는 원래 값으로 되돌린다.
- [ ] **Step 6: 통과 표시 후 커밋** — 문서 끝에 "통과: (날짜)". `git commit -m "docs: 관문 G1 — v1 차선 유지 설명과 면접 질문"`

---

### Task 8: 사이트 데이터 묶음과 합성 픽스처

**Files:** Create `sim/avp/publish.py`, `sim/avp/fixtures.py`, `sim/tests/test_publish.py`; Modify `sim/avp/__main__.py`

**Interfaces:**
- Consumes: `read_gz_json`, `write_gz_json`, `episode_to_json`, `map_to_json`, `aggregate`
- Produces:
  - `pick_hero(rows: Sequence[dict]) -> str | None` — 행은 `aggregate` 입력 행과 같은 모양(`scene_id` 포함). 규칙: driver `v1`, split `test`(없으면 `dev`), density `mid`, outcome `arrived` 중 `duration_s` **중앙값**(짝수면 작은 쪽) 장면.
  - `build_site_data(data_dir: Path, out_dir: Path, others_hz: float | None = None) -> None` — 분할·교통량은 파일 안 `meta`에서 읽는다(scene_id를 해석하지 않음). 출력: `out_dir/index.json`(`{"generated_at","drivers":[{"name","version","label"}],"hero_scene_id","scenes":[{"scene_id","split","density","seed","results":{driver:{"outcome","route_completion","duration_s"}}}]}`), `out_dir/scorecard.json`(`aggregate` 결과), `out_dir/episodes/{driver}/{scene_id}.json.gz`, `out_dir/maps/{scene_id}.json.gz`. `others_hz`가 있으면 공개용 사본의 `others`를 그 주기로 솎는다. label: reference → `"참고선 (MetaDrive 내장 IDM, 내 버전 아님)"`, v1 → `"v1 차선 유지"`.
  - `write_fixture_dataset(out_dir: Path) -> None` — MetaDrive 없이 부드러운 합성 궤적: `fixture-dev-low-00000`(arrived, 주변 차 0대), `fixture-dev-mid-00001`(crash_vehicle, 2프레임), `fixture-test-mid-00002`(arrived) × 운전자 2개 → `build_site_data`로 묶음
  - CLI: `publish --data ../data --out ../web/public/data [--others-hz 5]`, `fixture --out ../web/e2e/fixtures/data`

- [ ] **Step 1: 실패하는 테스트 작성**

```python
def test_pick_hero_is_median_not_best():
    rows = [hero_row("a", 30), hero_row("b", 50), hero_row("c", 90)]   # v1/test/mid/arrived
    assert pick_hero(rows) == "b"
def test_pick_hero_none_when_no_arrivals():
    assert pick_hero([{**hero_row("a", 30), "outcome": "timeout"}]) is None
def test_build_site_data_layout(tmp_path):
    write_fixture_dataset(tmp_path / "site")
    idx = json.loads((tmp_path / "site/index.json").read_text())
    assert idx["hero_scene_id"] == "fixture-test-mid-00002" and len(idx["scenes"]) == 3
    assert {s["split"] for s in idx["scenes"]} == {"dev", "test"}
    assert (tmp_path / "site/episodes/v1/fixture-dev-mid-00001.json.gz").exists()
    sc = json.loads((tmp_path / "site/scorecard.json").read_text())
    assert any(g["density"] == "all" for g in sc["groups"])
def test_others_hz_thins_published_copy(tmp_path):
    write_fixture_dataset(tmp_path / "raw")                              # 10Hz
    # raw 묶음의 에피소드를 data_dir 구조로 되돌린 헬퍼로 다시 publish
    build_site_data(as_data_dir(tmp_path / "raw"), tmp_path / "thin", others_hz=5)
    t_raw = read_gz_json(next((tmp_path / "raw/episodes/v1").glob("fixture-test*")))["frames"]["others"]
    t_thin = read_gz_json(next((tmp_path / "thin/episodes/v1").glob("fixture-test*")))["frames"]["others"]
    assert sum(1 for o in t_thin if o) <= sum(1 for o in t_raw if o) // 2 + 1
```

- [ ] **Step 2: 실패 확인** — Run: `cd sim && uv run pytest tests/test_publish.py -q` → FAIL
- [ ] **Step 3: 구현** (솎을 때 빠진 프레임의 `others`는 빈 목록이 아니라 생략 표시 `null` — 웹 보간이 앞뒤 프레임으로 채움. Task 12의 `poseAt`이 `null`을 처리)
- [ ] **Step 4: 통과 확인** — Run: `cd sim && uv run pytest -q -m "not metadrive"` → 전부 pass
- [ ] **Step 5: 웹 픽스처 생성(커밋 대상)** — Run: `cd sim && uv run python -m avp fixture --out ../web/e2e/fixtures/data && du -sh ../web/e2e/fixtures/data` → 500KB 이하. `git check-ignore web/e2e/fixtures/data/index.json`이 아무것도 출력하지 않아야 한다(무시되지 않음).
- [ ] **Step 6: 커밋** — `git add sim web/e2e/fixtures && git commit -m "feat(sim): 사이트 데이터 묶음과 웹 테스트용 합성 픽스처"`

---

### Task 9: [관문 G2 — 사용자] 평가 방법 이해·설명

**Files:** Create `docs/gates/stage1-g2-evaluation.md`, `web/src/content/ko/evaluation-method.md`(사용자 글)

- [ ] **Step 1: Claude가 원리 자료 작성** — 개발용/시험용 분리와 이유, 결과 분류 우선순위(보도 충돌 → 도로 이탈 등), 지표 정의와 위치(`avp/metrics.py`), Wilson 구간과 장면 수의 관계, 부트스트랩, 대표 장면 자동 선택 규칙, 재현성 범위(계산 시간 제외), 주변 차 반경 80m·솎기 같은 공개용 축약이 지표에는 영향 없다는 점.
- [ ] **Step 2: 사용자가 자기 말로 설명 글** — `web/src/content/ko/evaluation-method.md`. Claude는 틀린 곳만 짚는다.
- [ ] **Step 3: 예상 면접 질문 5개와 답** — 예: "충돌률 3%와 5%가 다르다고 말할 수 있나?", "시험용 세트를 왜 한 번만 돌리나?"
- [ ] **Step 4: AI 없이 즉석 수정** — 사용자가 AI 없이 `episode_metrics`에 지표 하나(예: 최저 속도)와 테스트 하나를 추가해 통과시킨다. 사이트에 안 쓸 지표면 되돌린다.
- [ ] **Step 5: 통과 표시 후 커밋** — `git commit -m "docs: 관문 G2 — 평가 방법 설명과 면접 질문"`

---

### Task 10: [사용자 결정] 사이트 시각 디자인 방향

> 스펙 8장: 큰 방향은 1단계 웹 작업 전에 사용자와 시안을 보고 정한다. 구현 시 `frontend-design:frontend-design` 스킬과 브레인스토밍의 시각 도우미를 쓴다.

**Files:** Create `docs/decisions/0003-visual-direction.md`

- [ ] **Step 1: 시안 2~3개** — 같은 내용(첫 화면: 한 줄 소개 + 대표 장면 재생 + 핵심 숫자 3개 / 장면 재생 화면)을 다른 방향으로. 시안마다 색·글꼴·밀도·밝은/어두운 바탕 한 줄.
- [ ] **Step 2: 사용자 선택** — 고른 시안과 이유, 색 토큰(배경·글자·강조·성공·실패·시험용 표시), 글꼴, 간격 단위를 결정 기록에.
- [ ] **Step 3: 커밋** — `git commit -m "docs: 사이트 시각 디자인 방향 결정"`

---

### Task 11: 웹 뼈대·테스트 도구 설정, 데이터 로더, 한국어 오류

**Files:**
- Create: `web/` 프로젝트, `web/vite.config.ts`(test 설정 포함), `web/src/test-setup.ts`, `web/playwright.config.ts`, `web/src/data/types.ts`, `web/src/data/load.ts`, `web/src/data/fixture-shape.test.ts`, `web/src/i18n/ko.ts`, `web/src/i18n/index.ts`, `web/src/ui/ErrorState.tsx`, `web/src/ui/Loading.tsx`, `web/src/ui/Layout.tsx`, `web/src/data/load.test.ts`, `web/src/ui/ErrorState.test.tsx`, `web/vercel.json`, `docs/decisions/0004-static-hosting-vercel.md`

**Interfaces:**
- Consumes: Task 1·8의 JSON 배치, Task 10의 디자인 토큰
- Produces:
  - `types.ts`: `EpisodeJson`, `MapJson`, `IndexJson`, `ScorecardJson`, `Outcome` — Python과 필드 이름 1:1. `frames.others` 원소는 `number[][] | null`(솎인 프레임).
  - `load.ts`: `class DataLoadError extends Error { kind: "not_found" | "corrupt" | "network" }` (템플릿의 `erasableSyntaxOnly` 때문에 생성자 매개변수 속성 대신 필드 선언), `fetchJson<T>(url: string, timeoutMs = 15000): Promise<T>`, `fetchGzJson<T>(url: string, timeoutMs = 15000): Promise<T>` —
    - 404 → `not_found`. 응답 `content-type`이 `text/html`이거나 본문이 `<`로 시작 → `not_found`(정적 호스팅·vite preview는 없는 파일에 index.html을 200으로 돌려줌).
    - 본문 첫 두 바이트가 `1f 8b`면 `new Response(bytes).body!.pipeThrough(new DecompressionStream("gzip"))`로 풀고, 아니면(호스팅이 이미 풀어 보낸 경우) 그대로 JSON 파싱. 풀기·파싱 실패 → `corrupt`.
    - `AbortController` 시간 제한 초과·fetch 실패 → `network`.
    - `dataBase()` = `"/data"`. `loadIndex()`, `loadScorecard()`, `loadEpisode(driver, sceneId)`, `loadMap(sceneId)`.
  - `i18n`: `t(key: keyof typeof ko): string`. `error.notFound` = "장면 데이터를 불러오지 못했습니다", `error.corrupt` = "데이터 파일이 손상되어 열 수 없습니다", `error.network` = "네트워크 오류로 데이터를 받지 못했습니다", `action.retry` = "다시 시도"
  - `ErrorState({ error: DataLoadError, onRetry: () => void })`
  - `vercel.json`: SPA 되돌리기 `{"source": "/((?!data/).*)", "destination": "/index.html"}`, `/data/(.*)\\.gz`에 `Content-Type: application/octet-stream`, `Cache-Control: public, max-age=3600`

- [ ] **Step 1: 프로젝트 생성(기존 `web/` 내용과 병합)과 도구 설정**
  Run: `pnpm create vite@9 .web-tmp --template react-ts --no-interactive --no-immediate && rsync -a --ignore-existing .web-tmp/ web/ && rm -rf .web-tmp && cd web && pnpm install && pnpm add react-router-dom three @react-three/fiber @react-three/drei marked && pnpm add -D vitest jsdom @testing-library/react @testing-library/jest-dom @playwright/test @types/three`
  설정:
  - `vite.config.ts`의 `test`: `environment: "jsdom"`, `setupFiles: ["src/test-setup.ts"]`(`import "@testing-library/jest-dom/vitest"`), `exclude: [...configDefaults.exclude, "e2e/**"]`
  - 테스트 파일은 `test`·`expect`·`vi`를 `vitest`에서 명시적으로 import. `tsconfig.app.json`의 `exclude`에 `src/**/*.test.ts(x)`, `src/test-setup.ts` 추가(빌드의 `tsc -b`가 테스트 전역 타입 때문에 깨지지 않게).
  - `playwright.config.ts`: `testDir: "e2e"`, `baseURL: process.env.PLAYWRIGHT_BASE_URL ?? "http://localhost:4173"`, `PLAYWRIGHT_BASE_URL`이 없을 때만 `webServer.command = "pnpm vite build --outDir dist-e2e && rm -rf dist-e2e/data && cp -R e2e/fixtures/data dist-e2e/data && pnpm vite preview --outDir dist-e2e --port 4173 --strictPort"`
  Expected: `pnpm build`, `pnpm vitest run`(테스트 0개로 통과) 성공
- [ ] **Step 2: 실패하는 테스트 작성**

```ts
test("gzip 응답을 풀어 JSON으로 읽는다", async () => {
  mockFetch(gzipBytes(JSON.stringify({ a: 1 })));
  expect(await fetchGzJson("/x.json.gz")).toEqual({ a: 1 });
});
test("호스팅이 이미 풀어 보낸 JSON도 읽는다", async () => {
  mockFetch(new TextEncoder().encode(JSON.stringify({ a: 1 })));
  expect(await fetchGzJson("/x.json.gz")).toEqual({ a: 1 });
});
test("404면 not_found", async () => {                                   // Review Focus 1
  mockFetch404(); await expect(fetchGzJson("/x.json.gz")).rejects.toMatchObject({ kind: "not_found" });
});
test("HTML이 200으로 오면 not_found", async () => {                     // Review Focus 1
  mockFetch(new TextEncoder().encode("<!doctype html><html></html>"), { "content-type": "text/html" });
  await expect(fetchGzJson("/x.json.gz")).rejects.toMatchObject({ kind: "not_found" });
});
test("깨진 gzip이면 corrupt", async () => {                              // Review Focus 1
  mockFetch(new Uint8Array([0x1f, 0x8b, 1, 2, 3]));
  await expect(fetchGzJson("/x.json.gz")).rejects.toMatchObject({ kind: "corrupt" });
});
test("응답이 멈추면 시간 제한 후 network", async () => {                 // Review Focus 1
  mockFetchHang(); await expect(fetchGzJson("/x.json.gz", 50)).rejects.toMatchObject({ kind: "network" });
});
test("오류 화면은 한국어 안내와 다시 시도 버튼", () => {
  const onRetry = vi.fn();
  render(<ErrorState error={new DataLoadError("not_found")} onRetry={onRetry} />);
  expect(screen.getByText("장면 데이터를 불러오지 못했습니다")).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "다시 시도" })); expect(onRetry).toHaveBeenCalled();
});
test("커밋된 픽스처가 types.ts 모양과 맞는다", async () => {              // Python↔TS 형식 어긋남 방지
  const idx: IndexJson = JSON.parse(readFileSync("e2e/fixtures/data/index.json", "utf8"));
  expect(idx.scenes[0]).toHaveProperty("results"); expect(idx).toHaveProperty("hero_scene_id");
  const ep: EpisodeJson = JSON.parse(gunzipSync(readFileSync(`e2e/fixtures/data/episodes/v1/${idx.scenes[0].scene_id}.json.gz`)).toString());
  expect(ep.schema).toBe("avp.episode/1"); expect(ep.frames.ego[0]).toHaveLength(6);
});
```

- [ ] **Step 3: 실패 확인** — Run: `cd web && pnpm vitest run` → FAIL
- [ ] **Step 4: 구현** — `Layout`은 Task 10의 토큰을 CSS 변수로, 상단 메뉴(첫 화면·성적표·장면·설명).
- [ ] **Step 5: 통과 확인** — Run: `cd web && pnpm vitest run && pnpm build` → 8 passed, 빌드 성공
- [ ] **Step 6: 결정 기록 0004** — Vercel 정적 배포(무료 범위, CLI로 로컬 데이터 업로드, SPA 되돌리기), 브라우저에서 gzip을 푸는 이유(업로드 용량), 대안(GitHub Pages / 별도 객체 저장소). 한도: Hobby CLI 업로드 100MB → 공개 묶음 80MB 예산.
- [ ] **Step 7: 커밋** — `git commit -m "feat(web): 웹 뼈대·테스트 설정, gzip 데이터 로더, 한국어 오류 화면"`

---

### Task 12: 재생기 (보간, 3D 장면, 시간 막대, 그래프)

> 그래프 코드를 쓰기 전에 `dataviz` 스킬을 읽는다.

**Files:** Create `web/src/data/pose.ts`, `web/src/player/usePlayback.ts`, `Scene3D.tsx`, `WebGLBoundary.tsx`, `Timeline.tsx`, `LineChart.tsx`, `Player.tsx`, 테스트 `web/src/data/pose.test.ts`, `web/src/player/usePlayback.test.ts`, `web/src/player/Player.test.tsx`; dev 전용 픽스처 서빙: `vite.config.ts`에 `FIXTURES=1`일 때 `/data/*`를 `e2e/fixtures/data`에서 내주는 작은 미들웨어 플러그인

**Interfaces:**
- Consumes: `EpisodeJson`, `MapJson` (Task 11)
- Produces:
  - `pose.ts`: `type Pose = { x: number; y: number; heading: number }`, `lerpAngle(a, b, u): number`(최단 방향), `poseAt(ep: EpisodeJson, t: number): { ego: Pose & { speed: number }; others: Array<Pose & { id: number; length: number; width: number }>; frameIndex: number }` — 두 프레임 사이 선형 보간, 주변 차는 id로 짝지음(한쪽에만 있으면 그 값), `others`가 `null`인 프레임은 앞뒤의 가장 가까운 `null` 아닌 프레임으로 보간, t는 `[0, 마지막 t]`로 자름, 프레임 1개면 그 프레임.
  - `usePlayback(duration: number)` → `{ t, playing, rate: 0.5|1|2|4, play(), pause(), seek(t), setRate(r) }` — rAF 콜백의 타임스탬프 인자로 경과 시간 계산(첫 틱은 기준점), 끝에서 멈춤.
  - `Scene3D({ map, ep, t })` — 좌표 매핑 **(x, y) → (x, 0, −y)**(그냥 y→z로 두면 좌우가 뒤집혀 좌측통행처럼 보임). 위에서 내려다보는 직교 카메라가 내 차를 따라감, 차선 선(종류별 색), 주변 차(instancing 상자), 내 차(강조색), 계획 경로(선), 끌어서 시점 이동 + "내 차 따라가기" 버튼.
  - `WebGLBoundary({ children })` — 자식이 던지는 오류(WebGL 컨텍스트 생성 실패 포함)를 잡아 `t("error.webgl")` = "이 기기에서는 3D 화면을 표시할 수 없습니다" 안내를 보여줌
  - `Timeline({ duration, t, playing, rate, outcome, onSeek, onPlay, onPause, onRate })` — 재생/정지(접근성 이름 "재생"/"정지"), 배속, 끌어서 이동, 충돌이면 끝에 표식. 현재 시각 요소에 `data-testid="time"`, `data-t={t}`.
  - `LineChart({ series: Array<{ label: string; xs: number[]; ys: number[] }>, cursorX: number, unit: string })` — SVG, 커서 세로선 동기화, 점 1개여도 그림.
  - `Player({ map, ep, autoplay?: boolean })` — `WebGLBoundary(Scene3D)` + Timeline + 그래프 2개(속도 km/h, 조향).

- [ ] **Step 1: 실패하는 테스트 작성**

```ts
test("lerpAngle은 π를 건너는 최단 방향", () => {
  const r = lerpAngle(3.0, -3.0, 0.5); expect(Math.cos(r)).toBeCloseTo(-1, 2);
  expect(Math.abs(lerpAngle(3.0, -3.0, 0.25) - 3.07)).toBeLessThan(0.01);
});
test("두 프레임 사이 중간 시각은 중간 위치", () => {
  expect(poseAt(twoFrameEpisode({ x0: 0, x1: 10, dt: 0.1 }), 0.05).ego.x).toBeCloseTo(5);
});
test("솎인(null) 프레임의 주변 차는 앞뒤 프레임으로 보간", () => {
  const p = poseAt(thinnedEpisode(), 0.1); expect(p.others.find(o => o.id === 1)?.x).toBeCloseTo(1);
});
test("프레임 1개 에피소드도 위치를 준다", () => {                       // Review Focus 2
  expect(poseAt(oneFrameEpisode(), 3.0).frameIndex).toBe(0);
});
test("재생은 rAF 시각으로 흐르고 끝에서 멈춘다", () => {
  vi.useFakeTimers();
  const { result } = renderHook(() => usePlayback(1.0));
  act(() => { result.current.setRate(4); result.current.play(); });
  act(() => { vi.advanceTimersByTime(300); });
  expect(result.current.t).toBe(1.0); expect(result.current.playing).toBe(false);
  vi.useRealTimers();
});
test("주변 차 0대·1프레임 에피소드도 재생기가 그려진다", () => {          // Review Focus 2·4
  render(<Player map={smallMap()} ep={oneFrameNoOthersEpisode()} />);   // Scene3D는 vi.mock으로 가짜
  expect(screen.getByRole("button", { name: "재생" })).toBeInTheDocument();
});
test("3D가 실패해도 한국어 안내를 보여준다", () => {                     // Review Focus 5
  render(<WebGLBoundary><Throws /></WebGLBoundary>);
  expect(screen.getByText("이 기기에서는 3D 화면을 표시할 수 없습니다")).toBeInTheDocument();
});
```

- [ ] **Step 2: 실패 확인** — Run: `cd web && pnpm vitest run` → FAIL
- [ ] **Step 3: 구현**
- [ ] **Step 4: 통과 확인** — Run: `cd web && pnpm vitest run` → 전부 pass
- [ ] **Step 5: 눈으로 확인** — Run: `cd web && FIXTURES=1 pnpm dev` → 픽스처 장면을 재생해 좌우가 맞는지(오른쪽 통행), 초당 60프레임 근처인지 브라우저 성능 패널로 확인하고 수치를 기록.
- [ ] **Step 6: 커밋** — `git commit -m "feat(web): 보간 재생기, 3D 장면, 시간 막대, 그래프"`

---

### Task 13: 페이지 + 브라우저 자동 테스트

**Files:** Create `web/src/pages/Home.tsx`, `Scorecard.tsx`, `Scenes.tsx`, `SceneView.tsx`, `About.tsx`, `web/src/content/ko/ai-disclosure.md`, `web/src/content/ko/limitations.md`, `web/e2e/site.spec.ts`; Modify `web/src/App.tsx`, `web/src/i18n/ko.ts`

**Interfaces:**
- Consumes: 로더(Task 11), `Player`(Task 12), 사용자 글(`v1-lane-keeping.md`, `evaluation-method.md`)
- Produces (경로):
  - `/` Home — 한 줄 소개 "시뮬레이터에서 자율주행 개발 흐름을 끝까지 돌려 보고, 그것을 평가하는 도구를 만들었습니다." / `hero_scene_id` 자동 재생(`data-testid="hero-player"`, "대표 장면은 규칙으로 자동 선택" 표시, 3D는 `React.lazy`로 지연 로딩) / 핵심 숫자 3개(`data-testid="key-number"`): ① "시험용 장면 N개 중 충돌률 X% (95% 구간 lo~hi)"(`rates.crash`) ② "경로 완주율 Y%" ③ 알려진 한계 1줄(`limitations.md` 첫 줄). 시험용 결과가 없으면 ①②는 개발용 값 + "개발용 세트 기준".
  - `/scorecard` — 운전자 × 지표 × (분할, 교통량) 표, 구간 표시. 참고선은 "내 버전 아님", 계산 시간이 없으면 "해당 없음".
  - `/scenes` — 필터(분할·교통량·결과), 시험용 행에 "시험용 — 튜닝·학습에 사용 안 함".
  - `/scenes/:sceneId?driver=v1` — **먼저 `index.json`에서 장면을 찾고 없으면 `not_found` 오류 화면**, 있으면 재생기 + 운전자 전환 + 결과·지표 요약. 로드 실패 시 `ErrorState`.
  - `/about` — v1 설명, 평가 방법, 알려진 한계, AI 사용 공개, 결정 기록 제목 목록(`ko.ts`에 직접 적음 — `docs/`는 Vite 루트 밖), 저장소 링크 자리.

- [ ] **Step 1: 실패하는 e2e 테스트 작성** — 장면 id는 하드코딩하지 않고 `/data/index.json`에서 읽는다(배포본에서도 같은 테스트를 쓰기 위해).

```ts
async function heroId(page) { return (await (await page.request.get("/data/index.json")).json()).hero_scene_id; }

test("첫 화면: 소개, 재생 캔버스, 핵심 숫자 3개", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByTestId("hero-player").locator("canvas")).toBeVisible();
  await expect(page.getByTestId("key-number")).toHaveCount(3);
});
test("장면을 열고 재생하면 시간이 흐른다", async ({ page }) => {
  await page.goto(`/scenes/${await heroId(page)}?driver=v1`);
  await page.getByRole("button", { name: "재생" }).click();
  await expect.poll(async () => Number(await page.getByTestId("time").getAttribute("data-t"))).toBeGreaterThan(0.2);
});
test("시험용 장면에는 시험용 표시", async ({ page }) => {
  await page.goto("/scenes");
  await expect(page.getByText("시험용 — 튜닝·학습에 사용 안 함").first()).toBeVisible();
});
test("없는 장면은 한국어 오류와 다시 시도", async ({ page }) => {             // Review Focus 1
  await page.goto("/scenes/no-such-scene?driver=v1");
  await expect(page.getByText("장면 데이터를 불러오지 못했습니다")).toBeVisible();
  await expect(page.getByRole("button", { name: "다시 시도" })).toBeVisible();
});
test.describe("휴대폰 세로 화면", () => {                                      // Review Focus 5
  test.use({ viewport: { width: 390, height: 844 }, hasTouch: true });
  test("가로 스크롤 없음", async ({ page }) => {
    for (const path of ["/", "/scorecard", `/scenes/${await heroId(page)}?driver=v1`]) {
      await page.goto(path);
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
    }
  });
  test("재생 버튼을 누를 수 있다", async ({ page }) => {
    await page.goto(`/scenes/${await heroId(page)}?driver=v1`);
    await page.getByRole("button", { name: "재생" }).tap();
  });
});
```

- [ ] **Step 2: 실패 확인** — Run: `cd web && pnpm exec playwright install chromium && pnpm exec playwright test` → FAIL
- [ ] **Step 3: 구현**
- [ ] **Step 4: 통과 확인** — Run: `cd web && pnpm exec playwright test && pnpm vitest run` → 전부 pass
- [ ] **Step 5: 번들 예산** — Run: `cd web && pnpm build` → 첫 화면 초기 JS(gzip) 300KB 이하인지 빌드 출력으로 확인·기록. 넘으면 3D 관련 코드 분할부터 조정.
- [ ] **Step 6: 커밋** — `git commit -m "feat(web): 첫 화면·성적표·장면·설명 페이지와 브라우저 테스트"`

---

### Task 13b: MetaDrive 실제 렌더링 영상 (사용자 요청, 2026-12-01 추가)

> 브라우저 재생은 기록을 다시 그린 것이므로, MetaDrive가 직접 렌더링한 영상을 함께 실어 "실제 시뮬레이터에서 돌렸다"는 증거로 삼는다.

**Files:** Create `sim/avp/sim/mac_render.py`(설계 부록 A의 맥 렌더링 우회), `sim/avp/clips.py`, `sim/tests/test_clips.py`; Modify `sim/avp/publish.py`(clips 복사·index에 목록), `sim/avp/__main__.py`(`clips` 명령), `web/src/data/types.ts`(`IndexJson.clips`)

**Interfaces:**
- `apply_mac_render_patch() -> None` — macOS에서만, 여러 번 불러도 한 번만 적용(안티에일리어싱 0, `gl-version 3 2`, simplepbr `use_330`, 셰이더 `texture2D(`→`texture(`, 지형 셰이더 사본).
- `pick_clip_scenes(rows) -> list[dict]` — 규칙: v1 · 시험용(없으면 개발용) · 교통량 중간에서 ① 대표 장면(`pick_hero`) ② 시드 순서상 첫 `crash_vehicle` ③ 첫 `out_of_road`. 각 `{"driver","scene_id","split","density","seed","reason"}`(reason: `"대표 장면"`, `"첫 차량 충돌"`, `"첫 도로 이탈"`). 해당 장면이 없으면 건너뜀.
- `render_clip(pick: dict, recorded: dict, out_path: Path, max_seconds=30.0, size=(960, 540)) -> dict` — 화면을 켠 MetaDrive로 같은 운전자·시드를 다시 돌리며 매 스텝 `env.capture()`. **프레임 수와 결과가 기록(`recorded`)과 다르면 `ClipMismatch` 예외**(기록과 어긋난 영상은 싣지 않음). 마지막 `max_seconds` 구간을 ffmpeg(libx264, 10fps, crf 28, faststart)로 MP4. 길 안내 표지는 끔(`show_navi_mark` 등).
- `publish`: `data/clips/{driver}/{scene_id}.mp4`가 있으면 `out/clips/`로 복사, `index.json`에 `"clips": [{"driver","scene_id","reason","path"}]`.
- CLI: `python -m avp clips --data ../data` (사용 전 확인: 렌더링 중 화면 창이 잠깐 열림)
- 웹: 첫 화면에 "MetaDrive에서 실제로 돌린 장면" 영상 줄(소리 없음, 반복, 선택 규칙 표시), 장면 화면에서 영상이 있는 장면은 "MetaDrive 화면" 보기 전환.

- [ ] Step 1: 실패하는 테스트 — `pick_clip_scenes` 규칙(대표·첫 충돌·첫 이탈, 없으면 건너뜀, 시험용 우선), `render_clip`이 기록과 다르면 `ClipMismatch`(`@pytest.mark.render`, 짧은 장면 하나)
- [ ] Step 2~4: 구현, 통과 확인 (`uv run pytest -q -m "not render"` + `uv run pytest -q -m render tests/test_clips.py`)
- [ ] Step 5: 웹 반영(Task 13 페이지에 포함), e2e: 픽스처에 짧은 테스트 영상 1개 포함, 첫 화면에 `<video>` 표시 확인
- [ ] Step 6: 커밋

---

### Task 14: [관문 G3 — 사용자] 웹 재생 구조 이해·설명

**Files:** Create `docs/gates/stage1-g3-web.md`, `web/src/content/ko/ai-workflow.md`(사용자 글)

- [ ] **Step 1: Claude가 원리 자료 작성** — 프레임 형식과 열 단위 압축, 브라우저 gzip 풀기와 "이미 풀린 응답"·"HTML로 온 응답" 처리, 10Hz → 60fps 보간과 각도 보간, 솎인 프레임 처리, 재생 시각 하나로 3D·시간 막대·그래프 동기화, 3D 성능(instancing, 지연 로딩), 오류·WebGL 실패 설계.
- [ ] **Step 2: 사용자가 자기 말로 설명** — 각 3~5문장. Claude는 틀린 곳만 짚는다.
- [ ] **Step 3: 예상 면접 질문 5개와 답** — 예: "프레임이 10Hz인데 화면이 부드러운 이유는?", "장면 파일이 1MB를 넘으면 무엇부터 줄일 건가?"
- [ ] **Step 4: AI 없이 즉석 수정** — 사용자가 AI 없이 그래프 하나(예: 가속 페달)를 재생기에 추가하고 커서 동기화 확인.
- [ ] **Step 5: AI 활용 과정 기록** (스펙 2.1) — Step 4와 같은 크기의 기능 하나를 이번에는 AI와 함께 추가하며 요구 정리 → AI 지시 → 검토·수정 → 테스트 과정을 `web/src/content/ko/ai-workflow.md`에 사용자가 기록, About의 AI 사용 공개 아래에 링크.
- [ ] **Step 6: 통과 표시 후 커밋** — `git commit -m "docs: 관문 G3 — 웹 재생 구조 설명과 AI 활용 기록"`

---

### Task 15: v1 확정, 시험용 세트 실행, 공개 배포

**Files:** Modify `sim/avp/drivers/v1_lane_keep.py`(`version="1.0.0"`), `web/index.html`, 루트 `README.md`, `web/src/pages/About.tsx`; Create `web/scripts/og-image.ts`, `web/public/og.png`, `docs/gates/stage1-release.md`

- [ ] **Step 1: v1 버전 확정** — `version="1.0.0"` 커밋 후 개발용 세트를 새 버전으로 다시 실행(`run --driver v1 --split dev --out ../data`). 코드 버전이 `-dirty`가 아닌지 `summary`의 meta로 확인.
- [ ] **Step 2: 시험용 세트 실행 (단 한 번)** — Run: `cd sim && uv run python -m avp run --driver reference --split test --confirm-final --out ../data && uv run python -m avp run --driver v1 --split test --confirm-final --out ../data` → 각 300개. 이 결과를 보고 v1을 고치지 않는다.
- [ ] **Step 2b: MetaDrive 영상 (Task 13b)** — Run: `cd sim && uv run python -m avp clips --data ../data` (화면 창이 잠깐 열림) → `data/clips/`에 영상, 기록과 다른 장면은 건너뜀
- [ ] **Step 3: 사이트 데이터** — Run: `cd sim && uv run python -m avp publish --data ../data --out ../web/public/data [Task 6 Step 5에서 정한 경우 --others-hz 5] && du -sh ../web/public/data && find ../web/public/data/episodes -size +1000k` → 전체 80MB 이하, 마지막 명령 출력 없음
- [ ] **Step 3b: 공개 전 검사** — Run: `cd sim && uv run python -m avp release-check --repo ..` → Expected: `공개 전 검사 통과`. 실패하면 배포하지 않는다(본인 글·관문 통과·버전 확정·시험용 결과).
- [ ] **Step 4: [사용자 확인] 공개 GitHub 저장소** — 공개 여부·이름을 사용자에게 묻는다(외부 공개 행위). 승인되면 `gh repo create` 후 About 저장소 링크 채우기.
- [ ] **Step 5: [사용자 로그인] Vercel 첫 배포** — 구현 시 `vercel:deployments-cicd` 스킬을 읽는다. 사용자가 `! vercel login` 후, Run: `cd web && vercel link --yes --project <이름> && vercel pull --yes --environment=production && vercel build --prod && vercel deploy --prebuilt --prod` → 프로덕션 도메인 `<이름>.vercel.app` 확인
- [ ] **Step 6: 로그인 없이 열리는지 확인** — Run: `curl -sI https://<이름>.vercel.app/ | head -1 && curl -sI https://<이름>.vercel.app/data/index.json | head -1` → 둘 다 `200`. 401이면 배포 보호 설정(Standard Protection은 생성 URL만 막고 프로덕션 도메인은 공개)과 접속한 주소가 프로덕션 도메인인지 확인. 사람들에게는 **프로덕션 도메인만** 공유.
- [ ] **Step 7: 링크 미리보기와 README** — `web/scripts/og-image.ts`(Playwright로 배포된 첫 화면 대표 장면을 1200×630 캡처) → `web/public/og.png`. `index.html`에 `og:title`, `og:description`, **절대 주소** `og:image`(`https://<이름>.vercel.app/og.png`), `twitter:card`. `README.md`: 포지셔닝 문구, 실행 방법(`uv sync`, `python -m avp run/summary/publish`, `pnpm dev`), 평가 규칙, AI 사용 공개, 결정 기록·관문 문서 위치. 다시 Step 5의 build·deploy.
- [ ] **Step 8: 배포본 검증** — Run: `cd web && PLAYWRIGHT_BASE_URL=https://<이름>.vercel.app pnpm exec playwright test` → 전부 pass. 휴대폰 실기기로 첫 화면 열기, Lighthouse(모바일) 성능 점수와 첫 화면 표시 시간을 `docs/gates/stage1-release.md`에 기록. 2초를 넘으면 원인과 조치를 적는다.
- [ ] **Step 9: 커밋** — `git commit -m "release: 1단계 — v1 1.0.0 시험용 평가와 공개 배포"`
