"""러너 결과(runs/, maps/)를 웹사이트가 읽는 데이터 묶음으로 만든다."""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from collections import Counter
from collections.abc import Sequence
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from avp.frames import read_gz_json, write_gz_json
from avp.metrics import aggregate

LABELS = {
    "reference": "참고선 (MetaDrive 내장 IDM · 내 버전 아님)",
    "v1": "v1 차선 유지",
    "v2": "v2 차선 변경·회피",
    "human": "실제 운전자 (nuScenes 기록 재생 · 참고용)",
    "e2e": "E2E 카메라 (학생)",
}
CAMERA_DRIVERS = ("e2e",)  # 모델이 본 카메라 영상을 함께 싣는 운전자 (runner가 data/camera/<운전자>/에 남김)
LATEST = "v2"  # 대표 장면·영상·첫 화면 숫자의 기준이 되는 최신 내 버전
PREVIOUS = {"v2": "v1"}  # 개선 폭 = 새 버전 − 직전 버전


def pick_hero(rows: Sequence[dict], driver: str = LATEST) -> str | None:
    """대표 장면: 최신 운전자 · 시험용(없으면 개발용) · 교통량 중간 · 도착한 장면 중 소요 시간이 중앙값(짝수면 작은 쪽).

    잘 나온 장면을 골라 보여주지 않으려고 규칙으로 자동 선택한다.
    """
    mine = [r for r in rows if r["driver"] == driver and r["density"] == "mid" and r["outcome"] == "arrived"]
    split = "test" if any(r["split"] == "test" for r in rows if r["driver"] == driver) else "dev"
    cand = sorted((r for r in mine if r["split"] == split), key=lambda r: (r["duration_s"], r["scene_id"]))
    if not cand:
        return None
    return cand[(len(cand) - 1) // 2]["scene_id"]


def _suite(row: dict) -> str:
    """장면 묶음: 실제 장면(nuScenes) "real" / 자체 생성 지도 "pg"."""
    return "real" if row["density"] == "real" else "pg"


def improvements(rows: Sequence[dict]) -> list[dict]:
    """개선 폭 = 새 버전 − 직전 버전 (장면 묶음·분할별, 비율은 0~1 차이)."""
    out = []
    for new, prev in PREVIOUS.items():
        for suite, split in sorted({(_suite(r), r["split"]) for r in rows}):
            a = [r for r in rows if r["driver"] == new and r["split"] == split and _suite(r) == suite]
            b = [r for r in rows if r["driver"] == prev and r["split"] == split and _suite(r) == suite]
            if not a or not b:
                continue

            def rate(rs, pred):
                return sum(1 for r in rs if pred(r["outcome"])) / len(rs)

            def mean_rc(rs):
                return sum(r["route_completion"] for r in rs) / len(rs)

            crash = lambda o: o in ("crash_vehicle", "crash_object")  # noqa: E731
            out.append({"driver": new, "previous": prev, "split": split, "suite": suite,
                        "crash": {"value": rate(a, crash) - rate(b, crash)},
                        "arrived": {"value": rate(a, lambda o: o == "arrived") - rate(b, lambda o: o == "arrived")},
                        "route_completion": {"value": mean_rc(a) - mean_rc(b)}})
    return out


POSTER_TIMEOUT_S = 60  # 영상 하나 표지 뽑기 시간 제한(보통 1초 안)


def _poster(src: Path, dst: Path) -> bool:
    """영상 끝 1초 전 프레임을 표지(JPEG)로 뽑는다 — 첫 화면 영상이 재생 전 검은 상자로 보이지 않게.

    실패 장면 영상은 끝(충돌·이탈) 직전이 가장 많은 것을 보여 준다. ffmpeg가 없거나 실패하면 False(표지 없이 영상만 싣는다).
    """
    if shutil.which("ffmpeg") is None:
        return False
    for seek in (["-sseof", "-1"], []):  # 1초보다 짧은 영상이면 첫 프레임
        try:  # 표준 입력을 닫아 입력을 기다리며 멈추지 않게, 망가진 영상에 붙잡히지 않게 시간 제한
            r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *seek, "-i", str(src), "-frames:v", "1",
                                "-vf", "scale='min(800,iw)':-2", "-q:v", "5", str(dst)],
                               capture_output=True, stdin=subprocess.DEVNULL, timeout=POSTER_TIMEOUT_S)
        except subprocess.TimeoutExpired:
            break
        if r.returncode == 0 and dst.exists() and dst.stat().st_size > 0:
            return True
    dst.unlink(missing_ok=True)
    return False


