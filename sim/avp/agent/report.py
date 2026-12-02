"""보고서 스키마와 근거 확인 (결정 기록 0011).

모델은 근거를 (호출 번호, 그 호출 결과 안의 위치 = JSON Pointer, RFC 6901)로만 가리킨다.
값은 코드가 호출 기록에서 꺼내 붙인다 — 모델이 쓴 숫자를 믿지 않는다. 가리킨 곳이 없거나 오류였던 호출이면 무효.
확인된 근거가 하나도 없는 주장은 "근거 없음"(supported=False)이고 공개하지 않는다.
본문에 쓴 숫자가 근거 값에 없으면 경고만 한다(지우지 않음 — 검토자가 본다).
"""
from __future__ import annotations

import copy
import json
import re

from avp.agent.tools import DRIVERS

_STR = {"type": "string"}
REPORT_SCHEMA = {
    "type": "object",
    "properties": {
        "summary": {"type": "string", "description": "묶음 전체의 실패 원인 요약 2~4문장"},
        "claims": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "kind": {"type": "string", "enum": ["관찰", "원인 가설", "개선 제안"]},
                    "text": _STR,
                    "confidence": {"type": "string", "enum": ["높음", "중간", "낮음"]},
                    "evidence": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {"call_id": _STR, "pointer": _STR, "note": _STR},
                            "required": ["call_id", "pointer", "note"],
                            "additionalProperties": False,
                        },
                    },
                },
                "required": ["kind", "text", "confidence", "evidence"],
                "additionalProperties": False,
            },
        },
        "unknowns": {"type": "array", "items": _STR},
    },
    "required": ["summary", "claims", "unknowns"],
    "additionalProperties": False,
}

_CTX_KEYS = ("scene_id", "t", "driver")
# 숫자 대조 전에 지우는 것: 장면 ID, 버전 표기, 호출 번호
_STRIP = re.compile(r"[a-z]+(?:-[a-z]+)*-\d{5}|\bv\d+(?:\.\d+)*|\b\d+\.\d+\.\d+\b|\bc\d+\b")
_NUM = re.compile(r"-?[0-9]+(?:\.[0-9]+)?")


def resolve_pointer(doc, pointer: str) -> tuple[object, dict]:
    """JSON Pointer로 값을 찾는다. 문맥(scene_id·t·driver)은 경로 위 가장 가까운 조상의 값. 없으면 KeyError."""
    if pointer and not pointer.startswith("/"):
        raise KeyError(pointer)
    ctx = {k: None for k in _CTX_KEYS}
    node = doc
    tokens = pointer.split("/")[1:] if pointer else []
    for raw in [None, *tokens]:
        if raw is not None:
            tok = raw.replace("~1", "/").replace("~0", "~")
            if isinstance(node, dict) and tok in node:
                node = node[tok]
                if tok in DRIVERS:  # compare_drivers의 results/v1/… — 그 운전자의 값이다(최종 검토 I1)
                    ctx["driver"] = tok
            elif isinstance(node, list) and tok.isascii() and tok.isdigit() and int(tok) < len(node):
                node = node[int(tok)]
            else:
                raise KeyError(pointer)
        if isinstance(node, dict):
            for k in _CTX_KEYS:
                if k in node and not isinstance(node[k], (dict, list)):
                    ctx[k] = node[k]
    return node, ctx


def _show(value):
    if isinstance(value, (dict, list)):
        s = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
        return s if len(s) <= 200 else s[:199] + "…"
    return value


def _numbers(value) -> list[float]:
    if isinstance(value, bool) or value is None:
        return []
    if isinstance(value, (int, float)):
        return [float(value)]
    if isinstance(value, dict):
        return [n for v in value.values() for n in _numbers(v)]
    if isinstance(value, list):
        return [n for v in value for n in _numbers(v)]
    if isinstance(value, str):
        return [float(m) for m in _NUM.findall(value)]
    return []


