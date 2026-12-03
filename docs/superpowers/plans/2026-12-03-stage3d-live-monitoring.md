# 3D 다중 실행 관제 + 명령 채널 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 미리 고른 합성 장면 4개를 v2로 동시에 돌리며 WebSocket으로 실시간 송출하는 로컬 관제 서버와, 정지·재개·목표 속도 변경 명령 채널, 그리고 같은 메시지 형식의 녹화본을 재생하는 사이트 `/live` 화면을 만든다.

**Architecture:** 서버(`sim/avp/live/`, FastAPI)는 실행마다 MetaDrive 프로세스를 하나씩 띄우고(MetaDrive 엔진은 프로세스당 하나), 0.1초 시계로 모든 실행을 한 프레임씩 진행한다. 명령은 다음 프레임 경계에서 적용되고 응답에 그 프레임 번호(k)가 붙는다. 서버는 세션 상태를 저장하지 않는다. 재연결하면 클라이언트가 장면 목록, 수락된 명령과 그 k, 실행별 마지막 k를 보내고, 서버는 결정론적 시뮬레이션을 그 지점까지 빨리 감아 이어서 보낸다. 느린 클라이언트에는 실행마다 최신 프레임만 남기고(역압), 응답·이벤트는 버리지 않는다. 사이트는 기본으로 녹화본(`data/live/recording.json.gz`, 서버가 보낸 메시지를 그대로 기록)을 재생한다. 주소에 `?server=ws://localhost:8765`가 있고 서버가 응답하면 실시간으로 연결한다.

**Tech Stack:** Python 3.11 · MetaDrive 0.4.3 · FastAPI + uvicorn[standard] (WebSocket) · multiprocessing(spawn) · React 19 + TypeScript · react-three-fiber(기존 Scene3D 재사용) · SVG 미니 지도 · Vitest · Playwright(`page.routeWebSocket` 모의 서버)

**Spec:** `docs/superpowers/specs/2026-12-01-av-portfolio-design.md` — 1.2(포지셔닝), 5.6 "관제 보기 / 직접 돌려보기 (B, 모듈형만)", 6(품질·테스트: 스트리밍·명령 채널), 8(빌더에게 맡기는 것: 메시지 형식·역압·재연결 세부)

## Global Constraints

- 사용자 결정(2026-12-03): **서버 호스팅 없음.** 로컬 실행 + 사이트는 녹화본. 배포본 `/live`는 녹화본만 재생하고, 실시간은 로컬 서버를 띄운 사람만 쓴다.
- 이름: 화면·글에서 "플릿 관제"라고 쓰지 않는다. **"다중 실행 관제"**, 화면 제목은 "관제 보기".
- 라이브는 모듈형만(v2). E2E·실제 장면(nuScenes)은 라이브에 쓰지 않는다. 장면은 개발용 합성 장면만 쓴다.
- 서버 상수(`sim/avp/live/protocol.py`):
  - 스키마: `LIVE_SCHEMA = "avp.live/1"`, `RECORDING_SCHEMA = "avp.live-recording/1"`
  - 실행 수: `MAX_RUNS = 4`, 동시 세션: `MAX_SESSIONS = 2`
  - 시간: `TICK_S = 0.1`(= DT), `RUN_LIMIT_S = 90.0`(`RUN_LIMIT_FRAMES = 900`)
  - 명령: `MAX_COMMANDS = 50`, `SPEED_KMH = (10.0, 60.0)`
  - 정지: `STOP_DECEL = 3.0`, `STOPPED_SPEED = 0.3`
  - 충돌 위험: `RISK_TTC_S = 2.0`, `RISK_REARM_S = 3.0`
  - 입력 한도: `RATE_LIMIT = (6, 60.0)`(주소별 start+resume 6회/60초), `FIRST_MSG_TIMEOUT_S = 10.0`, `MAX_MSG_BYTES = 65536`
  - 기본 포트 `8765`, 경로 `/live`, 상태 확인 `GET /health`
  - 허용 Origin: `http://localhost:5173`, `http://127.0.0.1:5173`, `http://localhost:4173`, `http://localhost:4174`, `https://av-eval-portfolio.vercel.app`
- 클라이언트 상수(`web/src/live/protocol.ts`):
  - 연결 유지: `PING_MS = 2000`, `PONG_TIMEOUT_MS = 6000`, `HEALTH_TIMEOUT_MS = 3000`
  - 재연결: `BACKOFF_MS = [500, 1000, 2000, 4000, 8000]`, `MAX_FAILS = 5`
  - 그리기: `WINDOW_FRAMES = 100`, `EVENTS_MAX = 200`, `RENDER_DELAY_S = 0.1`, `LIVE_CAPACITY = 128`
- `?server=`는 `ws:` 스킴과 호스트 `localhost`·`127.0.0.1`만 받는다. 그 밖의 주소는 무시하고 "로컬 주소만 연결합니다" 안내를 띄운다.
- 프레임 형식은 하나다. 라이브 frame 메시지의 `ego`·`others`·`plan` 행은 `episode_to_json`이 쓰는 행과 같은 함수로 만든다(반올림 자릿수 같음).
- 화면 문구는 `web/src/i18n/ko.ts`의 `live.*` 키에 둔다(자리 표시자는 기존처럼 `.replace('{x}', …)`). 서버가 보내는 거절 사유 문구만 서버(한국어)에서 만든다.
- 커밋 메시지는 `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`로 끝낸다. 브랜치는 `stage3d-live`(main에서)이고, 병합·푸시·배포는 사용자가 정한다.
- 설계 문서와 다르게 정한 것(결정 기록 0013에 남김):
  - (a) 실행 시간 제한은 "약 10초 분량" 대신 90초로 한다. 고른 장면이 도착까지 40~60초 걸리기 때문이다. 비용 상한은 4실행 × 2세션 × 90초로 막는다.
  - (b) "서버 깨우기"는 `?server=`가 있을 때 `/health`를 확인하는 것으로 대신한다. 호스팅이 없기 때문이다.
  - (c) "같은 입력 결과 재사용"과 Docker는 "직접 돌려보기"·호스팅 범위라 이번에 넣지 않는다.

## Review Focus

1. **세션이 끝나거나 클라이언트가 끊기면 MetaDrive 프로세스가 남으면 안 된다.** 빨리 감기 도중이어도 마찬가지다. 시험: Task 3 `test_process_handle_close_kills_worker`, Task 4 `test_disconnect_closes_handles`.
2. **깨진 입력에도 세션이 살아 있고 이유가 보여야 한다.** 대상: JSON 아님, 64KB 초과, `run: "1"`, `value: "abc"`·NaN·Infinity, 모르는 type. 시험: Task 1 `test_parse_rejects_bad_inputs`, Task 4 `test_bad_message_keeps_session`.
3. **조작한 이어받기 요청은 거절해야 한다.** 대상: k > last_k, last_k > 900, 없는 실행, 51개 이상 명령, 정해진 목록에 없는 장면, 같은 명령 id 두 번. 응답은 `error bad_resume`이다. 시험: Task 1 `test_parse_resume_rejects_tampering`, Task 3 `test_resume_rejects_invalid_logged_command`.
4. **녹화본 파일이 없거나 깨져도 `/live`가 비면 안 된다.** 오류 안내와 "다시 시도"가 나오고 메뉴는 그대로여야 한다. 시험: Task 8 e2e `녹화본을 못 받으면 오류 안내와 다시 시도`.
5. **백그라운드 탭에서 돌아와 메시지가 한꺼번에 들어와도 메모리가 자라지 않아야 한다.** 프레임 창은 100개, 이벤트는 200개로 묶는다. 시험: Task 6 `창과 이벤트 수는 한도를 넘지 않는다`.

---

## File Structure

**sim (서버)**
- `sim/avp/frames.py` (수정): `ego_row`, `agent_row`, `plan_rows`를 꺼내고 `episode_to_json`이 이를 쓴다.
- `sim/avp/live/__init__.py`
- `sim/avp/live/protocol.py`: 상수, 서버 메시지 생성 함수, 클라이언트 메시지 해석·검증(`Command`, `ResumeRequest`, `ProtocolError`).
- `sim/avp/live/outbox.py`: `Outbox`. 제어 메시지는 순서대로 보내고, 프레임은 실행마다 최신 것만 남긴다. 마지막 메시지(`close(final)`)를 붙일 수 있다.
- `sim/avp/live/run.py`: `LiveRun`. MetaDrive 실행 하나를 맡는다(명령 적용·이벤트·빨리 감기).
- `sim/avp/live/fake.py`: `FakeRun`. `LiveRun`과 같은 인터페이스의 결정론적 장난감 실행이며, 시험·픽스처 녹화본용이다.
- `sim/avp/live/handle.py`: `RunHandle` 프로토콜, `LocalRunHandle`(같은 프로세스), `ProcessRunHandle`(spawn 프로세스 + Pipe).
- `sim/avp/live/session.py`: `LiveSession`. 0.1초 시계, 명령 대기열, 응답, 이어받기, 끝 통계를 맡는다.
- `sim/avp/live/server.py`: `create_app(config)`, `RateLimiter`, `LiveConfig`.
- `sim/avp/live/scenes.py` + `sim/avp/live/scenes.json`: 규칙으로 고른 장면 4개(커밋한다).
- `sim/avp/live/record.py`: `record_session`, `SCRIPT`(녹화에 넣는 정해진 명령들).
- `sim/avp/__main__.py` (수정): `live serve|record|scenes`.
- `sim/avp/publish.py` (수정): `data/live/recording.json.gz`가 있으면 `out/live/`로 복사한다.
- `sim/avp/fixtures.py` (수정): `FakeRun`으로 만든 픽스처 녹화본을 쓴다.
- `sim/avp/release.py` (수정): 공개 묶음에 녹화본이 없으면 문제로 잡는다.
- 시험: `sim/tests/test_live_protocol.py`, `test_live_outbox.py`, `test_live_run.py`, `test_live_session.py`, `test_live_server.py`, `test_live_record.py`. 기존 `test_frames.py`, `test_publish.py`, `test_release.py`에도 추가한다.