def _video_frames(path: Path) -> int | None:
    """mp4 영상의 프레임 수(ffprobe, 머리 정보만 읽음). ffprobe가 없거나 읽지 못하면 None."""
    if shutil.which("ffprobe") is None:
        return None
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=nb_frames",
                            "-of", "csv=p=0", str(path)], capture_output=True, text=True, stdin=subprocess.DEVNULL,
                           timeout=POSTER_TIMEOUT_S)
        return int(r.stdout.strip())
    except (subprocess.TimeoutExpired, ValueError):
        return None


def _camera_videos(data_dir: Path, out_dir: Path, scenes: dict, n_frames: dict) -> dict[str, dict[str, str]]:
    """시험용이고 공개 묶음에 든 장면의 카메라 영상만 싣는다(작업 10). {운전자: {장면: 경로}}.

    영상 프레임 i = 행동 i(재생 시각 i × dt)이고, 끝 프레임(종료 순간)에는 행동이 없어 기록보다 1장 적을 수 있다.
    길이가 이와 다르면 다른 실행의 영상이므로, 확인할 수 없으면(ffprobe 없음) 시간이 어긋날 수 있으므로 싣지 않는다.
    """
    camera: dict[str, dict[str, str]] = {}
    dropped = []
    for drv in CAMERA_DRIVERS:
        for sid in sorted(scenes):
            src = data_dir / "camera" / drv / f"{sid}.mp4"
            if scenes[sid]["split"] != "test" or drv not in scenes[sid]["results"] or not src.exists():
                continue
            n, want = _video_frames(src), n_frames[(drv, sid)]
            if n is None or not want - 1 <= n <= want:
                dropped.append(f"{drv}/{sid}")
                continue
            rel = f"camera/{drv}/{sid}.mp4"
            (out_dir / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, out_dir / rel)
            camera.setdefault(drv, {})[sid] = rel
    if dropped:
        why = "ffprobe 없음" if shutil.which("ffprobe") is None else "기록과 길이가 다름"
        print(f"카메라 영상 {len(dropped)}개를 싣지 않음({why}): {', '.join(dropped[:5])}"
              f"{' …' if len(dropped) > 5 else ''}", file=sys.stderr)
    return camera


def _prepare_out(out_dir: Path) -> None:
    """출력 폴더는 비어 있거나 이전 묶음(index.json 있음)일 때만 지우고 다시 만든다."""
    if out_dir.exists() and any(out_dir.iterdir()):
        if not (out_dir / "index.json").exists():
            raise ValueError(f"{out_dir}는 비어 있지 않고 이전 사이트 묶음도 아닙니다. 다른 경로를 지정하세요.")
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)


def _thin_others(ep: dict, others_hz: float) -> dict:
    """공개용 사본에서 주변 차를 others_hz 주기로만 남긴다(빠진 프레임은 null → 웹이 앞뒤로 보간).

    마지막 프레임(충돌·이탈 순간)은 늘 남긴다 — 빠지면 웹이 그 앞 기록에 붙잡아 두어 충돌 상대가 어긋나 보인다.
    """
    step = max(1, round(1.0 / (ep["meta"]["dt"] * others_hz)))
    others = ep["frames"]["others"]
    last = len(others) - 1
    ep["frames"]["others"] = [o if i % step == 0 or i == last else None for i, o in enumerate(others)]
    return ep


def _real_block(rows: Sequence[dict], failures: dict, data_dir: Path, real_mode: str) -> dict:
    """성적표의 실제 장면 요약: 공개 방식, 분할별 포함·제외 장면 수, 실제 운전자 미도착 수, 개발용 실패 유형 수."""
    real = [r for r in rows if r["density"] == "real"]
    splits = {}
    for split in ("dev", "test"):
        f = data_dir / "nuscenes" / split / "scenes.json"
        if not f.exists():
            continue
        listed = json.loads(f.read_text("utf-8"))["scenes"]
        splits[split] = {"included": sum(1 for s in listed if s["included"]),
                         "excluded": sum(1 for s in listed if not s["included"]),
                         "human_not_arrived": sum(1 for r in real if r["driver"] == "human" and r["split"] == split
                                                  and r["outcome"] != "arrived")}
    kinds: dict[str, Counter] = {}
    for r in real:
        fail = failures.get((r["driver"], r["scene_id"]))
        if r["split"] == "dev" and fail and r["driver"] != "human":
            kinds.setdefault(r["driver"], Counter())[fail["kind"]] += 1
    return {"mode": real_mode, "splits": splits, "failure_kinds": {d: dict(c) for d, c in sorted(kinds.items())}}


