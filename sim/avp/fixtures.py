"""웹 테스트용 합성 데이터(MetaDrive 불필요). 장면 id는 'fixture-'로 시작해 실제 결과와 섞이지 않는다.

실제 장면 픽스처(fixture-dev-real-*)도 손으로 만든 합성 데이터이며 nuScenes 가공물이 아니다.
"""
from __future__ import annotations

import hashlib
import json
import math
import shutil
import subprocess
import tempfile
from pathlib import Path

from avp.frames import (Agent, Ego, Episode, EpisodeMeta, Frame, Line, MapGeometry, episode_to_json, map_to_json,
                        write_gz_json)
from avp.failure import classify_failure
from avp.metrics import episode_metrics
from avp.publish import build_site_data

DT = 0.1


def _road_map(length: float) -> MapGeometry:
    xs = [float(x) for x in range(0, int(length) + 1)]
    edge_r = tuple((x, -1.75) for x in xs)
    lane_div = tuple((x, 1.75) for x in xs)
    edge_l = tuple((x, 5.25) for x in xs)
    return MapGeometry(lines=(Line("edge", edge_r), Line("broken", lane_div), Line("edge", edge_l)))


def _episode(scene_id, split, density, seed, driver, n, n_others, outcome, real: bool = False) -> Episode:
    frames = []
    for i in range(n):
        t = i * DT
        v = 10.0
        x, y = v * t, 0.3 * math.sin(t / 3.0)
        ego = Ego(x=x, y=y, heading=0.1 * math.cos(t / 3.0), speed=v, steer=0.05 * math.cos(t), throttle=0.1)
        others = tuple(Agent(id=k, x=20.0 + 15.0 * k + 8.0 * t, y=3.5 * (k % 2), heading=0.0, length=4.5, width=1.85,
                             speed=8.0) for k in range(n_others))
        if real:  # 길을 건너는 보행자 하나와 길가의 콘 하나
            others += (Agent(id=90, x=30.0, y=-3.0 + 0.8 * t, heading=1.57, length=0.7, width=0.7, speed=0.8,
                             kind="pedestrian"),
                       Agent(id=91, x=12.0, y=-2.5, heading=0.0, length=0.8, width=0.8, speed=0.0, kind="object"))
        plan = None if driver == "reference" else tuple((x + j, y) for j in range(20))
        frames.append(Frame(t=t, ego=ego, others=others, plan=plan))
    rc = 1.0 if outcome == "arrived" else 0.05
    act = None if driver == "reference" else [28.0 if driver == "e2e" else 1.0] * n
    meta = EpisodeMeta(scene_id=scene_id, split=split, density=density, seed=seed, driver=driver,
                       driver_version=DRIVER_VERSION[driver], dt=DT,
                       metadrive_version="0.4.3", code_commit="fixture",
                       location="singapore-onenorth" if real else None, source_scene="fixture-scene" if real else None,
                       **({"model": "fixture-e2e.onnx@000000000000", "train_data": "fixture"} if driver == "e2e" else {}))
    failure = classify_failure(outcome, frames[-1].ego, frames[-1].others, None if real else "2X0_0_", 0.0, real=real)
    return Episode(meta=meta, frames=tuple(frames), outcome=outcome, metrics=episode_metrics(frames, rc, act, DT),
                   failure=failure)


DRIVER_VERSION = {"reference": "metadrive-0.4.3-idm", "v1": "1.0.0", "v2": "1.0.0-dev", "human": "nuscenes-log",
                  "e2e": "1.0.0"}
SCENES = [
    # (scene_id, split, density, seed, 프레임 수, 주변 차 수, {운전자: 결과}) — 결과가 없는 운전자는 그 장면을 돌리지 않음
    ("fixture-dev-low-00000", "dev", "low", 0, 120, 0, {"reference": "arrived", "v1": "arrived"}),  # v2 없음
    ("fixture-dev-mid-00001", "dev", "mid", 1, 2, 2,
     {"reference": "crash_vehicle", "v1": "crash_vehicle", "v2": "crash_vehicle"}),
    ("fixture-test-mid-00002", "test", "mid", 2, 150, 3,
     {"reference": "arrived", "v1": "crash_vehicle", "v2": "arrived", "e2e": "out_of_road"}),
]

