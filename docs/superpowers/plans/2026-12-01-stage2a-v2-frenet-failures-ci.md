# 2A단계: v2 Frenet 플래너 + 실패 자동 분류 + 버전 비교 + CI 회귀 시험 — 구현 계획

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 차선 변경·회피를 하는 v2(Frenet 후보 궤적 + 비용 선택)를 만들고, 실패를 유형·위치별로 자동 분류해 사이트에 실패 분석·버전 비교(v1 대 v2) 화면을 더하며, 코드가 바뀔 때마다 GitHub Actions에서 회귀 시험(NRT)을 돌린다.

**Architecture:** `sim/avp/frenet.py`(순수 수학: 다항식 궤적, Frenet↔좌표, 충돌 검사, 비용 선택)와 `sim/avp/drivers/v2_frenet.py`(MetaDrive 연결)로 나눈다. 실패 분류는 러너가 종료 순간의 상태로 계산해 에피소드 파일에 `failure`로 싣는다. 웹은 같은 장면의 두 운전자 에피소드를 함께 받아 한 재생 시각으로 겹쳐 그린다. CI는 개발용 일부 장면을 헤드리스로 돌려 커밋된 기준값과 비교한다.

**Tech Stack:** 1단계와 같음(Python 3.11, MetaDrive 0.4.3, numpy, pytest / React, TS, Vite, r3f, vitest, Playwright) + GitHub Actions(ubuntu-latest, uv, pnpm)

**Spec:** `docs/superpowers/specs/2026-12-01-av-portfolio-design.md` (5.2 v2, 5.5 실패 분류·CI 회귀 시험, 5.6 버전 비교·실패 분석, 7장 2단계). 이 계획은 2단계 중 nuScenes(2B)·스트리밍(2C)을 뺀 부분이다.

## Global Constraints

