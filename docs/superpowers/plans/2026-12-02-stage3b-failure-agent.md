# 3B단계: 실패 분석 AI 에이전트 — 구현 계획

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 개발용 실패 장면을 운전자 × 장면 종류 × 실패 유형으로 묶는다. 묶음마다 Claude가 도구로 결과 파일을 조회해 근거를 모으고, 주장마다 근거가 붙은 실패 원인 초안을 쓴다. 본인이 검증한 초안만 사이트 실패 분석 화면에 도구 호출 기록과 함께 싣는다.

**Architecture:**
- **에이전트(`sim/avp/agent/`):** Messages API를 직접 부르는 수동 루프다.
  - 도구 6개는 결과 파일(`data/runs`)을 읽는 순수 함수다. 위치는 내 차 기준(앞 m, 왼쪽 m)으로 돌려준다.
  - 최종 답은 구조화 출력(JSON 스키마)으로 받는다.
  - 주장의 근거는 (호출 번호, 그 호출 결과 안의 위치 = JSON Pointer)다. **값은 모델이 아니라 코드가 호출 기록에서 꺼내 붙인다.** 가리킨 곳이 없으면 그 근거는 무효다.
- **비용 통제:**
  - 묶음 하나: 도구 호출 16회, 턴 24회, 추정 비용 $1.5 상한
  - 실행 전체: 추정 비용 $6 상한(옵션으로 바꿈)
  - 시스템 프롬프트와 대화는 프롬프트 캐시를 쓴다. 이미 분석한 묶음은 다시 돌리지 않는다.
- **사람 검증:** 초안마다 검토용 마크다운을 만든다. 본인이 `검증: 예`로 바꾸고 `analysis accept`를 돌린 것만 공개 묶음(`analysis.json`)에 들어간다.
- **사이트:** 실패 분석 화면에 다음을 싣는다. 방문자는 LLM을 부르지 않는다.
  - "AI 초안 → 본인 검증" 표시
  - 주장별 근거(장면·시각·값, 재생 화면을 그 시각에서 여는 링크)
  - 도구 호출 기록 펼치기

**Tech Stack:** Python 3.11, `anthropic==2.16.0`(공식 SDK, 2026-12-02 최신), 기존 CLI·publish·release-check. 웹은 기존 React·vitest·Playwright.

**Spec:** `docs/superpowers/specs/2026-12-01-av-portfolio-design.md`
- 5.3 실패 분석 AI 에이전트: 도구, 근거 연결, 사람 검증, 실행 위치, 모델
- 검증 항목: "초안의 모든 주장에 근거 링크가 있는지 자동 점검"
- 4.1 서버 없음, 비용 원칙("사용자가 평가를 돌릴 때만 호출"), 개발용/시험용 분리("실패 분석·에이전트 실행은 개발용 세트에서만")
- 금지 항목: "AI 에이전트가 쓴 실패 분석을 사람이 검증하지 않고 사실처럼 게시하는 것"

**API 결정** (claude-api 스킬 문서로 확인, 2026-12-02):
- 모델은 `claude-opus-5-5`로, effort `high`, `thinking={"type": "adaptive"}`를 쓴다. 비스트리밍이고 `max_tokens=16000`이다.
- 호출은 `client.beta.messages.create(..., betas=["server-side-fallback-2026-07-01"], fallbacks="default")`다. 안전 분류기가 거절하면 서버가 대체 모델로 이어 쓴다.
- 이 모델은 강제 도구 호출(`tool_choice` any/tool)을 400으로 거절한다. 그래서 `auto`만 쓰고, 도구에는 `strict: true`를 건다.
- 프롬프트 캐시: 요청 상단에 `cache_control={"type": "ephemeral"}`(자동)을 두고, 시스템 블록에도 캐시를 건다. 메시지는 덧붙이기만 한다(이전 생각 블록 유지, 캐시 접두어 유지).
- 한도에 다다르면 대화 중간 시스템 메시지(`{"role": "system", ...}`)로 마무리를 지시한다.
- **Managed Agents와 tool runner를 쓰지 않는 이유:**
  - 도구가 로컬 결과 파일을 읽는다.
  - CI에서 키 없이 가짜 클라이언트로 루프 전체를 시험해야 한다.
  - 호출 수·비용 상한과, 사이트에 공개할 호출 기록을 루프가 직접 쥐어야 한다.
  - 대안은 결정 기록 0011에 남긴다.

## Global Constraints

- 분석은 **개발용 분할만** 한다. 도구는 시험용 장면 요청을 오류로 돌려준다(그 장면의 값은 결과에 넣지 않음).
- **키:**
  - 환경 변수 `ANTHROPIC_API_KEY`가 있으면 그것을 쓰고, 없으면 저장소 루트 `claudekey` 파일(git 제외, 권한 600)을 읽는다.
  - 키 값은 화면·로그·파일·호출 기록 어디에도 쓰지 않는다.
