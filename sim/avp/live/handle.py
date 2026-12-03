"""세션이 실행 하나를 다루는 손잡이.

- LocalRunHandle: 같은 프로세스에서 바로 부른다(FakeRun, 시험).
- ProcessRunHandle: 실행마다 프로세스 하나(spawn). MetaDrive 엔진은 프로세스당 하나만 만들 수 있어서다.
  부모는 Pipe로 ("start" | "replay" | "step" | "close", 인자)를 보내고 결과를 받는다.
"""
from __future__ import annotations

import asyncio
import multiprocessing
from collections.abc import Callable, Sequence
from dataclasses import asdict
from typing import Protocol

from avp.live.protocol import Command, ProtocolError
from avp.live.run import LiveScene, StepResult


class RunHandle(Protocol):
    driver_name: str
    driver_version: str

    async def start(self) -> dict: ...
    async def replay(self, cmds: Sequence[Command], until_k: int) -> str | None: ...
    async def step(self, cmds: Sequence[Command]) -> StepResult: ...
    async def close(self) -> None: ...


HandleFactory = Callable[[LiveScene, int], RunHandle]


class LocalRunHandle:
    def __init__(self, run_obj):
        self.run_obj = run_obj
        self.driver_name = run_obj.driver_name
        self.driver_version = run_obj.driver_version
        self.closed = False

    async def start(self) -> dict:
        m = self.run_obj.start()
        self.driver_name, self.driver_version = self.run_obj.driver_name, self.run_obj.driver_version
        return m

    async def replay(self, cmds, until_k):
        return self.run_obj.replay(cmds, until_k)

    async def step(self, cmds):
        return self.run_obj.step(list(cmds))

    async def close(self) -> None:
        if not self.closed:
            self.closed = True
            self.run_obj.close()


def _worker(conn, scene: dict, run: int, driver_name: str) -> None:
    """자식 프로세스: LiveRun 하나를 맡아 부모의 요청을 차례로 처리한다."""
    from avp.live.run import LiveRun

    r = LiveRun(LiveScene(**scene), run, driver_name)
    try:
        while True:
            try:
                op, args = conn.recv()
            except EOFError:
                return
            try:
                if op == "start":
                    out = {"map": r.start(), "driver": [r.driver_name, r.driver_version]}
                elif op == "replay":
                    out = r.replay([Command(**c) for c in args[0]], args[1])
                elif op == "step":
                    out = r.step([Command(**c) for c in args])
                elif op == "close":
                    conn.send(("ok", None))
                    return
                else:
                    raise ValueError(f"알 수 없는 요청 {op}")
                conn.send(("ok", out))
            except ProtocolError as e:
                conn.send(("error", e.code, e.message))
            except Exception as e:  # 시뮬레이터 오류는 부모에게 넘기고 계속 듣는다
                conn.send(("error", "sim_error", f"{type(e).__name__}: {e}"))
    finally:
        r.close()


class ProcessRunHandle:
    def __init__(self, scene: LiveScene, run: int, driver_name: str = "v2"):
        ctx = multiprocessing.get_context("spawn")
        self._conn, child = ctx.Pipe()
        self.process = ctx.Process(target=_worker, args=(child, asdict(scene), run, driver_name), daemon=True)
        self.process.start()
        child.close()
        self.driver_name, self.driver_version = driver_name, "?"
        self._busy = False
        self.closed = False

    async def _call(self, op: str, args=None):
        if self.closed:
            raise RuntimeError("닫힌 실행입니다")
        # 답을 받기 전에 취소되면 _busy는 참으로 남는다 — 자식은 아직 그 요청을 처리 중이므로 close()가 기다리지 않고 끝낸다
        self._busy = True
        self._conn.send((op, args))
        reply = await asyncio.to_thread(self._conn.recv)
        self._busy = False
        if reply[0] == "error":
            raise ProtocolError(reply[1], reply[2])
        return reply[1]

    async def start(self) -> dict:
        out = await self._call("start")
        self.driver_name, self.driver_version = out["driver"]
        return out["map"]

    async def replay(self, cmds, until_k):
        return await self._call("replay", ([asdict(c) for c in cmds], until_k))

    async def step(self, cmds):
        return await self._call("step", [asdict(c) for c in cmds])

    async def close(self) -> None:
        """자식을 끝낸다. 빨리 감기처럼 바쁜 중이면 기다리지 않고 바로 끝낸다(고아 프로세스 방지)."""
        first = not self.closed
        self.closed = True  # 두 번째 호출(앞 호출이 취소된 경우 등)도 아래에서 살아 있으면 끝낸다
        if first and not self._busy and self.process.is_alive():
            try:
                self._conn.send(("close", None))
                await asyncio.to_thread(self.process.join, 1.0)
            except (OSError, ValueError):
                pass
        if self.process.is_alive():
            self.process.terminate()
            await asyncio.to_thread(self.process.join, 2.0)
        if self.process.is_alive():
            self.process.kill()
            await asyncio.to_thread(self.process.join, 1.0)
        if not self._conn.closed:
            self._conn.close()
