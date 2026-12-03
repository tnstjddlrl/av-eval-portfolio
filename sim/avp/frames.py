"""프레임·지도·에피소드 자료형과 gzip JSON 직렬화.

형식은 하나다: 결과 파일, (3단계의) 실시간 스트림, MCAP 내보내기가 모두 이 프레임 형식을 공유한다.
용량을 줄이려고 프레임은 열 단위 배열로 묶고, 값은 정해진 자릿수로 반올림한다.
"""
from __future__ import annotations

import gzip
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Literal

Outcome = Literal["arrived", "crash_vehicle", "crash_object", "out_of_road", "timeout"]

SCHEMA_EPISODE = "avp.episode/1"
SCHEMA_MAP = "avp.map/1"
MAX_PLAN_POINTS = 20
AgentKind = Literal["vehicle", "pedestrian", "cyclist", "object"]
# 에피소드 JSON의 주변 물체 행: 차량은 7개 값(1단계 형식 그대로), 그 밖은 8번째에 종류 코드
KIND_CODE: dict[str, int] = {"vehicle": 0, "pedestrian": 1, "cyclist": 2, "object": 3}
_OPTIONAL_META = ("location", "source_scene", "model", "train_data")  # 있을 때만 쓰는 meta 항목 (None이면 JSON에 쓰지 않음)


@dataclass(frozen=True)
class Ego:
    x: float
    y: float
    heading: float
    speed: float  # m/s
    steer: float  # 차량이 실제 적용한 조향 (-1..1)
    throttle: float  # 차량이 실제 적용한 가속/제동 (-1..1)


@dataclass(frozen=True)
class Agent:
    id: int  # 에피소드 안에서 처음 본 순서대로 붙인 정수 번호
    x: float
    y: float
    heading: float
    length: float
    width: float
    speed: float
    kind: AgentKind = "vehicle"  # 실제 장면에는 보행자·자전거·정지 물체(콘·차단봉)도 있다


@dataclass(frozen=True)
class Frame:
    t: float
    ego: Ego
    others: tuple[Agent, ...]
    plan: tuple[tuple[float, float], ...] | None


@dataclass(frozen=True)
class Line:
    kind: Literal["solid", "broken", "edge"]
    pts: tuple[tuple[float, float], ...]


@dataclass(frozen=True)
class MapGeometry:
    lines: tuple[Line, ...]


@dataclass(frozen=True)
class EpisodeMeta:
    scene_id: str
    split: Literal["dev", "test"]
    density: Literal["low", "mid", "high", "real"]  # real = nuScenes 실제 장면 묶음 (seed = nuScenes 장면 번호)
    seed: int
    driver: str
    driver_version: str
    dt: float
    metadrive_version: str
    code_commit: str
    location: str | None = None  # 실제 장면: nuScenes 지도 이름 (boston-seaport 등)
    source_scene: str | None = None  # 실제 장면: nuScenes 장면 이름 (scene-0103 등)
    model: str | None = None  # 학습 모델 운전자(e2e): "<파일>@<sha256 앞 12자리>"
    train_data: str | None = None  # 학습 데이터 묶음 id (avp.e2e.shards.bundle_id)


@dataclass(frozen=True)
class Episode:
    meta: EpisodeMeta
    frames: tuple[Frame, ...]
    outcome: Outcome
    metrics: dict[str, float]
    failure: dict | None = None  # avp.failure.classify_failure 결과 {"kind", "block"} (도착이면 None)


def _r(v: float, nd: int) -> float:
    return round(float(v), nd)


def _xy(p: tuple[float, float]) -> list[float]:
    return [_r(p[0], 2), _r(p[1], 2)]


def _cap_plan(plan: tuple[tuple[float, float], ...]) -> list[list[float]]:
    """계획 경로를 처음·끝을 포함해 균등 간격으로 최대 20점만 남긴다."""
    n = len(plan)
    if n <= MAX_PLAN_POINTS:
        idx = range(n)
    else:
        idx = [round(i * (n - 1) / (MAX_PLAN_POINTS - 1)) for i in range(MAX_PLAN_POINTS)]
    return [_xy(plan[i]) for i in idx]


def ego_row(e: Ego) -> list[float]:
    """내 차 한 프레임: [x, y, 방향, 속도, 조향, 가속·제동] (결과 파일·실시간 스트림 공용)."""
    return [_r(e.x, 2), _r(e.y, 2), _r(e.heading, 3), _r(e.speed, 2), _r(e.steer, 2), _r(e.throttle, 2)]


def agent_row(a: Agent) -> list[float]:
    """주변 물체 한 개: [id, x, y, 방향, 길이, 폭, 속도] (+ 차량이 아니면 종류 코드)."""
    return ([a.id, _r(a.x, 2), _r(a.y, 2), _r(a.heading, 3), _r(a.length, 2), _r(a.width, 2), _r(a.speed, 2)]
            + ([] if a.kind == "vehicle" else [KIND_CODE[a.kind]]))


def plan_rows(plan: tuple[tuple[float, float], ...] | None) -> list[list[float]] | None:
    """계획 경로(최대 20점) 또는 None."""
    return None if plan is None else _cap_plan(plan)


def episode_to_json(ep: Episode) -> dict:
    fr = ep.frames
    return {
        "schema": SCHEMA_EPISODE,
        "meta": {k: v for k, v in asdict(ep.meta).items() if v is not None or k not in _OPTIONAL_META},
        "outcome": ep.outcome,
        "metrics": {k: float(v) for k, v in ep.metrics.items()},
        "failure": ep.failure,
        "frames": {
            "t": [_r(f.t, 2) for f in fr],
            "ego": [ego_row(f.ego) for f in fr],
            "others": [[agent_row(a) for a in f.others] for f in fr],
            "plan": [plan_rows(f.plan) for f in fr],
        },
    }


def map_to_json(m: MapGeometry) -> dict:
    return {"schema": SCHEMA_MAP, "lines": [{"kind": ln.kind, "pts": [_xy(p) for p in ln.pts]} for ln in m.lines]}


def write_gz_json(obj: dict, path: Path) -> int:
    """JSON을 gzip으로 쓴다. 같은 입력이면 같은 바이트(mtime=0). 쓴 바이트 수를 돌려준다."""
    data = gzip.compress(json.dumps(obj, separators=(",", ":"), ensure_ascii=False).encode("utf-8"), mtime=0)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return len(data)


def read_gz_json(path: Path) -> dict:
    return json.loads(gzip.decompress(Path(path).read_bytes()).decode("utf-8"))