- 방문자는 LLM을 부르지 않는다. 사이트는 정적이다.
- **사람이 검증한 분석만 공개한다.** 검증 전 초안은 `data/analysis/`에만 있다(git 제외).
- **근거 없는 주장은 공개하지 않는다.** 근거 없는 주장 = 확인된 근거가 0개인 주장이다.
- 실제 장면(nuScenes) 도구 결과는 내 차 기준 상대값만 담는다(절대 좌표·지도 없음). 개발용 실제 장면 재생을 공개하지 않는다는 결정(2026-12-02)과 맞춘다. 공개할 때는 nuScenes 출처를 표기한다.
- **실제 API 호출은 이 계획이 밝힌 상한 안에서만 한다:**
  - 시험 1묶음: 상한 $1.5
  - v2 전체 묶음: 실행 상한 $6
- 코드 식별자는 영어, 주석·문서·화면·커밋은 한국어로 쓴다.
- 커밋 끝에 `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`을 붙인다.
- 작업 브랜치는 `stage3b-agent`(main에서)다.

## Review Focus

1. **모델이 오류였던 호출, 없는 호출 번호, 없는 위치를 근거로 대는 경우** → 그 근거는 무효다. 근거가 모두 무효인 주장은 "근거 없음"이 되어 검토 파일에 경고로 뜨고 공개되지 않는다. (Task 2: `test_error_call_cannot_be_evidence`, `test_unknown_call_or_bad_pointer_is_unsupported`)
2. **도구 입력이 범위를 벗어난 경우**(음수 시각, 끝보다 뒤, 시작 > 끝, 아주 작은 간격) → 잘라서 처리한다. 행은 60개를 넘지 않고, 잘랐다는 표시가 붙는다. 예외로 루프가 죽지 않는다. (Task 1: `test_timeseries_clips_range_and_caps_rows`)
3. **모델이 시험용 장면을 요청하는 경우** → 오류 결과("시험용 장면은 분석에 쓰지 않습니다")만 돌려준다. 그 장면의 값은 호출 기록에 남지 않는다. (Task 1: `test_test_split_scene_is_refused`)
4. **키 유출** → 가짜 키로 끝까지 돌린 뒤, 쓴 파일과 화면 출력 어디에도 키가 없다. 공개 전 검사도 공개 묶음과 git 추적 파일에서 키 모양 문자열을 찾는다. (Task 4: `test_analyze_writes_files_and_never_the_key`, Task 5: `test_release_flags_api_key`)
5. **검토 파일을 잘못 고친 경우**(검증 줄 삭제, 주장 순서 바꿈·삭제, CRLF) → `analysis accept`가 무엇이 잘못됐는지 말하고 그 묶음을 공개 상태로 바꾸지 않는다. 일부만 반영하지 않는다. (Task 4: `test_review_malformed_is_rejected`)

---

## File Structure

```
sim/avp/agent/__init__.py
sim/avp/agent/tools.py       # ToolBox: 도구 6개(스키마·실행), 개발용만, 내 차 기준 좌표, 출력 상한
sim/avp/agent/groups.py      # 개발용 실패 묶음(운전자 × 장면 종류 × 유형)
sim/avp/agent/report.py      # 보고서 JSON 스키마, 근거(JSON Pointer) 확인, 본문 숫자 대조
sim/avp/agent/prompt.py      # 시스템 프롬프트, 과제 문장, 마무리 지시
sim/avp/agent/loop.py        # 수동 루프: 요청·도구 실행·상한·호출 기록·비용 추정
sim/avp/agent/review.py      # 검토용 마크다운 만들기·반영(검증·채택·본인 수정)
sim/avp/agent/analyze.py     # 키 읽기, 묶음 여러 개 실행(예산), 파일 쓰기
sim/avp/__main__.py          # analyze, analysis list|accept
sim/avp/publish.py, release.py, fixtures.py
sim/tests/test_agent_tools.py, test_agent_report.py, test_agent_loop.py, test_agent_cli.py (+ test_publish/test_release 추가)
web/src/data/types.ts, load.ts, labels.ts, analysis.ts(+test)
web/src/pages/AgentAnalyses.tsx, Failures.tsx, SceneView.tsx, About.tsx
web/src/player/usePlayback.ts(+test), Player.tsx
web/src/content/ko/failure-agent.md, web/src/index.css, web/e2e/site.spec.ts
docs/decisions/0011-failure-agent.md, README.md, web/src/content/ko/limitations.md, ai-disclosure.md
```

---

### Task 1: 도구 상자 — 결과 파일 조회 도구 6개와 실패 묶음

**Files:**
- Create: `sim/avp/agent/__init__.py`, `sim/avp/agent/tools.py`, `sim/avp/agent/groups.py`
- Test: `sim/tests/test_agent_tools.py`