- **v1 1.0.0은 고정**: `sim/avp/drivers/v1_lane_keep.py`의 동작을 바꾸지 않는다. v1을 다시 돌리는 것은 새 기록 항목(`failure`)을 채우기 위한 것뿐이며, 같은 시드면 결과·지표가 그대로여야 한다(다르면 멈추고 원인부터 찾는다).
- 튜닝·실패 분석·다음 버전 결정은 **개발용 세트만**. v2 시험용 세트는 v2 1.0.0 확정 뒤 단 한 번(`--confirm-final`).
- "개선 폭"은 **직전 자기 버전 대비**(v2 − v1). 참고선은 계속 "내 버전 아님".
- 사이트 문구는 `web/src/i18n/ko.ts`(새 문구)와 `web/src/content/ko/*.md`. 실패 유형·블록 이름은 한국어.
- 두 운전자를 겹쳐 그리는 색은 dataviz 검증기(`validate_palette.js`)를 통과한 쌍만 쓰고, 범례와 직접 라벨을 함께 둔다(색만으로 구분하지 않음).
- 공개 데이터 묶음 **80MB 이하**(운전자 3개). 넘으면 `publish --others-hz 5`.
- 코드 식별자 영어, 주석·문서·커밋·화면 문구 한국어. 커밋 끝에 `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. 작업 브랜치 `stage2a`.
- 공개 전 `python -m avp release-check --repo ..` 통과, 배포는 1단계와 같은 방식(`web/`에서 `vercel build --prod` → `vercel deploy --prebuilt --prod`).

## Review Focus

1. **옆 차선이 없는 도로(1차로)나 경로 중간에 차선 수가 바뀌는 곳** → v2는 실제로 있는 차선으로만 후보를 만든다(없는 차선으로 바꾸지 않음). (Task 3)
2. **모든 후보가 충돌하는 막힌 상황** → v2는 예외 없이 현재 차선에서 강하게 감속한다. (Task 2, Task 3)
3. **비교할 두 운전자 중 한쪽 결과가 없는 장면** → 비교 화면이 비지 않고 "이 운전자의 결과가 없습니다"를 보여준다. (Task 5)
4. **충돌했는데 마지막 프레임에 주변 차 기록이 없는 경우**(반경 밖·솎기) → 분류가 예외 없이 "차량 충돌(상대 위치 불명)". (Task 1)
5. **CI(Linux)와 맥에서 물리 결과가 조금 다른 경우** → 허용 오차 안이면 통과, 넘으면 무엇이 얼마나 달라졌는지 한국어로 출력. (Task 6)

---

## File Structure

```
sim/avp/failure.py           # 블록 기호, 실패 분류
sim/avp/frenet.py            # 다항식 궤적, Frenet↔좌표, 예측·충돌 검사, 비용 선택 (MetaDrive 없음)
sim/avp/drivers/v2_frenet.py # v2 운전자 (MetaDrive 연결)
sim/avp/nrt.py               # 회귀 시험: 실행·기준값 비교
sim/nrt/baseline.json        # 커밋된 회귀 기준값
sim/tests/test_failure.py, test_frenet.py, test_v2.py, test_nrt.py
web/src/player/Scene3D.tsx, Player.tsx, LineChart.tsx   # 비교(두 번째 운전자) 지원
web/src/pages/Failures.tsx   # 실패 분석 페이지
web/src/content/ko/failures.md, v2-frenet.md
.github/workflows/ci.yml
```

---

### Task 1: 실패 자동 분류 (유형·위치)

**Files:** Create `sim/avp/failure.py`, `sim/tests/test_failure.py`; Modify `sim/avp/frames.py`(`Episode.failure`), `sim/avp/runner.py`(종료 시 분류), `sim/avp/publish.py`(index의 장면 결과에 `failure`), `web/src/data/types.ts`

**Interfaces:**
- Produces (`avp.failure`):
  - `BLOCK_LABEL = {"S": "직선", "C": "곡선", "X": "교차로", "T": "T자 교차로", "O": "로터리", "r": "진입 램프", "R": "진출 램프", "f": "분기", "F": "분기", "y": "병목", "Y": "병목", "$": "톨게이트", "I": "출발 구간", "B": "양방향 도로", "U": "U턴 교차로", "P": "주차장", "?": "알 수 없음"}` (MetaDrive 0.4.3 `pgblock`의 `ID` 값)
  - `block_type(node: str) -> str` — 노드 이름 `"<숫자><기호><숫자>_<숫자>_"`에서 기호. `">"`, `">>"`, `">>>"` → `"I"`. 그 밖 → `"?"`.
  - `classify_failure(outcome: Outcome, ego: Ego, others: Sequence[Agent], end_node: str | None, yaw_rate: float) -> dict | None` — `arrived`면 `None`. 반환 `{"kind": str, "block": str}`:
    - `crash_vehicle`: 가장 가까운 주변 차를 내 차 좌표계로 → 앞(x > 1.0)이면 `"앞차 추돌"`, 뒤(x < −1.0)면 `"후방 추돌"`, 그 사이면 `"측면 충돌"`. 주변 차가 없으면 `"차량 충돌(상대 위치 불명)"`.
    - `crash_object` → `"물체 충돌"`.
    - `out_of_road`: |yaw_rate| > 0.1 rad/s면 `"곡선에서 실선 침범·이탈"`, 아니면 `"직선에서 실선 침범·이탈"`.
    - `timeout`: 내 차 속도 < 0.5 m/s면 `"멈춤"`, 아니면 `"시간 초과(진행 느림)"`.
    - `block = block_type(end_node)` (`None`이면 `"?"`).
- `Episode`에 `failure: dict | None = None` 필드 추가, `episode_to_json`에 `"failure"` 키. 러너는 종료 프레임의 내 차·주변 차, `env.agent.lane.index[1]`, 마지막 두 프레임의 방향 변화율로 분류.
- index 장면 결과: `results[driver] = {"outcome", "route_completion", "duration_s", "failure"}`.

- [ ] **Step 1: 실패하는 테스트**

```python
def test_block_type():
    assert block_type("2X0_0_") == "X" and block_type("1C0_1_") == "C" and block_type(">>") == "I"
    assert block_type("3O0_0_") == "O" and block_type("weird") == "?"

