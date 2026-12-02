"""에이전트 테스트용 가짜 Claude 클라이언트(키·네트워크 불필요). 정해 둔 응답을 차례로 돌려주고 요청을 기록한다."""
import json
from types import SimpleNamespace as NS

from avp.agent.loop import MODEL


def usage(i=100, o=50, cw=0, cr=0):
    return NS(input_tokens=i, output_tokens=o, cache_creation_input_tokens=cw, cache_read_input_tokens=cr)


def tool(name, args, tid):
    return NS(type="tool_use", id=tid, name=name, input={**args, "purpose": f"{name} 확인"})


def resp(blocks, stop="tool_use", u=None):
    return NS(content=blocks, stop_reason=stop, model=MODEL, usage=u or usage())


def final(report):
    return resp([NS(type="thinking", thinking=""), NS(type="text", text=json.dumps(report, ensure_ascii=False))],
                stop="end_turn")


class FakeClient:
    def __init__(self, script, api_key=None):
        self.script = list(script)
        self.requests = []
        self.api_key = api_key  # 실제 SDK처럼 키를 품고 있다 — 키가 파일·출력으로 새지 않는지 시험하려고
        self.beta = NS(messages=NS(create=self._create))

    def _create(self, **kw):
        self.requests.append({**kw, "messages": list(kw["messages"])})
        return self.script.pop(0)
