"""분석 세션 루프: 가짜 클라이언트로 요청 인자·도구 실행·상한·멈춤 사유·비용을 시험한다 (키·네트워크 불필요)."""
import json
from dataclasses import replace
from types import SimpleNamespace as NS

import pytest

from avp.agent.groups import Group
from avp.agent.loop import MODEL, Limits, estimate_usd, run_session
from avp.agent.report import REPORT_SCHEMA
from avp.agent.tools import ToolBox
from avp.fixtures import _episode
from avp.frames import episode_to_json, write_gz_json

GROUP = Group(id="v2-pg-abc123", driver="v2", driver_version="1.0.0", suite="pg", kind="앞차 추돌",
              scene_ids=("dev-mid-00001",))
REPORT = {"summary": "요약", "unknowns": [],
          "claims": [{"kind": "관찰", "text": "속도 10", "confidence": "중간",
                      "evidence": [{"call_id": "c2", "pointer": "/rows/0/speed", "note": "속도"}]}]}


def _usage(i=100, o=50, cw=0, cr=0):
    return NS(input_tokens=i, output_tokens=o, cache_creation_input_tokens=cw, cache_read_input_tokens=cr)


def tool(name, args, tid):
    return NS(type="tool_use", id=tid, name=name, input={**args, "purpose": f"{name} 확인"})


def resp(blocks, stop="tool_use", usage=None):
    return NS(content=blocks, stop_reason=stop, model=MODEL, usage=usage or _usage())


def final(report=REPORT):
    return resp([NS(type="thinking", thinking=""), NS(type="text", text=json.dumps(report, ensure_ascii=False))],
                stop="end_turn")


class FakeClient:
    def __init__(self, script):
        self.script = list(script)
        self.requests = []
        self.beta = NS(messages=NS(create=self._create))

    def _create(self, **kw):
        self.requests.append({**kw, "messages": list(kw["messages"])})
        return self.script.pop(0)


@pytest.fixture
def box(tmp_path):
    ep = _episode("dev-mid-00001", "dev", "mid", 1, "v2", 30, 2, "crash_vehicle")
    write_gz_json(episode_to_json(replace(ep, failure={"kind": "앞차 추돌", "block": "S"})),
                  tmp_path / "runs" / "v2" / "dev-mid-00001.json.gz")
    return ToolBox(tmp_path)


LF = ("list_failures", {"driver": "v2", "suite": "pg", "kind": "앞차 추돌"})
TS = ("timeseries", {"driver": "v2", "scene_id": "dev-mid-00001", "t_from": 0, "t_to": 1, "step": 0.5})


def test_session_runs_tools_and_returns_report(box):
    client = FakeClient([resp([tool(*LF, "tu1")]), resp([tool(*TS, "tu2")]), final()])
    out = run_session(client, box, GROUP, task_text="과제")
    assert out["status"] == "완료" and out["stop"] == "보고서 완성" and out["report"] == REPORT
    assert [c["id"] for c in out["trace"]] == ["c1", "c2"]
    assert out["trace"][1]["purpose"] == "timeseries 확인" and "purpose" not in out["trace"][1]["input"]
    assert out["trace"][1]["output"]["rows"][0]["speed"] == 10.0
    kw = client.requests[0]
    assert kw["model"] == "claude-opus-5-5" and kw["fallbacks"] == "default"
    assert kw["betas"] == ["server-side-fallback-2026-07-01"] and kw["thinking"] == {"type": "adaptive"}
    assert kw["output_config"]["effort"] == "high" and kw["output_config"]["format"]["schema"] is REPORT_SCHEMA
    assert all(t["strict"] for t in kw["tools"]) and kw["cache_control"] == {"type": "ephemeral"}
    assert kw["system"][0]["cache_control"] == {"type": "ephemeral"}
    result = client.requests[1]["messages"][-1]["content"][0]
    assert result["type"] == "tool_result" and result["tool_use_id"] == "tu1"
    assert json.loads(result["content"])["call_id"] == "c1"