**Interfaces:**
- Produces:
  - `Group` (frozen dataclass): `id: str`, `driver: str`, `driver_version: str`, `suite: Literal["pg", "real"]`, `kind: str`, `scene_ids: tuple[str, ...]`.
    - `id = f"{driver}-{suite}-{sha1(kind)[:6]}"`
  - `list_groups(data_dir: Path, drivers=("v1", "v2"), suites=("pg", "real"), min_scenes=3) -> list[Group]`.
    - 개발용·실패만 담고, `MAP_BLOCKED`는 뺀다.
    - 장면 수 내림차순, 같으면 id 순이다.
  - `ToolError(Exception)`.
  - `ToolBox(data_dir: Path)`:
    - `.specs() -> list[dict]`: 아래 순서 고정, `strict: True`, `additionalProperties: False`, 모든 도구에 필수 `purpose`(문자열: "이 호출로 확인하려는 것 한 문장").
    - `.call(name: str, args: dict, call_id: str) -> dict`: 결과 맨 위에 `call_id`가 있다. 잘못된 입력·시험용·없는 장면이면 `ToolError`.
  - 상수: `MAX_ROWS = 60`, `MAX_OBJECTS = 8`, `MAX_SCENES = 30`, `CORRIDOR_M = 2.0`(앞·뒤 차로 판정 폭의 반).
    - `EGO_SIZE`는 MetaDrive `DefaultVehicle`의 길이·폭이다. 설치된 metadrive 원본에서 값을 읽어 적고, metadrive 표시 테스트로 같은지 확인한다.
- **도구**(입력 → 결과의 주요 키). 모든 결과에 `scene_id`·`driver`가 있고, 시각이 있는 값은 행마다 `t`가 있다. 위치는 모두 내 차 기준이다: `ahead_m` = 앞(+), `left_m` = 왼쪽(+), 가속은 속도 차분(m/s²), `throttle`은 음수가 제동이다.
  1. `list_failures(driver, suite, kind)` → `n_dev_scenes`, `n_failures`, `by_block`(합성만), `by_density`, `scenes[≤30]`, `truncated`.
     - `scenes` 항목: `scene_id`, `density`, `block`, `end_t`, `route_completion`, `avg_speed_kmh`.
     - `kind == ""`이면 모든 유형의 개수만 준다.
  2. `scene_summary(driver, scene_id)` → `outcome`, `failure`, `metrics`(소수 3자리), `duration_s`, `end{t, speed, accel}`, `hardest_brake{t, accel}`, `min_gap{t, gap_m, kind}`, (실제 장면) `location`.
  3. `timeseries(driver, scene_id, t_from, t_to, step)` → `rows[≤60]`, `truncated`.
     - 행: `{t, speed, accel, steer, throttle, has_plan, front, rear}`.
     - `front`·`rear`: `|left_m| ≤ 2.0`인 물체 중 외곽 간격이 가장 작은 것의 `{gap_m, rel_speed, kind}` 또는 null.
  4. `surroundings(driver, scene_id, t)` → `t`, `ego{speed, accel, steer, throttle}`, `objects[≤8]`(외곽 간격순).
     - 물체 항목: `{id, kind, ahead_m, left_m, gap_m, speed, heading_diff_deg, closing_mps}`.
  5. `plan_at(driver, scene_id, t)` → `t`, `has_plan`, `points[[ahead_m, left_m] ≤20]`, `length_m`, `end_left_m`.
  6. `compare_drivers(scene_id)` → `results{driver: {outcome, failure_kind, route_completion, duration_s}}`(그 장면을 돌린 운전자 전부).

- [ ] **Step 1: 실패하는 테스트 작성** (`sim/tests/test_agent_tools.py`)
  - 결과 파일은 `avp.fixtures._episode` + `episode_to_json`으로 tmp에 만든다. 좌표가 필요한 테스트는 `Frame`·`Ego`·`Agent`를 직접 만든다.
  - `test_specs_are_strict_and_ordered`: 이름 순서가 `["list_failures", "scene_summary", "timeseries", "surroundings", "plan_at", "compare_drivers"]`이다. 각 spec이 `strict is True`, `input_schema["additionalProperties"] is False`이고, `"purpose" in input_schema["required"]`이다.
  - `test_list_groups_dev_only_and_excludes_map_defect`: 다음 조건에서 `list_groups`가 v2·pg·"앞차 추돌" 묶음 하나만 돌려준다.
    - v2 개발용 "앞차 추돌" 3장면
    - v2 개발용 지도 결함 3장면
    - v2 시험용 "앞차 추돌" 3장면
  - `test_test_split_scene_is_refused`: 시험용 장면의 `scene_summary`가 `pytest.raises(ToolError, match="시험용")`이다.
  - `test_timeseries_clips_range_and_caps_rows`: 100프레임 장면에 `t_from=-5, t_to=1e6, step=0.01`을 넣는다.
    - `len(rows) <= 60`, `rows[0]["t"] >= 0`, `rows[-1]["t"] <= 9.9`, `truncated is True`
    - `t_from > t_to`면 두 값을 바꿔 처리한다.
  - `test_surroundings_in_ego_frame`: 내 차는 (0, 0)에서 heading π/2, 상대 차는 (0, 10), (−3, 0)에 있다.
    - 앞 차: `ahead_m ≈ 10`, `left_m ≈ 0`
    - 둘째 차: `ahead_m ≈ 0`, `left_m ≈ 3`
  - `test_accel_from_speed`: 속도가 프레임마다(0.1초) 1 m/s씩 줄면 `accel == -10.0`이다.
  - `@pytest.mark.metadrive test_ego_size_matches_metadrive`