def analysis_site(data_dir: Path) -> dict | None:
    """본인이 검증한 실패 분석만(개발용, 근거 있는 주장만) 공개용으로 고른다. 없으면 None (결정 기록 0011).

    초안(report)·모델 원문(ai_report)은 싣지 않는다. 호출 기록(trace)은 에이전트 설계를 보여 주려고 싣는다.
    """
    groups = []
    for path in sorted((Path(data_dir) / "analysis").glob("*.json")):
        a = json.loads(path.read_text("utf-8"))
        pub = a.get("published")
        if a.get("status") != "검증됨" or a.get("split") != "dev" or not pub:
            continue
        claims = [c for c in pub["claims"] if c.get("supported") and any(e.get("ok") for e in c["evidence"])]
        if not claims:
            continue
        groups.append({k: a.get(k) for k in ("id", "driver", "driver_version", "suite", "kind", "n_scenes", "model",
                                             "created_at", "code_commit", "trace", "usage")}
                      | {"verified_at": a["review"]["verified_at"], "summary": pub["summary"],
                         "summary_edited": pub["summary_edited"], "claims": claims, "unknowns": pub.get("unknowns", []),
                         "unknowns_edited": pub.get("unknowns_edited", False)})
    return {"schema": "avp.analysis-site/1", "groups": groups} if groups else None


MODELS_DIR = Path(__file__).resolve().parents[1] / "models"  # 확정한 E2E 모델과 기록(json)


def _model_entry(model_id: str | None, models_dir: Path) -> dict:
    """결과 meta의 모델 id('<파일>@<sha12>')에 맞는 모델 기록에서 ONNX 추론만의 지연(p50) — sha가 다르면 싣지 않는다."""
    if not model_id:
        return {}
    name, _, sha = model_id.partition("@")
    rec = Path(models_dir) / (Path(name).stem + ".json")
    if not rec.exists():
        return {"model": model_id}
    meta = json.loads(rec.read_text("utf-8"))
    p50 = (meta.get("latency_ms") or {}).get("p50")
    return {"model": model_id, **({"onnx_p50_ms": p50} if meta.get("sha12") == sha and p50 is not None else {})}


