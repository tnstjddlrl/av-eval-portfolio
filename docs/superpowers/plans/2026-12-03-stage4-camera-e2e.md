# 4단계 카메라 E2E (teacher-student) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 앞 카메라 이미지 + 현재 속도 + 경로 안내 신호를 보고 미래 궤적을 내는 작은 CNN(학생)을 모듈형 v2(선생님)로 가르치고(행동 복제 → DAgger), ONNX로 내보내 평가 러너의 운전자 `e2e`로 시험용 세트에서 v2와 나란히 비교하며, 사이트에 카메라 영상·예측 궤적·성적표로 싣는다.

**Architecture:**
- **카메라:** 맥 우회 + 실시간 속도 제한 끄기로 카메라를 스텝당 약 35ms에 렌더링한다(`sim/avp/sim/camera.py`).
- **데이터:** 선생님 v2가 개발용 장면을 운전하며 (이미지, 속도, 안내 신호, 선생님 계획 궤적 6점)을 장면별 파일로 모은다. 일부 장면은 조향 잡음(DART)을 넣는다.
- **학습:** PyTorch(MPS)로 안내 신호별 출력 갈래가 있는 작은 CNN을 학습한다(조건부 모방학습).
- **DAgger:** 학생이 운전하고(β로 선생님과 섞음) 선생님이 다시 라벨을 붙여 데이터를 모은 뒤 다시 학습한다.
- **운전자:** ONNX로 내보내 onnxruntime(CPU)으로 추론한다. 예측 궤적은 v1과 같은 Pure Pursuit 추종기가 따라간다. 평가 러너의 운전자 규격 그대로라 결과 파일·성적표·사이트가 그대로 받는다.
- **사이트:** 시험용 장면마다 모델이 본 카메라 영상(160×96 그대로, 10fps mp4)을 재생 시간 막대와 맞춰 보여 준다.

**Tech Stack:** Python 3.11 · MetaDrive 0.4.3(맥 렌더링 우회) · PyTorch(MPS) · onnx · onnxruntime · ffmpeg · React/TS(기존 재생기)

**Spec:** `docs/superpowers/specs/2026-12-01-av-portfolio-design.md` 5.4(카메라 E2E), 5.5(평가 규칙), 5.6(사이트: 카메라 영상과 예측 궤적, 선생님 vs 학생), 8(빌더 판단: 해상도·CNN·궤적 길이·데이터 양·DAgger 횟수·증강·렌더링 속도)

## Global Constraints

- **선생님:** 모듈형 v2 1.0.0(정답 상태를 봄). **학생:** 카메라 + 속도 + 경로 안내 신호만 본다. 사이트 문구는 **"카메라 + 경로 안내"**, 이름은 **"teacher-student 증류(규칙 기반 teacher → 카메라 student)"**로 한다.
- **입력:**
  - 카메라: 앞 카메라(차 중심 기준 앞 0.8m, 높이 1.5m, 정면). 160×96 RGB로 렌더링하고 위 32행(하늘)을 잘라 **64×160** uint8로 쓴다.
  - 속도: m/s.
  - 안내 신호 4가지: `FOLLOW`(차선 따라가기) / `LEFT` / `RIGHT` / `STRAIGHT`(교차로 직진).
- **출력:** 내 차 좌표계(앞 +x, 왼쪽 +y) 웨이포인트 **6개, 0.5초 간격(0.5~3.0초)**. v2 후보 궤적의 가장 짧은 시간 범위가 3초라 늘려 그리지 않아도 된다.
- **데이터는 개발용만.** 시험용 시드(10000~)는 수집·학습·DAgger 어디에서도 거부한다(`ValueError`).
  - 합성 개발용은 시드 0~79를 학습에, **80~99를 검증(폐루프)**에 쓴다.
  - 실제 장면은 개발용 129개 중 정렬 순서 앞 103개를 학습, 뒤 26개를 검증에 쓴다.
- **시험용은 버전 확정(`e2e 1.0.0`) 뒤 한 번**만 돌린다(`--confirm-final`). 합성 시험용 300 + 실제 시험용 135.
- **재현성:** 결과 meta에 `model`(파일 이름 + sha256 앞 12자리), `train_data`(데이터 묶음 id), `seed`를 남긴다. 확정 모델 ONNX(≤10MB)는 저장소 `sim/models/e2e-1.0.0.onnx`에 커밋한다. 학습 데이터는 `data/e2e/`(git 밖)에 둔다.
- **운전자 이름** `e2e`, 버전 `1.0.0`(확정 전 `1.0.0-dev`). 사이트 표시 이름은 "E2E 카메라 (학생)"이다.
- **카메라 테스트**는 창을 여므로 pytest 마커 `render`로 둔다(기본 실행·CI에서 빠짐). 학습·모델·안내 신호·추종기 시험은 MetaDrive 없이 CI에서 돈다.
- **사이트 영상:** 시험용 E2E 장면의 카메라 영상만 싣는다. 장면당 ≤1MB, 전체 ≤60MB여야 하며 넘으면 공개 전 검사가 막는다.
- **한계 문구(사이트·글):** "MetaDrive 그래픽에서만 학습·평가, 실제 카메라 영상 성능은 알 수 없음", "노트북 규모 학습(데이터 N장, 모델 M만 파라미터)".
- **맥 작업 표시:** 카메라를 쓰는 동안 작업자마다 1×1 창이 뜬다(MetaDrive가 맥에서는 화면 밖 렌더링을 지원하지 않음). 긴 계산은 백그라운드로 돌리고 진행 기록에 시간을 남긴다.
- 커밋 메시지 끝에 `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`를 붙인다. 브랜치는 `stage4-e2e`(main에서)이고, 병합·푸시·배포는 사용자가 정한다.