- [ ] **Step 2: 실행해 실패 확인** — Run: `cd sim && uv run pytest tests/test_agent_tools.py -q` / Expected: `ModuleNotFoundError: avp.agent`
- [ ] **Step 3: `tools.py`·`groups.py` 구현**
  - 결과 파일은 장면별로 한 번 읽어 캐시한다(dict).
  - 시각 → 프레임 번호는 `round(t / dt)`를 [0, n−1]로 자른다.
  - 외곽 간격은 `avp.failure.box_gap`을 쓴다.
- [ ] **Step 4: 통과 확인** — Run: 같은 명령 / Expected: 전부 PASS(metadrive 표시 포함)
- [ ] **Step 5: 커밋** — `feat(agent): 결과 파일 조회 도구 6개와 개발용 실패 묶음`

### Task 2: 보고서 스키마와 근거 확인

**Files:** Create `sim/avp/agent/report.py` / Test `sim/tests/test_agent_report.py`

**Interfaces:**
- Consumes: Task 1의 도구 결과 형태(`call_id`, `scene_id`, `driver`, 행의 `t`).
- Produces:
  - `REPORT_SCHEMA`: `{summary: str, claims: [{kind: "관찰"|"원인 가설"|"개선 제안", text: str, confidence: "높음"|"중간"|"낮음", evidence: [{call_id: str, pointer: str, note: str}]}], unknowns: [str]}`. 모든 객체는 `additionalProperties: False`, 모든 키는 required다.
  - `resolve_pointer(doc: dict, pointer: str) -> tuple[object, dict]`: RFC 6901 형식이다(`~1` = `/`, `~0` = `~`). 문맥 `{scene_id, t, driver}`는 경로의 조상들에서 가장 가까운 값을 쓴다. 경로가 없으면 `KeyError`다.
  - `check_report(report: dict, trace: list[dict]) -> dict`: 보고서 사본을 돌려준다.
    - 근거마다 `{call_id, pointer, note, ok, value, scene_id, t, driver, tool, error}`
    - 주장마다 `supported`(ok 근거 ≥ 1), `number_warnings: [str]`
    - 맨 위 `check: {claims, unsupported, number_warnings}`
  - 값 표기: 수·문자·참거짓은 그대로 쓴다. 객체·배열은 짧은 JSON(200자에서 자름)이다.
  - 본문 숫자 대조: 장면 ID와 버전 표기(`v2` 등)를 지운 뒤 본문의 수를 하나씩 본다. ok 근거 값 중 `|a − b| ≤ max(0.051, 0.01·|b|)`인 것이 없으면 경고한다: `"본문 숫자 X가 근거 값에 없음"`. 경고일 뿐 주장을 지우지는 않는다(검토자가 본다).

- [ ] **Step 1: 실패하는 테스트**
  - `test_valid_evidence_resolves_value_and_context`
    - 호출 기록: `c1` = `{"call_id": "c1", "scene_id": "dev-mid-00001", "driver": "v2", "rows": [{"t": 1.2, "accel": -6.1}]}`
    - 근거 `/rows/0/accel` → `ok`, `value == -6.1`, `scene_id == "dev-mid-00001"`, `t == 1.2`, `tool == "timeseries"`
  - `test_unknown_call_or_bad_pointer_is_unsupported`: `c9`, `/rows/5/accel` 모두 `ok is False`, `supported is False`, `check["unsupported"] == 1`
  - `test_error_call_cannot_be_evidence`: 호출 기록 항목이 `is_error: True`면 무효(`error`에 "오류였던 호출")
  - `test_number_warning_only_for_unbacked_numbers`: 본문 "급제동 -6.1 m/s², 폭 2.3 m"(장면 dev-mid-00001) → 경고는 `["본문 숫자 2.3이 근거 값에 없음"]` 하나
  - `test_pointer_escapes`: 키 `"a/b"`는 `/a~1b`로 찾는다.
- [ ] **Step 2: 실패 확인** — Run: `cd sim && uv run pytest tests/test_agent_report.py -q` / Expected: ImportError
- [ ] **Step 3: `report.py` 구현**
- [ ] **Step 4: 통과 확인** — Expected: 5 passed
- [ ] **Step 5: 커밋** — `feat(agent): 보고서 스키마와 근거 확인(값은 호출 기록에서 꺼냄)`

### Task 3: 분석 세션 루프

**Files:** Create `sim/avp/agent/prompt.py`, `sim/avp/agent/loop.py` / Test `sim/tests/test_agent_loop.py`