**web**
- `web/src/live/protocol.ts`: 메시지 타입, 상수, `parseServerMsg`, `serverUrlFromQuery`.
- `web/src/live/state.ts`: `liveReducer`, `initialLiveState`, `resumeMessage`, `runEpisode`, `displayTime`.
- `web/src/live/connection.ts`: `LiveConnection`. 연결, 시작·이어받기, ping/pong, 재연결 간격, 명령 보내기를 맡는다.
- `web/src/live/recording.ts`: `loadRecording`, `RecordingPlayer`.
- `web/src/live/useLive.ts`: 모드 선택(녹화본/실시간)과 연결.
- `web/src/live/MiniMap.tsx`, `RunCard.tsx`, `EventList.tsx`
- `web/src/pages/Live.tsx`, `web/src/App.tsx`(경로 `/live`), `web/src/ui/Layout.tsx`(메뉴), `web/src/i18n/ko.ts`, `web/src/index.css`
- 시험: `web/src/live/state.test.ts`, `connection.test.ts`, `recording.test.ts`, `protocol.test.ts`, `web/e2e/live.spec.ts`, `web/e2e/live-mock.ts`
- 문서: `web/src/content/ko/live-monitoring.md`, `web/src/pages/About.tsx`(목차), `docs/decisions/0013-live-monitoring.md`, `README.md`

---

## 메시지 형식 (Task 1이 만들고 모든 Task가 쓴다)

서버 → 클라이언트 (JSON 텍스트):

```text
ready    {type, schema:"avp.live/1", session:{id, scenes:[scene_id…]}, driver:{name, version},
          runs:[{run, scene_id, density, seed, reason}], limits:{run_s, tick_ms, speed_kmh:[lo,hi], max_commands},
          resumed_from: null | [k…]}
map      {type, run, map: <avp.map/1>}
frame    {type, run, k, t, ego:[6], others:[[7|8]…], plan:[[x,y]…]|null,
          state:"driving"|"stopping"|"stopped"|"ended", v_target_kmh, progress}
ack      {type, id, run, accepted:true, k}  |  {type, id, run, accepted:false, reason}
event    {type, run, k, t, kind:"state", state} | {…, kind:"risk", ttc_s} | {…, kind:"end", outcome}
         (outcome: arrived | crash_vehicle | crash_object | out_of_road | time_limit)
pong     {type, id}
error    {type, code:"busy"|"rate_limited"|"bad_request"|"bad_resume"|"timeout", message}
end      {type, reason:"done", stats:{ticks, late_p95_ms, dropped}}
```

클라이언트 → 서버:

```text
start    {type}
resume   {type, session:{id, scenes:[…]}, commands:[{id, run, name, value?, k}], last_k:[k…]}
command  {type, id, run, name:"stop"|"resume"|"set_speed", value?}   (set_speed만 value: km/h)
ping     {type, id}
```

순서 보장: 프레임 k에 적용한 명령의 ack와 그 프레임의 event는 frame k보다 먼저 나간다. 제어 메시지는 프레임보다 먼저 보내고, 하나의 TCP 연결 안에서는 순서가 유지되기 때문이다. 그래서 클라이언트가 ack를 못 받았다면 그 명령의 효과가 담긴 프레임도 받지 못했다. 이어받을 때는 ack를 받은 명령만 다시 적용하므로, 받은 화면과 이어받은 화면이 어긋나지 않는다.

---

### Task 1: 프레임 행 공용화 + 프로토콜 + Outbox

**Files:**
- Modify: `sim/avp/frames.py` (`episode_to_json` 안의 행 생성)
- Create: `sim/avp/live/__init__.py`, `sim/avp/live/protocol.py`, `sim/avp/live/outbox.py`
- Test: `sim/tests/test_frames.py`(추가), `sim/tests/test_live_protocol.py`, `sim/tests/test_live_outbox.py`

**Interfaces:**
- Produces (frames.py): `ego_row(e: Ego) -> list[float]`, `agent_row(a: Agent) -> list[float]`, `plan_rows(plan) -> list[list[float]] | None`
- Produces (protocol.py):
  - 위 Global Constraints의 상수 전부
  - `@dataclass(frozen=True) Command(id: str, run: int, name: Literal["stop","resume","set_speed"], value: float | None = None, k: int | None = None)`
  - `@dataclass(frozen=True) ResumeRequest(session_id: str, scenes: tuple[str, ...], commands: tuple[Command, ...], last_k: tuple[int, ...])`
  - `class ProtocolError(ValueError)` (`code: str`, `message: str`)
  - `parse_client(raw: str | bytes) -> tuple[str, object]`: ("start", None) | ("resume", ResumeRequest) | ("command", Command) | ("ping", id). 구조와 타입만 본다(id는 1~32자 문자열, run은 int, name은 세 가지 중 하나, set_speed의 value는 유한한 수). 실패하면 ProtocolError("bad_request")를 던진다.
  - `check_command(cmd: Command, n_runs: int) -> str | None`: 값 검사. 거절 사유를 돌려주거나 None이다. run 범위 밖이면 `"없는 실행입니다"`, 목표 속도가 범위 밖이면 `"목표 속도는 10~60km/h 사이여야 합니다"`. 세션이 이 결과로 ack 거절을 보낸다. 형식이 맞는 명령의 값 오류는 연결 오류가 아니라 명령 거절로 보여야 하기 때문이다.
  - `validate_resume(req: ResumeRequest, preset_ids: Sequence[str]) -> None`: bad_resume이면 ProtocolError
  - 메시지 생성 함수: `ready_msg`, `map_msg(run, map_json)`, `frame_msg(run, k, frame: Frame, state, v_target_kmh, progress)`, `ack_ok(cmd, k)`, `ack_reject(cmd, reason)`, `event_msg(run, k, kind, **fields)`, `pong_msg(id)`, `error_msg(code, message)`, `end_msg(stats)`
- Produces (outbox.py): `Outbox` — `put(msg)`, `put_frame(run, msg)`, `async get() -> dict | None`, `get_nowait() -> dict | None`, `close(final: dict | None = None)`, 속성 `dropped: int`

- [ ] **Step 0: 브랜치**

```bash
git checkout main && git checkout -b stage3d-live
```

- [ ] **Step 1: 실패하는 시험 작성**

`test_frames.py`:
```python
def test_live_rows_match_episode_rows():
    ep = <기존 시험의 에피소드 하나>
    js = episode_to_json(ep)
    f = ep.frames[0]
    assert js["frames"]["ego"][0] == ego_row(f.ego)
    assert js["frames"]["others"][0] == [agent_row(a) for a in f.others]
    assert js["frames"]["plan"][0] == plan_rows(f.plan)
```

`test_live_protocol.py`:
- `test_parse_command_ok`: `parse_client('{"type":"command","id":"c1","run":2,"name":"set_speed","value":30}')`가 `("command", Command("c1", 2, "set_speed", 30.0))`이다.
- `test_parse_rejects_bad_inputs`: 아래 입력은 모두 `ProtocolError`(code `"bad_request"`)를 던지고, message는 비어 있지 않은 한국어여야 한다.
  - `"not json"`, `b"x" * 70000`, `{"type":"command","id":"c","run":"1","name":"stop"}`
  - `{…"run":true…}`, `{…"name":"fly"…}`, `{…"name":"set_speed","value":"abc"}`, `{…"value":NaN}`, `{…"value":Infinity}`
  - `{"type":"command","run":0,"name":"stop"}`(id 없음), id 33자, `{"type":"hello"}`, `[]`
- `test_check_command_values`:
  - set_speed 9.9와 60.1의 사유에는 `"10~60km/h"`가 들어 있고, 10과 60은 None이다.
  - n_runs=4일 때 run 4는 `"없는 실행입니다"`이다.
  - stop·resume은 값 검사 없이 None이다.
- `test_parse_resume_rejects_tampering`: `validate_resume`이 다음을 모두 code `"bad_resume"`으로 거절한다.
  - 장면이 preset에 없음
  - 장면 5개
  - `len(last_k) != len(scenes)`
  - last_k 901
  - 명령 k > 그 실행의 last_k
  - 명령 run 범위 밖
  - 명령 51개
  - 같은 id 두 번
  - 정상 요청은 통과한다.
- `test_frame_msg_uses_episode_rows`: `frame_msg(0, 5, frame, "driving", 50.0, 0.1)`의 ego·others·plan이 `ego_row`·`agent_row`·`plan_rows` 결과와 같고, `t == 0.5`이다.

