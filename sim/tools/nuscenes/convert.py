"""nuScenes 실제 장면을 고정 규칙으로 고르고 ScenarioNet(MetaDrive 시나리오) DB로 변환한다.

- 개발용: 공식 train 700장면에서 random.Random(20261202)로 150개 (조정·원인 분석은 여기서만)
- 시험용: 공식 val 150장면 전부 (버전 확정 뒤 운전자마다 한 번)

변환 결과는 nuScenes 가공물이므로 git에 넣지 않는다(저장소 루트 /data/ 아래). 결정 기록 0008.

    uv run python convert.py --split dev
    uv run python convert.py --split test
"""
from __future__ import annotations

import argparse
import json
import random
import time
from pathlib import Path

DEV_SEED = 20261202
DEV_COUNT = 150
VERSION = "v1.0-trainval"
REPO = Path(__file__).resolve().parents[3]
RULES = {
    "dev": f"nuScenes 공식 train에서 random.Random({DEV_SEED}).sample(정렬된 이름, {DEV_COUNT}) 후 이름순",
    "test": "nuScenes 공식 val 전부(이름순)",
}


def select_scenes(split: str, train: list[str], val: list[str]) -> list[str]:
    """평가 세트에 넣을 장면 이름. 입력 순서와 무관하게 늘 같은 결과."""
    if split == "dev":
        return sorted(random.Random(DEV_SEED).sample(sorted(train), DEV_COUNT))
    if split == "test":
        return sorted(val)
    raise ValueError(f"알 수 없는 분할: {split} (dev, test 중에서)")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="nuScenes → ScenarioNet DB 변환")
    parser.add_argument("--split", required=True, choices=["dev", "test"])
    parser.add_argument("--dataroot", default=str(Path("~/datasets/nuscenes").expanduser()))
    parser.add_argument("--out", default=str(REPO / "data" / "nuscenes"))
    args = parser.parse_args(argv)

    # 무거운 import는 여기서만 (테스트는 select_scenes만 쓴다)
    from nuscenes import NuScenes
    from nuscenes.utils.splits import create_splits_scenes
    from scenarionet.converter.nuscenes.utils import convert_nuscenes_scenario
    from scenarionet.converter.utils import write_to_directory_single_worker

    t0 = time.time()
    nusc = NuScenes(version=VERSION, dataroot=args.dataroot, verbose=False)
    splits = create_splits_scenes()
    names = select_scenes(args.split, splits["train"], splits["val"])
    by_name = {s["name"]: s for s in nusc.scene}
    missing = [n for n in names if n not in by_name]
    if missing:
        parser.error(f"메타데이터에 없는 장면 {len(missing)}개: {missing[:5]}")
    scenes = [by_name[n] for n in names]
    out = Path(args.out) / args.split
    out.mkdir(parents=True, exist_ok=True)
    db = out / "db"
    write_to_directory_single_worker(convert_nuscenes_scenario, scenes, str(db), VERSION, "nuscenes",
                                     overwrite=True, nuscenes=nusc)
    (out / "selection.json").write_text(json.dumps(
        {"split": args.split, "rule": RULES[args.split], "names": names}, ensure_ascii=False, indent=1), "utf-8")
    print(f"변환 {len(scenes)}장면 → {db} ({time.time() - t0:.0f}초)")
    return 0


if __name__ == "__main__":  # macOS(spawn) 다중 프로세스: 진입점 보호 필수
    raise SystemExit(main())