**Interfaces:**
- Consumes: `ToolBox.specs()`·`.call()`·`ToolError`(Task 1), `REPORT_SCHEMA`·`check_report`(Task 2), `Group`(Task 1).
- Produces:
  - `MODEL = "claude-opus-5-5"`, `BETAS = ["server-side-fallback-2026-07-01"]`
  - `PRICES: dict[str, tuple[float, float, float, float]]`: 백만 토큰당 (입력, 출력, 캐시 쓰기, 캐시 읽기) 달러.
    - `claude-opus-5-5`: (4.0, 20.0, 5.0, 0.20)
    - 모르는 모델(대체 모델로 이어 쓴 경우): 보수적으로 (10.0, 50.0, 12.5, 1.0)
  - `estimate_usd(usage: dict, model: str) -> float`
  - `Limits(max_tool_calls=16, max_turns=24, session_usd=1.5, max_tokens=16000, effort="high")`
  - `run_session(client, toolbox, group, *, task_text: str, limits=Limits()) -> dict`이 돌려주는 것:
    - `status`: "완료" | "중단"
    - `stop`: "보고서 완성" | "거절" | "출력 한도" | "턴 한도" | "비용 상한" | "보고서 형식 오류" | "API 오류: <종류>"
    - `report`: dict | None — 확인 전 원본
    - `trace`: `[{id, tool, purpose, input, output, is_error}]` — `input`에는 `purpose`를 뺀다
    - `turns`: `[{stop_reason, tool_calls, usage}]`
    - `usage`: `{input_tokens, output_tokens, cache_write, cache_read, cost_usd_est}`
    - `model`: `response.model`의 마지막 값
  - `prompt.py`: `SYSTEM`(고정 문자열), `NUDGE`, `task_message(group, n_dev_scenes, driver_doc) -> str`
    - `SYSTEM`에 담을 내용:
      - 역할
      - 데이터 의미(10Hz, 내 차 기준 축, 가속 = 속도 차분, throttle 음수 = 제동)
      - 실패 유형 뜻
      - 실제 장면의 기록 재생 차량은 반응하지 않는다는 점
      - MetaDrive는 실선에 닿으면 장면을 끝낸다는 점
      - 근거 규칙: `call_id` + 그 결과 안의 JSON Pointer, 본 값만 인용, 근거 없으면 `unknowns`로
      - 주장 종류(관찰·원인 가설·개선 제안)
      - 분량(요약 2~4문장, 주장 3~7개), 한국어
    - `task_message`에 담을 내용: 묶음(운전자·버전·종류·유형·장면 수), 도구 호출 한도, 운전자 설명 글(`web/src/content/ko/v1-lane-keeping.md`·`v2-frenet.md`)
- 루프 규칙:
  - 요청 인자: `model`, `max_tokens`, `system=[{"type": "text", "text": SYSTEM, "cache_control": {"type": "ephemeral"}}]`, `tools=specs`, `messages`, `cache_control={"type": "ephemeral"}`, `thinking={"type": "adaptive"}`, `output_config={"effort": ..., "format": {"type": "json_schema", "schema": REPORT_SCHEMA}}`, `betas=BETAS`, `fallbacks="default"`
  - 응답의 `content`를 그대로 assistant로 덧붙인다.
  - 한 응답의 도구 호출은 모두 실행해 결과를 **한 user 메시지**로 보낸다.
    - `tool_result.content`는 `json.dumps(output, ensure_ascii=False, separators=(",", ":"))`다.
    - `ToolError`면 `is_error: True`와 오류 문장을 보낸다.
    - 한도를 넘은 호출은 실행하지 않고 `is_error` "도구 호출 한도(16회)에 도달 — 지금까지의 근거로 보고서를 쓰세요"를 보낸다.
  - 호출 수 ≥ 한도이거나 추정 비용 ≥ 0.8 × `session_usd`가 되면, 도구 결과 뒤에 `{"role": "system", "content": NUDGE}`를 한 번만 덧붙인다.
  - `stop_reason`별 처리:
    - `end_turn`: 텍스트를 `json.loads`한다. 실패하면 "보고서 형식 오류"다.
    - `pause_turn`: 덧붙이고 계속한다.
    - `refusal`: "거절"
    - `max_tokens`: "출력 한도"
  - 턴이 끝날 때마다 비용을 확인한다. `session_usd`를 넘으면 "비용 상한"이다.
  - `anthropic.APIStatusError`·`APIConnectionError`는 "API 오류: <클래스 이름>"으로 끝낸다. 인증 오류는 다시 던진다(실행 전체 중단).

- [ ] **Step 1: 실패하는 테스트**
  - `FakeClient`는 `beta.messages.create(**kw)`를 기록하고, 정해 둔 `SimpleNamespace` 응답을 차례로 준다.
    - 블록: `type`, `id`, `name`, `input`, `text`
    - 응답: `stop_reason`, `model`, `usage`
  - `test_session_runs_tools_and_returns_report`
    - 대본: `list_failures` → `timeseries` → `c2` 근거를 쓴 JSON 보고서
    - `status == "완료"`, 호출 기록 id `["c1", "c2"]`
    - 첫 요청 인자: `model == "claude-opus-5-5"`, `fallbacks == "default"`, `output_config["effort"] == "high"`, `output_config["format"]["schema"] is REPORT_SCHEMA`, `all(t["strict"] for t in tools)`
  - `test_tool_call_cap_refuses_and_nudges`: `max_tool_calls=1`인데 한 응답에 도구 호출 2개 → 둘째가 `is_error`이고 "한도"를 포함한다. 시스템 메시지는 정확히 1개다.
  - `test_parallel_results_in_one_user_message`
  - `test_messages_are_append_only`: n번째 요청의 messages가 (n−1)번째 요청 messages로 시작한다.
  - `test_refusal_and_max_tokens_stop`(두 경우), `test_bad_json_final_is_reported`
  - `test_cost_estimate_and_session_cap`
    - `estimate_usd({"input_tokens": 1_000_000, "output_tokens": 0, "cache_write": 0, "cache_read": 0}, MODEL) == 4.0`
    - `session_usd=0.0001`이면 첫 턴 뒤 `stop == "비용 상한"`
