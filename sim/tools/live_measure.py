"""관제 서버 측정: 세션 시작, 이어받기 빨리 감기(last_k=300), 실시간 세션 30초의 틱 지연.

실행: cd sim && uv run python tools/live_measure.py  (결과: docs/measurements/2026-12-03-live-monitoring.md)
"""
import asyncio
import platform
import time

from avp.live.handle import ProcessRunHandle
from avp.live.outbox import Outbox
from avp.live.protocol import Command, ResumeRequest
from avp.live.scenes import load_preset
from avp.live.session import LiveSession


def step_times() -> None:
    """실행 하나의 한 프레임(운전자 계산 + 프레임 추출 + 시뮬레이터 한 스텝) 시간, 장면마다 처음 300프레임."""
    from avp.live.run import LiveRun

    for sc in load_preset():
        r = LiveRun(sc, 0)
        r.start()
        ms = []
        for _ in range(300):
            t0 = time.perf_counter()
            res = r.step([])
            ms.append((time.perf_counter() - t0) * 1000)
            if res["ended"]:
                break
        r.close()
        ms.sort()
        print(f"한 프레임 {sc.scene_id}: 평균 {sum(ms) / len(ms):.1f}ms · p95 {ms[int(0.95 * len(ms))]:.1f}ms ({len(ms)}프레임)")


async def main():
    scenes = load_preset()
    print(f"환경: {platform.machine()} · macOS {platform.mac_ver()[0]} · Python {platform.python_version()}")
    step_times()
    for trial in range(3):
        box = Outbox()
        s = LiveSession(scenes, ProcessRunHandle, box, tick_s=0)
        t0 = time.perf_counter()
        await s.start()
        t_start = time.perf_counter() - t0
        await s.close()
        box2 = Outbox()
        s2 = LiveSession(scenes, ProcessRunHandle, box2, tick_s=0)
        req = ResumeRequest("m", tuple(x.scene_id for x in scenes), (Command("a", 2, "stop", k=120),), (300, 300, 300, 300))
        t0 = time.perf_counter()
        await s2.resume(req)
        t_resume = time.perf_counter() - t0
        await s2.close()
        print(f"시도 {trial + 1}: 세션 시작(프로세스 4개 + MetaDrive 준비) {t_start:.2f}초 · 이어받기(last_k=300, 4실행) {t_resume:.2f}초")
    box = Outbox()
    s = LiveSession(scenes, ProcessRunHandle, box, tick_s=0.1)
    await s.start()

    task = asyncio.create_task(s.run())
    await asyncio.sleep(30)
    task.cancel()
    late = sorted(s._late_ms)
    p = lambda q: late[min(len(late) - 1, int(q * len(late)))]
    print(f"실시간 세션 30초({len(late)}틱, 4실행): 틱 지연 중앙값 {p(0.5):.1f}ms · p95 {p(0.95):.1f}ms · 최대 {late[-1]:.1f}ms · "
          f"버린 프레임 {box.dropped}(읽는 쪽 없음 → 실행마다 최신 1개만 남김)")
    await s.close()


if __name__ == "__main__":
    asyncio.run(main())
