"""실제 장면(nuScenes → ScenarioNet DB) 목록·제외 규칙과 MetaDrive ScenarioEnv 생성 (결정 기록 0008).

실제 장면에서는 내 차를 알고리즘이 몰고, 주변 차·보행자·물체는 기록대로 움직인다(내 차에 반응하지 않음).
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np

MIN_PATH_M = 20.0  # 내 차가 이보다 덜 움직인 장면은 뺀다 (기록 경로 2m 미만이면 MetaDrive가 즉시 "도착" 처리)
MINI_VAL = ("scene-0103", "scene-0916")  # MetaDrive 내장 예제 중 nuScenes 공식 val(= 우리 시험용) 장면
STATIC_REASON = "내 차 이동 거리 {path_m:.0f}m < 20m (정지 장면)"
HELD_OUT_REASON = "nuScenes 검증 세트(시험용)라 개발·테스트에 쓰지 않음"

# 충돌하면 즉시 끝낸다(자체 생성 지도와 같게). 이탈 규칙은 MetaDrive 기본: 기록 경로에서 옆으로 4m 넘게 벗어나면 이탈.
# 실선 기준(relax_out_of_road_done=False)은 실제 운전자 기록도 이탈시켜 쓰지 않는다(2026-12-02 사전 시험).
REAL_ENV_CONFIG = dict(use_render=False, log_level=50, crash_vehicle_done=True, crash_object_done=True,
                       crash_human_done=True)

_NAME = re.compile(r"^scene-(\d+)$")


def sample_db() -> Path:
    """MetaDrive에 들어 있는 nuScenes 예제 장면 10개(v1.0-mini). 테스트·회귀 시험용."""
    from metadrive.engine.asset_loader import AssetLoader

    return Path(AssetLoader.file_path("nuscenes", unix_style=False))


def scene_number(name: str) -> int:
    m = _NAME.match(name)
    if not m:
        raise ValueError(f"nuScenes 장면 이름이 아닙니다: {name}")
    return int(m.group(1))


def real_scene_id(split: str, number: int) -> str:
    return f"{split}-real-{number:05d}"


def _path_length(positions: np.ndarray, valid: np.ndarray) -> float:
    pts = np.asarray(positions, dtype=float)[np.asarray(valid, dtype=bool)][:, :2]
    return float(np.hypot(*np.diff(pts, axis=0).T).sum()) if len(pts) > 1 else 0.0


def list_scenes(db: Path) -> list[dict]:
    """DB의 장면을 ScenarioEnv가 쓰는 순서(index = reset 시드)대로."""
    from metadrive.scenario.utils import read_dataset_summary, read_scenario_data

    db = Path(db)
    _, lookup, mapping = read_dataset_summary(str(db))
    out = []
    for index, key in enumerate(lookup):
        sd = read_scenario_data(str(db / mapping[key] / key))
        sdc = sd["tracks"][sd["metadata"]["sdc_id"]]["state"]
        out.append({"index": index, "name": sd["id"], "number": scene_number(sd["id"]),
                    "location": sd["metadata"]["map"], "steps": int(sd["length"]),
                    "path_m": round(_path_length(sdc["position"], sdc["valid"]), 1)})
    return out


def build_scene_list(split: str, db: Path, exclude_names: tuple[str, ...] = ()) -> dict:
    """평가에 넣을 장면과 뺀 장면(사유 포함). 빼는 규칙은 미리 정한 것뿐이다(결과를 보고 고르지 않음)."""
    scenes = []
    for e in list_scenes(db):
        reason = None
        if e["name"] in exclude_names:
            reason = HELD_OUT_REASON
        elif e["path_m"] < MIN_PATH_M:
            reason = STATIC_REASON.format(path_m=e["path_m"])
        scenes.append({**e, "scene_id": real_scene_id(split, e["number"]), "included": reason is None,
                       "reason": reason})
    return {"split": split, "db": str(Path(db).resolve()), "min_path_m": MIN_PATH_M, "scenes": scenes}


def sample_scene_list() -> dict:
    """내장 예제 중 시험용(val) 장면을 뺀 목록 — 테스트·회귀 시험 전용."""
    return build_scene_list("dev", sample_db(), exclude_names=MINI_VAL)


def write_scene_list(real_dir: Path, data: dict) -> Path:
    path = Path(real_dir) / data["split"] / "scenes.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), "utf-8")
    return path


def load_scene_list(real_dir: Path, split: str) -> dict:
    return json.loads((Path(real_dir) / split / "scenes.json").read_text("utf-8"))


def make_real_env(db: Path, extra_config: dict | None = None):
    """실제 장면 DB 하나의 ScenarioEnv. reset(seed=index)로 장면을 고른다."""
    from metadrive.envs.scenario_env import ScenarioEnv
    from metadrive.scenario.utils import read_dataset_summary

    _, lookup, _ = read_dataset_summary(str(db))
    config = dict(REAL_ENV_CONFIG, data_directory=str(db), num_scenarios=len(lookup))
    config.update(extra_config or {})
    return ScenarioEnv(config)
