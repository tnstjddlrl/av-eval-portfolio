"""보낼 메시지 대기열 — 느린 클라이언트 때문에 시뮬레이션이 밀리지 않게 하는 역압 처리.

- 제어 메시지(ready·map·ack·event·pong·error)는 순서대로 모두 보낸다.
- 프레임은 실행마다 최신 것 하나만 남긴다. 클라이언트가 늦으면 중간 프레임을 건너뛰고(dropped),
  클라이언트는 k가 건너뛴 것을 보고 '건너뛴 프레임' 수를 표시한다.
- 실행이 끝나는 순간의 프레임(keep=True)은 버리지 않는다 — 충돌·도착 위치가 화면에 꼭 남아야 한다.
- 제어 메시지가 프레임보다 먼저 나가므로, 프레임 k에 적용한 명령의 ack는 늘 그 프레임보다 먼저 도착한다.
"""
from __future__ import annotations

import asyncio
from collections import deque


class Outbox:
    def __init__(self) -> None:
        self._control: deque = deque()
        self._frames: dict[int, list] = {}  # 실행 번호 → [(프레임, keep)] (삽입 순서 = 보내는 순서)
        self._final: object | None = None
        self._closed = False
        self._finished = False
        self._wake = asyncio.Event()
        self.dropped = 0

    def put(self, msg) -> None:
        self._control.append(msg)
        self._wake.set()

    def put_frame(self, run: int, msg, keep: bool = False) -> None:
        pending = self._frames.pop(run, [])  # 다시 넣어 순서를 뒤로 — 다른 실행의 오래된 프레임이 먼저 나간다
        kept = [p for p in pending if p[1]]
        self.dropped += len(pending) - len(kept)
        self._frames[run] = kept + [(msg, keep)]
        self._wake.set()

    def close(self, final=None) -> None:
        """남은 것을 다 보낸 뒤 final(있으면)을 보내고, 그다음 get()은 None."""
        self._final = final
        self._closed = True
        self._wake.set()

    def get_nowait(self):
        if self._control:
            return self._control.popleft()
        if self._frames:
            run = next(iter(self._frames))
            pending = self._frames[run]
            msg = pending.pop(0)[0]
            if not pending:
                del self._frames[run]
            return msg
        if self._closed and not self._finished:
            self._finished = True
            if self._final is not None:
                return self._final
        return None

    async def get(self):
        while True:
            msg = self.get_nowait()
            if msg is not None or self._finished:
                return msg
            self._wake.clear()
            await self._wake.wait()
