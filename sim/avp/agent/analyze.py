"""묶음 여러 개를 예산 안에서 분석하고 파일로 남긴다. 키 읽기도 여기서만 한다 (결정 기록 0011).

키: 환경 변수 ANTHROPIC_API_KEY가 있으면 그것, 없으면 저장소 루트 claudekey 파일(git 제외).
키 값은 화면·로그·파일 어디에도 쓰지 않는다 — 클라이언트 객체 안에만 있다.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

from avp.agent.groups import Group
from avp.agent.loop import Limits, run_session
from avp.agent.prompt import task_message
from avp.agent.report import check_report
from avp.agent.review import review_markdown
from avp.agent.tools import ToolBox

REPO = Path(__file__).resolve().parents[3]
KEY_FILE = "claudekey"
DRIVER_DOC = {"v1": "v1-lane-keeping.md", "v2": "v2-frenet.md"}
SCHEMA = "avp.analysis/1"


def load_api_key(repo_root: Path) -> str:
    key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if key:
        return key
    path = Path(repo_root) / KEY_FILE
    if path.exists():
        if path.stat().st_mode & 0o077:  # 다른 사용자가 읽을 수 있음(값은 출력하지 않는다)
            print(f"경고: {KEY_FILE} 권한이 넓습니다 — chmod 600 {KEY_FILE} 를 권장합니다", file=sys.stderr)
        key = path.read_text("utf-8").strip()
        if key:
            return key
    raise SystemExit("Claude API 키가 없습니다: 저장소 루트 claudekey 파일 또는 ANTHROPIC_API_KEY")


def make_client(repo_root: Path):
    import anthropic

    return anthropic.Anthropic(api_key=load_api_key(repo_root))


def driver_doc(repo_root: Path, driver: str) -> str:
    path = Path(repo_root) / "web/src/content/ko" / DRIVER_DOC.get(driver, "")
    return path.read_text("utf-8") if driver in DRIVER_DOC and path.exists() else "(설명 글 없음)"


def _commit(repo_root: Path) -> str:
    try:
        r = subprocess.run(["git", "describe", "--always", "--dirty"], cwd=repo_root, capture_output=True, text=True,
                           check=True)
        return r.stdout.strip() or "unknown"
    except Exception:
        return "unknown"


def analysis_path(data_dir: Path, gid: str) -> Path:
    return Path(data_dir) / "analysis" / f"{gid}.json"


def analyze_groups(client, data_dir: Path, repo_root: Path, groups: list[Group], *, limits: Limits = Limits(),
                   budget_usd: float = 6.0, redo: bool = False) -> list[Path]:
    data_dir = Path(data_dir)
    box = ToolBox(data_dir)
    spent, written = 0.0, []
    for g in groups:
        path = analysis_path(data_dir, g.id)
        if path.exists():
            if _protected(path):
                print(f"{g.id} 검증된 분석은 다시 돌리지 않음 (검증을 철회한 뒤 --redo)")
                continue
            stopped = json.loads(path.read_text("utf-8")).get("status") == "중단"
            if stopped:
                print(f"{g.id} 중단된 분석 — 다시 실행")
            elif not redo:
                print(f"{g.id} 이미 있음 — 건너뜀 (다시 하려면 --redo)")
                continue
        if spent + limits.session_usd > budget_usd:
            print(f"{g.id} 예산 부족으로 건너뜀 (지금까지 추정 ${spent:.2f}, 예산 ${budget_usd:.2f}, 묶음 상한 "
                  f"${limits.session_usd:.2f})")
            continue
        n_dev = box.call("list_failures", {"driver": g.driver, "suite": g.suite, "kind": ""}, "c0")["n_dev_scenes"]
        task = task_message(g, n_dev, driver_doc(repo_root, g.driver), limits.max_tool_calls)
        sess = run_session(client, box, g, task_text=task, limits=limits)
        spent += sess["usage"]["cost_usd_est"]
        stop = sess["stop"]
        try:
            report = check_report(sess["report"], sess["trace"], context=task) if sess["report"] is not None else None
        except Exception as e:  # 돈 낸 세션(원문·호출 기록)은 후처리 버그가 있어도 파일로 남긴다
            report, stop = None, f"근거 확인 오류: {type(e).__name__}"
        a = {"schema": SCHEMA, "id": g.id, "driver": g.driver, "driver_version": g.driver_version, "suite": g.suite,
             "split": "dev", "kind": g.kind, "n_scenes": len(g.scene_ids), "scene_ids": list(g.scene_ids),
             "status": "초안" if report is not None else "중단", "stop": stop, "model": sess["model"],
             "effort": limits.effort, "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
             "code_commit": _commit(repo_root), "report": report, "ai_report": sess["report"], "trace": sess["trace"],
             "turns": sess["turns"], "usage": sess["usage"], "limits": asdict(limits),
             "review": {"verified_at": None, "edited": False}}
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(a, ensure_ascii=False, indent=1) + "\n", "utf-8")
        written.append(path)
        if report is not None:
            review = path.with_suffix(".review.md")
            review.write_text(review_markdown(a), "utf-8")
            written.append(review)
            ok = report["check"]["claims"] - report["check"]["unsupported"]
            print(f"{g.id} {a['status']} 주장 {ok}/{report['check']['claims']} 추정 ${sess['usage']['cost_usd_est']:.2f} "
                  f"(도구 {len(sess['trace'])}회, {sess['stop']})")
        else:
            print(f"{g.id} 중단: {stop} 추정 ${sess['usage']['cost_usd_est']:.2f}")
    print(f"합계 추정 ${spent:.2f} (예산 ${budget_usd:.2f})")
    return written


def will_run(data_dir: Path, gid: str, redo: bool = False) -> bool:
    """analyze가 이 묶음을 실제로 돌릴지(검증된 것은 안 돌림, 중단된 것은 다시, 초안은 --redo일 때만)."""
    path = analysis_path(data_dir, gid)
    if not path.exists():
        return True
    if _protected(path):
        return False
    return redo or json.loads(path.read_text("utf-8")).get("status") == "중단"


def _protected(path: Path) -> bool:
    """검증된 분석, 또는 검토 파일에 `검증: 예`를 적어 둔 분석은 덮어쓰지 않는다(최종 검토 I4)."""
    if json.loads(path.read_text("utf-8")).get("status") == "검증됨":
        return True
    review = path.with_suffix(".review.md")
    return review.exists() and re.search(r"^검증:\s*예\s*$", review.read_text("utf-8"), re.M) is not None


def load_analyses(data_dir: Path) -> list[dict]:
    return [json.loads(p.read_text("utf-8")) for p in sorted((Path(data_dir) / "analysis").glob("*.json"))]