## Review Focus

1. **결정론:** 같은 모델 + 같은 장면 = 같은 결과인지. GPU 렌더링이 매번 같은 이미지를 내지 않으면 결과가 흔들린다. Task 1에서 같은 장면을 두 번 찍어 이미지가 같은지 시험하고, Task 9에서 시험용 몇 장면을 두 번 돌려 결과가 같은지 확인해 글에 쓴다.
2. **시험용 누수:** 수집·DAgger·학습이 시험용 시드나 실제 시험용 장면을 받으면 거부해야 한다. 시험: Task 4 `test_collect_refuses_test_split`, Task 5 `test_dataset_refuses_test_shards`.
3. **추종기 경계 상황:** 웨이포인트가 모두 내 차 뒤에 있음, 거의 정지(속도 0), 웨이포인트 간격 0, NaN 출력. 이때 행동은 유한한 값이어야 하고 멈춤(제동)이 기본이어야 한다. 시험: Task 3 `test_follow_degenerate_waypoints_brakes`.
4. **안내 신호 규칙:** 로터리·램프·T자에서 신호가 바뀌는 지점이 너무 이르거나 늦으면 학생이 갈 곳을 모른다. 시험: Task 2 `test_command_rule_on_synthetic_paths`(좌·우·직진·따라가기 경계값). 실제 장면에서는 `STRAIGHT`를 쓰지 않는다(블록 정보 없음).
5. **사이트 영상 동기화:** 영상이 없거나 못 받으면 재생기는 그대로 돌고 영상 자리에 안내가 나와야 한다. 탐색(seek)하면 영상도 그 시각으로 가야 한다. 시험: Task 10 e2e.

---

## 파일 구조

- `sim/avp/sim/camera.py`: `MacRGBCamera`, `camera_env_config(w, h)`, `CameraRig`(force_fps 끄기, `capture() -> uint8 (64,160,3)`)
- `sim/avp/e2e/__init__.py`
- `sim/avp/e2e/commands.py`: 안내 신호 규칙(`Command` enum, `route_command(path_xy, heading, in_junction)`, `command_at(env)`)
- `sim/avp/e2e/labels.py`: `teacher_waypoints(teacher, env) -> (6,2)`, 좌표 변환 `to_ego` / `to_world`
- `sim/avp/e2e/follow.py`: `follow_waypoints(wp_ego, speed, params) -> (steer_action, throttle)`
- `sim/avp/e2e/shards.py`: 장면별 데이터 파일(npz) 쓰기·읽기, 데이터 묶음 id(sha)
- `sim/avp/e2e/collect.py`: 선생님 운전 수집(DART 잡음), DAgger 수집(β 섞기)
- `sim/avp/e2e/model.py`: `E2ENet`(torch)
- `sim/avp/e2e/train.py`: 데이터 적재·증강·학습·검증 지표(ADE/FDE)·체크포인트
- `sim/avp/e2e/export.py`: ONNX 내보내기 + onnxruntime 일치 검사 + 지연 측정
- `sim/avp/drivers/e2e.py`: `E2EDriver`(ONNX, 운전자 규격, 카메라 영상 기록 훅)
- `sim/avp/e2e/dagger.py`: 라운드 진행·폐루프 검증·기록(`data/e2e/rounds.json`)
- `sim/avp/__main__.py`: `e2e collect|train|export|dagger|validate`, `run --driver e2e --model PATH`
- `sim/avp/frames.py`: EpisodeMeta 선택 항목 `model`, `train_data` 추가
- `sim/avp/runner.py`: `make_driver("e2e", model=...)`, 장면마다 카메라 영상 저장(`data/camera/e2e/<scene>.mp4`)
- `sim/avp/publish.py`, `sim/avp/release.py`: 카메라 영상 복사·크기 검사, E2E 실패 유형
- `sim/models/e2e-1.0.0.onnx`(확정 모델, 커밋)
- web: `src/data/types.ts`(index의 `camera` 경로), `src/player/CameraVideo.tsx`, `src/pages/SceneView.tsx`(E2E면 영상, 기본 비교 v2), `src/data/labels.ts`, 첫 화면 숫자, 성적표 지연 열
- 문서: `web/src/content/ko/camera-e2e.md`, `docs/decisions/0014-camera-e2e.md`, `docs/measurements/2026-12-xx-camera-e2e.md`, `README.md`, 한계 글