def build_site_data(data_dir: Path, out_dir: Path, others_hz: float | None = None,
                    real_mode: Literal["numbers", "test", "full"] = "numbers", ledger_path: Path | None = None,
                    models_dir: Path = MODELS_DIR) -> None:
    """실제 장면(nuScenes) 공개 범위. 숫자(성적표)는 늘 싣고, 궤적·지도·장면 목록은:
    numbers(기본) = 싣지 않음, test = 시험용 장면만(2026-12-02 사용자 결정), full = 전부. 결정 기록 0008.
    """
    data_dir, out_dir = Path(data_dir), Path(out_dir)
    episodes = sorted(data_dir.glob("runs/*/*.json.gz"))
    _prepare_out(out_dir)
    rows, versions, scenes, failures, n_frames, models = [], {}, {}, {}, {}, {}
    for path in episodes:
        ep = read_gz_json(path)
        m = ep["meta"]
        if m.get("model"):
            models.setdefault(m["driver"], Counter())[m["model"]] += 1
        rows.append({"scene_id": m["scene_id"], "driver": m["driver"], "split": m["split"], "density": m["density"],
                     "outcome": ep["outcome"], **ep["metrics"]})
        versions.setdefault(m["driver"], Counter())[m["driver_version"]] += 1
        failures[(m["driver"], m["scene_id"])] = ep.get("failure")
        n_frames[(m["driver"], m["scene_id"])] = len(ep["frames"]["t"])
        if m["density"] == "real" and not (real_mode == "full" or (real_mode == "test" and m["split"] == "test")):
            continue  # 공개 범위 밖: 장면 목록·재생 파일에 넣지 않는다(성적표 숫자에는 위에서 이미 들어감)
        sc = scenes.setdefault(m["scene_id"], {"scene_id": m["scene_id"], "split": m["split"],
                                               "density": m["density"], "seed": m["seed"], "results": {}})
        if m["density"] == "real":
            sc["location"], sc["source_scene"] = m.get("location"), m.get("source_scene")
        sc["results"][m["driver"]] = {"outcome": ep["outcome"], "route_completion": ep["metrics"]["route_completion"],
                                      "duration_s": ep["metrics"]["duration_s"], "failure": ep.get("failure")}
        dest = out_dir / "episodes" / m["driver"] / path.name
        if others_hz:
            write_gz_json(_thin_others(ep, others_hz), dest)
        else:
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, dest)
    # 지도 결함(실선이 가로막아 지날 틈이 없는 경로): python -m avp mapcheck 결과가 있는 분할만 표시
    checked = {}
    for split in ("dev", "test"):
        f = data_dir / "mapcheck" / f"{split}.json"
        if f.exists():
            checked[split] = {int(k) for k in json.loads(f.read_text("utf-8"))["blocked"]}
    for sc in scenes.values():
        if sc["split"] in checked and sc["density"] != "real":  # 지도 결함 검사는 자체 생성 지도(시드)만
            sc["map_blocked"] = sc["seed"] in checked[sc["split"]]
    map_blocked = {split: {"maps": len(seeds), "checked": True,
                           "scenes": sum(1 for sc in scenes.values() if sc["split"] == split and sc.get("map_blocked"))}
                   for split, seeds in checked.items()}
    for sid in scenes:
        src = data_dir / "maps" / f"{sid}.json.gz"
        if src.exists():
            (out_dir / "maps").mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, out_dir / "maps" / src.name)
    clips = []
    manifest = data_dir / "clips" / "clips.json"
    if manifest.exists():
        for c in json.loads(manifest.read_text("utf-8")):
            src = data_dir / "clips" / c["driver"] / f"{c['scene_id']}.mp4"
            episode = data_dir / "runs" / c["driver"] / f"{c['scene_id']}.json.gz"
            if not src.exists() or c["scene_id"] not in scenes or not episode.exists():
                continue
            # 영상을 만든 뒤 기록이 다시 만들어졌으면(지문 불일치) 오래된 영상이므로 싣지 않는다
            if hashlib.sha256(episode.read_bytes()).hexdigest() != c.get("episode_sha256"):
                continue
            rel = f"clips/{c['driver']}/{c['scene_id']}.mp4"
            (out_dir / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, out_dir / rel)
            clip = {"driver": c["driver"], "scene_id": c["scene_id"], "reason": c["reason"], "path": rel}
            poster = rel.removesuffix(".mp4") + ".jpg"
            if _poster(src, out_dir / poster):
                clip["poster"] = poster
            clips.append(clip)
    index = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "drivers": [{"name": d, "version": c.most_common(1)[0][0], "label": LABELS.get(d, d),
                     **(_model_entry(models[d].most_common(1)[0][0], models_dir) if d in models else {})}
                    for d, c in sorted(versions.items())],
        "hero_scene_id": pick_hero(rows),
        "scenes": [scenes[k] for k in sorted(scenes)],
        "clips": clips,
        "camera": _camera_videos(data_dir, out_dir, scenes, n_frames),
    }
    (out_dir / "index.json").write_text(json.dumps(index, ensure_ascii=False, separators=(",", ":")), "utf-8")
    scorecard = aggregate(rows) | {"improvements": improvements(rows), "map_blocked": map_blocked}
    if any(r["density"] == "real" for r in rows):
        scorecard["real"] = _real_block(rows, failures, data_dir, real_mode)
    # 계보: 원장(data/ledger.sqlite)이 있으면 성적표 그룹별 출처 요약을 싣는다(원장 파일 자체는 싣지 않음, 0010)
    ledger_file = Path(ledger_path) if ledger_path else data_dir / "ledger.sqlite"
    if ledger_file.exists():
        from avp.ledger import connect, lineage

        conn = connect(ledger_file)
        try:
            lin = lineage(conn, data_dir)
        finally:
            conn.close()
        (out_dir / "lineage.json").write_text(json.dumps(lin, ensure_ascii=False, separators=(",", ":")), "utf-8")
    (out_dir / "scorecard.json").write_text(json.dumps(scorecard, ensure_ascii=False, separators=(",", ":")), "utf-8")
    live = data_dir / "live" / "recording.json.gz"  # 관제 보기 녹화본 (python -m avp live record)
    if live.exists():
        (out_dir / "live").mkdir(parents=True, exist_ok=True)
        shutil.copyfile(live, out_dir / "live" / live.name)
    site_analysis = analysis_site(data_dir)
    if site_analysis:
        (out_dir / "analysis.json").write_text(json.dumps(site_analysis, ensure_ascii=False, separators=(",", ":")),
                                               "utf-8")
