"""공개 전 검사 (Task 15에서 배포 직전에 실행).

사이트 문구가 사실이 아닌 상태(글 자리가 비어 있음, 통과하지 않은 관문을 전제로 한 "본인이 썼다" 주장)나
확정되지 않은 결과(-dev 버전, 시험용 결과 없음)로 배포되는 것을 막는다.
2026-12-01 사용자 결정: 관문 통과 자체는 배포 조건이 아니다(완성 우선). 대신 공개 문구가 사실과 맞아야 한다.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

GATES = ("stage1-g1-v1.md", "stage1-g2-evaluation.md", "stage1-g3-web.md")
PASS_LINE = re.compile(r"^통과:\s*\d{4}-\d{2}-\d{2}", re.MULTILINE)
LICENSE_OK = re.compile(r"^공개 확인:\s*예(?![가-힣])", re.MULTILINE)  # '예정'·'예외'는 통과 아님
SCOPE_TEST = re.compile(r"^공개 범위:\s*시험용", re.MULTILINE)
REAL_SCOPE = "nuScenes 개발용 장면 궤적·지도가 공개 묶음에 있음 — 약관 기록의 공개 범위는 시험용"
REAL_LEAK = ("nuScenes 실제 장면 궤적·지도가 공개 묶음에 있음 — 약관 확인 기록(docs/gates/nuscenes-license.md "
             "'공개 확인: 예') 없이 배포 불가")
SELF_CLAIM = "설명 글은 본인이"


def release_problems(repo_root: Path) -> list[str]:
    root = Path(repo_root)
    problems: list[str] = []
    for md in sorted((root / "web/src/content/ko").glob("*.md")):
        if "작성 전" in md.read_text("utf-8"):
            problems.append(f"본인 글이 아직 작성 전: web/src/content/ko/{md.name}")
    passed = all((root / "docs/gates" / g).exists() and PASS_LINE.search((root / "docs/gates" / g).read_text("utf-8"))
                 for g in GATES)
    disclosure = root / "web/src/content/ko/ai-disclosure.md"
    if not passed and disclosure.exists() and SELF_CLAIM in disclosure.read_text("utf-8"):
        problems.append("AI 사용 공개 문구가 사실과 다름: 관문을 통과하지 않았는데 '설명 글은 본인이' 썼다고 주장")
    index = root / "web/public/data/index.json"
    if not index.exists():
        problems.append("사이트 데이터 없음: web/public/data/index.json (python -m avp publish)")
        return problems
    idx = json.loads(index.read_text("utf-8"))
    site = index.parent
    has_real = (any(site.glob("episodes/*/*-real-*.json.gz")) or any(site.glob("maps/*-real-*.json.gz"))
                or any(s.get("density") == "real" for s in idx.get("scenes", [])))
    lic = root / "docs/gates/nuscenes-license.md"
    lic_text = lic.read_text("utf-8") if lic.exists() else ""
    if has_real and not LICENSE_OK.search(lic_text):
        problems.append(REAL_LEAK)
    elif has_real and SCOPE_TEST.search(lic_text):
        dev_real = (any(site.glob("episodes/*/dev-real-*.json.gz")) or any(site.glob("maps/dev-real-*.json.gz"))
                    or any(s.get("density") == "real" and s.get("split") != "test" for s in idx.get("scenes", [])))
        if dev_real:
            problems.append(REAL_SCOPE)
    for d in idx.get("drivers", []):
        if d.get("version", "").endswith("-dev"):
            problems.append(f"확정되지 않은 버전: {d['name']} {d['version']} (-dev)")
    if not any(s.get("split") == "test" for s in idx.get("scenes", [])):
        problems.append("시험용 세트 결과 없음 (버전 확정 후 run --split test --confirm-final)")
    return problems