---

### Task 1: 빠른 카메라 (맥 렌더링 우회 + 실시간 제한 끄기)

**Files:**
- Create: `sim/avp/sim/camera.py`
- Modify: `sim/avp/sim/mac_render.py`(`sync-video false` 추가)
- Test: `sim/tests/test_camera.py`

**Interfaces:**
- Produces:
  - `CAM_W, CAM_H, CROP_TOP = 160, 96, 32`
  - `IMG_SHAPE = (64, 160, 3)`
  - `CAM_POS = (0.0, 0.8, 1.5)`, `CAM_HPR = (0.0, 0.0, 0.0)`
  - `camera_env_config() -> dict`: `image_observation=True`, `agent_observation=LidarStateObservation`, `sensors={"rgb_camera": (MacRGBCamera, 160, 96)}`, `vehicle_config.image_source="rgb_camera"`, `show_skybox=False`, 인터페이스 끔
  - `class CameraRig(env)`:
    - 만들 때 `env.engine.force_fps.disable()`
    - `capture() -> np.ndarray`: uint8 (64,160,3) RGB. `perceive(to_float=False, new_parent_node=agent.origin, position=CAM_POS, hpr=CAM_HPR)`로 찍고 BGR을 RGB로 바꾼 뒤 위 32행을 자른다.
    - `full_frame() -> np.ndarray`: (96,160,3), 영상용

- [ ] **Step 1: 실패하는 시험 작성** (`@pytest.mark.render`, 장면 dev-mid-00001)
  - `test_capture_shape_and_not_blank`: 모양이 (64,160,3) uint8이고, 표준편차 > 10, 평균이 20~235 사이다(하얀 화면·검은 화면 아님).
  - `test_capture_is_deterministic`: env를 두 번 새로 만들어 같은 행동열(v2) 30스텝 뒤 찍은 이미지의 평균 절대 차이가 < 1.0이다(Review Focus 1).
  - `test_step_with_camera_is_fast`: v2로 100스텝 + 매 스텝 캡처의 평균이 < 80ms다(맥 M3 기준, 확인 실험 ≈ 35+20ms).
  - `test_env_recreate_cost`: 장면마다 env를 새로 만들고 닫는 비용(카메라 포함)이 < 5초이고, 3번 반복해도 늘지 않는다(누수 없음). 이 값으로 Task 4의 작업자 수를 정한다.
- [ ] **Step 2:** `uv run pytest -q -m render tests/test_camera.py`가 ImportError로 FAIL하는지 본다.
- [ ] **Step 3:** 구현한다. `MacRGBCamera`는 `_setup_effect`의 멀티샘플을 0으로 바꾼 RGBCamera 하위 클래스다(확인 실험의 코드).
- [ ] **Step 4:** 같은 명령이 PASS하는지 보고, 측정값(스텝·캡처·env 생성 ms)을 진행 기록에 남긴다.
- [ ] **Step 5:** 커밋 `feat(e2e): 맥에서 빠른 앞 카메라 — 실시간 제한·관측 이미지 끄고 필요할 때만 찍기`

---

### Task 2: 경로 안내 신호와 선생님 궤적 라벨

**Files:**
- Create: `sim/avp/e2e/__init__.py`, `sim/avp/e2e/commands.py`, `sim/avp/e2e/labels.py`
- Modify: `sim/avp/drivers/v2_frenet.py`(마지막 선택을 `self.last_choice = (t, xy)`로 남김. 비상 감속이면 None. 행동은 바뀌지 않음)
- Test: `sim/tests/test_e2e_labels.py`

**Interfaces:**
- Produces:
  - `class Command(IntEnum)`: FOLLOW=0, LEFT=1, RIGHT=2, STRAIGHT=3
  - `route_command(path_xy: np.ndarray, heading: float, junction_ahead: bool) -> Command`
    - 경로를 따라 **30m** 앞 지점의 진행 방향과 지금 방향의 차이 Δ를 [-π, π]로 잰다.
    - Δ > +0.5rad면 LEFT, Δ < −0.5면 RIGHT.
    - 그 밖에는 `junction_ahead`(30m 안에 X·T 블록)면 STRAIGHT, 아니면 FOLLOW다.
  - `command_at(env) -> Command`
    - 합성 지도: `reference_path(env, ahead_m=40)`과 블록 기호(경로 앞 조각의 블록 id에 `X`·`T`)를 쓴다. 로터리(`O`)는 Δ 규칙만 따른다.
    - 실제 장면: `junction_ahead=False`.
  - `WAYPOINT_T = (0.5, 1.0, 1.5, 2.0, 2.5, 3.0)`
  - `teacher_waypoints(teacher: V2Frenet, env) -> np.ndarray (6,2)`: 내 차 좌표계다.
    - 선택된 궤적이 있으면 `last_choice`의 (t, xy)를 WAYPOINT_T로 보간한다.
    - 없으면(비상 감속) 기준 경로를 따라 지금 속도에서 6m/s²로 감속해 멈추는 위치를 쓴다.
  - `to_ego(xy_world, ego_xy, heading)`, `to_world(xy_ego, ego_xy, heading)`

