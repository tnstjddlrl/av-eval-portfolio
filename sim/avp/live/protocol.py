"""실시간 관제 메시지 형식, 상수, 클라이언트 입력 검증.

서버 → 클라이언트: ready, map, frame, ack, event, pong, error, end
클라이언트 → 서버: start, resume, command, ping
frame의 ego·others·plan 행은 결과 파일과 같은 함수로 만든다(프레임 형식은 하나, avp.frames).
"""
from __future__ import annotations

import json
import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

from avp.frames import Frame, agent_row, ego_row, plan_rows
from avp.sim.env import DT

LIVE_SCHEMA = "avp.live/1"
RECORDING_SCHEMA = "avp.live-recording/1"

MAX_RUNS = 4  # 한 세션에서 동시에 돌리는 실행 수
MAX_SESSIONS = 2  # 한 서버에서 동시에 열 수 있는 세션 수
TICK_S = DT  # 서버 시계 한 틱 = 시뮬레이션 한 프레임 (0.1초)
RUN_LIMIT_S = 90.0  # 실행 하나의 시간 제한(시뮬레이션 시간)
RUN_LIMIT_FRAMES = round(RUN_LIMIT_S / DT)
MAX_COMMANDS = 50  # 한 세션에서 받는 명령 수(수락 + 대기) — 이어받기 요청 크기의 상한도 된다
SPEED_KMH = (10.0, 60.0)  # 목표 속도 명령 범위
STOP_DECEL = 3.0  # 정지 명령의 감속도 m/s²
STOPPED_SPEED = 0.3  # 이 속도 아래면 '정지함'
RISK_TTC_S = 2.0  # 앞차까지 충돌 예상 시간이 이보다 짧으면 '충돌 위험'
RISK_REARM_S = 3.0  # 이보다 길어지면 다음 '충돌 위험'을 다시 낼 수 있다
RATE_LIMIT = (6, 60.0)  # 같은 주소에서 start·resume 6회 / 60초
FIRST_MSG_TIMEOUT_S = 10.0
MAX_MSG_BYTES = 65536
DEFAULT_PORT = 8765
ALLOWED_ORIGINS = (
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:4173",
    "http://localhost:4174",
    "https://av-eval-portfolio.vercel.app",
)
MAX_ID_LEN = 32

CommandName = Literal["stop", "resume", "set_speed"]
COMMAND_NAMES = ("stop", "resume", "set_speed")
RunState = Literal["driving", "stopping", "stopped", "ended"]


@dataclass(frozen=True)
class Command:
    id: str
    run: int
    name: CommandName
    value: float | None = None  # set_speed만: km/h
    k: int | None = None  # 이어받기 기록에서만: 서버가 적용한 프레임 번호


@dataclass(frozen=True)
class ResumeRequest:
    session_id: str
    scenes: tuple[str, ...]
    commands: tuple[Command, ...]
    last_k: tuple[int, ...]