def ego(x=0.0, y=0.0, h=0.0, v=5.0):
    return Ego(x=x, y=y, heading=h, speed=v, steer=0.0, throttle=0.0)

def agent(x, y):
    return Agent(id=1, x=x, y=y, heading=0.0, length=4.5, width=1.8, speed=3.0)

def test_crash_kinds_by_relative_position():
    assert classify_failure("crash_vehicle", ego(), [agent(4.0, 0.2)], "2X0_0_", 0.0) == {"kind": "앞차 추돌", "block": "X"}
    assert classify_failure("crash_vehicle", ego(), [agent(-4.0, 0.0)], "1C0_1_", 0.0)["kind"] == "후방 추돌"
    assert classify_failure("crash_vehicle", ego(), [agent(0.3, 2.0)], None, 0.0) == {"kind": "측면 충돌", "block": "?"}

def test_heading_is_respected():  # 북쪽(π/2)을 향할 때 위쪽 차가 앞차
    assert classify_failure("crash_vehicle", ego(h=math.pi / 2), [agent(0.0, 4.0)], "1S0_0_", 0.0)["kind"] == "앞차 추돌"

def test_crash_without_others_is_unknown_position():   # Review Focus 4
    assert classify_failure("crash_vehicle", ego(), [], "2X0_0_", 0.0)["kind"] == "차량 충돌(상대 위치 불명)"

def test_offroad_curve_vs_straight_and_timeout():
    assert classify_failure("out_of_road", ego(), [], "1C0_0_", 0.3)["kind"] == "곡선에서 실선 침범·이탈"
    assert classify_failure("out_of_road", ego(), [], "1S0_0_", 0.0)["kind"] == "직선에서 실선 침범·이탈"
    assert classify_failure("timeout", ego(v=0.1), [], "1S0_0_", 0.0)["kind"] == "멈춤"
    assert classify_failure("arrived", ego(), [], "1S0_0_", 0.0) is None