- [ ] **Step 1: 실패하는 시험 작성**
  - `test_command_rule_on_synthetic_paths`: 직선이면 FOLLOW, 직선 + junction이면 STRAIGHT, 30m 앞에서 +90° 꺾이면 LEFT, −90°면 RIGHT, +0.4rad 완만한 곡선이면 FOLLOW, 정확히 0.5rad면 FOLLOW(초과일 때만 LEFT).
  - `test_to_ego_world_roundtrip`: 무작위 점·자세에서 왕복 오차 < 1e-9, 그리고 앞 +x·왼쪽 +y 방향 확인.
  - `test_teacher_waypoints_follow_selected_trajectory` (`metadrive`): v2로 30스텝 진행한 뒤 웨이포인트 6개를 본다.
    - 모양은 (6,2)이고 x가 단조 증가한다(전진 중).
    - 첫 점 거리 ≈ 속도×0.5 ± 1.5m다.
  - `test_teacher_waypoints_emergency_is_a_stop`: `last_choice=None`으로 직접 두면 마지막 두 점 사이 거리가 0.1m 미만이다(멈춤).
  - `test_v2_behaviour_unchanged` (`metadrive`): v2 장면 하나의 결과 파일 바이트가 변경 전과 같다. 기존 NRT 기준값으로 확인한다.
- [ ] **Step 2~4:** 시험이 FAIL하는 것을 보고, 구현한 뒤 PASS를 확인한다. 이어서 `uv run python -m avp nrt`가 통과하는지 본다(v2 불변).
- [ ] **Step 5:** 커밋 `feat(e2e): 경로 안내 신호 규칙과 선생님(v2) 미래 궤적 라벨`

---

### Task 3: 웨이포인트 추종기 (v1과 같은 Pure Pursuit)

**Files:**
- Create: `sim/avp/e2e/follow.py`
- Test: `sim/tests/test_e2e_follow.py`

**Interfaces:**
- Produces:
  - `@dataclass FollowParams`: `k_lookahead=0.8`, `min_lookahead=5.0`, `tau=0.5`, `a_min=-6.0`, `a_max=2.0`, `wheelbase=2.47`, `rear_offset=1.42`
  - `follow_waypoints(wp_ego: np.ndarray (6,2), speed: float, max_steer_rad: float, p=FollowParams()) -> tuple[float, float]` → MetaDrive 행동 (조향, 가속·제동)
    - 경로는 [원점] + 웨이포인트(내 차 좌표계)다. 기존 `pure_pursuit`를 원점·방향 0으로 부르고 `steer_to_action`으로 바꾼다.
    - 목표 속도 v* = |wp[1]−wp[0]| / 0.5(0.75초 무렵 속도)이고, a = clip((v*−v)/tau, a_min, a_max)를 `accel_to_throttle`로 바꾼다.
    - 퇴화한 경우는 a_min 제동과 조향 0이다: NaN·무한대, 모든 점 x ≤ 0.5, 모든 점이 원점 0.3m 안.

- [ ] **Step 1: 실패하는 시험 작성**
  - `test_straight_waypoints_hold_speed_and_zero_steer`: 10m/s 직선 웨이포인트면 조향 ≈ 0, 가속 ≈ 0이다.
  - `test_left_curve_steers_left`: 왼쪽 곡선이면 조향 부호가 v1과 같은 왼쪽(STEER_SIGN 반영)이다.
  - `test_slowing_waypoints_brake`: 간격이 줄어드는 웨이포인트면 throttle < 0이다.
  - `test_follow_degenerate_waypoints_brakes`: NaN·inf·모두 뒤·모두 원점·속도 0 + 원점이면 모두 유한하고 throttle < 0, 조향 0이다(Review Focus 3).
- [ ] **Step 2~4:** FAIL을 보고, 구현한 뒤 PASS를 확인한다.
- [ ] **Step 5:** 커밋 `feat(e2e): 예측 궤적 추종기 — v1과 같은 Pure Pursuit, 퇴화한 출력은 제동`

---

### Task 4: 데이터 수집 (선생님 운전 + DART 잡음, DAgger 수집)

**Files:**
- Create: `sim/avp/e2e/shards.py`, `sim/avp/e2e/collect.py`
- Modify: `sim/avp/__main__.py`(`e2e collect`)
- Test: `sim/tests/test_e2e_data.py`(형식·거부, MetaDrive 없음), `sim/tests/test_e2e_collect.py`(`render`)

