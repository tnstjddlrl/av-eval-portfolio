"""에이전트 도구 상자: 결과 파일(data/runs)을 읽는 조회 도구 6개.

- 개발용 분할만 연다. 시험용 장면은 오류로 돌려주고 그 값은 결과에 넣지 않는다(시험용은 숫자로만 쓴다).
- 위치는 모두 내 차 기준이다: ahead_m = 앞(+)/뒤(-), left_m = 왼쪽(+)/오른쪽(-). 절대 좌표·지도는 주지 않는다
  (개발용 실제 장면 재생을 공개하지 않는다는 결정과 맞춤 — 호출 기록은 사이트에 공개될 수 있다).
- 결과 크기에 상한이 있다(행 60개, 물체 8개, 장면 30개). 넘으면 truncated=True.
  요청한 시각이 장면 밖이라 잘랐으면 clipped=True(결과의 t는 실제로 준 시각).
- 모든 결과 맨 위에 call_id가 있다. 보고서의 근거는 (call_id, 결과 안의 JSON Pointer)로 이 값을 가리킨다.
"""
from __future__ import annotations

import inspect
import math
from collections import Counter
from functools import lru_cache
from pathlib import Path

from avp.failure import EGO_SIZE, box_gap
from avp.frames import MODE_BLOCKED, MODE_NAMES, MODE_PLAN, Agent, Ego, agent_from_row, ego_from_row, read_gz_json

MAX_ROWS = 60
MAX_OBJECTS = 8
MAX_SCENES = 30
CORRIDOR_M = 2.0  # 앞·뒤 물체 판정: 내 차 기준 좌우 2m 안(차로 반쪽 1.75m + 여유)
DRIVERS = ["v1", "v2", "reference", "human"]
NO_PLAN_DRIVERS = ("reference", "human")  # 계획 경로를 기록하지 않는 운전자
# 판단 갈래 짧은 이름(시계열 행) — 결과 파일에 mode 열이 있는 운전자(v2)만
DECISION_SHORT = {0: "계획", 1: "비상 감속: 실선", 2: "비상 감속: 막힘", 3: "비상 감속: 경로 없음"}


class ToolError(Exception):
    """잘못된 입력·시험용 장면·없는 장면. 모델에는 is_error 결과로 돌려준다."""


def _spec(name: str, description: str, props: dict) -> dict:
    props = {**props, "purpose": {"type": "string", "description": "이 호출로 확인하려는 것 한 문장(호출 기록에 공개됨)"}}
    return {"name": name, "description": description, "strict": True,
            "input_schema": {"type": "object", "properties": props, "required": list(props),
                             "additionalProperties": False}}


_DRIVER = {"type": "string", "enum": DRIVERS, "description": "운전자: v1·v2(내 버전), reference(MetaDrive 내장 IDM), human(실제 운전 기록)"}
_SCENE = {"type": "string", "description": "장면 ID (예: dev-mid-00063, dev-real-00061). 개발용만"}
_T = {"type": "number", "description": "장면 시작부터의 시각(초)"}

