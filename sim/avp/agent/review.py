"""사람 검증: 초안마다 검토용 마크다운을 만들고, 본인이 고친 파일을 반영한다 (결정 기록 0011).

- 맨 위 `검증: 예`로 바꿔야 공개 대상이 된다. 주장마다 `채택: 예/아니오`.
- 요약·주장 본문은 고쳐도 된다. 고친 것은 edited=True → 사이트에 '본인 수정'으로 표시.
- 근거 목록·경고 줄은 자동 확인 결과라 반영할 때 무시한다. 근거 없는 주장은 채택해도 공개하지 않는다.
- 형식이 틀리면(검증 줄 없음, id 다름, 주장 빠짐, 채택 값 이상) ValueError — 일부만 반영하지 않는다.
"""
from __future__ import annotations

import copy
import re

SUITE_KO = {"pg": "합성 장면", "real": "실제 도로 장면(nuScenes)"}
_ID = re.compile(r"<!-- id: (\S+) -->")
_VERIFY = re.compile(r"^검증:\s*(\S+)\s*$", re.M)
_ADOPT = re.compile(r"^채택:\s*(\S+)(?:\s.*)?$", re.M)
_CLAIM = re.compile(r"^주장 (\d+) · ")
EVIDENCE_HEAD = "근거 (자동 확인):"


def _norm(s: str) -> str:
    return " ".join(s.split())


def _ev_line(e: dict) -> str:
    if not e["ok"]:
        return f"- ✘ {e['call_id']} `{e['pointer']}` — {e['error']}"
    where = "".join(f" · {x}" for x in (e["scene_id"], None if e["t"] is None else f"{e['t']}초") if x)
    note = f" — {e['note']}" if e.get("note") else ""
    return f"- ✔ {e['call_id']} `{e['pointer']}` = {e['value']}{where}{note}"


def review_markdown(analysis: dict) -> str:
    a, r = analysis, analysis["report"]
    lines = [f"# 실패 분석 검토 — {a['driver']} {a['driver_version']} · 개발용 · {SUITE_KO[a['suite']]} · {a['kind']} "
             f"· {a['n_scenes']}장면",
             f"<!-- id: {a['id']} -->", "", "검증: 아니오", "",
             "> 근거와 본문을 모두 확인했으면 위 줄을 `검증: 예`로 바꾸세요. 주장마다 `채택: 아니오`로 바꾸면 그 주장은 공개하지 않습니다.",
             "> 요약·주장 본문은 고쳐도 됩니다(사이트에 '본인 수정'으로 표시). 근거 목록과 경고 줄은 자동 확인 결과라 고쳐도 반영되지 않습니다.",
             "> 다 고친 뒤: `cd sim && uv run python -m avp analysis accept`", "",
             "## 요약", "", r["summary"].strip(), ""]
    for i, c in enumerate(r["claims"], 1):
        lines += [f"## 주장 {i} · {c['kind']} · 확신 {c['confidence']}", "",
                  "채택: 예" if c["supported"] else "채택: 아니오 (근거 없음 — 확인된 근거가 없어 공개할 수 없음)", "",
                  c["text"].strip(), "", EVIDENCE_HEAD, *[_ev_line(e) for e in c["evidence"]]]
        lines += [f"경고: {w}" for w in c["number_warnings"]] + [""]
    if r.get("unknowns"):
        lines += ["## 확인하지 못한 것 (참고 — 공개 글에 함께 실림)", "", *[f"- {u}" for u in r["unknowns"]], ""]
    lines += ["## 비용·호출 (참고)", "",
              f"- 모델 {a.get('model')}, 도구 호출 {len(a.get('trace', []))}회, 추정 ${a.get('usage', {}).get('cost_usd_est', 0):.2f}",
              ""]
    return "\n".join(lines)


def _sections(md: str) -> tuple[str, list[tuple[str, str]]]:
    parts = re.split(r"^## ", md, flags=re.M)
    secs = []
    for p in parts[1:]:
        title, _, body = p.partition("\n")
        secs.append((title.strip(), body))
    return parts[0], secs


def apply_review(analysis: dict, md: str, today: str) -> dict:
    """검토 파일을 반영한 사본. `검증: 아니오`면 바꾸지 않은 사본을 돌려준다."""
    md = md.replace("\r\n", "\n")
    head, secs = _sections(md)
    m = _ID.search(head)
    if not m or m.group(1) != analysis["id"]:
        raise ValueError(f"검토 파일의 id가 분석({analysis['id']})과 다름")
    v = _VERIFY.search(head)
    if not v:
        raise ValueError("'검증:' 줄이 없음 (맨 위에 `검증: 예` 또는 `검증: 아니오`)")
    if v.group(1) not in ("예", "아니오"):
        raise ValueError(f"'검증:' 값은 예 또는 아니오 (지금: {v.group(1)})")
    out = copy.deepcopy(analysis)
    if v.group(1) == "아니오":
        return out
    draft = analysis["report"]
    summary = next((body.strip() for title, body in secs if title == "요약"), None)
    if summary is None:
        raise ValueError("'## 요약' 절이 없음")
    found: dict[int, str] = {}
    for title, body in secs:
        cm = _CLAIM.match(title)
        if cm:
            n = int(cm.group(1))
            if n in found:
                raise ValueError(f"주장 {n}이 두 번 있음")
            found[n] = body
    want = set(range(1, len(draft["claims"]) + 1))
    if set(found) != want:
        raise ValueError(f"주장 번호가 초안과 다름: 빠짐 {sorted(want - set(found))}, 더 있음 {sorted(set(found) - want)}")
    claims, warnings = [], []
    for n in sorted(found):
        body, c = found[n], draft["claims"][n - 1]
        am = _ADOPT.search(body)
        if not am:
            raise ValueError(f"주장 {n}: '채택:' 줄이 없음")
        if am.group(1) not in ("예", "아니오"):
            raise ValueError(f"주장 {n}: '채택:' 값은 예 또는 아니오 (지금: {am.group(1)})")
        text = body[am.end():].split(EVIDENCE_HEAD)[0].strip()
        if not text:
            raise ValueError(f"주장 {n}: 본문이 비어 있음")
        if am.group(1) == "아니오":
            continue
        if not c["supported"]:
            warnings.append(f"주장 {n}: 근거 없음 — 채택해도 공개하지 않음")
            continue
        claims.append({**copy.deepcopy(c), "text": text, "edited": _norm(text) != _norm(c["text"])})
    if not claims:
        raise ValueError("채택한 주장(근거 있음)이 없음 — 공개할 내용이 없습니다")
    summary_edited = _norm(summary) != _norm(draft["summary"])
    out["published"] = {"summary": summary, "summary_edited": summary_edited, "claims": claims,
                        "unknowns": list(draft.get("unknowns", []))}
    out["status"] = "검증됨"
    out["review"] = {"verified_at": today, "edited": summary_edited or any(c["edited"] for c in claims),
                     "warnings": warnings}
    return out