- [ ] **Step 2: 실패 확인** — Run: `cd sim && uv run pytest tests/test_agent_loop.py -q` / Expected: ImportError
- [ ] **Step 3: `prompt.py`·`loop.py` 구현**
- [ ] **Step 4: 통과 확인** — Expected: 전부 PASS
- [ ] **Step 5: 커밋** — `feat(agent): 분석 세션 루프(상한·호출 기록·비용 추정·대체 모델)`

### Task 4: 명령 — analyze, analysis list·accept, 키 읽기, 검토 파일

**Files:**
- Create: `sim/avp/agent/analyze.py`, `sim/avp/agent/review.py`
- Modify: `sim/avp/__main__.py`, `sim/pyproject.toml`(+`anthropic==2.16.0`), `sim/uv.lock`, `.gitignore`(claudekey·.env — 이미 작업 트리에 있음)
- Test: `sim/tests/test_agent_cli.py`

**Interfaces:**
- Consumes: Task 1~3 전부.
- Produces:
  - `load_api_key(repo_root: Path) -> str`: env를 먼저 보고, 없으면 `claudekey`를 읽는다. 없으면 `SystemExit("Claude API 키가 없습니다: 저장소 루트 claudekey 파일 또는 ANTHROPIC_API_KEY")`다(키 값은 안 담음).
  - `analyze_groups(client, data_dir, repo_root, groups, *, limits, budget_usd, redo=False) -> list[Path]`
    - 묶음마다 다음을 쓴다:
      - `data/analysis/<id>.json`: `schema: "avp.analysis/1"`, 묶음 정보, `status`("초안" | "중단" | "검증됨"), `stop`, `model`, `effort`, `created_at`(UTC), `code_commit`, `report`(check 결과), `ai_report`(원본 보존), `trace`, `turns`, `usage`, `limits`, `review: {verified_at: null, edited: false}`
      - `data/analysis/<id>.review.md`
    - `redo`가 아니면 이미 있는 묶음은 건너뛴다.
    - `spent + limits.session_usd > budget_usd`이면 "예산 부족으로 건너뜀"을 출력한다.
    - 묶음마다 한 줄을 출력한다: `<id> <상태> 주장 <근거 있음>/<전체> 추정 $<x.xx>`
  - `review_markdown(analysis) -> str`
    - 맨 위: `<!-- id: <id> -->`, `검증: 아니오`
    - `## 요약`
    - `## 주장 N · <종류> · 확신 <확신>`: `채택: 예` 줄, 본문, `근거 (자동 확인):` 목록(✔/✘, 값·장면·시각·note), 숫자 경고
  - `apply_review(analysis, md, today) -> dict`
    - `검증: 예`면 `status = "검증됨"`, `review.verified_at = today`(KST 날짜)다.
    - 채택된 주장만 남긴다. 본문이 AI 원문과 다르면(공백 정규화 후) `edited: True`다. 요약도 같다.
    - 근거 없는 주장은 `채택: 예`여도 빼고 경고한다.
    - 형식이 틀리면 `ValueError`(무엇이 틀렸는지)를 낸다. 틀린 경우: id 불일치, 검증 줄 없음, 주장 번호 불일치·누락.
  - CLI
    - `python -m avp analyze [--data ../data] [--driver v1 v2] [--suite pg real] [--min-scenes 3] [--max-groups N] [--budget-usd 6] [--redo] [--dry-run]`
      - `--dry-run`: 키·네트워크 없이 묶음 목록과 최악 비용(묶음 수 × 1.5, 예산에서 자름)만 출력한다.
      - 기본 `--driver`는 `v2`다.
    - `python -m avp analysis list [--data]`: id·묶음·상태·주장·근거 없음·추정 비용을 표로 출력한다.
    - `python -m avp analysis accept [--data]`: `검증: 예`인 검토 파일을 모두 반영한다. 오류가 난 파일은 그대로 두고 이유를 출력하며, 종료 코드 1이다.