SPECS = [
    _spec("list_failures",
          "한 운전자의 개발용 장면 중 실패 유형별 개수와, 지정한 유형의 실패 장면 목록(시드 순 최대 30개)을 준다. "
          "kind를 빈 문자열로 주면 유형별 개수(by_kind)만 준다. by_block은 자체 생성 지도(pg)의 MetaDrive 지도 블록 기호별 개수.",
          {"driver": _DRIVER, "suite": {"type": "string", "enum": ["pg", "real"],
                                        "description": "pg = MetaDrive 자체 생성 지도, real = nuScenes 실제 도로 기록 재생"},
           "kind": {"type": "string", "description": "실패 유형 이름(정확히 일치) 또는 빈 문자열"}}),
    _spec("scene_summary",
          "한 장면의 결과·실패 유형·지표와 요약 통계(끝 상태, 가장 강한 감속 시각, 주변 물체와 가장 가까웠던 시각)를 준다.",
          {"driver": _DRIVER, "scene_id": _SCENE}),
    _spec("timeseries",
          "한 장면의 t_from~t_to 구간을 step 간격으로 준다(최대 60행, 넘으면 간격을 넓힘). 행: 속도 m/s, 가속 m/s²(속도 차분), "
          "조향(-1~1), throttle(-1~1, 음수 = 제동 — 그 시각 차에 걸려 있던 값, 곧 0.1초 전 판단의 결과), 계획 경로 유무, "
          "decision(그 시각에 내린 판단 갈래: 계획 / 비상 감속의 이유 — 기록하는 운전자만)과 blocked_by(모든 후보를 막은 "
          "물체 번호, 막은 후보가 많은 순), front·rear = 내 차 진행 방향 기준 좌우 2m 띠 안의 가장 가까운 앞·뒤 물체 "
          "(같은 차로가 아닐 수 있음: 곡선·교차로에서는 옆 차로 차가 잡히거나 같은 차로 앞차가 빠짐)의 외곽 간격 gap_m과 "
          "상대 속도 rel_speed(m/s, 진행 방향 성분: 상대 속도 − 내 속도 — 앞 물체는 음수, 뒤 물체는 양수면 가까워지는 중).",
          {"driver": _DRIVER, "scene_id": _SCENE, "t_from": _T, "t_to": _T,
           "step": {"type": "number", "description": "간격(초), 최소 0.1"}}),
    _spec("surroundings",
          "한 시각의 내 차 상태와 주변 물체(외곽 간격이 가까운 순 최대 8개)를 내 차 기준 좌표로 준다. "
          "closing_mps = 둘 사이 거리가 줄어드는 속도(양수면 가까워짐), heading_diff_deg = 진행 방향 차이.",
          {"driver": _DRIVER, "scene_id": _SCENE, "t": _T}),
    _spec("plan_at",
          "한 시각에 운전자가 세운 계획 경로(최대 20점, 내 차 기준 [앞 m, 왼쪽 m])와 길이, 끝점의 좌우 위치를 준다. "
          "has_plan=false면 그 시각에 계획이 없음(계획을 기록하지 않는 운전자, 또는 장면의 마지막 프레임). "
          "decision이 비상 감속이면 points는 고른 후보가 아니라 현재 차선 기준 경로 앞 20점(1m 간격)이고(plan_kind), "
          "blocked_by에 모든 후보를 막은 물체가 내 차 기준 좌표로 있다.",
          {"driver": _DRIVER, "scene_id": _SCENE, "t": _T}),
    _spec("compare_drivers",
          "같은 장면을 돌린 모든 운전자의 결과(결과·실패 유형·경로 완주율·시간)를 나란히 준다. 같은 운전자의 이전 판 "
          "결과(보관본)가 있으면 earlier_versions에 준다 — 서로 다른 운전자(v1과 v2 등)는 이전 판이 아니다. "
          "이전 판은 결과 요약만 준다(보관본에 프레임은 있지만 이 도구들로는 볼 수 없다).",
          {"scene_id": _SCENE}),
]


def _r(v: float, nd: int = 2) -> float:
    return round(float(v), nd)


def suite_of(meta: dict) -> str:
    return "real" if meta["density"] == "real" else "pg"


@lru_cache(maxsize=4096)
def _light(path: Path) -> dict:
    """프레임을 뺀 요약(목록·묶음용). 파일마다 한 번만 읽는다."""
    ep = read_gz_json(path)
    return {"meta": ep["meta"], "outcome": ep["outcome"], "failure": ep.get("failure"), "metrics": ep["metrics"],
            "end_t": ep["frames"]["t"][-1] if ep["frames"]["t"] else 0.0}


def scan_runs(data_dir: Path, driver: str) -> list[dict]:
    """한 운전자의 결과 파일 요약 전부(분할 구분 없이 — 거르는 것은 호출한 쪽)."""
    return [_light(p) for p in sorted((Path(data_dir) / "runs" / driver).glob("*.json.gz"))]


_ego, _agent = ego_from_row, agent_from_row


def _wrap(a: float) -> float:
    return (a + math.pi) % (2 * math.pi) - math.pi


def _to_ego(ego: Ego, x: float, y: float) -> tuple[float, float]:
    dx, dy = x - ego.x, y - ego.y
    c, s = math.cos(ego.heading), math.sin(ego.heading)
    return c * dx + s * dy, -s * dx + c * dy