`test_live_outbox.py` (`asyncio.run`으로 실행):
- `test_frames_latest_wins_per_run`: put_frame(0,f0a) → put_frame(0,f0b) → put_frame(1,f1)이면 꺼내는 순서는 [f0b, f1]이고 `dropped == 1`이다.
- `test_control_before_frames_and_never_dropped`: put_frame(0,f) → put(ack1) → put(ack2)이면 [ack1, ack2, f]이다.
- `test_close_final_after_drain`: put_frame(0,f) → put(ev) → close(end)이면 [ev, f, end, None]이다.
- `test_get_waits_until_put`: get()을 먼저 기다리고 있다가 나중에 put한 메시지를 받는다.

- [ ] **Step 2: 실패 확인**

Run: `cd sim && uv run pytest -q tests/test_frames.py tests/test_live_protocol.py tests/test_live_outbox.py`
Expected: ImportError로 FAIL(`ego_row`, `avp.live` 없음)

- [ ] **Step 3: 구현**
- `frames.py`: 행 함수 세 개를 꺼내고 `episode_to_json`이 그것을 쓰게 한다. 출력 바이트는 바뀌지 않아야 한다(기존 시험이 확인한다).
- `protocol.py`: `json.loads(..., parse_constant=거부)`로 NaN·Infinity를 막는다. run은 `type(x) is int`로 확인한다(bool 제외). 거절 사유 문구 예시: `"목표 속도는 10~60km/h 사이여야 합니다"`, `"알 수 없는 명령입니다"`, `"메시지가 너무 깁니다"`.
- `outbox.py`: 제어 메시지는 `collections.deque`에, 프레임은 run → msg인 `dict`에 둔다(삽입 순서를 쓰고, 꺼낸 뒤에는 지운다). 깨우기는 `asyncio.Event`로 한다.

- [ ] **Step 4: 통과 확인**

Run: `cd sim && uv run pytest -q tests/test_frames.py tests/test_live_protocol.py tests/test_live_outbox.py`
Expected: PASS. 이어서 `uv run pytest -q -m "not metadrive"`를 돌려 기존 시험이 모두 PASS인지 본다.

- [ ] **Step 5: 커밋**

```bash
git add sim/avp/frames.py sim/avp/live sim/tests/test_frames.py sim/tests/test_live_protocol.py sim/tests/test_live_outbox.py
git commit -m "feat(live): 실시간 메시지 형식·입력 검증과 역압 Outbox, 프레임 행 함수 공용화"
```

---

### Task 2: LiveRun (MetaDrive 실행 하나) + FakeRun

**Files:**
- Create: `sim/avp/live/run.py`, `sim/avp/live/fake.py`
- Test: `sim/tests/test_live_run.py`

**Interfaces:**
- Consumes: Task 1 `Command`, `frame_msg`, `ack_ok`, `ack_reject`, `event_msg`, 상수
- Produces:
  - `@dataclass(frozen=True) LiveScene(scene_id: str, density: str, seed: int, reason: str)`
  - `StepResult = dict`: `{"k": int, "acks": [ack…], "events": [event…], "frames": [frame msg…], "ended": outcome | None}`
  - `class LiveRun(scene: LiveScene, run: int, driver_name: str = "v2")`. `FakeRun(scene, run)`도 같은 메서드를 가진다.
    - `start() -> dict`: env를 만들고 `reset(seed)`와 `driver.reset`을 한 뒤 map JSON(avp.map/1)을 돌려준다.
    - `step(cmds: list[Command]) -> StepResult`
    - `replay(cmds: Sequence[Command], until_k: int) -> None`: 기록된 명령이 그 시점에 거절되면 `ProtocolError("bad_resume", …)`
    - `close() -> None`
    - 속성: `k: int`(다음에 만들 프레임 번호), `state: str`, `ended: str | None`, `driver_name`, `driver_version`

**동작 (step 한 번 = 프레임 k 하나):**
1. 이미 끝난 실행이면 각 cmd를 `"이미 끝난 실행입니다"`로 거절하고 frames는 빈 목록이다.
2. cmd를 순서대로 상태 검증 후 적용한다.
   - stop: state가 driving일 때만 받고 stopping으로 바꾼다. 아니면 `"이미 정지 중입니다"`.
   - resume: stopping·stopped일 때만 받고 driving으로 바꾼다. 아니면 `"이미 주행 중입니다"`.
   - set_speed: 언제나 받는다. `driver.p = dataclasses.replace(driver.p, v0=value/3.6)`.
   - 수락하면 `ack_ok(cmd, k)`, 상태가 바뀌면 `event(kind="state")`를 낸다.
3. `action, plan = driver.act(env)`. stopping·stopped면 `action[1] = accel_to_throttle(-STOP_DECEL)`이다.
4. `frame = extract_frame(env, k*DT, plan, id_map)` → `frame_msg`
5. `env.step(action)`
6. 마무리:
   - stopping이고 속도 < STOPPED_SPEED면 stopped로 바꾸고 state 이벤트를 낸다.
   - 충돌 위험: `lead_in_lane(env)`로 TTC = gap/(v−v_lead)를 구한다(v−v_lead > 0.5일 때). TTC < RISK_TTC_S이면 `risk` 이벤트를 한 번 낸다. TTC ≥ RISK_REARM_S이거나 앞차가 없으면 다시 낼 수 있게 한다.
   - 끝: terminated·truncated면 `outcome_from_info`를 쓴다. k+1 == RUN_LIMIT_FRAMES면 `"time_limit"`이다. 끝나면 마지막 프레임(k+1)도 frames에 넣고 `end` 이벤트를 내며 state는 `"ended"`가 된다.
7. k += 1

진행률은 `route_completion(env)`로 구한다. `replay`는 `step`을 그대로 반복하며 결과만 버린다. `extract_frame`의 id_map까지 같은 순서로 지나가야 결정론이 유지된다.

FakeRun은 일직선 도로 위 1차원 차다. 지도는 선 2개다. 속도는 목표 속도 쪽으로 ±2m/s²씩 바뀐다. 정지는 −STOP_DECEL이고, x ≥ 200m면 arrived다. 주변 차 1대는 x+30m에서 8m/s로 달린다. 명령 검증·상태·이벤트·k 규칙은 LiveRun과 같다. 공통 부분(명령 검증, 상태 전이)은 `run.py`의 `CommandState` 도우미 하나로 묶어 둘 다 쓴다.

- [ ] **Step 1: 실패하는 시험 작성** (`test_live_run.py`. MetaDrive가 필요한 시험은 `@pytest.mark.metadrive`, 장면은 `LiveScene("dev-mid-00003","mid",3,"시험")`)

```python
@pytest.mark.parametrize("cls", [FakeRun, pytest.param(LiveRun, marks=pytest.mark.metadrive)])
def test_stop_then_resume_changes_speed(cls):
    r = cls(SCENE, 0); r.start()
    for _ in range(40): r.step([])
    v0 = last_speed(r)
    res = r.step([Command("c1", 0, "stop")])
    assert res["acks"] == [{"type": "ack", "id": "c1", "run": 0, "accepted": True, "k": 40}]
    assert any(e["kind"] == "state" and e["state"] == "stopping" for e in res["events"])
    stopped_at = step_until(r, lambda res: any(e.get("state") == "stopped" for e in res["events"]), limit=100)
    assert stopped_at is not None and last_speed(r) < STOPPED_SPEED
    assert r.step([Command("c2", 0, "stop")])["acks"][0]["reason"] == "이미 정지 중입니다"
    r.step([Command("c3", 0, "resume")])
    for _ in range(30): r.step([])
    assert last_speed(r) > 1.0
    r.close()

@pytest.mark.parametrize("cls", [FakeRun, pytest.param(LiveRun, marks=pytest.mark.metadrive)])
def test_set_speed_caps_speed(cls):
    # set_speed 20 후 80프레임: 마지막 20프레임 속도 ≤ 20/3.6 + 0.8
    # 프레임 메시지 v_target_kmh == 20.0

@pytest.mark.parametrize("cls", [FakeRun, pytest.param(LiveRun, marks=pytest.mark.metadrive)])
def test_replay_reproduces_state(cls):
    # A: 0..59 진행, k=20에 set_speed 30, k=35에 stop 적용(ack k 기록)
    # B: 새 실행에서 start() 후 replay(수락된 명령(k 포함), until_k=59)
    # A와 B의 다음 step([]) 프레임이 같다 (ego·others·plan·state·k)

def test_resume_rejects_invalid_logged_command():   # FakeRun
    # replay([Command("c1",0,"resume",k=5)], 10) → ProtocolError, code "bad_resume" (주행 중 resume)

def test_ended_run_rejects_commands_and_emits_no_frames():   # FakeRun: 도착까지 진행
    # 끝난 step에서 frames 2개(k, k+1), end 이벤트 outcome "arrived", 이후 step([stop]) → 거절 "이미 끝난 실행입니다", frames == []

def test_time_limit_outcome():   # FakeRun 정지 상태로 900프레임 → end outcome "time_limit", 마지막 frame k == 900

def test_risk_event_fires_once_then_rearms():   # FakeRun: 앞차를 느리게 둔 변형(FakeRun(…, lead_speed=2.0))
    # 접근 중 risk 이벤트 1번, 정지 후 거리 벌어지면(TTC≥3) 재무장 → 재출발 후 다시 1번
```

- [ ] **Step 2: 실패 확인**