def test_tool_call_cap_refuses_and_nudges(box):
    client = FakeClient([resp([tool(*LF, "tu1"), tool(*TS, "tu2")]), final()])
    out = run_session(client, box, GROUP, task_text="과제", limits=Limits(max_tool_calls=1))
    second = client.requests[1]["messages"][-2]["content"][1]
    assert second["is_error"] is True and "한도" in second["content"]
    assert out["trace"][1]["is_error"] is True
    systems = [m for m in client.requests[1]["messages"] if m["role"] == "system"]
    assert len(systems) == 1 and client.requests[1]["messages"][-1]["role"] == "system"


def test_parallel_results_in_one_user_message(box):
    client = FakeClient([resp([tool(*LF, "tu1"), tool(*TS, "tu2")]), final()])
    run_session(client, box, GROUP, task_text="과제")
    last = client.requests[1]["messages"][-1]
    assert last["role"] == "user" and [r["tool_use_id"] for r in last["content"]] == ["tu1", "tu2"]


def test_tool_error_goes_back_as_is_error(box):
    bad = ("scene_summary", {"driver": "v2", "scene_id": "dev-mid-99999"})
    client = FakeClient([resp([tool(*bad, "tu1")]), final()])
    out = run_session(client, box, GROUP, task_text="과제")
    res = client.requests[1]["messages"][-1]["content"][0]
    assert res["is_error"] is True and "없는 장면" in res["content"] and out["trace"][0]["is_error"] is True


def test_messages_are_append_only(box):
    client = FakeClient([resp([tool(*LF, "tu1")]), resp([tool(*TS, "tu2")]), final()])
    run_session(client, box, GROUP, task_text="과제")
    for prev, cur in zip(client.requests, client.requests[1:]):
        assert cur["messages"][:len(prev["messages"])] == prev["messages"]


@pytest.mark.parametrize("stop,label", [("refusal", "거절"), ("max_tokens", "출력 한도")])
def test_refusal_and_max_tokens_stop(box, stop, label):
    out = run_session(FakeClient([resp([NS(type="text", text="")], stop=stop)]), box, GROUP, task_text="과제")
    assert out["status"] == "중단" and out["stop"] == label and out["report"] is None


def test_bad_json_final_is_reported(box):
    out = run_session(FakeClient([resp([NS(type="text", text="{깨진")], stop="end_turn")]), box, GROUP,
                      task_text="과제")
    assert out["status"] == "중단" and out["stop"] == "보고서 형식 오류"


def test_turn_cap(box):
    client = FakeClient([resp([tool(*LF, f"tu{i}")]) for i in range(3)])
    out = run_session(client, box, GROUP, task_text="과제", limits=Limits(max_turns=3, max_tool_calls=99))
    assert out["stop"] == "턴 한도" and len(client.requests) == 3


def test_cost_estimate_and_session_cap(box):
    assert estimate_usd({"input_tokens": 1_000_000, "output_tokens": 0, "cache_write": 0, "cache_read": 0}, MODEL) == 4.0
    assert estimate_usd({"input_tokens": 0, "output_tokens": 1_000_000, "cache_write": 1_000_000,
                         "cache_read": 1_000_000}, MODEL) == pytest.approx(25.2)
    assert estimate_usd({"input_tokens": 1_000_000, "output_tokens": 0, "cache_write": 0, "cache_read": 0},
                        "unknown-model") == 10.0
    client = FakeClient([resp([tool(*LF, "tu1")], usage=_usage(i=10_000)), final()])
    out = run_session(client, box, GROUP, task_text="과제", limits=Limits(session_usd=0.0001))
    assert out["stop"] == "비용 상한" and len(client.requests) == 1
    assert out["usage"]["input_tokens"] == 10_000 and out["usage"]["cost_usd_est"] == pytest.approx(0.041, abs=1e-4)
