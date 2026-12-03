"""관제 장면: 규칙으로 고른 개발용 합성 장면 목록(scenes.json, 저장소에 커밋). 서버는 결과 폴더 없이 이 목록만 쓴다."""
from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from avp.live.run import LiveScene

PRESET_PATH = Path(__file__).with_name("scenes.json")


def write_preset(scenes: list[LiveScene], path: Path = PRESET_PATH) -> None:
    Path(path).write_text(json.dumps([asdict(s) for s in scenes], ensure_ascii=False, indent=1) + "\n", "utf-8")


def load_preset(path: Path = PRESET_PATH) -> list[LiveScene]:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"관제 장면 목록이 없습니다({path}) — python -m avp live scenes 를 먼저 실행하세요")
    return [LiveScene(**d) for d in json.loads(path.read_text("utf-8"))]


DENSITY_KO = {"low": "적음", "mid": "중간", "high": "많음"}


def select_live_scenes(rows) -> list[LiveScene]:
    """규칙으로 고른 관제 장면 4개 (v2 · 개발용 · 합성, 90초 안에 끝난 장면만).

    교통량 적음·중간·많음마다 도착 장면 중 소요 시간 중앙값(짝수면 아래쪽, 같으면 시드가 작은 쪽) +
    교통량 중간에서 시드 순서상 첫 차량 충돌. 실시간 시연이 '잘 되는 장면'만 고르지 않도록 실패도 하나 넣는다.
    """
    from avp.live.protocol import RUN_LIMIT_S

    mine = [r for r in rows if r["driver"] == "v2" and r["split"] == "dev" and r["density"] in DENSITY_KO
            and r["duration_s"] <= RUN_LIMIT_S]
    out = []
    for d, ko in DENSITY_KO.items():
        arr = sorted((r for r in mine if r["density"] == d and r["outcome"] == "arrived"),
                     key=lambda r: (r["duration_s"], r["seed"]))
        if not arr:
            raise ValueError(f"교통량 {d}: v2 개발용 도착 장면이 없습니다")
        r = arr[(len(arr) - 1) // 2]
        out.append(LiveScene(r["scene_id"], d, r["seed"], f"교통량 {ko} · 도착 장면 중 소요 시간 중앙값"))
    crash = sorted((r for r in mine if r["density"] == "mid" and r["outcome"] == "crash_vehicle"), key=lambda r: r["seed"])
    if not crash:
        raise ValueError("교통량 mid: v2 개발용 차량 충돌 장면이 없습니다")
    out.append(LiveScene(crash[0]["scene_id"], "mid", crash[0]["seed"], "교통량 중간 · 시드 순서상 첫 차량 충돌"))
    return out


def scene_rows(data_dir: Path) -> list[dict]:
    """결과 폴더(runs/v2)의 개발용 합성 장면 요약 행."""
    from avp.frames import read_gz_json

    rows = []
    for p in sorted(Path(data_dir).glob("runs/v2/dev-*.json.gz")):
        d = read_gz_json(p)
        m = d["meta"]
        if m["density"] not in DENSITY_KO:
            continue
        rows.append({"scene_id": m["scene_id"], "driver": m["driver"], "split": m["split"], "density": m["density"],
                     "seed": m["seed"], "outcome": d["outcome"], "duration_s": d["metrics"]["duration_s"]})
    return rows