def _resolve(ev: dict, calls: dict) -> dict:
    out = {"call_id": ev["call_id"], "pointer": ev["pointer"], "note": ev.get("note", ""), "ok": False, "value": None,
           "scene_id": None, "t": None, "driver": None, "tool": None, "error": None}
    call = calls.get(ev["call_id"])
    if call is None:
        out["error"] = "호출 기록에 없음"
        return out
    out["tool"] = call["tool"]
    if ev["pointer"] == "":
        out["error"] = "위치가 결과 전체를 가리킴 — 값 하나를 가리켜야 함"
        return out
    if call.get("is_error"):
        out["error"] = "오류였던 호출은 근거가 될 수 없음"
        return out
    try:
        value, ctx = resolve_pointer(call["output"], ev["pointer"])
    except KeyError:
        out["error"] = "위치 없음: 그 호출 결과에 이 경로가 없음"
        return out
    out.update(ok=True, value=_show(value), _raw=value, **ctx)
    return out


def _scene_ids(node) -> set[str]:
    if isinstance(node, dict):
        own = {node["scene_id"]} if isinstance(node.get("scene_id"), str) else set()
        return own.union(*(_scene_ids(v) for v in node.values()))
    if isinstance(node, list):
        return set().union(*(_scene_ids(v) for v in node))
    return set()


def _warnings(text: str, evidence: list[dict], extra: set[float], scene_nums: set[str]) -> list[str]:
    """근거 값은 반올림 오차를 허용하고, 과제 문장(설계 글)의 숫자(extra)는 정확히 같을 때만 근거로 본다."""
    backed = [abs(n) for e in evidence if e["ok"] for n in _numbers(e["_raw"]) + _numbers(e["t"])]
    text = _STRIP.sub(" ", text)
    for num in scene_nums:  # "00134"처럼 장면 번호만 쓴 경우(호출 기록에 있는 장면)
        text = re.sub(rf"(?<![0-9.]){num}(?![0-9])", " ", text)
    warns = []
    for m in _NUM.findall(text):
        x = abs(float(m))
        if round(x, 6) not in extra and not any(abs(x - b) <= max(0.051, 0.01 * b) for b in backed):
            w = f"본문 숫자 {m.lstrip('-')}이 근거 값에 없음"
            if w not in warns:
                warns.append(w)
    return warns


def check_report(report: dict, trace: list[dict], context: str = "") -> dict:
    """보고서 사본에 근거 확인 결과를 붙여 돌려준다.

    context: 모델에게 준 과제 문장(운전자 설계 글 포함). 거기 있는 숫자(설계 상수 등)는 본문 숫자 대조에서 근거로 본다.
    """
    calls = {c["id"]: c for c in trace}
    # 0·0.1은 설계 글 어디에나 있어(0·50·75·100%, 0.1초) 근거로 보지 않는다
    extra = {round(abs(n), 6) for n in _numbers(_STRIP.sub(" ", context))} - {0.0, 0.1}
    scene_nums = {sid.rsplit("-", 1)[-1] for c in trace for sid in _scene_ids(c.get("output"))
                  if re.fullmatch(r".+-\d{5}", sid)}
    out = copy.deepcopy(report)
    unsupported = warned = 0
    resolved = []
    for claim in out["claims"]:
        evs = [_resolve(ev, calls) for ev in claim.get("evidence", [])]
        claim["supported"] = any(e["ok"] for e in evs)
        claim["number_warnings"] = _warnings(claim["text"], evs, extra, scene_nums)
        claim["evidence"] = evs
        resolved += evs
        unsupported += not claim["supported"]
        warned += len(claim["number_warnings"])
    # 요약은 모든 주장의 근거 값과 대조한다(최종 검토 I3)
    out["summary_warnings"] = _warnings(out.get("summary", ""), resolved, extra, scene_nums)
    for e in resolved:
        e.pop("_raw", None)
    out["check"] = {"claims": len(out["claims"]), "unsupported": unsupported, "number_warnings": warned}
    return out
