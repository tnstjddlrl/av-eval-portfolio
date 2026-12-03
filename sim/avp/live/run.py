"""관제 실행 하나: 시뮬레이션을 한 프레임씩 진행하며 명령을 적용하고 이벤트를 낸다.

명령은 프레임 경계에서 적용한다. step(cmds)가 만드는 프레임 k의 행동부터 명령이 반영되고, 수락 응답(ack)에 k가 붙는다.
그래서 (장면, 명령과 그 k)만 있으면 같은 실행을 처음부터 다시 만들 수 있다(replay). 이것이 상태 없는 이어받기의 근거다.
"""
from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass, replace

from avp.control import accel_to_throttle
from avp.frames import Frame, map_to_json
from avp.live.protocol import (RISK_REARM_S, RISK_TTC_S, RUN_LIMIT_FRAMES, STOP_DECEL, STOPPED_SPEED, Command,
                               ProtocolError, ack_ok, ack_reject, event_msg, frame_msg)
from avp.sim.env import DT


@dataclass(frozen=True)
class LiveScene:
    scene_id: str
    density: str
    seed: int
    reason: str


StepResult = dict  # {"k", "acks", "events", "frames", "ended"}

ENDED = "이미 끝난 실행입니다"
ALREADY_STOPPED = "이미 정지 중입니다"
ALREADY_DRIVING = "이미 주행 중입니다"


class RunCore:
    """명령 검증·상태 전이·이벤트·끝 판정. 시뮬레이터 부분은 하위 클래스의 훅이 맡는다."""

    driver_name = "?"
    driver_version = "?"

    def __init__(self, scene: LiveScene, run: int):
        self.scene = scene
        self.run = run
        self.k = 0
        self.state = "driving"
        self.ended: str | None = None
        self._risk_armed = True

    # ── 하위 클래스 훅 ──
    def _start(self) -> dict: ...
    def _act(self) -> tuple[list[float], tuple | None]: ...
    def _brake(self, action: list[float]) -> list[float]: ...
    def _frame(self, k: int, plan) -> Frame: ...
    def _env_step(self, action: list[float]) -> str | None: ...  # 끝났으면 결과(outcome)
    def _speed(self) -> float: ...
    def _target_kmh(self) -> float: ...
    def _set_target_kmh(self, kmh: float) -> None: ...
    def _progress(self) -> float: ...
    def _lead(self) -> tuple[float, float] | None: ...  # (앞차까지 간격 m, 앞차 속도 m/s)
    def close(self) -> None: ...

    # ── 공통 ──
    def start(self) -> dict:
        """시뮬레이터를 만들고 장면을 준비한다. 지도(avp.map/1)를 돌려준다."""
        return self._start()

    def check(self, cmd: Command) -> str | None:
        if self.ended:
            return ENDED
        if cmd.name == "stop" and self.state != "driving":
            return ALREADY_STOPPED
        if cmd.name == "resume" and self.state == "driving":
            return ALREADY_DRIVING
        return None

    def _apply(self, cmd: Command) -> bool:
        """적용하고 상태가 바뀌었으면 True."""
        if cmd.name == "stop":
            self.state = "stopping"
            return True
        if cmd.name == "resume":
            self.state = "driving"
            return True
        self._set_target_kmh(float(cmd.value))
        return False

    def _msg(self, k: int, frame: Frame) -> dict:
        return frame_msg(self.run, k, frame, self.state, self._target_kmh(), self._progress())

    def step(self, cmds: Sequence[Command]) -> StepResult:
        k = self.k
        res: StepResult = {"k": k, "acks": [], "events": [], "frames": [], "ended": None}
        if self.ended:
            res["acks"] = [ack_reject(c, ENDED) for c in cmds]
            return res
        # 정지 중 → 정지함은 이 프레임을 그리기 전에 바꾼다: 이벤트와 프레임 k가 같은 상태라 카드가 깜빡이지 않는다
        if self.state == "stopping" and self._speed() < STOPPED_SPEED:
            self.state = "stopped"
            res["events"].append(event_msg(self.run, k, "state", state="stopped"))
        for c in cmds:
            reason = self.check(c)
            if reason:
                res["acks"].append(ack_reject(c, reason))
                continue
            changed = self._apply(c)
            res["acks"].append(ack_ok(c, k))
            if changed:
                res["events"].append(event_msg(self.run, k, "state", state=self.state))
        action, plan = self._act()
        if self.state != "driving":
            action = self._brake(action)
        res["frames"].append(self._msg(k, self._frame(k, plan)))
        outcome = self._env_step(action)
        self._check_risk(k + 1, res)
        if outcome is None and k + 1 >= RUN_LIMIT_FRAMES:
            outcome = "time_limit"
        if outcome is not None:
            self.ended = outcome
            self.state = "ended"
            res["ended"] = outcome
            res["frames"].append(self._msg(k + 1, self._frame(k + 1, None)))
            res["events"].append(event_msg(self.run, k + 1, "end", outcome=outcome))
        self.k = k + 1
        return res

    def _check_risk(self, k: int, res: StepResult) -> None:
        ttc = math.inf
        lead = self._lead()
        if lead is not None:
            gap, lead_v = lead
            closing = self._speed() - lead_v
            if closing > 0.5:
                ttc = max(0.0, gap) / closing
        if ttc < RISK_TTC_S and self._risk_armed:
            self._risk_armed = False
            res["events"].append(event_msg(self.run, k, "risk", ttc_s=round(ttc, 1)))
        elif ttc >= RISK_REARM_S:
            self._risk_armed = True

    def replay(self, cmds: Sequence[Command], until_k: int) -> str | None:
        """프레임 0..until_k를 기록된 명령(각자 k)과 함께 다시 계산한다(보내지 않음). 다음 step은 until_k+1.

        그 사이에 실행이 끝났으면 결과(outcome)를 돌려준다."""
        by_k: dict[int, list[Command]] = {}
        for c in cmds:
            by_k.setdefault(c.k, []).append(c)
        while self.k <= until_k and not self.ended:
            batch = by_k.pop(self.k, [])
            res = self.step(batch)
            bad = [a for a in res["acks"] if not a["accepted"]]
            if bad:
                raise ProtocolError("bad_resume", f"명령 기록 {bad[0]['id']}을 프레임 {res['k']}에 적용할 수 없습니다: "
                                                  f"{bad[0]['reason']}")
        if by_k:
            raise ProtocolError("bad_resume", "실행이 끝난 뒤의 명령 기록이 있습니다")
        return self.ended


