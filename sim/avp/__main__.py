"""명령줄: python -m avp {run, summary, publish, fixture}"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from avp.drivers import DRIVERS
from avp.sim.env import DENSITY

TEST_GUARD = "시험용 세트는 버전 확정 때만 실행합니다. 확정했다면 --confirm-final을 붙이세요."


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m avp", description="자율주행 포트폴리오 평가 도구")
    sub = parser.add_subparsers(dest="cmd", required=True)

    run = sub.add_parser("run", help="운전자를 평가 세트에서 실행")
    run.add_argument("--driver", required=True, choices=sorted(DRIVERS))
    run.add_argument("--split", required=True, choices=["dev", "test"])
    run.add_argument("--density", default="low,mid,high")
    run.add_argument("--limit", type=int, default=None, help="(분할, 교통량) 조합마다 앞에서 N개 시드")
    run.add_argument("--workers", type=int, default=6)
    run.add_argument("--confirm-final", action="store_true", help="시험용 세트 실행 확인(버전 확정 때만)")
    run.add_argument("--out", default="../data")

    summary = sub.add_parser("summary", help="결과 요약 표")
    summary.add_argument("--data", default="../data")

    publish = sub.add_parser("publish", help="웹사이트용 데이터 묶음 만들기")
    publish.add_argument("--data", default="../data")
    publish.add_argument("--out", default="../web/public/data")
    publish.add_argument("--others-hz", type=float, default=None, help="공개용 사본의 주변 차 기록 주기(Hz)")

    fixture = sub.add_parser("fixture", help="웹 테스트용 합성 데이터 묶음 만들기")
    fixture.add_argument("--out", default="../web/e2e/fixtures/data")

    args = parser.parse_args(argv)
    if args.cmd == "run":
        if args.split == "test" and not args.confirm_final:
            parser.error(TEST_GUARD)
        densities = [d.strip() for d in args.density.split(",") if d.strip()]
        bad = [d for d in densities if d not in DENSITY]
        if bad:
            parser.error(f"알 수 없는 교통량: {', '.join(bad)} (low, mid, high 중에서)")
        from avp.runner import run_suite

        paths = run_suite(args.driver, args.split, densities, Path(args.out), workers=args.workers, limit=args.limit)
        print(f"{len(paths)}개 장면 완료 → {Path(args.out) / 'runs' / args.driver}")
    elif args.cmd == "summary":
        from avp.runner import summarize

        print(summarize(Path(args.data)))
    elif args.cmd == "publish":
        from avp.publish import build_site_data

        build_site_data(Path(args.data), Path(args.out), others_hz=args.others_hz)
        print(f"사이트 데이터 → {args.out}")
    elif args.cmd == "fixture":
        from avp.fixtures import write_fixture_dataset

        write_fixture_dataset(Path(args.out))
        print(f"합성 픽스처 → {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
