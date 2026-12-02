"""보고서 근거 확인: 값은 모델이 아니라 호출 기록에서 꺼낸다 (결정 기록 0011)."""
from avp.agent.report import REPORT_SCHEMA, check_report, resolve_pointer

CALL = {"id": "c1", "tool": "timeseries", "purpose": "충돌 직전 감속 확인", "input": {}, "is_error": False,
        "output": {"call_id": "c1", "scene_id": "dev-mid-00001", "driver": "v2",
                   "rows": [{"t": 1.2, "accel": -6.1}, {"t": 1.3, "accel": -5.0}]}}


def _report(text: str, evidence: list[dict], kind: str = "관찰") -> dict:
    return {"summary": "요약", "claims": [{"kind": kind, "text": text, "confidence": "중간", "evidence": evidence}],
            "unknowns": []}


def test_schema_is_closed():
    assert REPORT_SCHEMA["additionalProperties"] is False
    claim = REPORT_SCHEMA["properties"]["claims"]["items"]
    assert claim["additionalProperties"] is False and set(claim["required"]) == set(claim["properties"])
    ev = claim["properties"]["evidence"]["items"]
    assert set(ev["required"]) == {"call_id", "pointer", "note"}


def test_valid_evidence_resolves_value_and_context():
    out = check_report(_report("급제동", [{"call_id": "c1", "pointer": "/rows/0/accel", "note": "감속"}]), [CALL])
    ev = out["claims"][0]["evidence"][0]
    assert ev["ok"] is True and ev["value"] == -6.1 and ev["scene_id"] == "dev-mid-00001" and ev["t"] == 1.2
    assert ev["tool"] == "timeseries" and ev["driver"] == "v2" and ev["error"] is None
    assert out["claims"][0]["supported"] is True and out["check"] == {"claims": 1, "unsupported": 0,
                                                                     "number_warnings": 0}


def test_unknown_call_or_bad_pointer_is_unsupported():  # Review Focus 1
    out = check_report(_report("급제동", [{"call_id": "c9", "pointer": "/rows/0/accel", "note": ""},
                                         {"call_id": "c1", "pointer": "/rows/5/accel", "note": ""}]), [CALL])
    evs = out["claims"][0]["evidence"]
    assert [e["ok"] for e in evs] == [False, False]
    assert "호출 기록에 없음" in evs[0]["error"] and "위치 없음" in evs[1]["error"]
    assert out["claims"][0]["supported"] is False and out["check"]["unsupported"] == 1


def test_error_call_cannot_be_evidence():  # Review Focus 1
    err = {**CALL, "id": "c2", "is_error": True, "output": {"call_id": "c2", "error": "시험용 장면은 분석에 쓰지 않습니다"}}
    out = check_report(_report("x", [{"call_id": "c2", "pointer": "/error", "note": ""}]), [CALL, err])
    ev = out["claims"][0]["evidence"][0]
    assert ev["ok"] is False and "오류였던 호출" in ev["error"]


def test_number_warning_only_for_unbacked_numbers():
    text = "dev-mid-00001에서 v2가 1.2초에 급제동 -6.1 m/s², 폭 2.3 m"
    out = check_report(_report(text, [{"call_id": "c1", "pointer": "/rows/0/accel", "note": ""}]), [CALL])
    assert out["claims"][0]["number_warnings"] == ["본문 숫자 2.3이 근거 값에 없음"]
    assert out["check"]["number_warnings"] == 1


def test_pointer_escapes():
    doc = {"a/b": {"c~d": 3, "scene_id": "s", "t": 0.5}}
    value, ctx = resolve_pointer(doc, "/a~1b/c~0d")
    assert value == 3 and ctx == {"scene_id": "s", "t": 0.5, "driver": None}


def test_scene_number_abbreviation_is_not_a_number_claim():  # 첫 실제 실행: "00134"처럼 장면 번호만 쓴 경우
    out = check_report(_report("00001에서 급제동 -6.1", [{"call_id": "c1", "pointer": "/rows/0/accel", "note": ""}]),
                       [CALL])
    assert out["claims"][0]["number_warnings"] == []


def test_numbers_from_given_context_are_backed():  # 과제 문장(운전자 설계 글)에 있는 상수는 근거로 본다
    rep = _report("앞뒤 5.5m 검사, 급제동 -6.1", [{"call_id": "c1", "pointer": "/rows/0/accel", "note": ""}])
    assert check_report(rep, [CALL])["claims"][0]["number_warnings"] == ["본문 숫자 5.5이 근거 값에 없음"]
    assert check_report(rep, [CALL], context="앞뒤 5.5m 안")["claims"][0]["number_warnings"] == []


def test_driver_name_in_path_sets_driver_context():  # 최종 검토 I1: 다른 운전자의 값을 분석 대상의 값처럼 보이지 않게
    cmp = {"id": "c3", "tool": "compare_drivers", "purpose": "", "input": {}, "is_error": False,
           "output": {"call_id": "c3", "scene_id": "dev-mid-00001", "results": {"v1": {"outcome": "arrived"}}}}
    out = check_report(_report("x", [{"call_id": "c3", "pointer": "/results/v1/outcome", "note": ""}]), [cmp])
    assert out["claims"][0]["evidence"][0]["driver"] == "v1"


def test_non_ascii_digit_pointer_is_invalid_not_a_crash():  # 최종 검토: '²'.isdigit()가 참
    out = check_report(_report("x", [{"call_id": "c1", "pointer": "/rows/²", "note": ""}]), [CALL])
    assert out["claims"][0]["evidence"][0]["ok"] is False


def test_summary_numbers_are_checked():  # 최종 검토 I3: 요약도 숫자 대조
    rep = _report("급제동 -6.1", [{"call_id": "c1", "pointer": "/rows/0/accel", "note": ""}])
    rep["summary"] = "급제동 -6.1 뒤 41m 밖 차"
    assert check_report(rep, [CALL])["summary_warnings"] == ["본문 숫자 41이 근거 값에 없음"]


def test_root_pointer_is_not_evidence():  # 사소 항목: 결과 전체를 가리키는 것은 근거가 아니다
    out = check_report(_report("x", [{"call_id": "c1", "pointer": "", "note": ""}]), [CALL])
    ev = out["claims"][0]["evidence"][0]
    assert ev["ok"] is False and "결과 전체" in ev["error"]


def test_context_numbers_must_match_exactly():  # 사소 항목: 설계 글 숫자는 정확히 같을 때만, 0·0.1은 제외
    rep = _report("throttle -0.37 유지, 폭 1, 속도 0, 급제동 -6.1",
                  [{"call_id": "c1", "pointer": "/rows/0/accel", "note": ""}])
    out = check_report(rep, [CALL], context="상한 0.42, 1.03m, 0·50·100%")
    assert out["claims"][0]["number_warnings"] == ["본문 숫자 0.37이 근거 값에 없음", "본문 숫자 1이 근거 값에 없음",
                                                   "본문 숫자 0이 근거 값에 없음"]
    assert check_report(rep, [CALL], context="0.37 1")["claims"][0]["number_warnings"] == ["본문 숫자 0이 근거 값에 없음"]