class LiveRun(RunCore):
    """MetaDrive 합성 장면 하나를 모듈형 운전자(v2)로 돌린다. MetaDrive는 프로세스당 하나만 띄울 수 있다."""

    def __init__(self, scene: LiveScene, run: int, driver_name: str = "v2"):
        super().__init__(scene, run)
        from avp.drivers import DRIVERS

        self.driver = DRIVERS[driver_name]()
        self.driver_name = self.driver.name
        self.driver_version = self.driver.version
        self.env = None
        self._id_map: dict[str, int] = {}

    def _start(self) -> dict:
        from avp.sim.env import make_env
        from avp.sim.extract import extract_map

        self.env = make_env("dev", self.scene.density, self.driver.env_config())
        self.env.reset(seed=self.scene.seed)
        self.driver.reset(self.env)
        return map_to_json(extract_map(self.env))

    def _act(self):
        return self.driver.act(self.env)

    def _brake(self, action):
        return [action[0], accel_to_throttle(-STOP_DECEL)]

    def _frame(self, k, plan):
        from avp.sim.extract import extract_frame

        return extract_frame(self.env, round(k * DT, 6), plan, self._id_map)

    def _env_step(self, action):
        from avp.sim.extract import outcome_from_info

        _, _, terminated, truncated, info = self.env.step(action)
        return outcome_from_info(info, truncated) if (terminated or truncated) else None

    def _speed(self):
        return float(self.env.agent.speed)

    def _target_kmh(self):
        return float(self.driver.p.v0) * 3.6

    def _set_target_kmh(self, kmh):
        self.driver.p = replace(self.driver.p, v0=kmh / 3.6)

    def _progress(self):
        from avp.sim.extract import route_completion

        return route_completion(self.env)

    def _lead(self):
        from avp.sim.extract import lead_in_lane

        return lead_in_lane(self.env)

    def close(self) -> None:
        if self.env is not None:
            self.env.close()
            self.env = None
