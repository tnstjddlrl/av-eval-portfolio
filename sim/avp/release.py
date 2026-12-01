"""공개 전 검사 (Task 15에서 배포 직전에 실행).

사이트 문구가 아직 사실이 아닌 상태(본인 글 미작성, 관문 미통과)나 확정되지 않은 결과(-dev 버전, 시험용 결과 없음)로
배포되는 것을 막는다. 스펙 2.1: AI 사용 공개 문장("설명 글은 본인이 했습니다")은 관문을 통과해야 쓸 수 있다.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

GATES = ("stage1-g1-v1.md", "stage1-g2-evaluation.md", "stage1-g3-web.md")
PASS_LINE = re.compile(r"^통과:\s*\d{4}-\d{2}-\d{2}", re.MULTILINE)


def release_problems(repo_root: Path) -> list[str]:
    root = Path(repo_root)
    problems: list[str] = []
    for md in sorted((root / "web/src/content/ko").glob("*.md")):
        if "작성 전" in md.read_text("utf-8"):
            problems.append(f"본인 글이 아직 작성 전: web/src/content/ko/{md.name}")
    for g in GATES:
        path = root / "docs/gates" / g
        if not path.exists() or not PASS_LINE.search(path.read_text("utf-8")):
            problems.append(f"관문 미통과(통과 날짜 없음): docs/gates/{g}")
    index = root / "web/public/data/index.json"
    if not index.exists():
        problems.append("사이트 데이터 없음: web/public/data/index.json (python -m avp publish)")
        return problems
    idx = json.loads(index.read_text("utf-8"))
    for d in idx.get("drivers", []):
        if d.get("version", "").endswith("-dev"):
            problems.append(f"확정되지 않은 버전: {d['name']} {d['version']} (-dev)")
    if not any(s.get("split") == "test" for s in idx.get("scenes", [])):
        problems.append("시험용 세트 결과 없음 (버전 확정 후 run --split test --confirm-final)")
    return problems