**Interfaces:**
- Produces:
  - 장면 파일 `data/e2e/<묶음>/<scene_id>-<tag>.npz`(압축). 한 행은 표본 하나다.
    - `img` uint8 (N,64,160,3), `speed` f32 (N,), `cmd` u8 (N,), `wp` f32 (N,6,2), `k` i32 (N,)
    - `scene_id`, `split`, `tag`(bc|dart|dagger-r1…), `teacher` = "v2 1.0.0"
  - `write_shard(path, rows: dict, meta: dict)`, `read_shard(path) -> (rows, meta)`
  - `bundle_id(dir) -> str`: 파일 이름·크기·sha256 목록의 sha256 앞 12자리이고, 결과 meta의 `train_data`가 된다.
  - `collect_episode(env, rig, teacher, scene, *, every=2, steer_noise=0.0, student=None, beta=1.0, rng) -> rows`
    - 매 `every` 스텝마다 (이미지, 속도, 안내, 선생님 웨이포인트)를 남긴다.
    - 실행하는 행동은 확률 β로 선생님 행동, 아니면 `student`(웨이포인트 → follow_waypoints) 행동이다.
    - `steer_noise` > 0이면 선생님 조향에 OU 잡음(σ, 1초 상관)을 더한다(DART). 라벨은 늘 잡음 없는 선생님 웨이포인트다.
  - `collect(split, seeds, densities, out_dir, *, tag, noise, workers, student_model=None, beta=1.0, real_entries=None)`
    - `split != "dev"`면 `ValueError("시험용 세트는 E2E 수집에 쓰지 않습니다")`
    - 장면마다 env를 새로 만들고 작업자를 병렬로 돌린다(Task 1 측정으로 기본 4).

- [ ] **Step 1: 실패하는 시험 작성**
  - `test_shard_roundtrip_and_bundle_id`: 손으로 만든 행 3개로 쓰고 읽으면 같다. 파일 하나를 바꾸면 bundle_id가 바뀐다.
  - `test_collect_refuses_test_split`: `collect("test", …)`는 ValueError다. 실제 장면 entry의 split이 test여도 ValueError다(Review Focus 2).
  - `test_collect_episode_small` (`render`): dev-mid-00001 장면을 60스텝 every=2로 모으면 30행이고, wp 모양이 (30,6,2), 이미지가 비어 있지 않다.
  - `test_dart_noise_changes_path_not_labels` (`render`): 같은 장면을 noise=0과 0.1로 모으면 내 차 경로는 다르다(이미지 평균 차 > 0). 첫 행의 라벨은 같다(잡음 전).
- [ ] **Step 2~4:** FAIL을 보고, 구현한 뒤 PASS를 확인한다.
- [ ] **Step 5:** 커밋 `feat(e2e): 선생님 운전 데이터 수집(DART 잡음)·DAgger 수집, 장면별 데이터 파일과 묶음 id`

---

### Task 5: 모델과 학습 (PyTorch, MPS)

**Files:**
- Modify: `sim/pyproject.toml`·`uv.lock`(`torch`, `onnx`, `onnxruntime`를 `==`로 고정)
- Create: `sim/avp/e2e/model.py`, `sim/avp/e2e/train.py`
- Modify: `sim/avp/__main__.py`(`e2e train`)
- Test: `sim/tests/test_e2e_model.py`

**Interfaces:**
- Produces:
  - `class E2ENet(nn.Module)`
    - 입력: `img` float (B,3,64,160) 0~1, `speed` (B,1), `cmd` long (B,)
    - 줄기: Conv(3→32,5,s2)-BN-ReLU → Conv(32→64,3,s2) → Conv(64→96,3,s2) → Conv(96→128,3,s2) → Conv(128→192,3,s2) → 적응형 평균 풀링 (2,5) → 1920
    - 결합: [1920, speed/15] → 256 → ReLU
    - 갈래: 안내 신호 4가지마다 256→128→12, 출력은 cmd로 고른다 → (B,6,2)
    - 파라미터는 약 1.0~1.5M이다.
  - `train(bundles: list[Path], out: Path, *, epochs=20, batch=128, lr=1e-3, seed=0, val_frac=0.1, device="mps"|"cpu") -> dict`
    - 장면 단위로 학습·검증을 나누고(seed로), 표본 단위로 나누지 않는다(같은 장면의 이웃 프레임 누수 방지).
    - 손실은 웨이포인트 L1이다(시간이 먼 점은 가중치 1, 가까운 점은 1.5).
    - 증강은 밝기·대비 ±20%, 색조 작게, 좌우 반전 없음(좌우가 바뀌면 안내 신호와 어긋남).
    - 기록: 검증 ADE/FDE(m), 신호별 ADE, 학습 시간, 표본 수, 파라미터 수. `out/model.pt`, `out/train.json`
  - `load_bundles(paths) -> Dataset`: meta의 split이 test인 파일은 `ValueError`다.