REAL_SCENES = [
    # (scene_id, split, nuScenes 번호 자리, 프레임 수, {운전자: 결과}) — 합성 데이터
    ("fixture-dev-real-00001", "dev", 1, 80, {"human": "arrived", "v2": "crash_vehicle"}),
]


def write_fixture_dataset(out_dir: Path) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        data = Path(tmp)
        for sid, split, density, seed, n, n_others, outcomes in SCENES:
            for driver, outcome in outcomes.items():
                ep = _episode(sid, split, density, seed, driver, n, n_others, outcome)
                write_gz_json(episode_to_json(ep), data / "runs" / driver / f"{sid}.json.gz")
            write_gz_json(map_to_json(_road_map(max(30.0, n * DT * 10.0 + 20.0))), data / "maps" / f"{sid}.json.gz")
        for sid, split, number, n, outcomes in REAL_SCENES:
            for driver, outcome in outcomes.items():
                ep = _episode(sid, split, "real", number, driver, n, 1, outcome, real=True)
                write_gz_json(episode_to_json(ep), data / "runs" / driver / f"{sid}.json.gz")
            write_gz_json(map_to_json(_road_map(n * DT * 10.0 + 20.0)), data / "maps" / f"{sid}.json.gz")
        (data / "nuscenes" / "dev").mkdir(parents=True)
        (data / "nuscenes" / "dev" / "scenes.json").write_text(json.dumps(
            {"split": "dev", "db": "fixture", "min_path_m": 20.0,
             "scenes": [{"name": "fixture-scene", "included": True}, {"name": "fixture-static", "included": False}]}),
            "utf-8")
        (data / "mapcheck").mkdir(parents=True, exist_ok=True)  # 개발용 시드 1 지도가 막힘(지도 결함)
        (data / "mapcheck" / "dev.json").write_text(json.dumps(
            {"split": "dev", "seeds_checked": 100, "blocked": {"1": [["2X0_0_", "2X0_1_"]]}}), "utf-8")
        (data / "mapcheck" / "test.json").write_text(json.dumps(
            {"split": "test", "seeds_checked": 100, "blocked": {}}), "utf-8")
        if shutil.which("ffmpeg"):  # 웹 테스트용 1초짜리 영상(실제 MetaDrive 화면 아님)
            clip = data / "clips" / "v2" / "fixture-test-mid-00002.mp4"
            clip.parent.mkdir(parents=True)
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=size=320x180:rate=10",
                            "-t", "1", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "35", str(clip)], check=True)
            sha = hashlib.sha256((data / "runs" / "v2" / "fixture-test-mid-00002.json.gz").read_bytes()).hexdigest()
            (data / "clips" / "clips.json").write_text(json.dumps(
                [{"driver": "v2", "scene_id": "fixture-test-mid-00002", "reason": "대표 장면", "episode_sha256": sha}],
                ensure_ascii=False))
            # E2E 카메라 영상 자리(실제 카메라 아님): 160×96, 기록 150프레임 → 행동 149번 = 149장
            cam = data / "camera" / "e2e" / "fixture-test-mid-00002.mp4"
            cam.parent.mkdir(parents=True)
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=size=160x96:rate=10",
                            "-frames:v", "149", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "35", str(cam)],
                           check=True)
        from avp.ledger import connect, import_existing

        conn = connect(data / "ledger.sqlite")  # 원장 도입 전 결과처럼 재구성 → 묶음에 계보(lineage.json)가 생긴다
        try:
            import_existing(conn, data)
        finally:
            conn.close()
        _fixture_analysis(data)
        _fixture_live(data)
        models = data / "models"  # 픽스처 모델 기록 — 성적표의 ONNX 추론 지연 문구를 웹 시험이 보게
        models.mkdir()
        (models / "fixture-e2e.json").write_text(json.dumps({"sha12": "000000000000", "latency_ms": {"p50": 0.9}}),
                                                 "utf-8")
        build_site_data(data, Path(out_dir), real_mode="full", models_dir=models)  # 웹 테스트가 실제 장면 재생 화면도 확인하도록


