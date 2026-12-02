"""분석 세션 루프: Messages API를 직접 부르는 수동 루프 (결정 기록 0011).

- 모델 claude-opus-5-5, effort high, adaptive thinking. 안전 분류기 거절 시 서버가 대체 모델로 이어 쓴다(fallbacks).
- 강제 도구 호출은 이 모델에서 400이라 tool_choice는 기본(auto), 도구는 strict.
- 메시지는 덧붙이기만 한다(이전 생각 블록 유지, 프롬프트 캐시 접두어 유지). 한도에 가까우면 대화 중간 시스템 메시지로
  마무리를 지시하고, 한도를 넘은 호출은 실행하지 않고 오류 결과로 돌려준다.
- 모든 도구 호출을 기록한다(사이트에 공개할 호출 기록). 키는 클라이언트 안에만 있고 여기서는 다루지 않는다.
"""
from __future__ import annotations

import json
from dataclasses import dataclass

import anthropic

from avp.agent.groups import Group
from avp.agent.prompt import NUDGE, SYSTEM
from avp.agent.report import REPORT_SCHEMA
from avp.agent.tools import ToolBox, ToolError

MODEL = "claude-opus-5-5"
BETAS = ["server-side-fallback-2026-07-01"]
# 백만 토큰당 달러: (입력, 출력, 캐시 쓰기 5분, 캐시 읽기). 2026-12-02 claude-api 스킬 가격표.
PRICES: dict[str, tuple[float, float, float, float]] = {MODEL: (4.0, 20.0, 5.0, 0.20)}
UNKNOWN_PRICE = (10.0, 50.0, 12.5, 1.0)  # 대체 모델로 이어 쓴 경우: 보수적으로 높게


@dataclass(frozen=True)
class Limits:
    max_tool_calls: int = 16
    max_turns: int = 24
    session_usd: float = 1.5
    max_tokens: int = 16000
    effort: str = "high"


def estimate_usd(usage: dict, model: str) -> float:
    p = PRICES.get(model, UNKNOWN_PRICE)
    return (usage["input_tokens"] * p[0] + usage["output_tokens"] * p[1] + usage["cache_write"] * p[2]
            + usage["cache_read"] * p[3]) / 1_000_000


def _usage(u) -> dict:
    g = lambda k: int(getattr(u, k, 0) or 0)  # noqa: E731
    return {"input_tokens": g("input_tokens"), "output_tokens": g("output_tokens"),
            "cache_write": g("cache_creation_input_tokens"), "cache_read": g("cache_read_input_tokens")}


def _turn_usage(u, model: str) -> tuple[dict, float]:
    """한 응답의 토큰과 추정 비용. 대체 모델로 넘어간 응답은 최상위 usage가 마지막 시도만 담으므로
    usage.iterations(시도별, 모델 포함)를 합친다 — 시도마다 그 모델의 가격으로."""
    its = list(getattr(u, "iterations", None) or [])
    if not its:
        t = _usage(u)
        return t, estimate_usd(t, model)
    total = {"input_tokens": 0, "output_tokens": 0, "cache_write": 0, "cache_read": 0}
    cost = 0.0
    for it in its:
        t = _usage(it)
        cost += estimate_usd(t, getattr(it, "model", None) or model)
        for k in total:
            total[k] += t[k]
    return total, cost


def _request(messages: list, toolbox: ToolBox, limits: Limits) -> dict:
    return {
        "model": MODEL,
        "max_tokens": limits.max_tokens,
        "system": [{"type": "text", "text": SYSTEM, "cache_control": {"type": "ephemeral"}}],
        "tools": toolbox.specs(),
        "messages": messages,
        "cache_control": {"type": "ephemeral"},
        "thinking": {"type": "adaptive"},
        "output_config": {"effort": limits.effort, "format": {"type": "json_schema", "schema": REPORT_SCHEMA}},
        "betas": BETAS,
        "fallbacks": "default",
    }