- [ ] **Step 1: 실패하는 시험 작성** (CPU, 작은 합성 데이터)
  - `test_net_shapes_and_param_count`: 출력 (B,6,2), 파라미터 0.8M~2M, cmd별로 다른 갈래를 쓴다(같은 입력에 다른 cmd면 다른 출력).
  - `test_overfits_tiny_dataset`: 표본 64개(무작위 이미지 + 정해진 웨이포인트)로 200스텝이면 L1 < 0.1이다.
  - `test_split_is_by_scene`: 학습·검증 장면 집합이 서로 겹치지 않는다.
  - `test_dataset_refuses_test_shards`: split=test 파일이 섞이면 ValueError다(Review Focus 2).
  - `test_train_is_reproducible_on_cpu`: seed가 같으면 2에폭 뒤 검증 손실이 같다.
- [ ] **Step 2~4:** FAIL을 보고, 구현한 뒤 PASS를 확인한다. CI(리눅스)는 CPU로 돈다.
- [ ] **Step 5:** 커밋 `feat(e2e): 안내 신호별 갈래가 있는 작은 CNN과 학습(장면 단위 분할·증강·ADE/FDE)`

---

### Task 6: ONNX 내보내기와 E2E 운전자

**Files:**
- Create: `sim/avp/e2e/export.py`, `sim/avp/drivers/e2e.py`
- Modify: `sim/avp/drivers/__init__.py`, `sim/avp/runner.py`(`make_driver("e2e", model=PATH)`, 운전자 `env_config`의 카메라 설정, 장면마다 `CameraRig`), `sim/avp/frames.py`(meta 선택 항목 `model`·`train_data`), `web/src/data/types.ts`(같은 항목), `sim/avp/__main__.py`(`e2e export`, `run --model`)
- Test: `sim/tests/test_e2e_export.py`, `sim/tests/test_e2e_driver.py`(`render`)

**Interfaces:**
- Produces:
  - `export_onnx(model_pt: Path, out: Path) -> dict`
    - 입력 이름은 `img`(1,3,64,160) f32, `speed`(1,1), `cmd`(1,) int64, 출력은 `wp`(1,6,2), opset 17이다.
    - 무작위 입력 32개에서 torch와 onnxruntime 출력 차이가 < 1e-4다.
    - onnxruntime CPU 추론 지연 p50·p95(ms, 1000회)를 `out.with_suffix(".json")`에 남긴다.
  - `class E2EDriver`: `name="e2e"`, `version`, `measures_act_time=True`
    - `__init__(model: Path)`: onnxruntime 세션(intra_op 1스레드). 버전은 모델 json에서 읽는다.
    - `env_config(real=False)`: `camera_env_config()`
    - `reset(env)`: `CameraRig(env)`, 프레임 기록 비움
    - `act(env)`: 다음 순서로 처리하고 `(action, plan_world_20)`을 돌려준다. 계획 경로는 예측 웨이포인트를 세계 좌표로 바꾼 6점이다.
      1. 캡처
      2. 전처리
      3. 안내 신호(`command_at`)
      4. ONNX
      5. 추종기
      6. 영상용 프레임 저장(`self.frames.append(rig.full_frame())`)
    - `model_meta() -> {"model": "e2e-1.0.0.onnx@<sha12>", "train_data": "<bundle_id>"}`
  - 러너: 운전자에 `model_meta`가 있으면 EpisodeMeta에 넣는다. `frames`가 있으면 장면이 끝난 뒤 `data/camera/<driver>/<scene>.mp4`(ffmpeg, 10fps, H.264, crf 28)로 쓴다.

- [ ] **Step 1: 실패하는 시험 작성**
  - `test_onnx_matches_torch`: 작은 무작위 모델을 내보내 차이가 < 1e-4이고, json에 p50/p95가 있다.
  - `test_meta_optional_fields_roundtrip`: model·train_data가 있으면 JSON에 쓰고 없으면 빠진다(기존 결과 파일 바이트 불변).
  - `test_refuses_model_without_meta`: json이 없는 ONNX는 ValueError다(버전·데이터 출처 없는 모델 금지).
  - `test_e2e_driver_drives_a_scene` (`render`): 작은 모델로 dev-mid-00001을 80스텝까지 돌린다.
    - 행동이 유한하고, plan 6점, act_ms가 기록된다.
    - 영상 파일이 생기고 프레임 수가 스텝 수와 같다(ffprobe).
- [ ] **Step 2~4:** FAIL을 보고, 구현한 뒤 PASS를 확인한다. `uv run pytest -q`(기본, render 제외) 전체도 통과하는지 본다.
- [ ] **Step 5:** 커밋 `feat(e2e): ONNX 내보내기·일치 검사·추론 지연, 평가 러너의 운전자 e2e와 카메라 영상 저장`

---

### Task 7: DAgger 루프와 폐루프 검증