def _fixture_analysis(data: Path) -> None:
    """웹 테스트용 '본인 검증된' 실패 분석 하나. 손으로 쓴 보고서를 실제 도구·근거 확인·검토 반영 코드로 통과시킨다
    (모델 호출 없음 — 내용은 합성 데이터에 대한 예시일 뿐 실제 분석이 아니다)."""
    from avp.agent.report import check_report
    from avp.agent.review import apply_review, review_markdown
    from avp.agent.tools import ToolBox

    box, sid = ToolBox(data), "fixture-dev-mid-00001"
    calls = [("scene_summary", {"driver": "v2", "scene_id": sid, "purpose": "충돌 순간의 속도와 가장 가까웠던 물체 확인"}),
             ("timeseries", {"driver": "v2", "scene_id": sid, "t_from": 0.0, "t_to": 0.1, "step": 0.1,
                             "purpose": "충돌 직전 속도 변화 확인"})]
    trace = []
    for i, (name, args) in enumerate(calls, 1):
        trace.append({"id": f"c{i}", "tool": name, "purpose": args["purpose"],
                      "input": {k: v for k, v in args.items() if k != "purpose"},
                      "output": box.call(name, args, f"c{i}"), "is_error": False})
    raw = {"summary": "(예시) 합성 장면에서 내 차가 속도를 줄이지 않은 채 앞 물체와 부딪혔다.",
           "claims": [{"kind": "관찰", "text": "(예시) 충돌 순간 속도가 10 m/s였다.", "confidence": "높음",
                       "evidence": [{"call_id": "c1", "pointer": "/end/speed", "note": "끝 순간 속도"}]},
                      {"kind": "원인 가설", "text": "(예시) 감속하지 않았다.", "confidence": "중간",
                       "evidence": [{"call_id": "c2", "pointer": "/rows/1/accel", "note": "직전 가속"}]}],
           "unknowns": ["(예시) 운전자가 앞 물체를 언제 봤는지"]}
    a = {"schema": "avp.analysis/1", "id": "v2-pg-fixture", "driver": "v2", "driver_version": "1.0.0-dev", "suite": "pg",
         "split": "dev", "kind": "앞차 추돌", "n_scenes": 1, "scene_ids": [sid], "status": "초안", "stop": "보고서 완성",
         "model": "claude-opus-5-5", "effort": "high", "created_at": "2026-12-02T00:00:00+00:00",
         "code_commit": "fixture", "report": check_report(raw, trace), "ai_report": raw, "trace": trace, "turns": [],
         "usage": {"input_tokens": 0, "output_tokens": 0, "cache_write": 0, "cache_read": 0, "cost_usd_est": 0.0},
         "limits": {}, "review": {"verified_at": None, "edited": False}}
    md = review_markdown(a).replace("검증: 아니오", "검증: 예").replace("(예시) 감속하지 않았다.", "(예시) 감속하지 않았다(본인 수정).")
    out = apply_review(a, md, "2026-12-02")
    (data / "analysis").mkdir(parents=True, exist_ok=True)
    (data / "analysis" / "v2-pg-fixture.json").write_text(json.dumps(out, ensure_ascii=False), "utf-8")


def _fixture_live(data: Path) -> None:
    """관제 보기 녹화본 픽스처: 장난감 실행(FakeRun) 2개 — MetaDrive 결과가 아니다."""
    from avp.live.record import fake_recording

    write_gz_json(fake_recording(), data / "live" / "recording.json.gz")