def _relative(ego: Ego, a: Agent) -> dict:
    ahead, left = _to_ego(ego, a.x, a.y)
    rx, ry = a.x - ego.x, a.y - ego.y
    dvx = a.speed * math.cos(a.heading) - ego.speed * math.cos(ego.heading)
    dvy = a.speed * math.sin(a.heading) - ego.speed * math.sin(ego.heading)
    dist = math.hypot(rx, ry) or 1e-9
    diff = _wrap(a.heading - ego.heading)
    return {"id": a.id, "kind": a.kind, "ahead_m": _r(ahead), "left_m": _r(left), "gap_m": _r(box_gap(ego, EGO_SIZE, a)),
            "speed": _r(a.speed), "heading_diff_deg": round(math.degrees(diff)),
            "closing_mps": _r(-(rx * dvx + ry * dvy) / dist),
            "rel_speed": _r(a.speed * math.cos(diff) - ego.speed)}


class ToolBox:
    def __init__(self, data_dir: Path):
        self.data_dir = Path(data_dir)

    def specs(self) -> list[dict]:
        return SPECS

    # ── 파일 접근 ────────────────────────────────────────────────
    def _path(self, driver: str, scene_id: str) -> Path:
        if driver not in DRIVERS:
            raise ToolError(f"모르는 운전자: {driver}")
        path = self.data_dir / "runs" / driver / f"{scene_id}.json.gz"
        if "/" in scene_id or not path.exists():
            raise ToolError(f"없는 장면: {driver} {scene_id}")
        return path

    def _load(self, driver: str, scene_id: str) -> dict:
        path = self._path(driver, scene_id)
        if _light(path)["meta"]["split"] != "dev":
            raise ToolError("시험용 장면은 분석에 쓰지 않습니다(개발용만 — 시험용은 성적표 숫자로만 씀)")
        return _full(path)

    # ── 실행 ────────────────────────────────────────────────────
    def call(self, name: str, args: dict, call_id: str) -> dict:
        fn = getattr(self, f"_t_{name}", None)
        if fn is None:
            raise ToolError(f"모르는 도구: {name}")
        a = {k: v for k, v in args.items() if k != "purpose"}
        try:
            inspect.signature(fn).bind(**a)
        except TypeError as e:
            raise ToolError(f"입력이 맞지 않음: {e}") from e
        return {"call_id": call_id, **fn(**a)}  # 도구 안의 예외는 그대로(루프가 '도구 내부 오류'로 기록)

    def _t_list_failures(self, driver: str, suite: str, kind: str) -> dict:
        if driver not in DRIVERS:
            raise ToolError(f"모르는 운전자: {driver}")
        recs = [r for r in scan_runs(self.data_dir, driver) if r["meta"]["split"] == "dev" and suite_of(r["meta"]) == suite]
        fails = [r for r in recs if r["failure"]]
        hits = sorted((r for r in fails if kind and r["failure"]["kind"] == kind),
                      key=lambda r: (r["meta"]["seed"], r["meta"]["scene_id"]))
        out = {"driver": driver, "suite": suite, "kind": kind, "n_dev_scenes": len(recs),
               "n_failures": len(hits) if kind else len(fails),
               "by_kind": dict(Counter(r["failure"]["kind"] for r in fails).most_common()),
               "by_density": dict(Counter(r["meta"]["density"] for r in hits)),
               "scenes": [{"scene_id": r["meta"]["scene_id"], "density": r["meta"]["density"],
                           "block": r["failure"].get("block"), "end_t": r["end_t"],
                           "route_completion": _r(r["metrics"].get("route_completion", 0.0), 3),
                           "avg_speed_kmh": _r(r["metrics"].get("avg_speed_kmh", 0.0), 1)} for r in hits[:MAX_SCENES]],
               "truncated": len(hits) > MAX_SCENES}
        if suite == "pg":
            out["by_block"] = dict(Counter(r["failure"].get("block") or "?" for r in hits))
        return out

    def _t_scene_summary(self, driver: str, scene_id: str) -> dict:
        ep = self._load(driver, scene_id)
        f, acc = ep["frames"], ep["accel"]
        n = len(f["t"])
        hard = min(range(n), key=lambda i: acc[i]) if n else 0
        best = (math.inf, 0, None)
        for i in range(n):
            ego = _ego(f["ego"][i])
            for row in f["others"][i]:
                if math.hypot(row[1] - ego.x, row[2] - ego.y) > 40.0:
                    continue
                a = _agent(row)
                g = box_gap(ego, EGO_SIZE, a)
                if g < best[0]:
                    best = (g, i, a.kind)
        m = ep["meta"]
        out = {"driver": driver, "scene_id": scene_id, "suite": suite_of(m), "density": m["density"],
               "driver_version": m["driver_version"], "outcome": ep["outcome"], "failure": ep.get("failure"),
               "metrics": {k: _r(v, 3) for k, v in ep["metrics"].items()}, "duration_s": f["t"][-1] if n else 0.0,
               "n_frames": n,
               "end": {"t": f["t"][-1], "speed": f["ego"][-1][3], "accel": acc[-1]} if n else None,
               "hardest_brake": {"t": f["t"][hard], "accel": acc[hard]} if n else None,
               "min_gap": None if best[2] is None else {"t": f["t"][best[1]], "gap_m": _r(best[0]), "kind": best[2]}}
        if m.get("location"):
            out["location"] = m["location"]
        if "mode" in f:  # 판단 갈래를 기록하는 운전자: 갈래별 프레임 수와 첫 비상 감속 시각
            modes = [x for x in f["mode"] if x is not None]
            out["decisions"] = dict(Counter(DECISION_SHORT[x] for x in modes).most_common())
            first = next((i for i, x in enumerate(f["mode"]) if x not in (None, MODE_PLAN)), None)
            out["first_emergency_t"] = None if first is None else f["t"][first]
        return out

    def _rows_idx(self, ep: dict, t_from: float, t_to: float, step: float) -> tuple[list[int], bool, float, bool]:
        times = ep["frames"]["t"]
        dt, end = ep["meta"]["dt"], times[-1]
        lo, hi = sorted((min(max(float(t_from), 0.0), end), min(max(float(t_to), 0.0), end)))
        clipped = any(not 0.0 <= float(x) <= end for x in (t_from, t_to))
        step = max(float(step), dt)
        truncated = (hi - lo) / step + 1 > MAX_ROWS + 1e-9
        if truncated:
            step = (hi - lo) / (MAX_ROWS - 1)
        k = int(math.floor((hi - lo) / step + 1e-9)) + 1
        idx = sorted({min(len(times) - 1, max(0, round((lo + j * step) / dt))) for j in range(k)})
        return idx[:MAX_ROWS], truncated, step, clipped

    def _corridor(self, ego: Ego, others: list, front: bool) -> dict | None:
        cands = []
        for row in others:
            rel = _relative(ego, _agent(row))
            if abs(rel["left_m"]) <= CORRIDOR_M and (rel["ahead_m"] > 0) == front:
                cands.append(rel)
        if not cands:
            return None
        o = min(cands, key=lambda r: r["gap_m"])
        return {"id": o["id"], "kind": o["kind"], "gap_m": o["gap_m"], "rel_speed": o["rel_speed"]}

    def _t_timeseries(self, driver: str, scene_id: str, t_from: float, t_to: float, step: float) -> dict:
        ep = self._load(driver, scene_id)
        f, acc = ep["frames"], ep["accel"]
        idx, truncated, used, clipped = self._rows_idx(ep, t_from, t_to, step)
        rows = []
        for i in idx:
            e = f["ego"][i]
            ego = _ego(e)
            row = {"t": f["t"][i], "speed": e[3], "accel": acc[i], "steer": e[4], "throttle": e[5],
                   "has_plan": f["plan"][i] is not None}
            if "mode" in f:
                mode = f["mode"][i]
                row["decision"] = None if mode is None else DECISION_SHORT[mode]
                if mode == MODE_BLOCKED:
                    row["blocked_by"] = f["blockers"][i]
            row["front"] = self._corridor(ego, f["others"][i], True)
            row["rear"] = self._corridor(ego, f["others"][i], False)
            rows.append(row)
        return {"driver": driver, "scene_id": scene_id, "step_used": _r(used, 3), "rows": rows, "truncated": truncated,
                "clipped": clipped}

    @staticmethod
    def _outside(ep: dict, t: float) -> bool:
        return not 0.0 <= float(t) <= ep["frames"]["t"][-1]

    def _frame(self, ep: dict, t: float) -> int:
        n = len(ep["frames"]["t"])
        return min(n - 1, max(0, round(float(t) / ep["meta"]["dt"])))

    def _t_surroundings(self, driver: str, scene_id: str, t: float) -> dict:
        ep = self._load(driver, scene_id)
        f = ep["frames"]
        i = self._frame(ep, t)
        e = f["ego"][i]
        ego = _ego(e)
        objs = sorted((_relative(ego, _agent(row)) for row in f["others"][i]), key=lambda r: (r["gap_m"], r["id"]))
        for o in objs:
            o.pop("rel_speed")
        return {"driver": driver, "scene_id": scene_id, "t": f["t"][i], "clipped": self._outside(ep, t),
                "ego": {"speed": e[3], "accel": ep["accel"][i], "steer": e[4], "throttle": e[5]},
                "n_objects": len(objs), "objects": objs[:MAX_OBJECTS], "truncated": len(objs) > MAX_OBJECTS}

    def _t_plan_at(self, driver: str, scene_id: str, t: float) -> dict:
        ep = self._load(driver, scene_id)
        f = ep["frames"]
        i = self._frame(ep, t)
        plan = f["plan"][i]
        out = {"driver": driver, "scene_id": scene_id, "t": f["t"][i], "clipped": self._outside(ep, t),
               "has_plan": plan is not None}
        if plan is None:
            out.update(points=[], length_m=0.0, end_left_m=None)
            if driver in NO_PLAN_DRIVERS:
                out["note"] = "이 운전자는 계획 경로를 기록하지 않음"
            return out
        ego = _ego(f["ego"][i])
        pts = [[_r(a), _r(b)] for a, b in (_to_ego(ego, x, y) for x, y in plan)]
        length = sum(math.dist(plan[j], plan[j + 1]) for j in range(len(plan) - 1))
        out.update(points=pts, length_m=_r(length, 1), end_left_m=pts[-1][1])
        mode = f["mode"][i] if "mode" in f else None
        if mode is not None:
            out["decision"] = MODE_NAMES[mode]
            out["plan_kind"] = ("고른 후보 궤적" if mode == MODE_PLAN
                                else "현재 차선 기준 경로 앞 20점(비상 감속 — 고른 후보가 아님)")
            if mode == MODE_BLOCKED:
                by_id = {row[0]: row for row in f["others"][i]}
                out["blocked_by"] = [_relative(ego, _agent(by_id[k])) for k in f["blockers"][i] if k in by_id]
        return out

    def _t_compare_drivers(self, scene_id: str) -> dict:
        results = {}
        for d in DRIVERS:
            path = self.data_dir / "runs" / d / f"{scene_id}.json.gz"
            if "/" in scene_id or not path.exists():
                continue
            rec = _light(path)
            if rec["meta"]["split"] != "dev":
                raise ToolError("시험용 장면은 분석에 쓰지 않습니다(개발용만 — 시험용은 성적표 숫자로만 씀)")
            results[d] = {"driver_version": rec["meta"]["driver_version"], "outcome": rec["outcome"],
                          "failure_kind": (rec["failure"] or {}).get("kind"),
                          "route_completion": _r(rec["metrics"].get("route_completion", 0.0), 3),
                          "duration_s": rec["end_t"]}
        if not results:
            raise ToolError(f"없는 장면: {scene_id}")
        earlier = {}
        for path in sorted(self.data_dir.glob(f"archive/*/runs/*/{scene_id}.json.gz")):
            rec = _light(path)
            m = rec["meta"]
            if m["driver"] not in results or m["driver_version"] == results[m["driver"]]["driver_version"]:
                continue
            earlier[f"{m['driver']} {m['driver_version']}"] = {
                "outcome": rec["outcome"], "failure_kind": (rec["failure"] or {}).get("kind"),
                "route_completion": _r(rec["metrics"].get("route_completion", 0.0), 3), "duration_s": rec["end_t"]}
        out = {"scene_id": scene_id, "results": results}
        if earlier:
            out["earlier_versions"] = earlier
        return out


@lru_cache(maxsize=32)
def _full(path: Path) -> dict:
    """프레임까지 읽고 가속(속도 차분)을 붙인다. 최근 32개만 기억."""
    ep = read_gz_json(path)
    v, dt = [row[3] for row in ep["frames"]["ego"]], ep["meta"]["dt"]
    acc = [_r((v[i] - v[i - 1]) / dt) for i in range(1, len(v))]
    ep["accel"] = ([acc[0]] if acc else [0.0]) + acc if v else []
    return ep
