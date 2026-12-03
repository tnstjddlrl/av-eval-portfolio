"""FastAPI 관제 서버: GET /health, WS /live.

연결 하나 = 세션 하나. 첫 메시지(start 또는 resume) → 세션 시작 → 보내기·받기·시계 세 작업을 함께 돌린다.
클라이언트가 끊기거나 세션이 끝나면 실행 프로세스를 모두 닫는다.
"""
from __future__ import annotations

import asyncio
import logging
import time
from collections import defaultdict, deque
from collections.abc import Callable
from dataclasses import dataclass, field

import anyio
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from avp.live.outbox import Outbox
from avp.live.protocol import (ALLOWED_ORIGINS, FIRST_MSG_TIMEOUT_S, LIVE_SCHEMA, MAX_MSG_BYTES, MAX_RUNS, MAX_SESSIONS,
                               RATE_LIMIT, TICK_S, ProtocolError, error_msg, parse_client, pong_msg, validate_resume)
from avp.live.run import LiveScene
from avp.live.session import LiveSession


class RateLimiter:
    """키(접속 주소)마다 window_s 동안 limit번까지. 한 서버 프로세스 메모리 안의 기록이다."""

    def __init__(self, limit: int, window_s: float, clock: Callable[[], float] = time.monotonic):
        self.limit, self.window_s, self.clock = limit, window_s, clock
        self._hits: dict[str, deque] = defaultdict(deque)

    def allow(self, key: str) -> bool:
        now = self.clock()
        q = self._hits[key]
        while q and q[0] <= now - self.window_s:
            q.popleft()
        if len(q) >= self.limit:
            return False
        q.append(now)
        return True


@dataclass
class LiveConfig:
    scenes: list[LiveScene]
    factory: Callable
    origins: tuple[str, ...] = ALLOWED_ORIGINS
    max_sessions: int = MAX_SESSIONS
    rate: tuple[int, float] = RATE_LIMIT
    tick_s: float = TICK_S
    first_msg_timeout_s: float = FIRST_MSG_TIMEOUT_S
    clock: Callable[[], float] = field(default=time.monotonic)


async def _receive_text(ws: WebSocket) -> str | bytes | None:
    """텍스트든 바이너리든 받는다. 끊기면 None."""
    msg = await ws.receive()
    if msg["type"] == "websocket.disconnect":
        return None
    return msg.get("text") if msg.get("text") is not None else (msg.get("bytes") or b"")


