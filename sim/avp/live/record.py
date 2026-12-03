"""녹화본: 관제 세션 하나를 시계 없이 끝까지 돌리며 서버가 보낸 메시지를 그대로 기록한다.

사이트(서버 없음)는 이 파일을 같은 메시지 처리기로 재생한다. at_ms = 그 메시지를 낸 틱 × 100(시뮬레이션 시간)이라
같은 입력이면 같은 파일이 나온다. 정해진 명령(SCRIPT)으로 수락·거절·정지·재개를 함께 담는다.
"""
from __future__ import annotations

import importlib.metadata
from collections.abc import Callable, Sequence

from avp.live.outbox import Outbox
from avp.live.protocol import RECORDING_SCHEMA, TICK_S, Command
from avp.live.run import LiveScene
from avp.live.session import LiveSession

TICK_MS = round(TICK_S * 1000)

# (틱, 명령). 실제 녹화는 장면 4개: 범위 밖 목표 속도(거절) → 목표 속도 30 → 정지 → 다시 정지(거절) → 재개
SCRIPT: tuple[tuple[int, Command], ...] = (
    (50, Command("r1", 0, "set_speed", 90.0)),
    (80, Command("r2", 1, "set_speed", 30.0)),
    (120, Command("r3", 2, "stop")),
    (130, Command("r4", 2, "stop")),
    (200, Command("r5", 2, "resume")),
)
# 웹 시험용 픽스처(실행 2개)
FIXTURE_SCRIPT: tuple[tuple[int, Command], ...] = (
    (50, Command("f1", 0, "set_speed", 90.0)),
    (80, Command("f2", 1, "set_speed", 30.0)),
    (120, Command("f3", 1, "stop")),
    (130, Command("f4", 1, "stop")),
    (200, Command("f5", 1, "resume")),
)


class RecordingOutbox(Outbox):
    """버리는 것 없이 모든 메시지를 (틱 시각, 메시지)로 남긴다."""

    def __init__(self, clock_ms: Callable[[], int]):
        super().__init__()
        self.clock_ms = clock_ms
        self.entries: list[dict] = []

    def put(self, msg) -> None:
        self.entries.append({"at_ms": self.clock_ms(), "dir": "in", "msg": msg})

    def put_frame(self, run: int, msg, keep: bool = False) -> None:
        self.put(msg)

    def close(self, final=None) -> None:
        if final is not None:
            self.put(final)


def command_json(c: Command) -> dict:
    d = {"type": "command", "id": c.id, "run": c.run, "name": c.name}
    if c.value is not None:
        d["value"] = c.value
    return d


async def record_session(scenes: Sequence[LiveScene], factory, script=SCRIPT,
                         code_commit: str | None = None) -> dict:
    holder: dict = {}
    box = RecordingOutbox(lambda: holder["s"].tick * TICK_MS)
    session = LiveSession(scenes, factory, box, tick_s=0, session_id="recording")
    holder["s"] = session
    by_tick: dict[int, list[Command]] = {}
    for t, c in script:
        by_tick.setdefault(t, []).append(c)

    def on_tick(t: int) -> None:
        for c in by_tick.get(t, []):
            box.entries.append({"at_ms": t * TICK_MS, "dir": "out", "msg": command_json(c)})
            session.command(c)

    await session.start()
    try:
        await session.run(on_tick)
    finally:
        await session.close()
    if code_commit is None:
        from avp.runner import code_version

        code_commit = code_version()
    h0 = session.handles[0]
    return {
        "schema": RECORDING_SCHEMA,
        "code_commit": code_commit,
        "metadrive_version": importlib.metadata.version("metadrive-simulator"),
        "driver": {"name": h0.driver_name, "version": h0.driver_version},
        "entries": box.entries,
    }


def fake_recording() -> dict:
    """MetaDrive 없이 만드는 녹화본: 장난감 실행(FakeRun) 2개 + FIXTURE_SCRIPT. 웹 시험 픽스처와 같다."""
    import asyncio

    from avp.live.fake import FakeRun
    from avp.live.handle import LocalRunHandle

    scenes = [LiveScene("fixture-dev-low-00000", "low", 0, "픽스처 · 장난감 실행 1"),
              LiveScene("fixture-dev-mid-00001", "mid", 1, "픽스처 · 장난감 실행 2")]
    return asyncio.run(record_session(scenes, lambda s, r: LocalRunHandle(FakeRun(s, r)), FIXTURE_SCRIPT,
                                      code_commit="fixture"))