Run: `cd sim && uv run pytest -q tests/test_live_run.py`
Expected: ImportError로 FAIL

- [ ] **Step 3: 구현.** `run.py`(`LiveScene`, `CommandState`, `LiveRun`)와 `fake.py`(`FakeRun`)를 만든다. LiveRun의 env는 `make_env(split="dev", density, driver.env_config())`로 만들고 `reset(seed=seed)`한다. 러너와 같은 방식이다.

- [ ] **Step 4: 통과 확인**

Run: `cd sim && uv run pytest -q tests/test_live_run.py`
Expected: PASS (MetaDrive 시험 포함)

- [ ] **Step 5: 커밋**

```bash
git add sim/avp/live/run.py sim/avp/live/fake.py sim/tests/test_live_run.py
git commit -m "feat(live): 실행 하나 — 정지·재개·목표 속도 명령, 충돌 위험·끝 이벤트, 결정론적 빨리 감기"
```

---

### Task 3: 실행 핸들(프로세스) + LiveSession

**Files:**
- Create: `sim/avp/live/handle.py`, `sim/avp/live/session.py`
- Test: `sim/tests/test_live_session.py`

**Interfaces:**
- Consumes: Task 1 `Outbox`·메시지 생성 함수·`ResumeRequest`, Task 2 `LiveScene`·`LiveRun`·`FakeRun`·`StepResult`
- Produces:
  - `class RunHandle(Protocol)`: `async start() -> dict`, `async replay(cmds, until_k) -> None`, `async step(cmds) -> StepResult`, `async close() -> None`, 속성 `driver_name`, `driver_version`
  - `LocalRunHandle(run_obj)`: 같은 프로세스에서 직접 부른다(시험용, FakeRun용).
  - `ProcessRunHandle(scene, run, driver_name="v2")`: `multiprocessing.get_context("spawn")` + `Pipe`. 자식은 `("start"|"replay"|"step"|"close", args)`를 받아 LiveRun을 부르고 결과나 `("error", code, message)`를 돌려준다. 부모는 `await asyncio.to_thread(conn.recv)`로 받는다. `close()`는 "close"를 보내고 1초를 기다린 뒤, 살아 있으면 `terminate()` 후 `join(2)`한다.
  - `HandleFactory = Callable[[LiveScene, int], RunHandle]`
  - `class LiveSession(scenes: Sequence[LiveScene], factory: HandleFactory, outbox: Outbox, *, tick_s: float = TICK_S, session_id: str | None = None)`
    - `async start() -> None`: 핸들을 모두 start(동시)하고 `ready_msg`(resumed_from=None)와 실행별 `map_msg`를 보낸다.
    - `async resume(req: ResumeRequest) -> None`: start 후 실행별로 `replay(그 실행의 명령, last_k)`를 동시에 돌린다. 그다음 ready(resumed_from=last_k)와 map을 보낸다. 다음 프레임은 last_k+1부터다.
    - `command(cmd: Command) -> None`: 다음 순서로 확인하고 걸리면 바로 ack 거절을 보낸다.
      1. 준비 전이면 `"준비 중입니다"`
      2. `check_command(cmd, len(scenes))`의 사유
      3. 수락·대기 수가 MAX_COMMANDS 이상이면 `"명령 한도(50개)를 넘었습니다"`

      셋 다 통과하면 다음 틱의 그 실행 대기열에 넣는다. 상태 검사(이미 정지 중 등)는 그 틱에 실행이 한다.
    - `async run(on_tick: Callable[[int], None] | None = None) -> None`: 틱마다 `on_tick(tick)`을 부르고, 끝나지 않은 실행 전부를 `asyncio.gather(step(대기열))`로 진행한다. ack·event는 `outbox.put`, frame은 `outbox.put_frame`으로 보낸다. 모든 실행이 끝나면 `outbox.close(end_msg(stats))`로 마친다. 틱 간격은 `t0 + n*tick_s` 기준으로 sleep하고 늦은 정도(ms)를 모아 p95를 낸다. tick_s=0이면 sleep하지 않는다.
    - `async close() -> None`: 핸들을 모두 close한다. 여러 번 불러도 된다.
    - 속성: `tick: int`(지금까지 진행한 틱 수), `session_id`

- [ ] **Step 1: 실패하는 시험 작성** (FakeRun + LocalRunHandle, tick_s=0, `asyncio.run`)
- `test_start_sends_ready_then_maps_then_frames`: 메시지 순서는 ready(runs 2개, limits.run_s == 90) → map×2 → frame들이다. 각 실행의 frame k가 0부터 빠짐없이 이어지고, 마지막은 end(stats.ticks > 0)이다.
- `test_command_applies_at_next_tick_with_ack_before_frame`: on_tick(10)에서 `command(stop run 0)`을 하면 ack.k == 10이다. 그 ack가 run 0의 frame k=10보다 먼저 나온다.
- `test_rejects_before_ready_and_over_limit`: start 전 command는 ack 거절 `"준비 중입니다"`이다. 51번째 명령은 `"명령 한도(50개)를 넘었습니다"`이다.
- `test_resume_continues_from_last_k_with_same_state`:
  - 세션 A를 끝까지 돌리며 run 0에 k=20 stop, k=40 resume을 넣고 모든 frame을 모은다.
  - 세션 B는 resume(명령 2개, last_k=[50, 50])으로 시작한다.
  - B의 ready.resumed_from == [50, 50]이고, B의 첫 frame은 k=51이며 A의 k=51과 같다.
- `test_resume_rejects_invalid_logged_command`: 주행 중 resume이 기록된 이어받기는 `ProtocolError("bad_resume")`이고 핸들이 모두 닫힌다.
- `test_slow_consumer_drops_frames_not_acks`:
  - outbox를 읽지 않은 채 실행을 30틱 진행한다(on_tick에서 30이면 멈추는 테스트용 플래그, 또는 tick_s=0으로 run을 task로 띄우고 30틱 뒤 읽기).
  - 그 뒤 읽으면 실행마다 frame은 1개만 남아 있고 `outbox.dropped >= 2*29 - 2`이다.
  - 그 사이에 보낸 명령의 ack는 모두 들어 있다.
- `test_process_handle_close_kills_worker` (`@pytest.mark.metadrive`):
  - ProcessRunHandle로 start와 step 5번을 한다.
  - close 후 자식 프로세스 `is_alive() == False`이다.
  - replay(until_k=600)을 띄우고 0.2초 뒤 close해도 2초 안에 죽는다.

- [ ] **Step 2: 실패 확인**

Run: `cd sim && uv run pytest -q tests/test_live_session.py`
Expected: ImportError로 FAIL

- [ ] **Step 3: 구현.** ProcessRunHandle의 자식 함수는 모듈 최상위 `_worker(conn, scene_dict, run, driver_name)`로 둔다(spawn이 피클로 넘긴다).

- [ ] **Step 4: 통과 확인**

Run: `cd sim && uv run pytest -q tests/test_live_session.py tests/test_live_run.py`
Expected: PASS

- [ ] **Step 5: 커밋**

```bash
git add sim/avp/live/handle.py sim/avp/live/session.py sim/tests/test_live_session.py
git commit -m "feat(live): 다중 실행 세션 — 0.1초 시계, 명령 대기열·응답, 상태 없는 이어받기, 실행별 프로세스"
```

---

### Task 4: FastAPI 서버 + `live serve`

**Files:**
- Modify: `sim/pyproject.toml`, `sim/uv.lock`
  - `uv add fastapi "uvicorn[standard]"`, `uv add --dev httpx`
  - 받은 버전은 기존 관례대로 `==`로 고정한다.
- Create: `sim/avp/live/server.py`
- Modify: `sim/avp/__main__.py` (`live serve --port 8765 --host 127.0.0.1`)
- Test: `sim/tests/test_live_server.py`

**Interfaces:**
- Consumes: Task 3 `LiveSession`, `HandleFactory`, `ProcessRunHandle`. Task 5가 만들 `load_preset() -> list[LiveScene]`는 이 Task에서 `LiveConfig.scenes`로 주입받는다.
- Produces:
  - `@dataclass LiveConfig(scenes: list[LiveScene], factory: HandleFactory, origins: tuple[str, ...] = ALLOWED_ORIGINS, max_sessions: int = MAX_SESSIONS, rate: tuple[int, float] = RATE_LIMIT, tick_s: float = TICK_S, first_msg_timeout_s: float = FIRST_MSG_TIMEOUT_S, clock: Callable[[], float] = time.monotonic)`
  - `create_app(config: LiveConfig) -> FastAPI`
  - `class RateLimiter(limit: int, window_s: float, clock)`: `allow(key: str) -> bool`