def create_app(config: LiveConfig) -> FastAPI:
    app = FastAPI(title="avp live", docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(CORSMiddleware, allow_origins=list(config.origins), allow_methods=["GET"])
    limiter = RateLimiter(config.rate[0], config.rate[1], config.clock)
    presets = {s.scene_id: s for s in config.scenes}
    open_sessions = {"n": 0}

    @app.get("/health")
    def health() -> dict:
        return {"ok": True, "schema": LIVE_SCHEMA, "busy": open_sessions["n"] >= config.max_sessions, "driver": "v2"}

    @app.websocket("/live")
    async def live(ws: WebSocket) -> None:
        origin = ws.headers.get("origin")
        if origin is not None and origin not in config.origins:
            await ws.close(code=1008)
            return
        await ws.accept()

        async def refuse(code: str, message: str) -> None:
            await ws.send_json(error_msg(code, message))
            await ws.close()

        try:
            raw = await asyncio.wait_for(_receive_text(ws), config.first_msg_timeout_s)
        except asyncio.TimeoutError:
            await refuse("timeout", f"첫 메시지(start 또는 resume)가 {config.first_msg_timeout_s:g}초 안에 오지 않았습니다")
            return
        if raw is None:
            return
        try:
            kind, payload = parse_client(raw)
            if kind not in ("start", "resume"):
                raise ProtocolError("bad_request", "처음에는 start나 resume을 보내야 합니다")
            if kind == "resume":
                validate_resume(payload, list(presets))
        except ProtocolError as e:
            await refuse(e.code, e.message)
            return
        if open_sessions["n"] >= config.max_sessions:  # 자리가 없어 거절한 것은 횟수에 넣지 않는다
            await refuse("busy", f"동시에 돌릴 수 있는 관제 세션({config.max_sessions}개)이 모두 쓰이는 중입니다")
            return
        if not limiter.allow(ws.client.host if ws.client else "?"):
            await refuse("rate_limited", f"같은 주소에서 {config.rate[1]:g}초에 {config.rate[0]}번까지 시작할 수 있습니다")
            return

        open_sessions["n"] += 1
        outbox = Outbox()
        scenes = config.scenes[:MAX_RUNS] if kind == "start" else [presets[s] for s in payload.scenes]
        session = LiveSession(scenes, config.factory, outbox, tick_s=config.tick_s)
        tasks: list[asyncio.Task] = []
        log = logging.getLogger("avp.live")

        # 보내기·받기를 시작·빨리 감기보다 먼저 띄운다: 이어받기가 몇 초 걸려도 pong이 나가 화면이 끊지 않고,
        # 그 사이 클라이언트가 끊기면 받기 작업이 알아채 빨리 감기를 멈추고 프로세스를 닫는다(최종 검토 C1)
        async def sender() -> None:
            while (msg := await outbox.get()) is not None:
                await ws.send_json(msg)
            await ws.close(code=1000)

        async def receiver() -> None:
            while (data := await _receive_text(ws)) is not None:
                try:
                    k, p = parse_client(data)
                    if k == "command":
                        session.command(p)
                    elif k == "ping":
                        outbox.put(pong_msg(p))
                    else:
                        raise ProtocolError("bad_request", "이미 세션이 열려 있습니다")
                except ProtocolError as e:
                    outbox.put(error_msg(e.code, e.message))
                except Exception:  # 마지막 방어: 메시지 하나 때문에 세션이 이유 없이 닫히지 않게
                    log.exception("관제 메시지 처리 오류")
                    outbox.put(error_msg("bad_request", "메시지를 처리하지 못했습니다"))

        async def runner() -> None:
            try:
                if kind == "start":
                    await session.start()
                else:
                    await session.resume(payload)
            except ProtocolError as e:
                outbox.put(error_msg(e.code, e.message))
                outbox.close()
                return
            except Exception as e:  # 시뮬레이터 프로세스를 못 띄운 경우 등 — 이유를 남기고 끝낸다
                log.exception("관제 세션 시작 오류")
                outbox.put(error_msg("sim_error", f"시뮬레이터를 준비하지 못했습니다: {e}"))
                outbox.close()
                return
            try:
                await session.run()
            except Exception as e:  # 시뮬레이터 오류도 화면에 이유를 남기고 끝낸다
                log.exception("관제 세션 오류")
                outbox.put(error_msg("sim_error", f"시뮬레이션 오류로 세션을 끝냅니다: {e}"))
                outbox.close()

        try:
            tasks = [asyncio.create_task(f()) for f in (sender, receiver, runner)]
            await asyncio.wait(tasks[:2], return_when=asyncio.FIRST_COMPLETED)
        except WebSocketDisconnect:
            pass
        finally:
            # 서버가 이 처리기를 취소해도(종료·테스트 클라이언트) 실행 프로세스는 반드시 닫는다 — 고아 MetaDrive 방지
            with anyio.CancelScope(shield=True):
                for t in tasks:
                    t.cancel()
                await asyncio.gather(*tasks, return_exceptions=True)
                await session.close()
                open_sessions["n"] -= 1
                try:  # 보내기 작업이 닫기 전에 끝났으면(받기 쪽 종료 등) 여기서 닫는다
                    await ws.close(code=1000)
                except Exception:
                    pass

    return app


# WebSocket 한 메시지의 최대 크기(바이트). 이보다 크면 uvicorn이 메모리에 다 받기 전에 연결을 끊는다(1009).
# 64KB~1MB 사이는 받아서 "메시지가 너무 깁니다"로 그 메시지만 거절한다.
WS_MAX_BYTES = 16 * MAX_MSG_BYTES


def serve(scenes: list[LiveScene], host: str, port: int, factory: Callable | None = None) -> None:
    """로컬 관제 서버를 띄운다(python -m avp live serve)."""
    import uvicorn

    if factory is None:
        from avp.live.handle import ProcessRunHandle

        factory = ProcessRunHandle
    uvicorn.run(create_app(LiveConfig(scenes, factory)), host=host, port=port, log_level="warning",
                ws_max_size=WS_MAX_BYTES)