**Files:**
- Create: `sim/avp/e2e/dagger.py`
- Modify: `sim/avp/__main__.py`(`e2e dagger`, `e2e validate`)
- Test: `sim/tests/test_e2e_dagger.py`(일정·기록 형식은 MetaDrive 없이, 수집·학습은 주입한 가짜로)

**Interfaces:**
- Produces:
  - `BETAS = (0.5, 0.25, 0.0)`: 라운드 1~3에서 선생님 행동을 섞는 비율
  - `validate(model_onnx, seeds=range(80,100), densities=("low","mid","high"), real_entries=검증 26) -> dict`: 폐루프 결과다(장면 60 + 26). 도착률·충돌률·완주율·시간 초과, 그리고 v2의 같은 장면 결과와 차이. 결과는 `data/e2e/val/<이름>/` 아래 러너 형식으로 남긴다.
  - `run_dagger(start_model, rounds=3, scenes_per_round=120, out=data/e2e) -> list[dict]`
    - 라운드마다 다음을 한다.
      1. 학생(직전 모델)이 β로 운전하고 선생님이 라벨을 붙여 `dagger-r{n}` 묶음을 모은다(개발용 학습 시드에서 고정 순서로 120장면).
      2. 지금까지의 모든 묶음으로 처음부터 다시 학습한다(seed 고정).
      3. 내보낸다.
      4. 검증한다.
    - 결과는 `data/e2e/rounds.json`에 쌓는다. 라운드, 표본 수, 학습 ADE, 폐루프 지표, 걸린 시간을 남긴다.
  - 확정 규칙: 폐루프 검증 **완주율 평균이 가장 높은** 라운드 모델을 고른다(같으면 충돌률이 낮은 쪽). 시험용은 보지 않는다.

- [ ] **Step 1: 실패하는 시험 작성**
  - `test_beta_schedule_and_round_record`: 가짜 수집·학습·검증으로 3라운드를 돌리면 rounds.json이 3개이고, β가 0.5→0.25→0이며, 묶음 목록이 누적된다.
  - `test_pick_final_by_val_completion`: 라운드 지표로 고른 결과가 규칙과 같다.
  - `test_validate_refuses_test`: 시험용 시드·장면은 ValueError다.
- [ ] **Step 2~4:** FAIL을 보고, 구현한 뒤 PASS를 확인한다.
- [ ] **Step 5:** 커밋 `feat(e2e): DAgger 라운드(β 섞기·누적 재학습)와 개발용 검증 장면 폐루프 평가`

---

### Task 8: 실험 — 수집 → 행동 복제 → DAgger → 데이터 양 곡선 → 확정

(계산이 오래 걸리는 Task다. 단계마다 백그라운드로 돌리고 시간·숫자를 진행 기록과 측정 기록에 남긴다.)

- [ ] **Step 1: 행동 복제 데이터.** `e2e collect --split dev --seeds 0-79 --tag bc --every 2`(합성 240장면)와 실제 개발용 학습 103장면을 모은다. 같은 장면 중 1/3에는 `--noise 0.1`(DART, tag dart)을 넣는다. 예상은 표본 약 6만, 1시간 안쪽이다.
- [ ] **Step 2: 행동 복제 학습·검증.** `e2e train` → `e2e export` → `e2e validate`. 결과는 라운드 0으로 기록한다.
- [ ] **Step 3: 데이터 양 곡선(설계 "가능하면").** 행동 복제 데이터의 25%와 50%(장면 단위 무작위, seed 0)로 학습·검증해 3점 곡선을 만든다. 시간이 2시간을 넘으면 25%만 하고 Ruling으로 남긴다.
- [ ] **Step 4: DAgger 3라운드**(`e2e dagger --rounds 3`).
- [ ] **Step 5: 확정.** 규칙으로 고른 모델을 `sim/models/e2e-1.0.0.onnx`(+json)로 두고 운전자 버전을 `1.0.0`으로 한다. 지연은 onnxruntime CPU p50/p95와 act_ms(캡처·전처리·추론·추종 포함)를 따로 적는다.
- [ ] **Step 6:** 커밋 `feat(e2e): 행동 복제·DAgger 실험 결과로 e2e 1.0.0 확정(모델·학습 기록)`

계획이 틀렸을 때의 판단 규칙: 행동 복제의 폐루프 완주율이 30% 미만이면, DAgger 전에 아래를 하나씩 시도하고 각각 Ruling으로 남긴다.
1. 카메라 높이·각도(아래로 5°)
2. 웨이포인트 가중치
3. 학습 에폭 40

---

### Task 9: 시험용 세트 한 번 실행과 결정론 확인

