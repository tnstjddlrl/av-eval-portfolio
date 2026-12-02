"""analyze·analysis 명령, 키 읽기, 검토 파일(검증·채택·본인 수정) — 가짜 클라이언트, 가짜 키 (결정 기록 0011)."""
import json
from dataclasses import replace
from pathlib import Path

import pytest
from agent_fakes import FakeClient, final, resp, tool

from avp.agent import analyze as an
from avp.agent.report import check_report
from avp.agent.review import apply_review, review_markdown
from avp.fixtures import _episode
from avp.frames import episode_to_json, write_gz_json

FAKE_KEY = "sk-ant-" + "test" + "x" * 40  # 이어 붙여 만든다: 저장소에 키 모양 문자열이 없게


def _data(tmp_path: Path, kinds=("앞차 추돌",)) -> Path:
    data = tmp_path / "data"
    seed = 0
    for kind in kinds:
        for _ in range(3):
            sid = f"dev-mid-{seed:05d}"
            ep = _episode(sid, "dev", "mid", seed, "v2", 30, 2, "crash_vehicle")
            write_gz_json(episode_to_json(replace(ep, failure={"kind": kind, "block": "S"})),
                          data / "runs" / "v2" / f"{sid}.json.gz")
            seed += 1
    return data


def _report(n_claims=2):
    claims = [{"kind": "관찰", "text": f"실패 3장면 ({'가나다'[i]})", "confidence": "중간",
               "evidence": [{"call_id": "c1", "pointer": "/n_failures", "note": "실패 수"}]} for i in range(n_claims)]
    return {"summary": "앞차와 가까워져 부딪힌다.", "claims": claims, "unknowns": ["판단 이유"]}


def _script():
    return [resp([tool("list_failures", {"driver": "v2", "suite": "pg", "kind": "앞차 추돌"}, "tu1")]),
            final(_report())]


@pytest.fixture
def no_env_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)


def test_load_api_key_env_then_file(tmp_path, monkeypatch, no_env_key):
    with pytest.raises(SystemExit) as e:
        an.load_api_key(tmp_path)
    assert "claudekey" in str(e.value) and "sk-ant" not in str(e.value)
    (tmp_path / "claudekey").write_text(FAKE_KEY + "\n", "utf-8")
    assert an.load_api_key(tmp_path) == FAKE_KEY
    monkeypatch.setenv("ANTHROPIC_API_KEY", FAKE_KEY + "env")
    assert an.load_api_key(tmp_path) == FAKE_KEY + "env"


def _run_cli(argv, monkeypatch, script):
    from avp import __main__ as cli

    clients = []

    def make(root):
        clients.append(FakeClient(script, api_key=an.load_api_key(root)))
        return clients[-1]

    monkeypatch.setattr(an, "make_client", make)
    code = cli.main(argv)
    return code, clients


def test_analyze_writes_files_and_never_the_key(tmp_path, monkeypatch, capsys):  # Review Focus 4
    monkeypatch.setenv("ANTHROPIC_API_KEY", FAKE_KEY)
    data = _data(tmp_path)
    code, clients = _run_cli(["analyze", "--data", str(data)], monkeypatch, _script())
    out = capsys.readouterr()
    assert code == 0 and clients[0].api_key == FAKE_KEY
    files = sorted((data / "analysis").iterdir())
    assert [p.suffix for p in files] == [".json", ".md"]
    a = json.loads(files[0].read_text("utf-8"))
    assert a["schema"] == "avp.analysis/1" and a["status"] == "초안" and a["split"] == "dev"
    assert a["report"]["check"] == {"claims": 2, "unsupported": 0, "number_warnings": 0}
    assert a["report"]["claims"][0]["evidence"][0]["value"] == 3 and a["usage"]["cost_usd_est"] > 0
    assert "주장 2/2" in out.out
    for p in files:
        assert FAKE_KEY not in p.read_text("utf-8")
    assert FAKE_KEY not in out.out + out.err


