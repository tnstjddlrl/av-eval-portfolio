"""관제 세션: 실행 여러 개를 0.1초 시계 하나로 함께 진행하고, 명령을 받아 다음 프레임 경계에서 적용한다.

서버는 세션 상태를 따로 저장하지 않는다. 연결이 끊기면 클라이언트가 (장면, 수락된 명령과 그 k, 실행별 마지막 k)를 보내고,
resume()이 결정론적 시뮬레이션을 그 지점까지 빨리 감아 이어서 보낸다.
"""
from __future__ import annotations

import asyncio
import uuid
from collections.abc import Callable, Sequence

from avp.live.outbox import Outbox
from avp.live.protocol import (MAX_COMMANDS, TICK_S, Command, ResumeRequest, ack_reject, check_command, end_msg,
                               map_msg, ready_msg)
from avp.live.run import ENDED, LiveScene

NOT_READY = "준비 중입니다"
OVER_LIMIT = f"명령 한도({MAX_COMMANDS}개)를 넘었습니다"


def _p95(xs: list[float]) -> float:
    if not xs:
        return 0.0
    s = sorted(xs)
    return round(s[min(len(s) - 1, int(0.95 * len(s)))], 1)


class LiveSession:
    def __init__(self, scenes: Sequence[LiveScene], factory, outbox: Outbox, *, tick_s: float = TICK_S,
                 session_id: str | None = None):
        self.scenes = list(scenes)
        self.factory = factory
        self.outbox = outbox
        self.tick_s = tick_s
        self.session_id = session_id or uuid.uuid4().hex[:12]
        self.handles: list = []
        self.ready = False
        self.tick = 0
        self._queue: dict[int, list[Command]] = {}
        self._count = 0  # 수락됐거나 대기 중인 명령 수
        self._ended: set[int] = set()
        self._late_ms: list[float] = []
        self._closed = False

    async def _open(self) -> list[dict]:
        self.handles = []
        for i, s in enumerate(self.scenes):  # 하나씩 넣어 두어 중간에 실패해도 이미 띄운 것은 close()가 닫는다
            self.handles.append(self.factory(s, i))
        return list(await asyncio.gather(*(h.start() for h in self.handles)))

    def _announce(self, maps: list[dict], resumed_from) -> None:
        h0 = self.handles[0]
        self.outbox.put(ready_msg(self.session_id, self.scenes, (h0.driver_name, h0.driver_version), resumed_from))
        for i, m in enumerate(maps):
            self.outbox.put(map_msg(i, m))
        self.ready = True

    async def start(self) -> None:
        try:
            maps = await self._open()
        except BaseException:
            await self.close()
            raise
        self._announce(maps, None)

    async def resume(self, req: ResumeRequest) -> None:
        """req는 validate_resume을 통과한 것. 실행마다 기록된 명령으로 last_k까지 빨리 감는다."""
        self.session_id = req.session_id
        try:
            maps = await self._open()
            ended = await asyncio.gather(*(
                h.replay([c for c in req.commands if c.run == i], req.last_k[i]) for i, h in enumerate(self.handles)))
        except BaseException:
            await self.close()
            raise
        self._ended = {i for i, e in enumerate(ended) if e}
        self._count = len(req.commands)
        self.tick = max(req.last_k) + 1
        self._announce(maps, list(req.last_k))

    def command(self, cmd: Command) -> None:
        reason = None
        if not self.ready:
            reason = NOT_READY
        else:
            reason = check_command(cmd, len(self.scenes))
            if reason is None and cmd.run in self._ended:
                reason = ENDED
            if reason is None and self._count >= MAX_COMMANDS:
                reason = OVER_LIMIT
        if reason:
            self.outbox.put(ack_reject(cmd, reason))
            return
        self._count += 1
        self._queue.setdefault(cmd.run, []).append(cmd)

    async def run(self, on_tick: Callable[[int], None] | None = None) -> None:
        loop = asyncio.get_running_loop()
        t0 = loop.time()
        n = 0
        while len(self._ended) < len(self.handles):
            if self.tick_s > 0:
                target = t0 + n * self.tick_s
                delay = target - loop.time()
                if delay > 0:
                    await asyncio.sleep(delay)
                # 지연 = 이 틱을 실제로 시작한 시각 − 목표 시각 (앞 틱이 넘친 것 + 잠에서 늦게 깬 것)
                self._late_ms.append(max(0.0, loop.time() - target) * 1000.0)
            else:
                await asyncio.sleep(0)  # 시계 없이 돌 때도 받기·보내기 작업에 차례를 준다
            if on_tick:
                on_tick(self.tick)
            active = [i for i in range(len(self.handles)) if i not in self._ended]
            batches = {i: self._queue.pop(i, []) for i in active}
            results = await asyncio.gather(*(self.handles[i].step(batches[i]) for i in active))
            for i, res in zip(active, results):
                for a in res["acks"]:
                    if not a["accepted"]:
                        self._count -= 1
                    self.outbox.put(a)
                for e in res["events"]:
                    self.outbox.put(e)
                last = res["ended"] is not None
                for f in res["frames"]:
                    self.outbox.put_frame(i, f, keep=last)
                if last:
                    self._ended.add(i)
            self.tick += 1
            n += 1
        self.outbox.close(end_msg({"ticks": n, "late_p95_ms": _p95(self._late_ms), "dropped": self.outbox.dropped}))

    async def close(self) -> None:
        """여러 번 불러도 된다. 앞 호출이 취소돼 끝나지 못했어도 다시 부르면 마저 닫는다(핸들 close가 멱등)."""
        self._closed = True
        await asyncio.gather(*(h.close() for h in self.handles), return_exceptions=True)