**동작:**
- `GET /health` → `{"ok": true, "schema": "avp.live/1", "busy": <세션 수 ≥ max>, "driver": "v2"}`. CORS는 `origins`만 허용한다(`CORSMiddleware`).
- `WS /live` 순서:
  1. Origin 헤더가 있고 허용 목록에 없으면 accept 없이 close(1008)한다.
  2. accept한다.
  3. 첫 메시지를 `first_msg_timeout_s` 안에 받는다. 없으면 `error timeout` 후 close한다.
  4. start나 resume가 아니면 `error bad_request` 후 close한다.
  5. `RateLimiter.allow(client.host)`가 거짓이면 `error rate_limited`(`"같은 주소에서 1분에 6번까지 시작할 수 있습니다"`) 후 close한다.
  6. 세션 수가 max 이상이면 `error busy`(`"동시에 돌릴 수 있는 관제 세션(2개)이 모두 쓰이는 중입니다"`) 후 close한다.
  7. 세션 start/resume. `ProtocolError`면 `error <code>` 후 close한다.
  8. 세 작업을 함께 돌린다.
     - sender: outbox.get()을 `send_json`으로 보내고, None이면 close(1000)한다.
     - receiver: command는 `session.command`로, ping은 `outbox.put(pong_msg)`로 보낸다. 깨진 메시지는 `error bad_request`를 보내되 세션은 유지한다. 크기 초과도 같다.
     - runner: `session.run()`
  9. 어느 쪽이든 끝나면(클라이언트 끊김 포함) 나머지를 cancel하고 `session.close()`한다.
- `live serve`: `uvicorn.run(create_app(LiveConfig(load_preset(), ProcessRunHandle)), host, port)`. 기본 host는 `127.0.0.1`(로컬만)이다.

- [ ] **Step 1: 실패하는 시험 작성** (`TestClient`, FakeRun 기반 factory, tick_s=0, `clock` 주입)
- `test_health_and_cors`: `/health`가 200이고 `ok`이다. `Origin: http://localhost:5173` 요청에는 `access-control-allow-origin`이 그대로 오고, `https://evil.example`에는 그 헤더가 없다.
- `test_start_streams_until_end`: start 뒤 ready, map, frame…, end가 오고 연결이 닫힌다.
- `test_command_roundtrip`: ready 직후 command stop을 보내면 수신 메시지 중 `ack accepted`와 `event state stopping`이 있다.
- `test_bad_message_keeps_session`: 세션 중 `"not json"`과 `{"type":"command","id":"x","run":0,"name":"set_speed","value":99}`를 보낸다. 앞은 `error bad_request`, 뒤는 ack 거절(사유에 "10~60km/h")이다. 그 뒤에도 frame이 계속 오다가 end로 끝난다.
- `test_rate_limit_and_busy`:
  - rate=(2, 60)이면 세 번째 start가 `error rate_limited`이다.
  - max_sessions=1에서 첫 세션이 열려 있는 동안 두 번째는 `error busy`이다. 첫 세션 factory의 step이 끝나지 않도록 막는 FakeHandle을 쓴다.
- `test_origin_rejected`: `websocket_connect("/live", headers={"origin": "https://evil.example"})`는 연결 거부(WebSocketDisconnect, code 1008)이다.
- `test_first_message_timeout`: first_msg_timeout_s=0.05에서 아무것도 보내지 않으면 `error timeout`이다.
- `test_disconnect_closes_handles`: start 후 frame 하나를 받고 연결을 닫으면, factory가 만든 핸들 전부 `closed == True`이다(짧게 폴링).
- `test_resume_unknown_scene`: preset에 없는 장면으로 resume하면 `error bad_resume`이다.

- [ ] **Step 2: 실패 확인**

Run: `cd sim && uv run pytest -q tests/test_live_server.py`
Expected: FAIL (fastapi 없음, 또는 server 모듈 없음)

- [ ] **Step 3: 의존성 추가와 구현**

- [ ] **Step 4: 통과 확인**

Run: `cd sim && uv run pytest -q tests/test_live_server.py tests/test_live_session.py`
Expected: PASS

- [ ] **Step 5: 커밋**

```bash
git add sim/pyproject.toml sim/uv.lock sim/avp/live/server.py sim/avp/__main__.py sim/tests/test_live_server.py
git commit -m "feat(live): FastAPI WebSocket 관제 서버 — Origin·횟수·동시 세션 제한, 깨진 입력 처리, live serve"
```

---

### Task 5: 장면 선정 + 녹화 + 공개 묶음·픽스처·공개 전 검사

**Files:**
- Create: `sim/avp/live/scenes.py`, `sim/avp/live/record.py`
- Modify: `sim/avp/__main__.py` (`live scenes --data ../data`, `live record --out ../data/live/recording.json.gz [--fake]`), `sim/avp/publish.py`, `sim/avp/fixtures.py`, `sim/avp/release.py`
- Test: `sim/tests/test_live_record.py`, `sim/tests/test_publish.py`(추가), `sim/tests/test_release.py`(추가)

**Interfaces:**
- Consumes: Task 2 `LiveScene`·`FakeRun`, Task 3 `LiveSession`·`LocalRunHandle`·`ProcessRunHandle`, Task 1 `Outbox`·상수
- Produces:
  - `select_live_scenes(rows: Sequence[dict]) -> list[LiveScene]`. rows는 `publish`의 장면 요약 행 형식(`driver, split, density, scene_id, seed, outcome, duration_s`)이다.
    - v2·dev·합성에서 교통량 low·mid·high마다, 도착한 장면 중 duration_s가 중앙값인 장면을 고른다(같으면 seed가 작은 쪽, reason `"교통량 <한글> · 도착 장면 중 소요 시간 중앙값"`).
    - 여기에 mid에서 seed 순서로 첫 `crash_vehicle` 장면을 더한다(reason `"교통량 중간 · 시드 순서상 첫 차량 충돌"`).
    - 단 duration_s ≤ RUN_LIMIT_S인 것만 고른다.
  - `write_preset(scenes, path=PRESET_PATH)`, `load_preset(path=PRESET_PATH) -> list[LiveScene]`. `PRESET_PATH = sim/avp/live/scenes.json`이고 커밋한다.
  - `SCRIPT: tuple[tuple[int, Command], ...]` (틱, 명령):
    - `(50, set_speed run 0 value 90)` → 거절 예시
    - `(80, set_speed run 1 value 30)`
    - `(120, stop run 2)`, `(130, stop run 2)` → "이미 정지 중"
    - `(200, resume run 2)`
    - 명령 id는 `"r1"…"r5"`이다.
  - `async record_session(scenes, factory, script=SCRIPT) -> dict`
    - 반환: `{"schema": RECORDING_SCHEMA, "code_commit", "metadrive_version", "driver": {name, version}, "entries": [{"at_ms": int, "dir": "in"|"out", "msg": {...}}]}`
    - "in"은 서버→클라이언트, "out"은 보낸 command다. at_ms = 그 메시지를 낸 틱 × 100이다.
    - 녹화는 버리는 것 없이 모든 프레임을 담는다. `RecordingOutbox(Outbox)`가 put·put_frame마다 (session.tick, msg)를 기록한다.
    - 같은 입력이면 같은 결과다(벽시계 값을 넣지 않는다).
  - `FIXTURE_SCRIPT`: 실행 2개용 녹화 명령이다.
    - `(50, set_speed run 0 value 90)`, `(80, set_speed run 1 value 30)`
    - `(120, stop run 1)`, `(130, stop run 1)`, `(200, resume run 1)`
    - id는 `"f1"…"f5"`이다.
  - publish: `data/live/recording.json.gz`가 있으면 `out/live/recording.json.gz`로 복사한다.
  - fixtures: `record_session(FakeRun 장면 2개, LocalRunHandle(FakeRun), SCRIPT를 run 0·1로 맞춘 FIXTURE_SCRIPT)`를 `data/live/recording.json.gz`로 쓴다. publish를 거쳐 `web/e2e/fixtures/data/live/`에 들어간다.
  - release: `web/public/data/live/recording.json.gz`가 없거나, 풀어서 `schema != RECORDING_SCHEMA`이면 문제로 잡는다. 문구: `"관제 보기 녹화본이 공개 묶음에 없음 — python -m avp live record 후 publish"`.

- [ ] **Step 1: 실패하는 시험 작성**
- `test_select_live_scenes_rule`: 손으로 만든 rows(low 도착 3개는 duration 30·40·50, mid는 도착 1개와 crash 2개 seed 7·4, high 도착 1개, v1 행과 test 행은 섞어 둠)에서 → [low 40초 장면, mid 도착, high 도착, mid seed 4 충돌] 순서이고 reason이 위 문구다.
- `test_preset_roundtrip`: write → load 결과가 같다.
- `test_record_session_fake_is_deterministic_and_complete`:
  - FakeRun 2개로 두 번 녹화해 `json.dumps`가 같다.
  - entries의 at_ms가 줄지 않는다.
  - "out" 5개가 있다(FIXTURE_SCRIPT).
  - 거절 ack에 "10~60km/h"가 있고, "이미 정지 중입니다" ack가 있다.
  - 실행별 frame k가 빠짐없이 이어진다.
  - 마지막 entry는 end다.
- `test_publish_copies_live_recording`, `test_release_flags_missing_recording` (기존 시험 형식을 따른다)

- [ ] **Step 2: 실패 확인**

Run: `cd sim && uv run pytest -q tests/test_live_record.py tests/test_publish.py tests/test_release.py`
Expected: FAIL

- [ ] **Step 3: 구현.** 실제 녹화는 `live record`가 `ProcessRunHandle`로 `load_preset()` 장면을 tick_s=0으로 돌린다. `--fake`면 FakeRun을 쓴다.

- [ ] **Step 4: 통과 확인과 픽스처 다시 만들기**

Run:
- `cd sim && uv run pytest -q tests/test_live_record.py tests/test_publish.py tests/test_release.py`
- `uv run python -m avp fixture`
- `ls ../web/e2e/fixtures/data/live/`