class ProtocolError(ValueError):
    """잘못된 클라이언트 메시지. code는 error 메시지의 code(bad_request, bad_resume …)."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def _bad(message: str) -> ProtocolError:
    return ProtocolError("bad_request", message)


def _reject_constant(name: str):
    raise _bad("숫자가 아닌 값(NaN·Infinity)은 받을 수 없습니다")


def _is_int(v) -> bool:
    return type(v) is int  # bool 제외


def _is_number(v) -> bool:
    try:
        return type(v) in (int, float) and math.isfinite(v)
    except OverflowError:  # float로 바꿀 수 없을 만큼 큰 정수
        return False


def _command(d: dict, with_k: bool) -> Command:
    cid = d.get("id")
    if not isinstance(cid, str) or not 0 < len(cid) <= MAX_ID_LEN:
        raise _bad(f"명령 id는 1~{MAX_ID_LEN}자 문자열이어야 합니다")
    run = d.get("run")
    if not _is_int(run):
        raise _bad("명령의 run은 정수여야 합니다")
    name = d.get("name")
    if name not in COMMAND_NAMES:
        raise _bad("알 수 없는 명령입니다")
    value = None
    if name == "set_speed":
        value = d.get("value")
        if not _is_number(value):
            raise _bad("목표 속도는 숫자(km/h)여야 합니다")
        value = float(value)
    k = None
    if with_k:
        k = d.get("k")
        if k is not None and not _is_int(k):
            raise _bad("명령의 k는 정수여야 합니다")
    return Command(cid, run, name, value, k)


def parse_client(raw: str | bytes) -> tuple[str, object]:
    """클라이언트 메시지의 구조·타입 검사. 값의 범위는 check_command / validate_resume가 본다."""
    size = len(raw) if isinstance(raw, bytes) else len(raw.encode("utf-8", "surrogatepass"))
    if size > MAX_MSG_BYTES:
        raise _bad(f"메시지가 너무 깁니다({MAX_MSG_BYTES // 1024}KB까지)")
    try:
        d = json.loads(raw, parse_constant=_reject_constant)
    except ProtocolError:
        raise
    except (ValueError, UnicodeDecodeError):
        raise _bad("JSON 메시지가 아닙니다") from None
    except RecursionError:  # 깊게 중첩된 배열·객체
        raise _bad("메시지가 너무 깊게 중첩되어 있습니다") from None
    if not isinstance(d, dict):
        raise _bad("메시지는 JSON 객체여야 합니다")
    kind = d.get("type")
    if kind == "start":
        return "start", None
    if kind == "ping":
        pid = d.get("id")
        if not _is_int(pid):
            raise _bad("ping id는 정수여야 합니다")
        return "ping", pid
    if kind == "command":
        return "command", _command(d, with_k=False)
    if kind == "resume":
        session = d.get("session")
        if not isinstance(session, dict):
            raise _bad("이어받기에 session이 없습니다")
        sid, scenes = session.get("id"), session.get("scenes")
        if not isinstance(sid, str) or not 0 < len(sid) <= MAX_ID_LEN:
            raise _bad("session id가 올바르지 않습니다")
        if not isinstance(scenes, list) or not all(isinstance(s, str) for s in scenes):
            raise _bad("session scenes는 문자열 목록이어야 합니다")
        cmds, last_k = d.get("commands"), d.get("last_k")
        if not isinstance(cmds, list) or not all(isinstance(c, dict) for c in cmds):
            raise _bad("commands는 명령 목록이어야 합니다")
        if not isinstance(last_k, list) or not all(_is_int(k) for k in last_k):
            raise _bad("last_k는 정수 목록이어야 합니다")
        return "resume", ResumeRequest(sid, tuple(scenes), tuple(_command(c, with_k=True) for c in cmds),
                                       tuple(last_k))
    raise _bad("알 수 없는 메시지 종류입니다")


def check_command(cmd: Command, n_runs: int) -> str | None:
    """형식이 맞는 명령의 값 검사 → 거절 사유(한국어) 또는 None. 세션이 ack 거절로 보낸다."""
    if not 0 <= cmd.run < n_runs:
        return "없는 실행입니다"
    if cmd.name == "set_speed":
        lo, hi = SPEED_KMH
        if cmd.value is None or not lo <= cmd.value <= hi:
            return f"목표 속도는 {lo:g}~{hi:g}km/h 사이여야 합니다"
    return None


def validate_resume(req: ResumeRequest, preset_ids: Sequence[str]) -> None:
    """이어받기 요청이 이 서버에서 만들 수 있었던 세션인지 확인. 아니면 ProtocolError('bad_resume')."""
    def bad(msg: str) -> ProtocolError:
        return ProtocolError("bad_resume", msg)

    n = len(req.scenes)
    if not 0 < n <= MAX_RUNS:
        raise bad(f"장면은 1~{MAX_RUNS}개여야 합니다")
    if any(s not in preset_ids for s in req.scenes):
        raise bad("이 서버의 관제 장면 목록에 없는 장면입니다")
    if len(req.last_k) != n:
        raise bad("last_k 수가 장면 수와 다릅니다")
    if any(not -1 <= k <= RUN_LIMIT_FRAMES for k in req.last_k):  # -1 = 아직 프레임을 하나도 받지 못함
        raise bad(f"last_k는 -1~{RUN_LIMIT_FRAMES} 사이여야 합니다")
    if len(req.commands) > MAX_COMMANDS:
        raise bad(f"명령 기록은 {MAX_COMMANDS}개까지입니다")
    if len({c.id for c in req.commands}) != len(req.commands):
        raise bad("같은 명령 id가 두 번 있습니다")
    for c in req.commands:
        reason = check_command(c, n)
        if reason:
            raise bad(f"명령 기록 {c.id}: {reason}")
        if c.k is None or not 0 <= c.k <= req.last_k[c.run]:
            raise bad(f"명령 기록 {c.id}: 적용 프레임이 받은 범위 밖입니다")


# ── 서버 → 클라이언트 메시지 ────────────────────────────────────────────────

def ready_msg(session_id: str, scenes: Sequence, driver: tuple[str, str],
              resumed_from: Sequence[int] | None) -> dict:
    """scenes: LiveScene 목록 (scene_id, density, seed, reason)."""
    return {
        "type": "ready", "schema": LIVE_SCHEMA,
        "session": {"id": session_id, "scenes": [s.scene_id for s in scenes]},
        "driver": {"name": driver[0], "version": driver[1]},
        "runs": [{"run": i, "scene_id": s.scene_id, "density": s.density, "seed": s.seed, "reason": s.reason}
                 for i, s in enumerate(scenes)],
        "limits": {"run_s": RUN_LIMIT_S, "tick_ms": round(TICK_S * 1000), "speed_kmh": list(SPEED_KMH),
                   "max_commands": MAX_COMMANDS},
        "resumed_from": None if resumed_from is None else list(resumed_from),
    }


def map_msg(run: int, map_json: dict) -> dict:
    return {"type": "map", "run": run, "map": map_json}


def frame_msg(run: int, k: int, frame: Frame, state: str, v_target_kmh: float, progress: float) -> dict:
    return {
        "type": "frame", "run": run, "k": k, "t": round(k * DT, 2),
        "ego": ego_row(frame.ego), "others": [agent_row(a) for a in frame.others], "plan": plan_rows(frame.plan),
        "state": state, "v_target_kmh": round(float(v_target_kmh), 1), "progress": round(float(progress), 3),
    }


def ack_ok(cmd: Command, k: int) -> dict:
    return {"type": "ack", "id": cmd.id, "run": cmd.run, "accepted": True, "k": k}


def ack_reject(cmd: Command, reason: str) -> dict:
    return {"type": "ack", "id": cmd.id, "run": cmd.run, "accepted": False, "reason": reason}


def event_msg(run: int, k: int, kind: str, **fields) -> dict:
    return {"type": "event", "run": run, "k": k, "t": round(k * DT, 2), "kind": kind, **fields}


def pong_msg(pid: int) -> dict:
    return {"type": "pong", "id": pid}


def error_msg(code: str, message: str) -> dict:
    return {"type": "error", "code": code, "message": message}


def end_msg(stats: dict) -> dict:
    return {"type": "end", "reason": "done", "stats": stats}