```

- [ ] **Step 2: 실패 확인** — Run: `cd sim && uv run pytest tests/test_failure.py -q` → FAIL
- [ ] **Step 3: 구현** — `failure.py`, `Episode.failure`, 러너·publish 연결, `types.ts`에 `failure?: { kind: string; block: string } | null`
- [ ] **Step 4: 러너 연결 테스트 추가·통과** — `tests/test_runner.py`에 `test_failed_episode_has_failure_and_arrived_has_none`(MetaDrive, 개발용 장면 몇 개를 돌려 `outcome != "arrived"`면 `failure["kind"]`가 문자열·`block`이 `BLOCK_LABEL`의 키, `arrived`면 `None`). Run: `cd sim && uv run pytest -q` → 전부 pass
- [ ] **Step 5: v1 재실행 동일성 확인** — v1 1.0.0을 개발용 `--limit 10`으로 다시 돌려, 기존 `data/runs/v1`의 같은 장면과 `outcome`·`metrics`(계산 시간 제외)·`frames`가 같은지 스크립트로 비교 → 모두 같음. 다르면 멈춘다.
- [ ] **Step 6: 커밋** — `git commit -m "feat(sim): 실패 자동 분류(유형·블록 위치)"`

---

### Task 2: Frenet 수학 (후보 궤적·충돌 검사·비용 선택)

**Files:** Create `sim/avp/frenet.py`, `sim/tests/test_frenet.py`

**Interfaces:**
- Produces (`avp.frenet`, MetaDrive 없음):
  - `quintic(d0, dd0, ddd0, d1, dd1, ddd1, T) -> np.ndarray` (계수 6개, d(t)=Σ c_i t^i)
  - `quartic(s0, v0, a0, v1, a1, T) -> np.ndarray` (계수 5개)
  - `poly(c: np.ndarray, t: np.ndarray, deriv: int = 0) -> np.ndarray`
  - `@dataclass Candidate(d_target: float, v_target: float, T: float, t: np.ndarray, s: np.ndarray, d: np.ndarray, v: np.ndarray, a: np.ndarray, cost: float = math.inf)`
  - `generate(s0, v0, a0, d0, dd0, ddd0, d_targets: Sequence[float], v_targets: Sequence[float], horizons: Sequence[float], dt: float = 0.1, total: float = 4.0) -> list[Candidate]` — 각 (d, v, T)마다 가로는 quintic(끝에서 dd=ddd=0), 세로는 quartic(끝에서 a=0). T 뒤 ~`total`초까지는 d_target·v_target 유지로 연장.
  - `predict(others: Sequence[tuple[float, float, float]], t: np.ndarray) -> np.ndarray` — (s, d, v_s) 등속 예측, 모양 (N, len(t), 2)
  - `collides(c: Candidate, pred: np.ndarray, length: float = 5.5, width: float = 2.3) -> bool` — 어느 시각이든 |Δs| < length 이고 |Δd| < width면 충돌
  - `@dataclass Weights(lat_jerk=0.1, lon_jerk=0.05, speed=1.0, lane_change=2.0, horizon=0.5)`
  - `select(cands: list[Candidate], pred: np.ndarray, d_current: float, v_desired: float, a_limits=(-6.0, 3.0), w: Weights = Weights()) -> Candidate | None` — 가속도 한계 밖·충돌 후보 제외, 비용 = `lat_jerk·Σ(d''')²·dt + lon_jerk·Σ(s''')²·dt + speed·(v_desired − v_end)² + lane_change·|d_target − d_current| + horizon/T` 최소. 없으면 `None`.
  - `to_xy(path: np.ndarray, s: np.ndarray, d: np.ndarray) -> np.ndarray` — 폴리라인을 따라 s 위치를 보간하고 왼쪽 법선 방향으로 d만큼 (d 양수 = 왼쪽, `control.project_to_path`와 같은 규약)

- [ ] **Step 1: 실패하는 테스트**

```python
def test_quintic_meets_boundary_conditions():
    c = quintic(0.0, 0.5, 0.0, 3.5, 0.0, 0.0, 4.0)
    t = np.array([0.0, 4.0])
    assert poly(c, t) == pytest.approx([0.0, 3.5]) and poly(c, t, 1) == pytest.approx([0.5, 0.0], abs=1e-9)
    assert poly(c, t, 2) == pytest.approx([0.0, 0.0], abs=1e-9)

def test_quartic_meets_boundary_conditions():
    c = quartic(0.0, 10.0, 0.0, 14.0, 0.0, 3.0)
    assert poly(c, np.array([3.0]), 1)[0] == pytest.approx(14.0) and poly(c, np.array([3.0]), 2)[0] == pytest.approx(0.0, abs=1e-9)

def test_to_xy_straight_path_left_is_positive_y():
    path = np.array([[x, 0.0] for x in range(50)], dtype=float)
    assert to_xy(path, np.array([10.0]), np.array([3.5]))[0] == pytest.approx([10.0, 3.5])

def test_free_road_keeps_lane_and_speed():
    cands = generate(0, 10, 0, 0, 0, 0, d_targets=[0.0, 3.5], v_targets=[10, 14], horizons=[3, 4])
    best = select(cands, predict([], cands[0].t), d_current=0.0, v_desired=14.0)
    assert best.d_target == 0.0 and best.v_target == 14