Expected: PASS, 그리고 `recording.json.gz`가 있다.

- [ ] **Step 5: 커밋** (픽스처 녹화본 포함)

```bash
git add sim/avp/live/scenes.py sim/avp/live/record.py sim/avp/__main__.py sim/avp/publish.py sim/avp/fixtures.py sim/avp/release.py sim/tests web/e2e/fixtures/data/live
git commit -m "feat(live): 관제 장면 규칙 선정, 같은 메시지 형식의 녹화본, 공개 묶음·픽스처·공개 전 검사"
```

---

### Task 6: 웹 — 메시지 타입, 상태 reducer, 녹화본 재생

**Files:**
- Create: `web/src/live/protocol.ts`, `web/src/live/state.ts`, `web/src/live/recording.ts`
- Test: `web/src/live/protocol.test.ts`, `web/src/live/state.test.ts`, `web/src/live/recording.test.ts`

**Interfaces:**
- Consumes: 메시지 형식 절, `EgoRow`·`AgentRow`·`MapJson`·`EpisodeJson`(data/types.ts), `fetchGzJson`(data/load.ts)
- Produces:
  - protocol.ts:
    - 서버 메시지 타입 `ServerMsg` 합집합(`ReadyMsg`, `MapMsg`, `FrameMsg`, `AckMsg`, `EventMsg`, `PongMsg`, `ErrorMsg`, `EndMsg`)
    - `CommandMsg`, `ResumeMsg`, 클라이언트 상수 전부
    - `parseServerMsg(raw: string): ServerMsg | null` (type이 모르는 값이면 null)
    - `serverUrlFromQuery(search: string): { url: string | null; rejected: boolean }`
  - state.ts:
    - `type ConnStatus = 'idle'|'connecting'|'live'|'resuming'|'reconnecting'|'offline'|'refused'|'ended'`
    - `interface RunView { run; scene_id; density; seed; reason; map: MapJson | null; frames: { t: number[]; ego: EgoRow[]; others: AgentRow[][]; plan: ([number, number][] | null)[] }; lastK: number; skipped: number; state; vTargetKmh: number | null; progress: number; outcome: string | null; risk: number | null; receivedAt: number }`
    - `interface CommandView { cmd: CommandMsg; status: 'sent'|'accepted'|'rejected'|'lost'|'not_sent'; reason?: string; k?: number }`
    - `interface EventView { id: number; at: number; run: number | null; kind: 'sent'|'accepted'|'rejected'|'lost'|'not_sent'|'state'|'risk'|'end'|'conn_lost'|'resumed'|'session_end'|'error'; text: string }`
    - `interface LiveState { mode: 'live'|'recording'; conn: { status: ConnStatus; attempt: number; rttMs: number | null; message: string | null }; session: { id: string; scenes: string[] } | null; driver: { name: string; version: string } | null; limits: ReadyMsg['limits'] | null; runs: RunView[]; commands: Record<string, CommandView>; events: EventView[]; selected: number; nextEventId: number }`
    - `type LiveAction = { type: 'server'; msg: ServerMsg; at: number } | { type: 'sent' | 'not_sent'; cmd: CommandMsg; at: number } | { type: 'conn'; status: ConnStatus; attempt?: number; message?: string; at: number } | { type: 'rtt'; ms: number } | { type: 'select'; run: number } | { type: 'reset'; mode: 'live'|'recording' }`
    - `initialLiveState(mode): LiveState`
    - `liveReducer(s: LiveState, a: LiveAction): LiveState`
    - `resumeMessage(s: LiveState): ResumeMsg` (수락된 명령만, k 포함. last_k는 실행별 lastK)
    - `runEpisode(r: RunView, driver: string): EpisodeJson` (poseAt·Scene3D용. 창 안의 프레임만)
    - `displayTime(lastT: number, prevT: number, receivedAt: number, now: number, delay = RENDER_DELAY_S): number` (= lastT − delay + (now − receivedAt)/1000을 [prevT, lastT]로 자른 값)
    - `eventText(e)`는 EventView를 만들 때 ko.ts 문구로 채운다.
  - recording.ts:
    - `interface RecordingJson { schema: 'avp.live-recording/1'; code_commit: string; driver: {name; version}; entries: { at_ms: number; dir: 'in'|'out'; msg: unknown }[] }`
    - `loadRecording(): Promise<RecordingJson>` (`${dataBase()}/live/recording.json.gz`)
    - `class RecordingPlayer(rec, dispatch, clock = { now: () => performance.now(), setTimeout, clearTimeout })`: `start()`, `stop()`, `restart()`, `readonly done: boolean`. 지난 시간(ms) ≥ at_ms인 항목을 순서대로 보낸다. "in"은 `{type:'server'}`, "out"은 `{type:'sent'}`이고 at은 at_ms다. 시작할 때 `{type:'reset', mode:'recording'}`을 보낸다.

**reducer 규칙:**
- ready:
  - resumed_from이 null이면 runs를 새로 만든다.
  - 값이 있으면 runs를 유지하고 실행별로 `resumed` 이벤트(`"프레임 {k}부터 이어받음"`)를 남긴다.
  - conn.status는 live, attempt는 0이 된다.
- frame:
  - `k > lastK + 1`이면 `skipped += k − lastK − 1`이다.
  - `k <= lastK`면 무시한다(중복).
  - 창은 마지막 WINDOW_FRAMES개만 남긴다.
  - receivedAt = at이다.
  - state·vTargetKmh·progress를 갱신한다.
- ack:
  - accepted면 accepted, k이고 이벤트 `"#{n} {명령} 수락 (프레임 {k})"`를 남긴다.
  - 아니면 rejected, reason이고 이벤트 `"#{n} {명령} 거절: {reason}"`을 남긴다.
- event:
  - state: `"#{n} 정지 중"` / `"정지함"` / `"주행 재개"`
  - risk: `"#{n} 충돌 위험 — 앞차까지 {ttc}초"`이고 run.risk = ttc다.
  - end: outcome 문구(기존 labels.ts의 결과 이름을 쓰고, time_limit은 `"시간 제한(90초)"`)이며 run.outcome을 채운다.
- conn이 reconnecting이나 offline으로 바뀔 때:
  - `sent` 상태 명령은 모두 `lost`가 되고 이벤트 `"#{n} {명령}: 응답 전에 연결이 끊겨 적용되지 않았습니다"`를 남긴다.
  - 이벤트 `conn_lost`를 남긴다.
- error: busy·rate_limited면 conn refused이고 message를 채운다. 그 밖은 error 이벤트를 남긴다.
- end: conn ended이고 이벤트 `session_end`를 남긴다.
- events는 최신이 앞이고 EVENTS_MAX개까지만 둔다.

- [ ] **Step 1: 실패하는 시험 작성** (`state.test.ts`에서 ready/map/frame 메시지를 만드는 작은 도우미를 시험 파일 안에 둔다)
- `ready → frame 들 → 마지막 k와 건너뛴 프레임 수`: k 0,1,2,5를 받으면 lastK 5, skipped 2다. k=4(중복·과거)는 무시한다.
- `명령 보냄 → 수락 → 이벤트 순서`: sent c1 stop run 0 → ack ok k 12이면 commands.c1이 accepted·k 12이고, events[0].text에 "수락 (프레임 12)"가 있다.
- `거절 사유가 그대로 보인다`: ack 거절 `"목표 속도는 10~60km/h 사이여야 합니다"`가 events[0].text에 들어 있다.
- `연결이 끊기면 응답 없는 명령은 lost`: sent c2 → conn reconnecting이면 c2.status는 lost이고 그 이벤트 문구가 나온다. 이미 accepted인 c1은 그대로다.
- `resumeMessage는 수락된 명령과 실행별 마지막 k`: 이어서 `{type:'resume', session, commands:[{id:'c1', run:0, name:'stop', k:12}], last_k:[lastK0, lastK1]}`이다. rejected·lost는 빠진다.
- `이어받은 ready는 기록을 지우지 않는다`: resumed_from이 [7, 7]이면 runs[0].frames.t.length는 그대로이고 '이어받음' 이벤트가 나온다.
- `창과 이벤트 수는 한도를 넘지 않는다`: frame 1000개와 ack 이벤트 500개를 넣어도 frames.t.length == 100이고 events.length == 200이다.
- `runEpisode와 poseAt`: frame 3개로 만든 에피소드에 `poseAt(ep, t)`를 하면 보간 위치가 나온다.
- `displayTime 자르기`: (lastT 5, prevT 4.9, receivedAt 1000, now 1050)이면 4.95이고, now 2000이면 5다. 0.1초 전에 받은 직후는 4.9 근처다.
- `protocol.test.ts`:
  - `serverUrlFromQuery('?server=ws://localhost:8765')` → url은 `ws://localhost:8765/live`
  - `?server=ws://127.0.0.1:9000/live` → 그대로
  - `?server=wss://evil.example` → url null, rejected true
  - `?server=ws://evil.example:8765` → rejected
  - 없으면 url null, rejected false
  - `parseServerMsg('{"type":"nope"}')` → null, `parseServerMsg('x')` → null
- `recording.test.ts` (vi.useFakeTimers + 주입 clock):
  - 항목 at_ms가 0, 100, 250이면 0ms에 1개, 100ms에 2개, 250ms에 3개를 보내고 done이 된다.
  - out 항목은 `{type:'sent'}`로 보낸다.
  - restart하면 reset을 다시 보낸다.
