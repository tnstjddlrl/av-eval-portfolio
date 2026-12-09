"""명령줄: python -m avp {run, summary, publish, clips, release-check, fixture, mapcheck, nrt, real-scenes, ledger, relabel,
analyze, analysis, live, e2e}"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from avp.drivers import DRIVERS
from avp.sim.env import DENSITY

TEST_GUARD = "시험용 세트는 버전 확정 때만 실행합니다. 확정했다면 --confirm-final을 붙이세요."


def _parse_seeds(text: str) -> list[int]:
    """'0-79' 또는 '1,2,5' 또는 섞어서."""
    out: list[int] = []
    for part in text.split(","):
        a, sep, b = part.strip().partition("-")
        out.extend(range(int(a), int(b) + 1) if sep else [int(a)])
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m avp", description="자율주행 포트폴리오 평가 도구")
    sub = parser.add_subparsers(dest="cmd", required=True)

    run = sub.add_parser("run", help="운전자를 평가 세트에서 실행")
    run.add_argument("--driver", required=True, choices=sorted([*DRIVERS, "e2e"]))
    run.add_argument("--model", default=None, help="e2e: ONNX 모델 파일(옆에 같은 이름 .json 기록 필요)")
    run.add_argument("--split", required=True, choices=["dev", "test"])
    run.add_argument("--density", default="low,mid,high", help="low,mid,high 중에서, 또는 real(nuScenes 실제 장면)")
    run.add_argument("--real-dir", default="../data/nuscenes", help="실제 장면 목록·DB 폴더 (python -m avp real-scenes)")
    run.add_argument("--ledger", default=None, help="실행·데이터 원장 파일 (기본 <--out>/ledger.sqlite)")
    run.add_argument("--limit", type=int, default=None, help="(분할, 교통량) 조합마다 앞에서 N개 시드")
    run.add_argument("--workers", type=int, default=6)
    run.add_argument("--confirm-final", action="store_true", help="시험용 세트 실행 확인(버전 확정 때만)")
    run.add_argument("--out", default="../data")
    run.add_argument("--v1", nargs="*", default=None, metavar="키=값",
                     help="v1 실험 설정 (예: k_lookahead=0.5 a_lat_max=2.0). 결과 버전에 표시됨 — 실험은 --out ../data-exp/<이름>로")

    summary = sub.add_parser("summary", help="결과 요약 표")
    summary.add_argument("--data", default="../data")

    publish = sub.add_parser("publish", help="웹사이트용 데이터 묶음 만들기")
    publish.add_argument("--data", default="../data")
    publish.add_argument("--out", default="../web/public/data")
    publish.add_argument("--others-hz", type=float, default=None, help="공개용 사본의 주변 차 기록 주기(Hz)")
    publish.add_argument("--real", choices=["numbers", "test", "full"], default="numbers",
                         help="실제 장면(nuScenes) 재생 공개 범위: numbers = 숫자만(기본), test = 시험용만, full = 전부 "
                              "(test·full은 약관 확인 기록 필요)")

    clips = sub.add_parser("clips", help="규칙으로 고른 장면을 MetaDrive 화면으로 렌더링해 영상 만들기 (창이 열림)")
    clips.add_argument("--data", default="../data")
    clips.add_argument("--max-seconds", type=float, default=30.0)

    rel = sub.add_parser("release-check", help="공개 전 검사 (본인 글·관문 통과·버전 확정·시험용 결과)")
    rel.add_argument("--repo", default="..")

    fixture = sub.add_parser("fixture", help="웹 테스트용 합성 데이터 묶음 만들기")
    fixture.add_argument("--out", default="../web/e2e/fixtures/data")

    mc = sub.add_parser("mapcheck", help="지도 결함 검사: 실선이 가로막아 차가 지날 틈이 없는 경로 조각을 찾아 data/mapcheck/<분할>.json에 기록")
    mc.add_argument("--split", required=True, choices=["dev", "test"])
    mc.add_argument("--out", default="../data")

    nrt = sub.add_parser("nrt", help="회귀 시험: 개발용 일부 장면 결과를 기준값과 비교 (나빠지면 종료 코드 1)")
    nrt.add_argument("--baseline", default=None, help="기준값 파일 (기본 sim/nrt/baseline.json)")
    nrt.add_argument("--update", action="store_true", help="기준값을 지금 결과로 새로 씀 (의도한 변경일 때만)")
    nrt.add_argument("--limit", type=int, default=10)
    nrt.add_argument("--workers", type=int, default=4)

    lg = sub.add_parser("ledger", help="실행·데이터 원장: import(결과 파일로 재구성) / runs(실행 기록 표)")
    lg.add_argument("action", choices=["import", "runs"])
    lg.add_argument("--data", default="../data")

    rl = sub.add_parser("relabel", help="결과 파일 재분류: 자체 생성 지도 차량 충돌의 상대 = 실제로 닿은 차(결정 기록 0017), "
                                        "막힌 조각(data/mapcheck)의 도로 이탈 = 지도 결함(0018) "
                                        "— 기본은 미리 보기, --apply면 파일을 고치고 원장에 기록")
    rl.add_argument("--data", default="../data")
    rl.add_argument("--apply", action="store_true")

    rs = sub.add_parser("real-scenes", help="실제 장면(nuScenes 변환 DB) 목록 만들기: 정지 장면 제외 → <real-dir>/<분할>/scenes.json")
    rs.add_argument("--split", required=True, choices=["dev", "test"])
    rs.add_argument("--real-dir", default="../data/nuscenes")

    az = sub.add_parser("analyze", help="실패 분석 AI 에이전트: 개발용 실패 묶음마다 원인 초안을 쓴다 (Claude API, 비용 발생)")
    az.add_argument("--data", default="../data")
    az.add_argument("--driver", nargs="+", default=["v2"], choices=["v1", "v2"])
    az.add_argument("--suite", nargs="+", default=["pg", "real"], choices=["pg", "real"])
    az.add_argument("--min-scenes", type=int, default=3)
    az.add_argument("--max-groups", type=int, default=None)
    az.add_argument("--budget-usd", type=float, default=6.0, help="실행 전체 추정 비용 상한(달러)")
    az.add_argument("--redo", action="store_true", help="이미 분석한 묶음도 다시 (검증된 분석은 제외)")
    az.add_argument("--group", nargs="+", default=None, help="이 묶음 id만 (python -m avp analyze --dry-run으로 id 확인)")
    az.add_argument("--dry-run", action="store_true", help="키·네트워크 없이 묶음과 최대 비용만 보기")

    ans = sub.add_parser("analysis", help="실패 분석 초안: list(목록) / accept(검토 파일 반영 — 검증: 예인 것만)")
    ans.add_argument("action", choices=["list", "accept"])
    ans.add_argument("--data", default="../data")

    lv = sub.add_parser("live", help="다중 실행 관제: serve(로컬 서버) / record(녹화본) / scenes(장면 선정)")
    lv_sub = lv.add_subparsers(dest="live_cmd", required=True)
    lv_serve = lv_sub.add_parser("serve", help="로컬 관제 서버 (WebSocket /live, 상태 /health)")
    lv_serve.add_argument("--host", default="127.0.0.1", help="기본은 이 컴퓨터에서만 접속")
    lv_serve.add_argument("--port", type=int, default=8765)
    lv_scenes = lv_sub.add_parser("scenes", help="관제 장면 규칙 선정 → sim/avp/live/scenes.json")
    lv_scenes.add_argument("--data", default="../data")
    lv_rec = lv_sub.add_parser("record", help="관제 세션 녹화본 만들기 (정해진 명령 포함, 시계 없이 끝까지)")
    lv_rec.add_argument("--out", default="../data/live/recording.json.gz")
    lv_rec.add_argument("--fake", action="store_true", help="MetaDrive 없이 장난감 실행 2개로(웹 시험·형식 확인용)")

    e2 = sub.add_parser("e2e", help="카메라 E2E: collect(수집) / train / export / dagger / validate")
    e2_sub = e2.add_subparsers(dest="e2e_cmd", required=True)
    e2c = e2_sub.add_parser("collect", help="선생님(v2) 운전 데이터 수집 — 개발용만 (카메라 창이 뜸)")
    e2c.add_argument("--split", default="dev")
    e2c.add_argument("--seeds", default="0-79", help="합성 장면 시드: 0-79 또는 1,2,5")
    e2c.add_argument("--density", default="low,mid,high")
    e2c.add_argument("--real", action="store_true", help="합성 대신 실제 장면(nuScenes 개발용)")
    e2c.add_argument("--real-dir", default="../data/nuscenes")
    e2c.add_argument("--real-slice", default="0:103", help="포함 장면 목록의 범위(학습 0:103, 검증 103:)")
    e2c.add_argument("--tag", default="bc")
    e2c.add_argument("--every", type=int, default=2)
    e2c.add_argument("--noise", type=float, default=0.0, help="DART 조향 잡음 σ")
    e2c.add_argument("--beta", type=float, default=1.0)
    e2c.add_argument("--student", default=None, help="DAgger: 학생 ONNX 모델")
    e2c.add_argument("--workers", type=int, default=4)
    e2c.add_argument("--out", default=None, help="기본 ../data/e2e/<tag>")
    e2c.add_argument("--resume", action="store_true", help="이미 온전한 파일이 있는 장면은 건너뛴다(끊긴 수집 이어서)")
    e2c.add_argument("--rules", type=int, default=None, help="신호·라벨 규칙 판(기본 = 지금 판, 1 = e2e 1.0.0)")
    e2t = e2_sub.add_parser("train", help="학습(MPS): 데이터 묶음 폴더들 → model.pt·train.json")
    e2t.add_argument("bundles", nargs="+", help="데이터 묶음 폴더(../data/e2e/bc 등)")
    e2t.add_argument("--out", required=True)
    e2t.add_argument("--epochs", type=int, default=20)
    e2t.add_argument("--batch", type=int, default=128)
    e2t.add_argument("--lr", type=float, default=1e-3)
    e2t.add_argument("--seed", type=int, default=0)
    e2t.add_argument("--device", default=None)
    e2t.add_argument("--scene-frac", type=float, default=1.0, help="학습 장면 중 이 비율만(데이터 양 곡선, 장면 단위)")
    e2x = e2_sub.add_parser("export", help="ONNX 내보내기 + 일치 검사 + CPU 추론 지연 → <out>.onnx/.json")
    e2x.add_argument("model_pt")
    e2x.add_argument("--out", required=True)
    e2x.add_argument("--version", required=True, help="개발 버전 이름(예: 1.1.0-dev)")
    e2v = e2_sub.add_parser("validate", help="개발용 검증 장면(합성 시드 80~99, 실제 뒤 26개)에서 폐루프 평가")
    e2v.add_argument("model")
    e2v.add_argument("--out", required=True)
    e2v.add_argument("--real-dir", default=None, help="주면 실제 장면 검증도(예: ../data/nuscenes)")
    e2v.add_argument("--workers", type=int, default=4)
    e2d = e2_sub.add_parser("dagger", help="DAgger 라운드: 학생 운전 + 선생님 라벨 → 누적 재학습 → 검증")
    e2d.add_argument("--start", required=True, help="라운드 0(행동 복제) ONNX 모델")
    e2d.add_argument("--bundles", nargs="+", required=True, help="처음 데이터 묶음 폴더들")
    e2d.add_argument("--out", default="../data/e2e/dagger")
    e2d.add_argument("--rounds", type=int, default=3)
    e2d.add_argument("--real-dir", default=None)
    e2d.add_argument("--workers", type=int, default=4)
    e2d.add_argument("--version", required=True, help="라운드 모델의 개발 버전 이름(예: 1.1.0-dev)")
    e2d.add_argument("--start-train-json", default=None, help="시작 모델의 train.json — 라운드 0 기록에 학습 데이터·표본 수")
    e2f = e2_sub.add_parser("finalize", help="버전 확정: rounds.json에서 확정 규칙으로 고른 라운드 → models/e2e-<버전>")
    e2f.add_argument("--dagger-dir", required=True)
    e2f.add_argument("--version", required=True, help="확정 버전(예: 1.1.0)")
    e2f.add_argument("--models-dir", default="models")

    args = parser.parse_args(argv)
    if args.cmd == "run":
        if args.split == "test" and not args.confirm_final:
            parser.error(TEST_GUARD)
        densities = [d.strip() for d in args.density.split(",") if d.strip()]
        real = "real" in densities
        if real and len(densities) > 1:
            parser.error("real은 다른 교통량과 함께 쓸 수 없습니다")
        if args.driver == "human" and not real:
            parser.error("human(실제 운전자)은 --density real에서만 돌릴 수 있습니다")
        bad = [d for d in densities if d not in DENSITY and d != "real"]
        if bad:
            parser.error(f"알 수 없는 교통량: {', '.join(bad)} (low, mid, high 중에서, 또는 real)")
        if args.driver == "e2e" and not args.model:
            parser.error("e2e는 --model(ONNX 파일)이 필요합니다")
        if args.driver == "e2e":
            from avp.sim.camera import AssetsMissing, check_assets

            try:
                check_assets()
            except AssetsMissing as e:
                print(e, file=sys.stderr)
                return 1
        if args.v1:
            from avp.drivers.v1_lane_keep import parse_v1_params

            try:
                parse_v1_params(args.v1)
            except ValueError as e:
                parser.error(str(e))
        from datetime import datetime, timezone

        from avp.runner import run_real_suite, run_suite

        started = datetime.now(timezone.utc).isoformat(timespec="seconds")
        if real:
            paths = run_real_suite(args.driver, args.split, Path(args.real_dir), Path(args.out), workers=args.workers,
                                   limit=args.limit, driver_params=args.v1, model=args.model)
        else:
            paths = run_suite(args.driver, args.split, densities, Path(args.out), workers=args.workers,
                              limit=args.limit, driver_params=args.v1, model=args.model)
        print(f"{len(paths)}개 장면 완료 → {Path(args.out) / 'runs' / args.driver}")
        if paths:  # 끝까지 쓴 결과만, 한 트랜잭션으로 원장에 기록(도중 실패면 여기까지 오지 않음)
            from avp.ledger import connect, record_run

            conn = connect(Path(args.ledger) if args.ledger else Path(args.out) / "ledger.sqlite")
            try:
                rid = record_run(conn, origin="recorded", command="python -m avp " + " ".join(argv if argv is not None else sys.argv[1:]),
                                 started_at=started, finished_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                                 episode_paths=paths, data_dir=Path(args.out),
                                 real_dir=Path(args.real_dir) if real else None)
            finally:
                conn.close()
            print(f"원장 기록: 실행 #{rid} ({len(paths)}개 장면)")
    elif args.cmd == "summary":
        from avp.runner import summarize

        print(summarize(Path(args.data)))
    elif args.cmd == "publish":
        from avp.publish import build_site_data

        build_site_data(Path(args.data), Path(args.out), others_hz=args.others_hz, real_mode=args.real)
        print(f"사이트 데이터 → {args.out}")
    elif args.cmd == "clips":
        import json

        from avp.clips import ClipMismatch, pick_clip_scenes, render_clip
        from avp.frames import read_gz_json

        import hashlib

        data = Path(args.data)
        stale = data / "clips" / "clips.json"
        if stale.exists():
            stale.unlink()  # 중간에 멈춰도 이전 목록이 남아 새 기록 옆에 실리지 않게
        episodes = {}
        for p in sorted(data.glob("runs/*/*.json.gz")):
            d = read_gz_json(p)
            episodes[(d["meta"]["driver"], d["meta"]["scene_id"])] = d
        rows = [{**{k: d["meta"][k] for k in ("scene_id", "driver", "split", "density", "seed")},
                 "outcome": d["outcome"], "duration_s": d["metrics"]["duration_s"]} for d in episodes.values()]
        made = []
        for pick in pick_clip_scenes(rows):
            out = data / "clips" / pick["driver"] / f"{pick['scene_id']}.mp4"
            try:
                info = render_clip(pick, episodes[(pick["driver"], pick["scene_id"])], out, max_seconds=args.max_seconds)
            except ClipMismatch as e:
                print(f"건너뜀(기록과 다름): {e}", file=sys.stderr)
                continue
            ep_file = data / "runs" / pick["driver"] / f"{pick['scene_id']}.json.gz"
            made.append({"driver": pick["driver"], "scene_id": pick["scene_id"], "reason": pick["reason"],
                         "episode_sha256": hashlib.sha256(ep_file.read_bytes()).hexdigest()})
            print(f"{pick['reason']}: {pick['scene_id']} → {out} ({info['seconds']}초)")
        (data / "clips").mkdir(parents=True, exist_ok=True)
        (data / "clips" / "clips.json").write_text(json.dumps(made, ensure_ascii=False), "utf-8")
    elif args.cmd == "release-check":
        from avp.release import release_problems

        problems = release_problems(Path(args.repo))
        for p in problems:
            print(f"✕ {p}")
        if problems:
            print(f"공개할 수 없습니다: 문제 {len(problems)}개", file=sys.stderr)
            return 1
        print("공개 전 검사 통과")
    elif args.cmd == "fixture":
        from avp.fixtures import write_fixture_dataset

        write_fixture_dataset(Path(args.out))
        print(f"합성 픽스처 → {args.out}")
    elif args.cmd == "mapcheck":
        import json

        from avp.sim.mapcheck import run_mapcheck

        r = run_mapcheck(args.split)
        dest = Path(args.out) / "mapcheck" / f"{args.split}.json"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps(r, ensure_ascii=False, indent=1, sort_keys=True) + "\n", "utf-8")
        print(f"{args.split}: 지도 {r['seeds_checked']}개 중 {len(r['blocked'])}개가 실선으로 막힘 → {dest}")
    elif args.cmd == "relabel":
        from collections import Counter
        from datetime import datetime, timezone

        from avp.ledger import SPLIT_LABEL, connect, relabel

        conn = connect(Path(args.data) / "ledger.sqlite")
        try:
            at = datetime.now(timezone.utc).isoformat(timespec="seconds")
            changes = relabel(conn, Path(args.data), at=at, command="python -m avp relabel --apply", apply=args.apply)
        finally:
            conn.close()
        counts = Counter((c["driver"], c["split"], c["old_kind"], c["new_kind"], c["file"].startswith("archive/"))
                         for c in changes)
        for (drv, split, old, new, arch), n in sorted(counts.items()):
            print(f"{drv} {SPLIT_LABEL.get(split, split)}{' (보관)' if arch else ''}: {old} → {new} {n}")
        print(f"다시 쓴 결과 파일 {len(changes)}개 — 원장 relabels에 기록" if args.apply
              else f"미리 보기: 바뀔 결과 파일 {len(changes)}개 (적용하려면 --apply)")
    elif args.cmd == "ledger":
        from avp.ledger import connect, import_existing, list_runs

        conn = connect(Path(args.data) / "ledger.sqlite")
        try:
            if args.action == "import":
                ids = import_existing(conn, Path(args.data))
                print(f"재구성한 실행 {len(ids)}개 (원장 도입 전 결과)")
            else:
                print(f"{'#':>3}  {'날짜':<10}  {'운전자@버전':<32}{'분할':<6}{'장면 세트':<36}{'커밋':<10}출처")
                for r in list_runs(conn):
                    origin = "기록" if r["origin"] == "recorded" else "재구성"
                    print(f"{r['id']:>3}  {r['finished_at'][:10]:<10}  {r['driver'] + '@' + r['driver_version']:<32}"
                          f"{r['split']:<6}{r['scene_set']:<36}{r['code_commit']:<10}{origin}")
        finally:
            conn.close()
    elif args.cmd == "real-scenes":
        from avp.sim.real import build_scene_list, write_scene_list

        real_dir = Path(args.real_dir)
        data = build_scene_list(args.split, real_dir / args.split / "db")
        dest = write_scene_list(real_dir, data)
        n_in = sum(s["included"] for s in data["scenes"])
        print(f"{args.split}: 포함 {n_in} · 제외 {len(data['scenes']) - n_in} → {dest}")
    elif args.cmd == "analyze":
        from avp.agent import analyze as an
        from avp.agent.groups import list_groups
        from avp.agent.loop import Limits

        limits = Limits()
        groups = list_groups(Path(args.data), drivers=tuple(args.driver), suites=tuple(args.suite),
                             min_scenes=args.min_scenes)
        if args.group:
            groups = [g for g in groups if g.id in set(args.group)]
        groups = groups[:args.max_groups]
        if args.dry_run:
            todo = [g for g in groups if an.will_run(Path(args.data), g.id, args.redo)]
            worst = min(len(todo) * limits.session_usd, args.budget_usd)
            print(f"묶음 {len(groups)}개(실행할 것 {len(todo)}개) · 최대 추정 비용 ${worst:.2f} "
                  f"(묶음당 상한 ${limits.session_usd:.2f}, 예산 ${args.budget_usd:.2f})")
            for g in groups:
                done = "" if g in todo else " (건너뜀: 이미 있음·검증됨)"
                print(f"  {g.id}  {g.suite:<4} {len(g.scene_ids):>3}장면  {g.kind}{done}")
            return 0
        client = an.make_client(an.REPO)
        an.analyze_groups(client, Path(args.data), an.REPO, groups, limits=limits, budget_usd=args.budget_usd,
                          redo=args.redo)
    elif args.cmd == "analysis":
        import json
        from datetime import datetime, timedelta, timezone

        from avp.agent.analyze import analysis_path, load_analyses
        from avp.agent.review import apply_review

        data = Path(args.data)
        if args.action == "list":
            print(f"{'id':<18}{'상태':<6}{'주장':>6}{'근거 없음':>9}{'추정 비용':>9}  묶음")
            for a in load_analyses(data):
                chk = (a.get("report") or {}).get("check", {})
                print(f"{a['id']:<18}{a['status']:<6}{chk.get('claims', 0):>6}{chk.get('unsupported', 0):>9}"
                      f"{a['usage'].get('cost_usd_est', 0):>9.2f}  {a['driver']} · {a['suite']} · {a['kind']}")
            return 0
        today = datetime.now(timezone(timedelta(hours=9))).date().isoformat()  # 한국 날짜
        bad = verified = 0
        for review in sorted((data / "analysis").glob("*.review.md")):
            path = analysis_path(data, review.name.removesuffix(".review.md"))
            if not path.exists():
                print(f"✕ {review.name}: 짝이 되는 분석 파일이 없음")
                bad += 1
                continue
            a = json.loads(path.read_text("utf-8"))
            if a.get("report") is None:
                print(f"· {a['id']}: 중단된 분석이라 반영할 보고서가 없음")
                continue
            try:
                out = apply_review(a, review.read_text("utf-8"), today)
            except ValueError as e:
                print(f"✕ {a['id']}: {e} — 반영하지 않음")
                bad += 1
                continue
            if out["status"] != "검증됨":
                if a.get("status") == "검증됨":
                    path.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", "utf-8")
                    print(f"↺ {a['id']} 검증 철회 — 공개 대상에서 뺌 (publish 후 배포하면 사이트에서 사라짐)")
                continue
            path.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", "utf-8")
            verified += 1
            pub = out["published"]
            print(f"✔ {a['id']} 검증됨: 주장 {len(pub['claims'])}개 공개 (본인 수정 "
                  f"{sum(c['edited'] for c in pub['claims']) + pub['summary_edited']}곳)")
            for w in out["review"]["warnings"]:
                print(f"  · {w}")
            dropped = len(a["report"]["claims"]) - len(pub["claims"])
            if dropped:
                print(f"  · 주장 {dropped}개를 뺐습니다 — 요약이 뺀 주장의 내용을 말하지 않는지 확인하세요")
        print(f"검증 반영 {verified}개, 오류 {bad}개")
        if bad:
            return 1
    elif args.cmd == "live":
        if args.live_cmd == "serve":
            from avp.live.scenes import load_preset
            from avp.live.server import serve

            try:
                scenes = load_preset()
            except FileNotFoundError as e:
                print(e, file=sys.stderr)
                return 1
            print(f"관제 서버: ws://{args.host}:{args.port}/live · 장면 {', '.join(s.scene_id for s in scenes)}")
            serve(scenes, args.host, args.port)
        elif args.live_cmd == "scenes":
            from avp.live.scenes import PRESET_PATH, scene_rows, select_live_scenes, write_preset

            scenes = select_live_scenes(scene_rows(Path(args.data)))
            write_preset(scenes)
            for s in scenes:
                print(f"{s.scene_id}  {s.reason}")
            print(f"→ {PRESET_PATH.name} (커밋하세요)")
        elif args.live_cmd == "record":
            import asyncio
            import time

            from avp.frames import write_gz_json
            from avp.live.handle import ProcessRunHandle
            from avp.live.record import fake_recording, record_session
            from avp.live.scenes import load_preset

            t0 = time.perf_counter()
            rec = fake_recording() if args.fake else asyncio.run(record_session(load_preset(), ProcessRunHandle))
            n = write_gz_json(rec, Path(args.out))
            end = rec["entries"][-1]["msg"]
            frames = sum(1 for e in rec["entries"] if e["msg"]["type"] == "frame")
            print(f"녹화본 → {args.out}: 메시지 {len(rec['entries'])}개(프레임 {frames}), gzip {n / 1024:.0f}KB, "
                  f"{end['stats']['ticks'] / 10:.1f}초 분량, 만드는 데 {time.perf_counter() - t0:.1f}초")
    elif args.cmd == "e2e":
        from avp.e2e.collect import TEST_REFUSED

        try:
            if args.e2e_cmd in ("collect", "validate", "dagger"):  # 카메라를 그리는 명령 — 작업자를 띄우기 전에 자산 확인
                from avp.sim.camera import check_assets

                check_assets()
            if args.e2e_cmd == "collect":
                from avp.e2e.collect import collect, collect_real
                from avp.e2e.rules import CURRENT as CURRENT_RULES
                from avp.e2e.rules import rules_of

                out = Path(args.out or f"../data/e2e/{args.tag}")
                kw = dict(tag=args.tag, every=args.every, noise=args.noise, beta=args.beta,
                          student_model=Path(args.student) if args.student else None, workers=args.workers,
                          resume=args.resume)
                kw["rules"] = CURRENT_RULES if args.rules is None else rules_of({"rules": args.rules})
                if args.real:
                    from avp.sim.real import load_scene_list

                    if args.split != "dev":
                        raise ValueError(TEST_REFUSED)
                    listing = load_scene_list(Path(args.real_dir), "dev")
                    a, _, b = args.real_slice.partition(":")
                    entries = [e for e in listing["scenes"] if e["included"]][int(a or 0):int(b) if b else None]
                    db = listing.get("db") or str(Path(args.real_dir) / "dev" / "db")
                    paths = collect_real(args.split, entries, Path(db), out, **kw)
                else:
                    paths = collect(args.split, _parse_seeds(args.seeds), args.density.split(","), out, **kw)
                print(f"수집 {len(paths)}장면 → {out}")
            elif args.e2e_cmd == "train":
                from avp.e2e.train import train

                info = train([Path(b) for b in args.bundles], Path(args.out), epochs=args.epochs, batch=args.batch,
                             lr=args.lr, seed=args.seed, device=args.device, scene_frac=args.scene_frac)
                print(f"학습 끝: 표본 {info['samples']}, 파라미터 {info['params']:,}, {info['seconds']}초 → {args.out}")
            elif args.e2e_cmd == "export":
                from avp.e2e.export import export_onnx

                meta = export_onnx(Path(args.model_pt), Path(args.out), version=args.version)
                print(f"ONNX → {args.out} (sha {meta['sha12']}, 지연 p50 {meta['latency_ms']['p50']}ms · "
                      f"p95 {meta['latency_ms']['p95']}ms, torch와 최대 차 {meta['max_abs_diff']:.1e})")
            elif args.e2e_cmd == "validate":
                import json as _json

                from avp.e2e.dagger import validate

                res = validate(Path(args.model), Path(args.out), workers=args.workers,
                               real_dir=Path(args.real_dir) if args.real_dir else None)
                (Path(args.out) / "validate.json").write_text(_json.dumps(res, ensure_ascii=False, indent=1), "utf-8")
                print(_json.dumps(res, ensure_ascii=False))
            elif args.e2e_cmd == "dagger":
                from avp.e2e.dagger import pick_final, run_dagger

                rounds = run_dagger(Path(args.start), [Path(b) for b in args.bundles], Path(args.out),
                                    rounds=args.rounds, workers=args.workers,
                                    real_dir=Path(args.real_dir) if args.real_dir else None, version=args.version,
                                    start_train_json=Path(args.start_train_json) if args.start_train_json else None)
                best = pick_final(rounds)
                print(f"DAgger {len(rounds)}라운드 끝 — 검증 완주율 최고: 라운드 {best['round']} ({best['model']})")
            elif args.e2e_cmd == "finalize":
                from avp.e2e.finalize import finalize

                meta = finalize(Path(args.dagger_dir), args.version, Path(args.models_dir))
                print(f"확정 e2e {meta['version']}: 라운드 {meta['selected']['round']} (sha {meta['sha12']}, "
                      f"검증 완주율 {meta['selected']['val']['all']['route_completion']:.1%}, "
                      f"act 평균 {meta['act_ms']['mean']}ms) → {args.models_dir}/e2e-{meta['version']}.onnx")
        except ValueError as e:
            print(e, file=sys.stderr)
            return 1
    elif args.cmd == "nrt":
        from avp import nrt as nrt_mod

        path = Path(args.baseline) if args.baseline else nrt_mod.BASELINE
        current = nrt_mod.run_nrt(limit=args.limit, workers=args.workers)
        for drv, c in current.items():
            print(f"{drv}: 장면 {c['n']} · 도착 {c['arrived']} · 충돌 {c['crash']} · 실선 침범·이탈 {c['out_of_road']} "
                  f"· 시간 초과 {c['timeout']} · 완주율 {c['route_completion_mean']:.1%}")
        if args.update:
            nrt_mod.write_baseline(current, path)
            print(f"기준값을 새로 썼습니다 → {path} (커밋 메시지에 이유를 적으세요)")
            return 0
        problems = nrt_mod.compare(current, nrt_mod.load_baseline(path))
        for p in problems:
            print(f"✕ {p}")
        if problems:
            print(f"회귀 시험 실패: 문제 {len(problems)}개", file=sys.stderr)
            return 1
        print("회귀 시험 통과 (기준값 대비 나빠진 것 없음)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