def test_budget_skips_groups(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("ANTHROPIC_API_KEY", FAKE_KEY)
    data = _data(tmp_path, kinds=("앞차 추돌", "측면 충돌"))
    _run_cli(["analyze", "--data", str(data), "--budget-usd", "1.5"], monkeypatch, _script())
    assert "예산 부족으로 건너뜀" in capsys.readouterr().out
    assert len(list((data / "analysis").glob("*.json"))) == 1


def test_existing_analysis_is_skipped(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("ANTHROPIC_API_KEY", FAKE_KEY)
    data = _data(tmp_path)
    _run_cli(["analyze", "--data", str(data)], monkeypatch, _script())
    _, clients = _run_cli(["analyze", "--data", str(data)], monkeypatch, [])  # 빈 대본: 부르면 IndexError
    assert "이미 있음" in capsys.readouterr().out and clients[0].requests == []


def test_dry_run_needs_no_key(tmp_path, monkeypatch, capsys, no_env_key):
    from avp import __main__ as cli

    def boom(root):
        raise AssertionError("dry-run이 클라이언트를 만듦")

    monkeypatch.setattr(an, "make_client", boom)
    data = _data(tmp_path, kinds=("앞차 추돌", "측면 충돌"))
    assert cli.main(["analyze", "--data", str(data), "--dry-run"]) == 0
    out = capsys.readouterr().out
    assert "묶음 2개" in out and "최대 추정 비용 $3.00" in out and not (data / "analysis").exists()


def _analysis(report=None):
    trace = [{"id": "c1", "tool": "list_failures", "purpose": "분포", "input": {}, "is_error": False,
              "output": {"call_id": "c1", "driver": "v2", "n_failures": 3}}]
    raw = report or _report(3)
    return {"schema": "avp.analysis/1", "id": "v2-pg-abc123", "driver": "v2", "driver_version": "1.0.0", "suite": "pg",
            "split": "dev", "kind": "앞차 추돌", "n_scenes": 3, "status": "초안", "trace": trace,
            "ai_report": raw, "report": check_report(raw, trace), "usage": {"cost_usd_est": 0.5},
            "model": "claude-opus-5-5", "review": {"verified_at": None, "edited": False}}


def test_review_roundtrip():
    a = _analysis()
    md = review_markdown(a)
    assert "검증: 아니오" in md and "<!-- id: v2-pg-abc123 -->" in md and "✔ c1 `/n_failures` = 3" in md
    md = md.replace("검증: 아니오", "검증: 예").replace("실패 3장면 (가)", "실패 3장면 (본인이 고침)")
    head, rest = md.split("## 주장 2", 1)
    md = head + "## 주장 2" + rest.replace("채택: 예", "채택: 아니오", 1)
    for text in (md, md.replace("\n", "\r\n")):
        out = apply_review(a, text, "2026-12-03")
        assert out["status"] == "검증됨" and out["review"]["verified_at"] == "2026-12-03"
        texts = [c["text"] for c in out["published"]["claims"]]
        assert texts == ["실패 3장면 (본인이 고침)", "실패 3장면 (다)"]
        assert [c["edited"] for c in out["published"]["claims"]] == [True, False]
        assert out["review"]["edited"] is True and out["published"]["summary_edited"] is False
        assert out["published"]["claims"][0]["evidence"][0]["value"] == 3
    assert a["status"] == "초안"  # 원본은 그대로


def test_review_not_verified_changes_nothing():
    a = _analysis()
    assert apply_review(a, review_markdown(a), "2026-12-03")["status"] == "초안"


def test_review_malformed_is_rejected():  # Review Focus 5
    a = _analysis()
    md = review_markdown(a).replace("검증: 아니오", "검증: 예")
    with pytest.raises(ValueError, match="검증"):
        apply_review(a, md.replace("검증: 예\n", ""), "d")
    with pytest.raises(ValueError, match="주장"):
        apply_review(a, md.split("## 주장 3")[0], "d")
    with pytest.raises(ValueError, match="id"):
        apply_review(a, md.replace("v2-pg-abc123", "v2-pg-zzz999"), "d")
    with pytest.raises(ValueError, match="채택"):
        apply_review(a, md.replace("채택: 예", "채택: 글쎄"), "d")
    assert a["status"] == "초안"


def test_unsupported_claim_cannot_be_adopted():
    raw = _report(2)
    raw["claims"][1]["evidence"] = [{"call_id": "c7", "pointer": "/x", "note": "없는 호출"}]
    a = _analysis(raw)
    md = review_markdown(a)
    assert "근거 없음" in md
    md = md.replace("검증: 아니오", "검증: 예").replace("채택: 아니오", "채택: 예")
    out = apply_review(a, md, "d")
    assert len(out["published"]["claims"]) == 1 and any("근거 없음" in w for w in out["review"]["warnings"])


def test_accept_command(tmp_path, capsys):
    from avp import __main__ as cli

    data = tmp_path / "data"
    (data / "analysis").mkdir(parents=True)
    a = _analysis()
    (data / "analysis" / f"{a['id']}.json").write_text(json.dumps(a, ensure_ascii=False), "utf-8")
    review = data / "analysis" / f"{a['id']}.review.md"
    review.write_text(review_markdown(a).replace("검증: 아니오", "검증: 예").replace("## 요약", "## 요약 깨짐"), "utf-8")
    assert cli.main(["analysis", "accept", "--data", str(data)]) == 1
    assert json.loads((data / "analysis" / f"{a['id']}.json").read_text("utf-8"))["status"] == "초안"
    review.write_text(review_markdown(a).replace("검증: 아니오", "검증: 예"), "utf-8")
    assert cli.main(["analysis", "accept", "--data", str(data)]) == 0
    assert json.loads((data / "analysis" / f"{a['id']}.json").read_text("utf-8"))["status"] == "검증됨"
    assert cli.main(["analysis", "list", "--data", str(data)]) == 0
    assert "v2-pg-abc123" in capsys.readouterr().out


def _verified(a=None):
    a = a or _analysis()
    return apply_review(a, review_markdown(a).replace("검증: 아니오", "검증: 예"), "2026-12-03")


def test_review_revoke_returns_to_draft():  # 최종 검토 C1
    v = _verified()
    assert v["status"] == "검증됨"
    out = apply_review(v, review_markdown(v), "2026-12-04")  # 검증: 아니오 그대로
    assert out["status"] == "초안" and "published" not in out and out["review"]["verified_at"] is None


def test_accept_command_reports_revoke(tmp_path, capsys):  # 최종 검토 C1
    from avp import __main__ as cli

    data = tmp_path / "data"
    (data / "analysis").mkdir(parents=True)
    v = _verified()
    (data / "analysis" / f"{v['id']}.json").write_text(json.dumps(v, ensure_ascii=False), "utf-8")
    (data / "analysis" / f"{v['id']}.review.md").write_text(review_markdown(v), "utf-8")
    assert cli.main(["analysis", "accept", "--data", str(data)]) == 0
    assert "검증 철회" in capsys.readouterr().out
    assert json.loads((data / "analysis" / f"{v['id']}.json").read_text("utf-8"))["status"] == "초안"


def test_review_unknowns_and_notes_are_editable():  # 최종 검토 I2: 공개되는 AI 글은 모두 검토자가 고칠 수 있어야
    a = _analysis()
    a["report"]["unknowns"] = ["판단 이유", "다른 장면"]
    md = review_markdown(a).replace("검증: 아니오", "검증: 예")
    md = md.replace("- 판단 이유\n", "- 판단 이유(본인이 고침)\n").replace("- 다른 장면\n", "")
    md = md.replace("= 3 — 실패 수", "= 3 — 실패 장면 수(본인)", 1)
    out = apply_review(a, md, "d")
    assert out["published"]["unknowns"] == ["판단 이유(본인이 고침)"] and out["published"]["unknowns_edited"] is True
    c0 = out["published"]["claims"][0]
    assert c0["evidence"][0]["note"] == "실패 장면 수(본인)" and c0["edited"] is True
    assert out["published"]["claims"][1]["edited"] is False


def test_review_deleting_evidence_line_drops_it():  # 최종 검토 I2: 근거 줄을 지우면 그 근거를 싣지 않는다
    a = _analysis()
    md = review_markdown(a).replace("검증: 아니오", "검증: 예")
    head, rest = md.split("## 주장 2", 1)
    rest = rest.replace("- ✔ c1 `/n_failures` = 3 — 실패 수\n", "", 1)
    out = apply_review(a, head + "## 주장 2" + rest, "d")
    assert len(out["published"]["claims"]) == 2  # 근거가 없어진 주장 2는 빠진다
    assert any("주장 2" in w and "근거" in w for w in out["review"]["warnings"])


def test_review_evidence_heading_removed_does_not_leak_lines_into_text():
    a = _analysis()
    md = review_markdown(a).replace("검증: 아니오", "검증: 예").replace("근거 (자동 확인):\n", "")
    out = apply_review(a, md, "d")
    assert all("✔" not in c["text"] for c in out["published"]["claims"])


def test_redo_keeps_verified_and_retries_stopped(tmp_path, monkeypatch, capsys):  # 최종 검토 I4
    monkeypatch.setenv("ANTHROPIC_API_KEY", FAKE_KEY)
    data = _data(tmp_path, kinds=("앞차 추돌", "측면 충돌"))
    _run_cli(["analyze", "--data", str(data)], monkeypatch, _script() + _script())
    paths = sorted((data / "analysis").glob("*.json"))
    verified = json.loads(paths[0].read_text("utf-8")) | {"status": "검증됨"}
    paths[0].write_text(json.dumps(verified, ensure_ascii=False), "utf-8")
    stopped = json.loads(paths[1].read_text("utf-8")) | {"status": "중단", "report": None}
    paths[1].write_text(json.dumps(stopped, ensure_ascii=False), "utf-8")
    capsys.readouterr()
    _, clients = _run_cli(["analyze", "--data", str(data)], monkeypatch, _script())  # 중단은 다시, 검증됨은 그대로
    out = capsys.readouterr().out
    assert len(clients[0].requests) == 2 and json.loads(paths[1].read_text("utf-8"))["status"] == "초안"
    _, clients = _run_cli(["analyze", "--data", str(data), "--redo"], monkeypatch, _script())
    out = capsys.readouterr().out
    assert "검증된 분석은 다시 돌리지 않음" in out and json.loads(paths[0].read_text("utf-8"))["status"] == "검증됨"
    assert len(clients[0].requests) == 2  # --redo로도 검증되지 않은 하나만


def test_group_option_selects_one(tmp_path, monkeypatch, capsys):
    from avp.agent.groups import list_groups

    monkeypatch.setenv("ANTHROPIC_API_KEY", FAKE_KEY)
    data = _data(tmp_path, kinds=("앞차 추돌", "측면 충돌"))
    gid = list_groups(data, drivers=("v2",))[1].id
    _run_cli(["analyze", "--data", str(data), "--group", gid], monkeypatch, _script())
    assert [p.stem for p in (data / "analysis").glob("*.json")] == [gid]


def test_check_failure_still_saves_paid_session(tmp_path, monkeypatch, capsys):  # 최종 검토: 돈 낸 결과가 후처리 예외로 사라지지 않게
    monkeypatch.setenv("ANTHROPIC_API_KEY", FAKE_KEY)

    def boom(*a, **k):
        raise RuntimeError("근거 확인 버그")

    monkeypatch.setattr(an, "check_report", boom)
    data = _data(tmp_path)
    _run_cli(["analyze", "--data", str(data)], monkeypatch, _script())
    a = json.loads(next((data / "analysis").glob("*.json")).read_text("utf-8"))
    assert a["status"] == "중단" and a["stop"].startswith("근거 확인 오류") and a["ai_report"] and a["trace"]


def test_reaccept_keeps_first_verified_date():  # 사소 항목
    v = _verified()
    md = review_markdown(v).replace("검증: 아니오", "검증: 예")
    assert apply_review(v, md, "2026-12-09")["review"]["verified_at"] == "2026-12-03"
    edited = apply_review(v, md.replace("실패 3장면 (가)", "실패 3장면 (다시 고침)"), "2026-12-09")
    assert edited["review"]["verified_at"] == "2026-12-09"


def test_heading_kind_change_warns():  # 사소 항목: 제목의 종류·확신은 바꿀 수 없다고 알린다
    a = _analysis()
    md = review_markdown(a).replace("검증: 아니오", "검증: 예").replace("## 주장 1 · 관찰 · 확신 중간", "## 주장 1 · 원인 가설 · 확신 높음")
    out = apply_review(a, md, "d")
    assert out["published"]["claims"][0]["kind"] == "관찰"
    assert any("주장 1" in w and "종류·확신" in w for w in out["review"]["warnings"])


def test_claim_order_swap_is_accepted():  # Task 4 판정 고정: 순서를 바꿔도 번호로 짝짓는다
    a = _analysis()
    md = review_markdown(a).replace("검증: 아니오", "검증: 예")
    head, rest = md.split("## 주장 1", 1)
    c1, rest = rest.split("## 주장 2", 1)
    c2, tail = rest.split("## 주장 3", 1)
    swapped = head + "## 주장 2" + c2 + "## 주장 1" + c1 + "## 주장 3" + tail
    out = apply_review(a, swapped, "d")
    assert [c["text"] for c in out["published"]["claims"]] == ["실패 3장면 (가)", "실패 3장면 (나)", "실패 3장면 (다)"]


def test_key_file_permission_warning(tmp_path, capsys, no_env_key):  # 사소 항목
    key = tmp_path / "claudekey"
    key.write_text(FAKE_KEY, "utf-8")
    key.chmod(0o644)
    assert an.load_api_key(tmp_path) == FAKE_KEY
    err = capsys.readouterr().err
    assert "chmod 600" in err and FAKE_KEY not in err
    key.chmod(0o600)
    an.load_api_key(tmp_path)
    assert capsys.readouterr().err == ""


def test_dry_run_cost_excludes_done_groups(tmp_path, monkeypatch, capsys):  # 사소 항목
    from avp import __main__ as cli

    monkeypatch.setenv("ANTHROPIC_API_KEY", FAKE_KEY)
    data = _data(tmp_path, kinds=("앞차 추돌", "측면 충돌"))
    _run_cli(["analyze", "--data", str(data), "--max-groups", "1"], monkeypatch, _script())
    capsys.readouterr()
    assert cli.main(["analyze", "--data", str(data), "--dry-run"]) == 0
    out = capsys.readouterr().out
    assert "묶음 2개(실행할 것 1개)" in out and "최대 추정 비용 $1.50" in out