def _dump(obj: dict) -> str:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def run_session(client, toolbox: ToolBox, group: Group, *, task_text: str, limits: Limits = Limits()) -> dict:
    messages: list = [{"role": "user", "content": task_text}]
    trace: list[dict] = []
    turns: list[dict] = []
    usage = {"input_tokens": 0, "output_tokens": 0, "cache_write": 0, "cache_read": 0}
    spent = 0.0
    model, report, nudged = MODEL, None, False
    status, stop = "중단", "턴 한도"
    for _ in range(limits.max_turns):
        try:
            resp = client.beta.messages.create(**_request(messages, toolbox, limits))
        except anthropic.AuthenticationError:
            raise  # 키 문제는 실행 전체를 멈춘다
        except (anthropic.APIStatusError, anthropic.APIConnectionError) as e:
            stop = f"API 오류: {type(e).__name__}"
            break
        model = getattr(resp, "model", None) or model
        u, turn_cost = _turn_usage(resp.usage, model)
        spent += turn_cost
        for k in usage:
            usage[k] += u[k]
        uses = [b for b in resp.content if b.type == "tool_use"]
        turns.append({"stop_reason": resp.stop_reason, "tool_calls": len(uses), "usage": u})
        messages.append({"role": "assistant", "content": resp.content})
        if resp.stop_reason == "end_turn":
            text = "".join(b.text for b in resp.content if b.type == "text")
            try:
                report = json.loads(text)
                status, stop = "완료", "보고서 완성"
            except json.JSONDecodeError:
                stop = "보고서 형식 오류"
            break
        if resp.stop_reason == "refusal":
            stop = "거절"
            break
        if resp.stop_reason == "max_tokens":
            stop = "출력 한도"
            break
        if resp.stop_reason not in ("tool_use", "pause_turn"):
            stop = f"알 수 없는 멈춤: {resp.stop_reason}"
            break
        if uses:
            messages.append({"role": "user", "content": [_run_tool(toolbox, b, trace, limits) for b in uses]})
        cost = spent
        if cost >= limits.session_usd:
            stop = "비용 상한"
            break
        calls = sum(not c["refused"] for c in trace)
        if uses and not nudged and (calls >= limits.max_tool_calls or cost >= 0.8 * limits.session_usd):
            messages.append({"role": "system", "content": NUDGE})
            nudged = True
    usage["cost_usd_est"] = round(spent, 4)
    return {"status": status, "stop": stop, "report": report, "trace": trace, "turns": turns, "usage": usage,
            "model": model}


def _run_tool(toolbox: ToolBox, block, trace: list[dict], limits: Limits) -> dict:
    cid = f"c{len(trace) + 1}"
    args = block.input if isinstance(block.input, dict) else {}
    entry = {"id": cid, "tool": block.name, "purpose": str(args.get("purpose", "")),
             "input": {k: v for k, v in args.items() if k != "purpose"}, "output": None, "is_error": False,
             "refused": False}
    if sum(not c["refused"] for c in trace) >= limits.max_tool_calls:
        entry["refused"] = True  # 실행하지 않음 — 사이트의 "도구 호출 N회"에서 따로 센다
        out, err = {"call_id": cid, "error": f"도구 호출 한도({limits.max_tool_calls}회)에 도달 — 지금까지의 근거로 "
                                            "보고서를 쓰세요"}, True
    else:
        try:
            out, err = toolbox.call(block.name, args, cid), False
        except ToolError as e:
            out, err = {"call_id": cid, "error": str(e)}, True
        except Exception as e:  # 도구 버그 하나로 유료 세션 전체를 버리지 않는다 — 오류로 기록해 드러낸다
            # 예외 문장은 싣지 않는다: 로컬 경로(계정 이름)가 들어갈 수 있고 호출 기록은 공개 대상이다
            out, err = {"call_id": cid, "error": f"도구 내부 오류: {type(e).__name__}"}, True
    entry.update(output=out, is_error=err)
    trace.append(entry)
    result = {"type": "tool_result", "tool_use_id": block.id, "content": _dump(out)}
    if err:
        result["is_error"] = True
    return result

