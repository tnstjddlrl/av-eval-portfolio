"""사람 검증: 초안마다 검토용 마크다운을 만들고, 본인이 고친 파일을 반영한다 (결정 기록 0011).

- 맨 위 `검증: 예`로 바꿔야 공개 대상이 된다. `아니오`로 되돌리면 검증을 철회한다(공개 대상에서 빠짐).
- 주장마다 `채택: 예/아니오`. 공개되는 AI 글은 모두 고칠 수 있다(고친 것은 사이트에 '본인 수정'):
  요약, 주장 본문, 근거 설명(✔ 줄의 ' — ' 뒤), 확인하지 못한 것(줄 수정·삭제).
- ✔ 근거 줄을 지우면 그 근거는 싣지 않는다. 남은 근거가 없는 주장은 공개하지 않는다.
- 근거 값·위치·경고는 자동 확인 결과라 고쳐도 반영되지 않는다.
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
_EV_OK = re.compile(r"^- ✔ (\S+) `([^`]*)` = (.*?)(?: — (.*))?$")
EVIDENCE_HEAD = "근거 (자동 확인):"
UNKNOWNS_TITLE = "확인하지 못한 것"
_TEXT_END = (EVIDENCE_HEAD, "- ✔", "- ✘", "경고:")


def _norm(s: str) -> str:
    return " ".join(s.split())


def _ev_line(e: dict, driver: str) -> str:
    if not e["ok"]:
        return f"- ✘ {e['call_id']} `{e['pointer']}` — {e['error']}"
    other = f"{e['driver']}의 값" if e.get("driver") and e["driver"] != driver else None
    parts = (e["scene_id"], other, None if e["t"] is None else f"{e['t']}초")
    where = "".join(f" · {x}" for x in parts if x)
    note = f" — {e['note']}" if e.get("note") else ""
    return f"- ✔ {e['call_id']} `{e['pointer']}` = {e['value']}{where}{note}"


def review_markdown(analysis: dict) -> str:
    a, r = analysis, analysis["report"]
    lines = [f"# 실패 분석 검토 — {a['driver']} {a['driver_version']} · 개발용 · {SUITE_KO[a['suite']]} · {a['kind']} "
             f"· {a['n_scenes']}장면",
             f"<!-- id: {a['id']} -->", "", "검증: 아니오", "",
             "> 근거와 본문을 모두 확인했으면 위 줄을 `검증: 예`로 바꾸세요(다시 `아니오`로 바꾸면 검증 철회). "
             "주장마다 `채택: 아니오`로 바꾸면 그 주장은 공개하지 않습니다.",
             "> 공개되는 글은 모두 고칠 수 있습니다: 요약, 주장 본문, 근거 줄의 ' — ' 뒤 설명, 확인하지 못한 것. "
             "고친 곳은 사이트에 '본인 수정'으로 표시됩니다. ✔ 근거 줄을 지우면 그 근거는 싣지 않습니다.",
             "> 근거 값·위치와 경고 줄은 자동 확인 결과라 고쳐도 반영되지 않습니다.",
             "> 다 고친 뒤: `cd sim && uv run python -m avp analysis accept`", "",
             "## 요약", "", r["summary"].strip(), ""]
    lines += [f"경고: {w}" for w in r.get("summary_warnings", [])]
    if r.get("summary_warnings"):
        lines.append("")
    for i, c in enumerate(r["claims"], 1):
        lines += [f"## 주장 {i} · {c['kind']} · 확신 {c['confidence']}", "",
                  "채택: 예" if c["supported"] else "채택: 아니오 (근거 없음 — 확인된 근거가 없어 공개할 수 없음)", "",
                  c["text"].strip(), "", EVIDENCE_HEAD, *[_ev_line(e, a["driver"]) for e in c["evidence"]]]
        lines += [f"경고: {w}" for w in c["number_warnings"]] + [""]
    lines += [f"## {UNKNOWNS_TITLE} (공개 글에 함께 실림 — 줄을 고치거나 지울 수 있음)", "",
              *[f"- {u}" for u in r.get("unknowns", [])], ""]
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


def _claim_text(after_adopt: str) -> str:
    lines = []
    for line in after_adopt.split("\n"):
        if line.strip().startswith(_TEXT_END):
            break
        lines.append(line)
    return "\n".join(lines).strip()


def _revoke(out: dict) -> dict:
    if out.get("status") == "검증됨":
        out["status"] = "초안"
    out.pop("published", None)
    out["review"] = {"verified_at": None, "edited": False, "warnings": []}
    return out


def apply_review(analysis: dict, md: str, today: str) -> dict:
    """검토 파일을 반영한 사본. `검증: 아니오`면 검증을 철회한 사본(초안)을 돌려준다."""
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
        return _revoke(out)
    draft = analysis.get("report")
    if draft is None:
        raise ValueError("보고서가 없는 분석(중단)이라 검증할 수 없음")
    summary = next((body.strip() for title, body in secs if title == "요약"), None)
    if summary is None:
        raise ValueError("'## 요약' 절이 없음")
    summary = "\n".join(ln for ln in summary.split("\n") if not ln.startswith("경고:")).strip()
    found: dict[int, str] = {}
    titles: dict[int, str] = {}
    for title, body in secs:
        cm = _CLAIM.match(title)
        if cm:
            n = int(cm.group(1))
            if n in found:
                raise ValueError(f"주장 {n}이 두 번 있음")
            found[n], titles[n] = body, title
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
        text = _claim_text(body[am.end():])
        if not text:
            raise ValueError(f"주장 {n}: 본문이 비어 있음")
        if am.group(1) == "아니오":
            continue
        if _norm(titles[n]) != _norm(f"주장 {n} · {c['kind']} · 확신 {c['confidence']}"):
            warnings.append(f"주장 {n}: 제목의 종류·확신은 바꿀 수 없음 — 초안 값({c['kind']}, 확신 {c['confidence']}) 유지. "
                            "다르게 보면 본문에 쓰거나 채택하지 마세요")
        if not c["supported"]:
            warnings.append(f"주장 {n}: 근거 없음 — 채택해도 공개하지 않음")
            continue
        kept = {}
        for line in body.split("\n"):
            em = _EV_OK.match(line.strip())
            if em:
                kept.setdefault((em.group(1), em.group(2)), (em.group(4) or "").strip())
        evidence, note_edited = [], False
        for e in c["evidence"]:
            if not e["ok"]:
                evidence.append(copy.deepcopy(e))  # 무효 근거는 개수만 사이트에 보인다
            elif (e["call_id"], e["pointer"]) in kept:
                note = kept[(e["call_id"], e["pointer"])]
                note_edited |= _norm(note) != _norm(e.get("note", ""))
                evidence.append({**copy.deepcopy(e), "note": note})
        if not any(e["ok"] for e in evidence):
            warnings.append(f"주장 {n}: 남은 근거가 없어 공개하지 않음(✔ 근거 줄이 모두 지워짐)")
            continue
        claims.append({**copy.deepcopy(c), "text": text, "evidence": evidence,
                       "edited": _norm(text) != _norm(c["text"]) or note_edited})
    if not claims:
        raise ValueError("채택한 주장(근거 있음)이 없음 — 공개할 내용이 없습니다")
    unk_body = next((body for title, body in secs if title.startswith(UNKNOWNS_TITLE)), "")
    unknowns = [ln.strip()[2:].strip() for ln in unk_body.split("\n") if ln.strip().startswith("- ")]
    unknowns_edited = unknowns != list(draft.get("unknowns", []))
    summary_edited = _norm(summary) != _norm(draft["summary"])
    out["published"] = {"summary": summary, "summary_edited": summary_edited, "claims": claims,
                        "unknowns": unknowns, "unknowns_edited": unknowns_edited}
    out["status"] = "검증됨"
    same = analysis.get("status") == "검증됨" and analysis.get("published") == out["published"]
    out["review"] = {"verified_at": analysis["review"]["verified_at"] if same else today,  # 내용이 같으면 첫 검증 날짜
                     "edited": summary_edited or unknowns_edited or any(c["edited"] for c in claims),
                     "warnings": warnings}
    return out