- [ ] **Step 1: 실패하는 테스트**
  - `test_load_api_key_env_then_file`
    - 가짜 키는 `"sk-ant-" + "x" * 40`처럼 이어 붙여 만든다. 키 모양 검사에 걸리지 않게 하려는 것이다.
    - 키가 없으면 `SystemExit` 메시지에 키가 없다.
  - `test_analyze_writes_files_and_never_the_key`: `analyze`를 `FakeClient`로 끝까지 돌린 뒤(클라이언트 생성 함수는 monkeypatch), 쓴 파일 전체와 `capsys` 출력에 가짜 키가 없다.
  - `test_budget_skips_groups`, `test_existing_analysis_is_skipped`, `test_dry_run_needs_no_key`
  - `test_review_roundtrip`
    - 검토 파일을 이렇게 고친다: `검증: 예`, 주장 1 본문 수정, 주장 2 `채택: 아니오`
    - 결과: `status == "검증됨"`, 주장 1개, `edited is True`, `verified_at` 있음
    - CRLF로 저장한 파일도 같다.
  - `test_review_malformed_is_rejected`: 검증 줄 삭제, 주장 3 삭제, id 바꿈 → 각각 `ValueError`. 파일은 `status == "초안"` 그대로다.
  - `test_unsupported_claim_cannot_be_adopted`
- [ ] **Step 2: 실패 확인** — Run: `cd sim && uv run pytest tests/test_agent_cli.py -q` / Expected: ImportError
- [ ] **Step 3: 구현.** `uv add anthropic==2.16.0`을 실행한다. 클라이언트는 `anthropic.Anthropic(api_key=load_api_key(repo_root))`로, `analyze` 명령 안에서만 만든다.
- [ ] **Step 4: 통과 확인** — Run: `cd sim && uv run pytest -q -p no:warnings` / Expected: 전부 PASS
- [ ] **Step 5: 커밋** — `feat(agent): analyze·analysis 명령, 키 읽기, 검토 파일(검증·채택·본인 수정)`

### Task 5: 공개 묶음 analysis.json과 공개 전 검사

**Files:**
- Modify: `sim/avp/publish.py`, `sim/avp/release.py`, `sim/avp/fixtures.py`
- Test: `sim/tests/test_publish.py`, `sim/tests/test_release.py`(추가)

**Interfaces:**
- Consumes: Task 4의 분석 파일 형식.
- Produces:
  - `build_site_data`가 `data/analysis/*.json` 중 `status == "검증됨"`이고 개발용인 것만 `analysis.json`에 싣는다.
    - 형식: `{schema: "avp.analysis-site/1", groups: [...]}`
    - 묶음 항목: `id`, `driver`, `driver_version`, `suite`, `kind`, `n_scenes`, `model`, `created_at`, `verified_at`, `summary`, `summary_edited`, `claims`(supported만), `unknowns`, `trace`, `usage`
    - `ai_report`는 싣지 않는다.
    - 검증된 묶음이 없으면 파일을 쓰지 않는다.
  - `release_problems`에 추가하는 검사:
    - (a) `analysis.json`에 검증 안 된 묶음이나 근거 없는 주장이 있으면 문제
    - (b) 공개 묶음의 `*.json`과 `git ls-files` 추적 파일에 `sk-ant-[A-Za-z0-9_-]{20,}`가 있으면 "API 키로 보이는 문자열"
  - 픽스처: `fixture-dev-mid-00001`(v2·충돌)의 검증된 분석 하나를 실제 `check_report`로 만들어 넣는다. 웹 테스트용이다.

- [ ] **Step 1: 실패하는 테스트**
  - `test_publish_includes_only_verified_analyses`: 초안 1, 검증됨 1 → `analysis.json`의 groups는 1개다. `ai_report`가 없고, 근거 없는 주장은 빠진다.
  - `test_release_flags_unverified_analysis`
  - `test_release_flags_api_key`: 공개 묶음 json에 가짜 키를 넣으면 문제로 잡는다.
  - `test_fixture_bundle_has_analysis`
- [ ] **Step 2: 실패 확인** → **Step 3: 구현** → **Step 4: 통과 확인** — Run: `cd sim && uv run pytest -q -p no:warnings` / Expected: 전부 PASS
- [ ] **Step 5: 커밋** — `feat(publish): 검증된 실패 분석만 analysis.json에, 공개 전 검사에 키·미검증 확인`

### Task 6: 웹 — 실패 분석 화면의 AI 분석, 재생 시각 링크, 설명 글

**Files:**
- Modify: `web/src/data/types.ts`, `load.ts`(`loadAnalysis`: 404 → null), `labels.ts`(`TOOL_LABEL`)
- Create: `web/src/data/analysis.ts`(+test), `web/src/pages/AgentAnalyses.tsx`, `web/src/content/ko/failure-agent.md`
- Modify: `web/src/pages/Failures.tsx`, `SceneView.tsx`, `About.tsx`, `web/src/player/usePlayback.ts`(+test), `Player.tsx`, `web/src/index.css`, `web/e2e/site.spec.ts`

**Interfaces:**
- Consumes: Task 5의 `analysis.json` 형식.
- Produces:
  - `evidenceLabel(e) -> string`: `"<scene_id> · <t>초 · <pointer 마지막 키> = <value>"`
  - `evidenceHref(e, sceneIds: Set<string>) -> string | null`: 공개 장면이면 `/scenes/<id>?driver=<d>&t=<t>`, 아니면 null(개발용 실제 장면은 재생 비공개)
  - `usePlayback(duration, initialT = 0)`: initialT는 [0, duration]으로 자른다.
  - SceneView는 `?t=`를 읽어 Player에 넘긴다.
