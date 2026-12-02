"""분석 단위: 개발용 실패를 운전자 × 장면 종류(pg/real) × 실패 유형으로 묶는다.

지도 결함(실선이 길을 가로막음)은 운전자 실패가 아니므로 묶지 않는다(결정 기록 0006).
"""
from __future__ import annotations

import hashlib
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from avp.agent.tools import scan_runs, suite_of
from avp.failure import MAP_BLOCKED


@dataclass(frozen=True)
class Group:
    id: str
    driver: str
    driver_version: str
    suite: Literal["pg", "real"]
    kind: str
    scene_ids: tuple[str, ...]


def group_id(driver: str, suite: str, kind: str) -> str:
    return f"{driver}-{suite}-{hashlib.sha1(kind.encode('utf-8')).hexdigest()[:6]}"


def list_groups(data_dir: Path, drivers=("v1", "v2"), suites=("pg", "real"), min_scenes: int = 3) -> list[Group]:
    groups = []
    for driver in drivers:
        buckets: dict[tuple[str, str], list[dict]] = defaultdict(list)
        for rec in scan_runs(data_dir, driver):
            m, fail = rec["meta"], rec["failure"]
            if m["split"] != "dev" or not fail or fail["kind"] == MAP_BLOCKED or suite_of(m) not in suites:
                continue
            buckets[(suite_of(m), fail["kind"])].append(rec)
        for (suite, kind), recs in buckets.items():
            if len(recs) < min_scenes:
                continue
            recs.sort(key=lambda r: (r["meta"]["seed"], r["meta"]["scene_id"]))
            version = Counter(r["meta"]["driver_version"] for r in recs).most_common(1)[0][0]
            groups.append(Group(id=group_id(driver, suite, kind), driver=driver, driver_version=version, suite=suite,
                                kind=kind, scene_ids=tuple(r["meta"]["scene_id"] for r in recs)))
    return sorted(groups, key=lambda g: (-len(g.scene_ids), g.id))