def test_slow_lead_in_lane_with_free_left_lane_changes_lane():
    cands = generate(0, 12, 0, 0, 0, 0, d_targets=[0.0, 3.5], v_targets=[6, 9, 12], horizons=[3, 4])
    pred = predict([(25.0, 0.0, 3.0)], cands[0].t)      # 25m 앞, 같은 차선, 3m/s (차선 변경 중 옆 간격 확보)
    assert select(cands, pred, d_current=0.0, v_desired=14.0).d_target == 3.5

def test_all_lanes_blocked_returns_none():                 # Review Focus 2 (상위에서 비상 감속)
    cands = generate(0, 12, 0, 0, 0, 0, d_targets=[0.0, 3.5], v_targets=[12], horizons=[3])
    pred = predict([(8.0, 0.0, 0.0), (8.0, 3.5, 0.0)], cands[0].t)
    assert select(cands, pred, d_current=0.0, v_desired=14.0) is None
```

- [ ] **Step 2: 실패 확인** — Run: `cd sim && uv run pytest tests/test_frenet.py -q` → FAIL
- [ ] **Step 3: 구현** (quintic·quartic은 경계 조건 연립방정식을 `np.linalg.solve`로)
- [ ] **Step 4: 통과 확인** — Expected: 6 passed
- [ ] **Step 5: 커밋** — `git commit -m "feat(sim): Frenet 후보 궤적·충돌 검사·비용 선택"`

---

### Task 3: v2 운전자 (MetaDrive)

**Files:** Create `sim/avp/drivers/v2_frenet.py`, `sim/tests/test_v2.py`, `docs/decisions/0005-v2-frenet.md`; Modify `sim/avp/drivers/__init__.py`(`"v2"` 등록), `sim/avp/sim/extract.py`(옆 차선 중심 찾기)

**Interfaces:**
- Consumes: Task 2 전부, `reference_path`, `project_to_path`, `pure_pursuit`, `rear_axle`, `curve_speed_limit`, `accel_to_throttle`, `steer_to_action`, `max_steer_rad`, `STEER_SIGN`
- Produces:
  - `avp.sim.extract.lane_offsets(env, path: np.ndarray) -> list[float]` — 현재 도로의 **실제로 있는** 차선 중 현재 차선과 같은 것·바로 옆 것(번호 ±1)의 중심점을 기준 경로에 투영한 d 값(현재 차선은 약 0). 차선이 하나면 `[d_current]`만. (부호를 가정하지 않고 투영으로 구함)
  - `avp.sim.extract.others_frenet(env, path) -> list[tuple[float, float, float]]` — 주변 차 (s, d, 경로 방향 속도)
  - `V2Params(v0=13.9, a_lat_max=2.0, v_steps=(0.0, 0.5, 0.75, 1.0), horizons=(3.0, 4.0, 5.0), emergency_decel=6.0, k_lookahead=0.8, min_lookahead=5.0)` — v_targets = v_desired × v_steps, v_desired = min(v0, curve_speed_limit)
  - `V2Frenet(params)` — `name="v2"`, `version="1.0.0-dev"`, `measures_act_time=True`. 매 스텝: 기준 경로(80m) → 차선 d 후보 → `generate` → `select`. 고른 후보의 좌표 궤적을 뒷바퀴 축 Pure Pursuit로 추종, 가속은 후보의 0.3초 뒤 속도로 향하는 값(`(v(0.3) − v)/0.3`)을 `accel_to_throttle`로. 후보가 없으면 현재 차선을 따라 −`emergency_decel` 감속. 계획 경로로 고른 후보의 좌표 앞 20점.
  - `avp.drivers.DRIVERS["v2"] = V2Frenet`

- [ ] **Step 1: 실패하는 테스트** (`@pytest.mark.metadrive`)

```python
def test_lane_offsets_only_real_lanes(md_env):                       # Review Focus 1
    env = md_env("dev", "low"); env.reset(seed=0)
    path = reference_path(env, ahead_m=80.0)
    offs = lane_offsets(env, path)
    n = len(env.current_map.road_network.graph[env.agent.lane.index[0]][env.agent.lane.index[1]])
    assert 1 <= len(offs) <= min(3, n) and min(abs(o) for o in offs) < 0.5
    assert all(abs(abs(o) - 3.5) < 0.6 for o in offs if abs(o) >= 0.5)

