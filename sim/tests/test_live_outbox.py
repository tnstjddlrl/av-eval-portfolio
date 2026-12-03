"""역압 Outbox: 프레임은 실행마다 최신 것만, 제어 메시지는 순서대로·버리지 않음."""
import asyncio

from avp.live.outbox import Outbox


def _drain(box: Outbox) -> list:
    out = []
    while (m := box.get_nowait()) is not None:
        out.append(m)
    return out


def test_frames_latest_wins_per_run():
    box = Outbox()
    box.put_frame(0, "f0a")
    box.put_frame(0, "f0b")
    box.put_frame(1, "f1")
    assert _drain(box) == ["f0b", "f1"]
    assert box.dropped == 1


def test_control_before_frames_and_never_dropped():
    box = Outbox()
    box.put_frame(0, "f")
    box.put("ack1")
    box.put("ack2")
    assert _drain(box) == ["ack1", "ack2", "f"]
    assert box.dropped == 0


def test_close_final_after_drain():
    async def go():
        box = Outbox()
        box.put_frame(0, "f")
        box.put("ev")
        box.close("end")
        return [await box.get() for _ in range(4)]

    assert asyncio.run(go()) == ["ev", "f", "end", None]


def test_get_waits_until_put():
    async def go():
        box = Outbox()
        task = asyncio.create_task(box.get())
        await asyncio.sleep(0.01)
        assert not task.done()
        box.put_frame(2, "late")
        return await asyncio.wait_for(task, 1.0)

    assert asyncio.run(go()) == "late"


def test_kept_frames_are_not_replaced():
    """실행의 마지막 프레임(끝 순간)은 다음 프레임이 와도 버리지 않는다."""
    box = Outbox()
    box.put_frame(0, "f8")
    box.put_frame(0, "f9", keep=True)
    box.put_frame(0, "f10", keep=True)
    box.put_frame(1, "g")
    assert _drain(box) == ["f9", "f10", "g"]
    assert box.dropped == 1
