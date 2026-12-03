"""시험·픽스처용 장난감 실행: 일직선 도로 위 1차원 차와 앞차 한 대. MetaDrive 없이 LiveRun과 같은 규칙으로 동작한다."""
from __future__ import annotations

from avp.frames import Agent, Ego, Frame
from avp.live.protocol import STOP_DECEL
from avp.live.run import LiveScene, RunCore
from avp.sim.env import DT

ROAD_END = 200.0  # 이 위치에 닿으면 도착
ACCEL = 2.0  # 목표 속도로 가는 가감속 m/s²
CAR_LENGTH = 4.5


class FakeRun(RunCore):
    driver_name = "fake"
    driver_version = "0"

    def __init__(self, scene: LiveScene, run: int, lead_speed: float = 12.0, lead_start: float = 40.0):
        super().__init__(scene, run)
        self.lead_speed = lead_speed
        self.lead_start = lead_start
        self.x = self.v = self.a = 0.0
        self.lead_x = lead_start
        self.v0 = 13.9

    def _start(self) -> dict:
        self.x = self.v = self.a = 0.0
        self.lead_x = self.lead_start
        return {"schema": "avp.map/1", "lines": [
            {"kind": "edge", "pts": [[-10.0, -1.75], [ROAD_END + 10, -1.75]]},
            {"kind": "edge", "pts": [[-10.0, 1.75], [ROAD_END + 10, 1.75]]},
        ]}

    def _act(self):
        a = max(-ACCEL, min(ACCEL, (self.v0 - self.v) / DT))
        return [0.0, a], ((self.x, 0.0), (self.x + 20.0, 0.0))

    def _brake(self, action):
        return [action[0], -STOP_DECEL]

    def _frame(self, k, plan):
        ego = Ego(self.x, 0.0, 0.0, self.v, 0.0, max(-1.0, min(1.0, self.a / 3.0)))
        lead = Agent(1, self.lead_x, 0.0, 0.0, CAR_LENGTH, 1.9, self.lead_speed)
        return Frame(t=round(k * DT, 6), ego=ego, others=(lead,), plan=plan)

    def _env_step(self, action):
        self.a = action[1]
        self.v = max(0.0, self.v + self.a * DT)
        self.x += self.v * DT
        self.lead_x += self.lead_speed * DT
        if self.lead_x - self.x - CAR_LENGTH < 0:
            return "crash_vehicle"
        if self.x >= ROAD_END:
            return "arrived"
        return None

    def _speed(self):
        return self.v

    def _target_kmh(self):
        return self.v0 * 3.6

    def _set_target_kmh(self, kmh):
        self.v0 = kmh / 3.6

    def _progress(self):
        return min(1.0, max(0.0, self.x / ROAD_END))

    def _lead(self):
        return self.lead_x - self.x - CAR_LENGTH, self.lead_speed

    def close(self) -> None:
        pass
