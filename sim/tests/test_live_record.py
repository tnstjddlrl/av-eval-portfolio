"""녹화본: 서버가 보낸 메시지를 그대로, 정해진 명령과 함께 — 같은 입력이면 같은 결과."""
import asyncio
import json

from avp.live.fake import FakeRun
from avp.live.handle import LocalRunHandle
from avp.live.protocol import RECORDING_SCHEMA
from avp.live.record import FIXTURE_SCRIPT, SCRIPT, record_session
from avp.live.run import LiveScene

SCENES = [LiveScene("fixture-dev-low-00001", "low", 1, "가"), LiveScene("fixture-dev-mid-00002", "mid", 2, "나")]


def _record():
    return asyncio.run(record_session(SCENES, lambda s, r: LocalRunHandle(FakeRun(s, r)), FIXTURE_SCRIPT))


def test_scripts_cover_accept_and_reject():
    assert [t for t, _ in SCRIPT] == sorted(t for t, _ in SCRIPT)
    assert {c.name for _, c in SCRIPT} == {"stop", "resume", "set_speed"}
    assert max(c.run for _, c in FIXTURE_SCRIPT) == 1
    assert len({c.id for _, c in SCRIPT}) == len(SCRIPT)


def test_record_session_fake_is_deterministic_and_complete():
    a, b = _record(), _record()
    assert json.dumps(a, ensure_ascii=False) == json.dumps(b, ensure_ascii=False)
    assert a["schema"] == RECORDING_SCHEMA and a["driver"] == {"name": "fake", "version": "0"}
    entries = a["entries"]
    assert [e["at_ms"] for e in entries] == sorted(e["at_ms"] for e in entries)
    assert entries[0]["dir"] == "in" and entries[0]["msg"]["type"] == "ready"
    outs = [e for e in entries if e["dir"] == "out"]
    assert len(outs) == 5 and all(e["msg"]["type"] == "command" for e in outs)
    assert outs[0]["at_ms"] == 5000
    acks = [e["msg"] for e in entries if e["msg"]["type"] == "ack"]
    assert any(not x["accepted"] and "10~60km/h" in x["reason"] for x in acks)
    assert any(not x["accepted"] and x["reason"] == "이미 정지 중입니다" for x in acks)
    for run in (0, 1):
        ks = [e["msg"]["k"] for e in entries if e["msg"]["type"] == "frame" and e["msg"]["run"] == run]
        assert ks == list(range(len(ks))) and len(ks) > 50
    assert entries[-1]["msg"]["type"] == "end"
    # 명령 응답은 그 명령을 보낸 틱에 기록된다(화면에서 '보냄' 바로 뒤에 '수락/거절')
    first_ack = next(e for e in entries if e["msg"]["type"] == "ack")
    assert first_ack["at_ms"] == 5000


def test_cli_record_fake_needs_no_metadrive(tmp_path):  # 사소 8: 계획의 live record --fake
    from avp.__main__ import main
    from avp.frames import read_gz_json

    out = tmp_path / "rec.json.gz"
    assert main(["live", "record", "--fake", "--out", str(out)]) == 0
    rec = read_gz_json(out)
    assert rec["driver"]["name"] == "fake" and rec["code_commit"] == "fixture"
    assert any(e["dir"] == "out" for e in rec["entries"])