- [ ] **Step 1:** `run --driver e2e --model sim/models/e2e-1.0.0.onnx --split test --confirm-final`을 합성(300)과 실제(`--density real`, 135)로 돌린다. 원장 기록이 자동으로 남는다.
- [ ] **Step 2: 결정론.** 시험용 3장면(교통량별 첫 시드)을 다시 돌려 결과 파일이 같은지 본다. 다르면 차이(위치 최대 오차)를 측정 기록과 글에 그대로 쓴다(Review Focus 1).
- [ ] **Step 3:** `summary`로 v2와 비교 표를 만든다(측정 기록용).
- [ ] **Step 4:** 커밋 `docs: e2e 1.0.0 시험용 결과 기록`(결과 파일은 git 밖, 측정 기록만)

---

### Task 10: 사이트 — 성적표·장면 화면(카메라 영상과 예측 궤적)·첫 화면

**Files:**
- Modify: `sim/avp/publish.py`(`data/camera/e2e/*.mp4` 중 공개 범위 장면만 `camera/e2e/`로 복사하고 index에 `camera: {e2e: {scene_id: path}}`), `sim/avp/release.py`(영상 크기 장면당 ≤1MB·합계 ≤60MB), `sim/avp/failure.py`(E2E 실패 유형 "경로 안내와 다른 길" — 끝날 때 차가 경로 밖 차선에 있으면), labels
- Web:
  - Create `src/player/CameraVideo.tsx`
  - Modify `src/pages/SceneView.tsx`: e2e면 영상 패널을 보여 주고 비교 기본값을 v2로 한다.
  - Modify `src/data/labels.ts`: 이름 "E2E 카메라 (학생)", 범례
  - Modify 첫 화면: "모듈형 vs E2E" 한 줄
  - Modify 성적표: 지연 열 act_ms(이미 있는 means)를 E2E 행에 표시
- Test: `sim/tests/test_publish.py`·`test_release.py`·`test_failure.py`에 추가. web 단위 `CameraVideo.test.tsx`, e2e `site.spec.ts`. 픽스처 e2e 장면 1개와 1초짜리 영상(ffmpeg testsrc, 실제 카메라 아님)을 둔다.

**Interfaces:**
- `CameraVideo({ src, t, playing, rate, onError })`
  - 재생기 시계 t에 맞춰 `video.currentTime`을 맞춘다. 차이가 0.15초를 넘으면 맞추고, 재생 중이면 play, 멈추면 pause, rate는 playbackRate로 한다.
  - 못 받으면 "카메라 영상을 불러오지 못했습니다"를 보여 주고 재생기는 그대로 돈다.
  - 화면에는 CSS `image-rendering: pixelated`로 확대하고 캡션 "모델이 본 화면 그대로(160×96)"를 단다.

- [ ] **Step 1: 실패하는 시험**
  - publish가 공개 범위 영상만 복사하고 index에 경로를 넣는다.
  - release가 1MB 넘는 영상과 합계 60MB 초과를 잡는다.
  - 실패 유형 "경로 안내와 다른 길" 분류 규칙.
  - `CameraVideo`: t가 바뀌면 currentTime을 맞추고, 오류면 안내가 나온다.
  - e2e:
    - 픽스처 e2e 장면을 열면 영상이 보이고, 시간 막대를 움직이면 영상 currentTime이 따라간다(±0.2초).
    - 영상 경로를 abort하면 안내가 나오고 재생은 된다(Review Focus 5).
    - 성적표에 E2E 행과 지연 값이 있다.
- [ ] **Step 2~4:** FAIL을 보고, 구현한 뒤 PASS를 확인한다. 이어서 web vitest·build·budget·e2e 전체와 sim 전체를 돌린다.
- [ ] **Step 5:** 커밋 `feat(web): E2E 결과 — 카메라 영상(모델 입력 그대로)과 예측 궤적, 선생님 비교, 성적표 지연`

---

### Task 11: 공개 묶음·문서·마무리

- [ ] **Step 1:** `publish --real test` → `release-check`(성적표가 바뀌므로 `node scripts/og-image.mjs`로 링크 미리보기도 다시).
- [ ] **Step 2: 설명 글** `web/src/content/ko/camera-e2e.md`("카메라 E2E는 어떻게 만들었나")
  - 입력·출력·선생님·학생
  - 안내 신호 규칙
  - DART·DAgger와 라운드별 숫자
  - 데이터 양 곡선
  - ONNX와 지연
  - 시험용 결과와 v2 비교
  - 결정론 확인 결과
  - 맥 카메라 속도 개선(10fps → 약 28fps, 원인)
  - 한계 문구 2개
- [ ] **Step 3:** 결정 기록 0014, 측정 기록, README(실행 절·결과 표), 한계 글, About 목차, ko.ts 결정 목록을 고친다.
- [ ] **Step 4:** 전체 검증을 돌린다. sim 전체(+ `-m render` 카메라 시험 따로), nrt, web vitest·build·budget·e2e, release-check.
- [ ] **Step 5:** 커밋 `docs: 카메라 E2E 설명 글·결정 기록 0014·측정 기록·README`

배포는 사용자가 요청할 때만 한다.