- 픽스처 모양: 기존 `fixture-shape.test.ts`에 시험을 추가한다. `e2e/fixtures/data/live/recording.json.gz`를 풀어(node zlib) schema, entries가 비지 않았는지, 첫 in 메시지가 ready인지, 모든 in 메시지가 `parseServerMsg`를 통과하는지 확인한다.

- [ ] **Step 2: 실패 확인**

Run: `cd web && pnpm vitest run src/live src/data/fixture-shape.test.ts`
Expected: FAIL (모듈 없음)

- [ ] **Step 3: 구현** (ko.ts에 `live.*` 키를 추가한다)

- [ ] **Step 4: 통과 확인**

Run: `cd web && pnpm vitest run`
Expected: PASS (기존 76개 + 새 시험)

- [ ] **Step 5: 커밋**

```bash
git add web/src/live web/src/i18n/ko.ts web/src/data/fixture-shape.test.ts
git commit -m "feat(web): 관제 메시지 타입·상태 reducer·녹화본 재생기 — 건너뛴 프레임, 끊김 시 응답 없는 명령 처리"
```

---

### Task 7: 웹 — 실시간 연결 (재연결·이어받기·ping)

**Files:**
- Create: `web/src/live/connection.ts`, `web/src/live/useLive.ts`
- Test: `web/src/live/connection.test.ts`

**Interfaces:**
- Consumes: Task 6 `LiveAction`, `resumeMessage`, `parseServerMsg`, 상수
- Produces:
  - `class LiveConnection(url: string, dispatch: (a: LiveAction) => void, getState: () => LiveState, deps = { WebSocket: globalThis.WebSocket, now: () => Date.now(), setTimeout, clearTimeout, setInterval, clearInterval })`
    - `connect(): void`
    - `send(cmd: Omit<CommandMsg, 'type'|'id'>): string`. id(`c<n>`)를 돌려주고, 열려 있지 않으면 `not_sent`를 dispatch한다.
    - `close(): void`. 사용자가 닫은 것이라 재연결하지 않는다.
  - `probeHealth(wsUrl: string, timeoutMs = HEALTH_TIMEOUT_MS, fetchImpl = fetch): Promise<boolean>`. `ws://h:p/live`를 `http://h:p/health`로 바꿔 확인한다.
  - `useLive(search: string): { state: LiveState; send?: LiveConnection['send']; select(run: number): void; restart?(): void; notice: 'none'|'rejected_url'|'server_unreachable' }`

**동작:**
- 열리면 이전 ready를 받은 적이 없으면 `{type:'start'}`, 있으면 `resumeMessage(getState())`를 보낸다.
- conn 상태: 열릴 때 connecting, resume을 보낸 뒤 resuming, ready를 받으면 live다.
- `PING_MS`마다 `{type:'ping', id}`를 보낸다. pong을 받으면 rtt를 dispatch한다.
- 마지막 수신 뒤 `PONG_TIMEOUT_MS`가 지나도록 아무 메시지가 없으면 소켓을 닫고 재연결 절차를 밟는다.
- close/error(사용자 close·end·refused가 아닐 때): conn을 reconnecting으로 바꾸고 `BACKOFF_MS[min(fails, 4)]` 뒤 다시 연결한다.
  - ready를 받기 전에 연속으로 실패한 횟수가 MAX_FAILS에 닿으면 offline이다.
  - ready를 받으면 fails는 0으로 돌아간다.
- error busy·rate_limited면 재연결하지 않는다(refused).
- useLive:
  - `serverUrlFromQuery`가 rejected면 notice `rejected_url`이고 녹화본 모드다.
  - url이 있으면 probeHealth가 참일 때 실시간 모드이고, 거짓이면 notice `server_unreachable`이며 녹화본 모드다.
  - url이 없으면 녹화본 모드다.
  - 녹화본 모드는 `loadRecording` 후 RecordingPlayer.start를 부르고, 오류는 `useData`의 Async 상태로 돌려준다.

- [ ] **Step 1: 실패하는 시험 작성** (FakeWebSocket 클래스를 시험 파일 안에 두고 open·message·close를 시험에서 일으킨다. vi.useFakeTimers를 쓴다)
- `열리면 start를 보낸다`
- `끊기면 backoff 뒤 resume — 수락된 명령과 마지막 k`:
  - ready → frame k 0..9 → send stop → ack ok k 5 → 소켓 close
  - 500ms 뒤 새 소켓이 열리면 첫 메시지는 `resume`, commands `[{…k:5}]`, last_k `[9]`이다.
- `응답 전에 끊긴 명령은 lost, 끊긴 동안 보낸 명령은 not_sent`
- `pong이 6초 동안 없으면 닫고 재연결`: 6000ms 진행 후 소켓 close가 불리고 reconnecting이 dispatch된다.
- `ready 없이 5번 실패하면 offline`: 지연이 500·1000·2000·4000ms로 늘어나는 것도 확인한다.
- `busy 오류면 다시 연결하지 않는다`
- `probeHealth`: fetch가 200 ok면 true, 거부·시간 초과면 false다. URL이 `http://localhost:8765/health`인지도 본다.

- [ ] **Step 2: 실패 확인**

Run: `cd web && pnpm vitest run src/live/connection.test.ts`
Expected: FAIL

- [ ] **Step 3: 구현**

- [ ] **Step 4: 통과 확인**

Run: `cd web && pnpm vitest run`
Expected: PASS

- [ ] **Step 5: 커밋**

```bash
git add web/src/live/connection.ts web/src/live/useLive.ts web/src/live/connection.test.ts
git commit -m "feat(web): 관제 연결 — 자동 재연결·이어받기, ping으로 끊김 감지, 로컬 서버 상태 확인"
```

---

### Task 8: 웹 — `/live` 화면 + 메뉴 + e2e

**Files:**
- Create: `web/src/live/MiniMap.tsx`, `web/src/live/RunCard.tsx`, `web/src/live/EventList.tsx`, `web/src/pages/Live.tsx`, `web/e2e/live.spec.ts`, `web/e2e/live-mock.ts`
- Modify: `web/src/App.tsx`, `web/src/ui/Layout.tsx`(`관제 보기` 메뉴, 키 `nav.live`), `web/src/i18n/ko.ts`, `web/src/index.css`

**Interfaces:**
- Consumes: Task 7 `useLive`, Task 6 `runEpisode`·`displayTime`, 기존 `Scene3D`(lazy, `capacity=LIVE_CAPACITY`, others는 `slice(0, LIVE_CAPACITY)`), `poseAt`, `ErrorState`, `Loading`, `WebGLBoundary`
- Produces: 경로 `/live` (lazy `pages/Live`)

**화면 (설계 문서 5.6 모양):**
- 머리:
  - 제목은 `관제 보기 — 실시간 (모듈형 v2 1.0.0)`, 녹화본이면 `관제 보기 — 녹화본 (모듈형 v2 1.0.0)`이다.
  - 오른쪽 연결 표시:
    - 실시간: `● 정상 · 지연 {rtt}ms`
    - `재연결 중 ({n}번째)`, `이어받는 중`, `연결 끊김`
    - 녹화본: `녹화본` 배지
- 안내줄(notice): rejected_url이면 `로컬 주소(localhost·127.0.0.1)만 연결합니다 — 녹화본을 재생합니다`, server_unreachable이면 `서버에 연결하지 못해 녹화본을 재생합니다`.
- 큰 화면: 선택한 실행을 Scene3D로 그린다. 따라가기 카메라를 쓰고, `displayTime`을 rAF로 갱신해 `poseAt`으로 보간한다. WebGL이 없으면 MiniMap을 크게 보여 준다.
- 카드 4개(데스크톱 4열, 900px 아래 2열, 560px 아래 1열):
  - MiniMap: SVG, 내 차 중심 100m 범위. 지도 path는 지도마다 한 번 만들고, 매 프레임 바뀌는 것은 `<g transform>`뿐이다.
  - 장면 이름과 reason, `{속도}km/h`, `진행 {p}%`, 상태(주행/정지 중/정지/결과 이름/⚠ 충돌 위험), `목표 {v}km/h`, `건너뛴 프레임 {n}`(0이면 숨김)
  - 명령: `정지`, `재개`, 숫자 입력(min 10, max 60, 기본 30)과 `목표 속도 보내기`
  - 실시간 모드에서 연결이 live이고 실행이 끝나지 않았을 때만 버튼을 켠다. 녹화본에서는 끄고 `녹화본에서는 명령을 보낼 수 없습니다`를 보여 준다.
  - 카드를 누르면 큰 화면에 선택된다(`aria-pressed`).
- 이벤트 목록: `<ol aria-live="polite">`, 최신이 위, 시각을 앞에 붙인다(실시간은 HH:MM:SS, 녹화본은 `{t}초`).
- 녹화본 끝: `다시 재생` 버튼
- 아래 설명:
  - 로컬 실행 방법 `cd sim && uv run python -m avp live serve` → `pnpm dev` → `http://localhost:5173/live?server=ws://localhost:8765`
  - 설명 글 `/about#live-monitoring` 링크

