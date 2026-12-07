"""운전자 e2e: 앞 카메라 + 속도 + 경로 안내 → (ONNX 학생) 웨이포인트 6개 → v1과 같은 추종기 (결정 기록 0014).

선생님 v2와 달리 시뮬레이터 정답 상태(주변 차 위치·차선)를 보지 않는다. 안내 신호만 경로에서 뽑는다.
act 시간 = 캡처 + 전처리 + 안내 신호 + ONNX 추론 + 추종기 (성적표의 실시간성 지표).
규칙 판(avp.e2e.rules)은 모델 기록(json)에서 읽는다 — 1.0.0 모델은 판 1(그때의 신호·추종기) 그대로 돈다.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np

from avp.sim.camera import CROP_TOP


class OnnxStudent:
    """(이미지 uint8 (64,160,3), 속도 m/s, 안내 신호) → 웨이포인트 (6,2). 학습과 같은 전처리."""

    def __init__(self, model: Path):
        import onnxruntime as ort

        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 1
        self.sess = ort.InferenceSession(str(model), opts, providers=["CPUExecutionProvider"])

    def __call__(self, img: np.ndarray, speed: float, cmd: int) -> np.ndarray:
        x = np.ascontiguousarray(img.transpose(2, 0, 1)[None], dtype=np.float32) / np.float32(255.0)
        feeds = {"img": x, "speed": np.array([[speed]], dtype=np.float32), "cmd": np.array([int(cmd)], dtype=np.int64)}
        return self.sess.run(["wp"], feeds)[0][0]


class E2EDriver:
    name = "e2e"
    measures_act_time = True
    follows_route_commands = True  # 경로 안내 신호로 갈래를 고른다 → 끝 위치가 경로 밖이면 '경로 안내와 다른 길'

    def __init__(self, model: Path):
        model = Path(model)
        meta_path = model.with_suffix(".json")
        if not meta_path.exists():
            raise ValueError(f"모델 기록({meta_path.name})이 없는 ONNX는 쓰지 않습니다 — 버전·학습 데이터 출처를 알 수 없음")
        self.meta = json.loads(meta_path.read_text("utf-8"))
        self.version = self.meta["version"]
        sha = hashlib.sha256(model.read_bytes()).hexdigest()[:12]
        if self.meta.get("sha12") != sha:  # 다른 모델의 기록이면 버전·학습 데이터 출처가 결과에 잘못 찍힌다
            raise ValueError(f"모델 기록({meta_path.name})의 sha12({self.meta.get('sha12')})가 ONNX 파일({sha})과 짝이 "
                             "맞지 않습니다 — 같은 내보내기에서 나온 파일인지 확인하세요")
        self.model_id = f"{model.name}@{sha}"
        from avp.e2e.follow import follow_params
        from avp.e2e.rules import rules_of

        self.rules = rules_of(self.meta)  # 모델이 배운 규칙 판으로 신호·추종기를 돌린다(1.0.0 = 판 1 그대로)
        self.follow = follow_params(self.rules)
        self.student = OnnxStudent(model)
        self.frames: list[np.ndarray] = []

    def env_config(self, real: bool = False) -> dict:
        from avp.sim.camera import camera_env_config

        return camera_env_config()

    def reset(self, env) -> None:
        from avp.sim.camera import CameraRig
        from avp.sim.extract import max_steer_rad

        from avp.e2e.commands import CommandTracker

        self.rig = CameraRig(env)
        self.max_steer = max_steer_rad(env)
        self.tracker = CommandTracker(self.rules)
        self.frames = []

    def act(self, env):
        from avp.e2e.follow import follow_waypoints
        from avp.e2e.labels import to_world

        full = self.rig.full_frame()
        self.frames.append(full)  # 영상: 모델이 본 화면(+ 잘라낸 하늘) 그대로
        a = env.agent
        speed = float(a.speed)
        wp = self.student(full[CROP_TOP:], speed, int(self.tracker(env)))
        action = list(follow_waypoints(wp, speed, self.max_steer, self.follow))
        world = to_world(wp, (float(a.position[0]), float(a.position[1])), float(a.heading_theta)) \
            if np.all(np.isfinite(wp)) else None
        return action, (tuple(map(tuple, world)) if world is not None else None)

    def model_meta(self) -> dict:
        return {"model": self.model_id, "train_data": self.meta.get("train_data")}