- **화면** (실패 분석 페이지, 표 아래 "AI 실패 분석 (본인 검증)" 절 — 검증된 묶음이 없으면 절 자체를 숨김). 묶음마다 다음을 보여 준다:
  - 제목: `<운전자> · <합성/실제> · <유형> (<n>장면)`
  - 표시: "AI 초안 → 본인 검증 <날짜>", 모델 이름
  - 요약("본인 수정" 표시)
  - 주장 목록: 종류·확신 표시, 본문, 근거 칩(링크 또는 글자)
  - 확인 못 한 것
  - `<details>` "도구 호출 기록 N회 · 추정 비용 $x": 호출마다 도구 이름(TOOL_LABEL), 목적, 입력, 결과(JSON, `<pre>`, 접힘)
  - 실제 장면 묶음에는 `NuScenesSourceLine`을 붙인다.
- About: "실패 분석 에이전트" 절(`failure-agent.md`): 도구, 근거 확인, 상한·비용, 사람 검증, 하지 않는 것.

- [ ] **Step 1: 실패하는 테스트**
  - vitest: `usePlayback(5, 2.5)`가 2.5에서 시작하고, `usePlayback(5, 99)`는 5에서 시작한다.
  - vitest: `evidenceLabel`·`evidenceHref`(공개 장면 → 링크, 비공개 → null)
  - e2e `failures page shows verified AI analysis`:
    - `/failures`에 "AI 초안 → 본인 검증"과 주장 본문이 보인다.
    - 근거 링크를 누르면 `/scenes/fixture-dev-mid-00001?driver=v2&t=`로 간다.
    - "도구 호출 기록"을 펼치면 `c1`의 목적 문장이 보인다.
  - e2e `failures page without analysis.json`: `page.route`로 404를 만들면 절이 없고 페이지는 정상이다.
- [ ] **Step 2: 실패 확인** — Run: `cd web && pnpm vitest run && pnpm exec playwright test` / Expected: 새 테스트 FAIL
- [ ] **Step 3: 구현.** CSS는 기존 토큰을 쓰고, 모바일 390px에서 넘침이 없어야 한다.
- [ ] **Step 4: 통과 확인** — Run: `pnpm vitest run && pnpm build && pnpm exec playwright test` / Expected: 전부 PASS
- [ ] **Step 5: 커밋** — `feat(web): 실패 분석 화면에 본인 검증된 AI 분석·근거·도구 호출 기록, 재생 시각 링크`

### Task 7: 결정 기록·설명 글, 실제 실행, 배포

**Files:**
- Create: `docs/decisions/0011-failure-agent.md`
- Modify: `README.md`, `web/src/content/ko/limitations.md`, `web/src/content/ko/ai-disclosure.md`(실패 분석 초안은 Claude API, 검증·채택은 본인)

- [ ] **Step 1: 결정 기록 0011**
  - 무엇을 정했나: 모델·effort, 수동 루프, 도구 6개·내 차 기준 좌표, 근거 = 호출 번호 + 위치(값은 코드가 꺼냄), 상한·캐시·대체 모델, 사람 검증, 개발용만
  - 대안과 버린 이유: Managed Agents, SDK tool runner, 장면마다 따로 분석, 그림(MCAP) 입력
  - 비용: 추정 비용은 클라이언트 계산이다. 에이전트 판단의 정확도를 따로 재지 않았다(사용자 검증 결과와의 비교는 검증이 쌓인 뒤).
- [ ] **Step 2: 실제 시험 1묶음** — Run: `cd sim && uv run python -m avp analyze --driver v2 --max-groups 1`
  - Expected: `<id> 완료 주장 k/n 추정 $x`(x ≤ 1.5). 분석 JSON·검토 파일이 생긴다.
  - 이어서 다음을 확인한다:
    - 호출 기록과 근거 값이 결과 파일과 맞는지
    - 검토 파일 형식
    - 추정 비용
    - `data/analysis`·출력 어디에도 키가 없는지(`grep -rc "sk-ant-"` = 0)
- [ ] **Step 3: v2 전체 묶음** — Run: `uv run python -m avp analyze --driver v2 --budget-usd 6`
  - Expected: 남은 묶음을 예산 안에서 분석한다. 예산이 모자라면 건너뛴 묶음이 출력된다.
- [ ] **Step 4: 공개·검사·배포**
  - Run: `python -m avp publish --real test` → `release-check` → `pnpm build`·`playwright test` → Vercel 배포 → 운영 e2e
  - Expected: 검사가 통과한다. 검증된 분석이 아직 없으므로 사이트에는 About 설명만 바뀐다.
- [ ] **Step 5: 커밋** — `docs: 실패 분석 에이전트 결정 기록 0011, 설명 글, README`
- **넘김:** 본인이 `data/analysis/*.review.md`를 검토한다(`검증: 예`). 그다음 `analysis accept` → `publish` → 배포하면 사이트에 나온다.