**e2e (`live-mock.ts`)**: `mockLiveServer(page, opts)`는 `page.route('http://localhost:8765/health', …)`와 `page.routeWebSocket('ws://localhost:8765/live', ws => …)`를 쓰는 모의 서버다.
- 실행 2개, 선 2개짜리 지도, 0.1초마다 frame을 보낸다.
- stop 명령은 수락하고 state 이벤트를 보내고, set_speed가 범위 밖이면 거절한다.
- `dropAfterFrames` 옵션이 있으면 그만큼 보낸 뒤 close한다.
- 다음 연결에서 받은 첫 메시지를 `opts.onFirstMessage`로 넘긴다.

- [ ] **Step 1: 실패하는 e2e 작성** (`live.spec.ts`)
- `메뉴에서 관제 보기 — 녹화본 재생, 명령 버튼은 꺼짐`:
  - 첫 화면에서 `관제 보기` 링크를 누르면 `/live`이고 `녹화본` 배지가 보인다.
  - 카드가 픽스처 실행 수(2)만큼 있다.
  - 이벤트 목록에 `거절`과 `10~60km/h`가 나온다(녹화 SCRIPT의 at_ms 5초 안).
  - `정지` 버튼이 disabled다.
- `실시간(모의 서버): 정지 명령 → 수락 → 정지 중`:
  - `/live?server=ws://localhost:8765`에서 `● 정상` 표시가 보인다.
  - #1 카드 `정지`를 누르면 이벤트에 `수락 (프레임`이 나오고 카드 상태가 `정지 중`이다.
- `실시간: 범위 밖 목표 속도는 서버가 거절하고 사유가 보인다`: 입력 90 → 보내기 → 이벤트에 `거절: 목표 속도는 10~60km/h`
- `연결이 끊기면 다시 연결해 마지막 프레임부터 이어받는다`:
  - dropAfterFrames 20, 그 전에 정지 수락
  - 다음 연결의 첫 메시지가 type resume이고, last_k[0]이 화면이 받은 마지막 k이며(모의 서버가 보낸 수 − 1), commands에 정지와 k가 있다.
  - 화면에 `이어받음`이 나온다.
- `서버가 없으면 안내와 함께 녹화본`: health를 abort하면 `서버에 연결하지 못해 녹화본을 재생합니다`가 나오고 `녹화본` 배지가 보인다.
- `원격 주소는 연결하지 않는다`: `?server=ws://example.com:8765`면 `로컬 주소(localhost·127.0.0.1)만 연결합니다`가 나오고, routeWebSocket이 불리지 않는다.
- `녹화본을 못 받으면 오류 안내와 다시 시도`: `**/data/live/recording.json.gz`를 abort하면 오류 문구와 `다시 시도`가 나오고 메뉴는 보인다.
- `휴대폰 390·320px에서 /live 가로 스크롤 없음` (기존 휴대폰 describe 안에서 같은 방식으로)

- [ ] **Step 2: 실패 확인**

Run: `cd web && lsof -ti :4173 :4174 | xargs kill 2>/dev/null; pnpm exec playwright test e2e/live.spec.ts`
Expected: FAIL (`/live` 없음)

- [ ] **Step 3: 구현.** 화면과 메뉴, CSS를 만든다. 메뉴 순서는 첫 화면 · 성적표 · 장면 · 실패 분석 · 관제 보기 · 설명이다.

- [ ] **Step 4: 통과 확인**

Run:
- `cd web && pnpm vitest run && pnpm build && pnpm budget && pnpm lint`
- `pnpm exec playwright test`

Expected: 모두 PASS이고, 예산 안이다(첫 화면 JS·CSS가 바뀌지 않거나 예산 이하, 가장 큰 지연 청크 ≤ 268KB). 휴대폰과 데스크톱 스크린샷을 찍어 눈으로 확인한다(카드 줄바꿈, 버튼 크기, 이벤트 목록).

- [ ] **Step 5: 커밋**

```bash
git add web/src web/e2e
git commit -m "feat(web): 관제 보기 화면 — 실행 카드·미니 지도·3D 선택 실행·이벤트 목록·명령 버튼, 녹화본·모의 서버 e2e"
```

---

### Task 9: 실제 녹화·로컬 실시간 검증·측정·문서

**Files:**
- Modify: `sim/avp/live/scenes.json`(실제 선정 결과), `README.md`, `web/src/pages/About.tsx`, `web/src/i18n/ko.ts`(`decisions`에 0013 추가)
- Create: `web/src/content/ko/live-monitoring.md`, `docs/decisions/0013-live-monitoring.md`, `docs/measurements/2026-12-03-live-monitoring.md`

- [ ] **Step 1: 장면 선정과 녹화**

Run: `cd sim && uv run python -m avp live scenes --data ../data && uv run python -m avp live record --out ../data/live/recording.json.gz`
Expected:
- scenes.json에 4개(low·mid·high 도착 + mid 첫 충돌)가 들어간다.
- 녹화본 gzip이 2MB 이하다.
- 2MB를 넘으면 `--max-seconds 60` 옵션을 record에 더해 끝을 자른다. 자른 사실은 녹화본 메타 `truncated_at_s`와 화면 안내에 남긴다. 이 경우 Task 5 시험을 하나 추가한다.

- [ ] **Step 2: 로컬 실시간 검증 (실제 서버)**
- `uv run python -m avp live serve &`와 `cd web && pnpm dev`를 띄운다.
- Playwright로 `http://localhost:5173/live?server=ws://localhost:8765`를 열어 다음을 확인한다.
  1. 4장면이 실시간으로 진행한다(속도·진행률이 바뀐다).
  2. #3 정지 → 수락 → 정지 중 → 정지함 → 재개
  3. 목표 속도 20 → 카드 목표 20km/h, 속도가 내려간다.
  4. **서버 프로세스를 죽였다가 다시 띄우면** 화면이 재연결해 이어받는다(`프레임 N부터 이어받음`). 정지 명령의 효과가 유지된다.
  5. 세션이 끝나면 `ps`로 MetaDrive 자식 프로세스가 남지 않았는지 본다.
- 스크린샷은 scratchpad에 둔다.

- [ ] **Step 3: 측정**
- 실제 서버 세션 1회의 `end.stats`(ticks, late_p95_ms, dropped)
- 세션 시작까지 걸린 시간(프로세스 4개 spawn + MetaDrive import)
- 이어받기 빨리 감기 시간(last_k가 약 300일 때)
- 녹화본 크기(gzip·원본)
- 위 값을 `docs/measurements/2026-12-03-live-monitoring.md`에 출력 원본과 함께 적는다.

- [ ] **Step 4: 문서**
- `live-monitoring.md` (설명 글 "다중 실행 관제와 명령 채널은 어떻게 만들었나", 기존 글 형식):
  - 한 줄 요약: 로컬 서버 + 녹화본, 호스팅을 하지 않은 이유(사용자 결정: 비용·운영). 녹화본은 서버가 보낸 메시지를 그대로 담는다.
  - 메시지 형식과 프레임 형식 하나
  - 시계와 명령 적용 시점(k)
  - 상태 없는 이어받기(결정론 + 빨리 감기)와 그것이 성립하는 조건(같은 플랫폼, 장면마다 새 env, 순서 보장)
  - 역압(실행별 최신 프레임만, 응답·이벤트는 안 버림, 건너뛴 프레임 표시)
  - 끊긴 동안의 명령 정책(not_sent·lost)과 그 이유(오래된 정지 명령을 나중에 몰래 적용하지 않음)
  - 제한(4실행, 2세션, 90초, 50명령, 주소별 6회/분, Origin)
  - 측정값
  - 한계: 한 서버 메모리 안의 횟수 제한, 녹화본은 명령을 직접 보낼 수 없음, 맥·리눅스 물리 차이로 다른 플랫폼 간 이어받기는 성립하지 않음
- 결정 기록 0013: 무엇을, 왜, 대안(서버가 세션 상태를 들고 있는 방식, 프레임 큐 무제한, 호스팅 Vercel·Cloud Run), Global Constraints의 (a)(b)(c)
- README 실행 절에 `live scenes|record|serve`와 로컬 연결 주소, 구조 절에 서버를 넣는다.
- About 목차에 글을 추가한다(id `live-monitoring`).
- ko.ts `decisions`에 `0013 다중 실행 관제와 명령 채널(로컬 서버 + 녹화본)`을 추가한다.

- [ ] **Step 5: 전체 검증**

Run:
- `cd sim && uv run pytest -q -p no:warnings && uv run python -m avp nrt`
- `uv run python -m avp publish --data ../data --out ../web/public/data --real test && uv run python -m avp release-check --repo ..`
- `cd ../web && pnpm vitest run && pnpm build && pnpm budget && pnpm exec playwright test`

Expected: 모두 PASS이고 release-check 문제 0이다. 성적표가 바뀌지 않았으므로 og 대조도 그대로 통과해야 한다.

- [ ] **Step 6: 커밋**

```bash
git add sim/avp/live/scenes.json README.md web/src docs/decisions/0013-live-monitoring.md docs/measurements/2026-12-03-live-monitoring.md
git commit -m "docs: 다중 실행 관제·명령 채널 설명 글, 결정 기록 0013, 측정 기록, 실제 장면 선정"
```

배포는 사용자가 요청할 때만 한다(`web/`에서 `vercel build --prod` → `vercel deploy --prebuilt --prod`). 공개 묶음에 녹화본이 들어가 있어야 한다.