def test_v2_drives_and_changes_lanes_in_some_dev_scenes(tmp_path):
    paths = run_suite("v2", "dev", ["mid"], tmp_path, workers=4, limit=20)
    eps = [read_gz_json(p) for p in paths]
    assert sum(e["outcome"] == "arrived" for e in eps) >= 5
    assert any(lane_changed(e) for e in eps)   # 헬퍼: 계획 경로 끝점의 d가 0에서 ±3.5 근처로 바뀐 프레임이 있음

def test_v2_brakes_when_blocked(md_env):                              # Review Focus 2
    # 직선 지도·교통 없음에서 select가 None을 돌려주도록 패치하면 감속 행동(가속 < 0)을 낸다
    env = md_env("dev", "low", {"traffic_density": 0.0, "map": "SSSS"}); env.reset(seed=0)
    for _ in range(40): env.step([0.0, 0.6])
    d = V2Frenet(); d.reset(env)
    with patch("avp.drivers.v2_frenet.select", return_value=None):
        action, _ = d.act(env)
    assert action[1] < 0
```

- [ ] **Step 2: 실패 확인** — Run: `cd sim && uv run pytest tests/test_v2.py -q` → FAIL
- [ ] **Step 3: 구현**
- [ ] **Step 4: 통과 확인** — Expected: 3 passed. 이어서 `uv run pytest -q` 전체 pass
- [ ] **Step 5: 개발용 비교** — Run: `cd sim && uv run python -m avp run --driver v2 --split dev --out ../data && uv run python -m avp summary --data ../data` → v1·v2·참고선 표. **가중치 튜닝은 개발용 결과로만**, 바꾼 값과 근거를 `0005-v2-frenet.md`에 표로 기록(1단계 0002처럼 후보 비교).
- [ ] **Step 6: 커밋** — `git commit -m "feat(sim): v2 Frenet 차선 변경·회피 운전자"`

---

### Task 4: 사이트 데이터 — v2 등록, 개선 폭, 최신 운전자 기준

**Files:** Modify `sim/avp/publish.py`, `sim/avp/clips.py`, `sim/tests/test_publish.py`, `sim/tests/test_clips.py`, `sim/avp/fixtures.py`(v2 픽스처 추가)

**Interfaces:**
- `publish.LABELS["v2"] = "v2 차선 변경·회피"`, `publish.LATEST = "v2"`, `publish.PREVIOUS = {"v2": "v1"}`
- `pick_hero(rows, driver: str = LATEST)`, `pick_clip_scenes(rows, driver: str = LATEST)` — 기존 규칙 그대로, 운전자만 매개변수
- `scorecard.json`에 `"improvements": [{"driver": "v2", "previous": "v1", "split": s, "crash": {"value": Δ}, "arrived": {"value": Δ}, "route_completion": {"value": Δ}}]` — Δ = 새 − 이전(비율은 0~1 차이)
- 픽스처: 장면 3개 × 운전자 3개(참고선·v1·v2). `fixture-test-mid-00002`는 v2 `arrived`, v1 `crash_vehicle`로 만들어 비교 화면을 시험할 수 있게. 장면 하나는 **v2 결과를 빼서**(Review Focus 3) 만든다.

- [ ] **Step 1: 실패하는 테스트** — `test_improvements_are_new_minus_previous`(v1 충돌 2/3, v2 1/3 → crash Δ ≈ −1/3), `test_hero_and_clips_use_latest_driver`, `test_fixture_has_scene_missing_v2`
- [ ] **Step 2~4: 구현·통과** — Run: `cd sim && uv run pytest -q -m "not metadrive"` → pass, `uv run python -m avp fixture --out ../web/e2e/fixtures/data`
- [ ] **Step 5: 커밋** — `git commit -m "feat(sim): v2 사이트 데이터, 개선 폭, 최신 운전자 기준 대표·영상 장면"`

---

### Task 5: 웹 — 버전 비교, 실패 분석 페이지, 개선 폭

> 그래프·색을 만지기 전에 `dataviz` 스킬을 다시 읽는다. 두 운전자 색은 `node <dataviz>/scripts/validate_palette.js "<내 버전 색>,<비교 색>" --mode light`로 검증하고 결과를 결정 기록 0003에 덧붙인다.

**Files:** Create `web/src/pages/Failures.tsx`, `web/src/content/ko/failures.md`, `web/src/content/ko/v2-frenet.md`, `web/src/player/Player.compare.test.tsx`; Modify `web/src/player/Scene3D.tsx`, `Player.tsx`, `LineChart.tsx`, `web/src/pages/SceneView.tsx`, `Home.tsx`, `Scenes.tsx`, `About.tsx`, `web/src/App.tsx`, `web/src/ui/Layout.tsx`, `web/src/i18n/ko.ts`, `web/src/index.css`, `web/e2e/site.spec.ts`

**Interfaces:**
- `Player({ map, ep, compare?: { ep: EpisodeJson; label: string }, autoplay?, loop?, showCharts? })` — `compare`가 있으면 두 번째 내 차(비교 색, 반투명)와 계획 경로를 함께 그리고, 시간 막대 길이는 두 에피소드 중 긴 쪽, 그래프는 시리즈 2개(범례 + 끝점 직접 라벨). 각 운전자의 끝 시점에 결과 표식.
- `LineChart`의 `series`에 `color` 선택 항목.
- `/scenes/:sceneId?driver=v2&compare=v1` — 비교할 운전자 선택 UI("비교: 없음 / 참고선 / v1"). 비교 대상 결과가 없으면 "이 운전자의 결과가 없습니다" 안내(Review Focus 3).
- `/failures` — 최신 운전자(v2)·**개발용 세트**의 실패 유형 × 블록 표(개수), 유형별 대표 장면(시드 순 처음 3개, 장면 링크), `failures.md` 분석 글. 상단에 "실패 분석은 개발용 세트에서만 합니다" 안내. 메뉴에 "실패 분석" 추가.
- 첫 화면 핵심 숫자 ①의 설명에 "v1 대비 ±x.x%p" (scorecard `improvements`, 시험용 우선).
- 장면 목록 필터에 실패 유형 추가, 장면 화면 결과 줄에 실패 유형·블록 표시.

- [ ] **Step 1: 실패하는 테스트**

```ts
test("비교 운전자가 있으면 범례에 두 이름이 나온다", () => {
  render(<Player map={smallMap()} ep={twoFrameEpisode({x0:0,x1:10,dt:0.1})} compare={{ ep: oneFrameEpisode(), label: "v1" }} />)
  expect(screen.getAllByText("v1").length).toBeGreaterThan(0)
})
```
e2e(`site.spec.ts`): `/failures`에 표와 "개발용 세트" 안내, `/scenes/fixture-test-mid-00002?driver=v2&compare=v1`에 범례 두 이름, v2 결과가 없는 픽스처 장면에서 "이 운전자의 결과가 없습니다".
- [ ] **Step 2: 실패 확인** — Run: `cd web && pnpm vitest run && pnpm exec playwright test` → FAIL
- [ ] **Step 3: 구현**
- [ ] **Step 4: 통과 확인** — vitest·playwright 전부 pass, `pnpm build`
- [ ] **Step 5: 커밋** — `git commit -m "feat(web): 버전 비교·실패 분석 페이지·개선 폭"`

---

### Task 6: CI 회귀 시험 (NRT)

**Files:** Create `sim/avp/nrt.py`, `sim/tests/test_nrt.py`, `sim/nrt/baseline.json`, `.github/workflows/ci.yml`; Modify `sim/avp/__main__.py`(`nrt` 명령)

**Interfaces:**
- `run_nrt(drivers: Sequence[str] = ("v1", "v2"), limit: int = 10, workers: int = 4) -> dict` — 개발용 세 교통량 × 앞에서 `limit`개 시드를 돌려 운전자별 `{"n", "arrived", "crash", "out_of_road", "timeout", "route_completion_mean"}`
- `compare(current: dict, baseline: dict, count_tol: int = 2, rc_tol: float = 0.03) -> list[str]` — 도착이 `count_tol`보다 많이 줄거나, 충돌·이탈이 `count_tol`보다 많이 늘거나, 완주율 평균이 `rc_tol`보다 많이 떨어지면 한국어 문제 문장(예: `"v2 도착 30 → 26 (허용 ±2)"`). 운전자가 기준값에 없으면 문제.
- CLI: `python -m avp nrt [--update]` — 비교 결과 출력, 문제가 있으면 종료 코드 1. `--update`는 `sim/nrt/baseline.json`을 새로 씀(의도한 변경일 때만, 커밋 메시지에 이유).
- CI(`ubuntu-latest`): ① sim — `uv sync`, `uv run pytest -q`, `uv run python -m avp nrt` ② web — `pnpm install --frozen-lockfile`, `pnpm vitest run`, `pnpm build`, `pnpm exec playwright install --with-deps chromium`, `pnpm exec playwright test`. MetaDrive 자산은 `~/.cache`·패키지 자산 폴더를 `actions/cache`로.

- [ ] **Step 1: 실패하는 테스트** — `compare`: 같으면 `[]`; 도착 −3 → 문제 1개(문장에 "허용 ±2"); 완주율 −0.05 → 문제; 운전자 누락 → 문제(Review Focus 5)
- [ ] **Step 2~4: 구현·통과** — Run: `cd sim && uv run pytest tests/test_nrt.py -q`
- [ ] **Step 5: 기준값 만들기** — Run: `cd sim && uv run python -m avp nrt --update` → `sim/nrt/baseline.json` (맥에서 생성)
- [ ] **Step 6: CI 확인** — 브랜치를 푸시해 GitHub Actions가 통과하는지 확인(`gh run watch`). Linux 결과가 맥 기준값과 허용 오차를 넘게 다르면, 원인(플랫폼 물리 차이)을 결정 기록에 적고 기준값을 CI 실행 결과로 다시 만든다.
- [ ] **Step 7: 커밋** — `git commit -m "ci: 회귀 시험(NRT)과 웹 테스트를 GitHub Actions로"`

---

### Task 7: v2 확정, 시험용 실행, 영상, 배포

- [ ] **Step 1:** v1 1.0.0을 개발용·시험용에서 다시 돌려 `failure` 항목을 채운다(같은 버전·같은 시드 — 결과가 이전과 같은지 Task 1 Step 5 방식으로 확인, 다르면 멈춤).
- [ ] **Step 2:** v2 `version="1.0.0"` 확정 커밋 → 개발용 재실행 → 시험용 단 한 번(`--confirm-final`).
- [ ] **Step 3:** `python -m avp clips --data ../data`(최신 운전자 v2 기준), `publish` → 용량 80MB 이하 확인(넘으면 `--others-hz 5`).
- [ ] **Step 4:** 사이트 글 갱신 — `v2-frenet.md`, `failures.md`, `limitations.md`(새 한계), README 결과표(참고선·v1·v2).
- [ ] **Step 5:** `release-check` → 배포(1단계와 같은 명령) → 로그인 없는 접근·배포본 e2e·Lighthouse 데스크톱 기록(`docs/gates/stage2a-release.md`).
- [ ] **Step 6:** 브랜치 마무리(병합 방법은 사용자에게 묻는다).
