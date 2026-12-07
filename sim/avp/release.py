"""공개 전 검사 (Task 15에서 배포 직전에 실행).

사이트 문구가 사실이 아닌 상태(글 자리가 비어 있음, 통과하지 않은 관문을 전제로 한 "본인이 썼다" 주장)나
확정되지 않은 결과(-dev 버전, 시험용 결과 없음)로 배포되는 것을 막는다.
2026-12-01 사용자 결정: 관문 통과 자체는 배포 조건이 아니다(완성 우선). 대신 공개 문구가 사실과 맞아야 한다.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import re
import subprocess
from pathlib import Path

GATES = ("stage1-g1-v1.md", "stage1-g2-evaluation.md", "stage1-g3-web.md")
PASS_LINE = re.compile(r"^통과:\s*\d{4}-\d{2}-\d{2}", re.MULTILINE)
LICENSE_OK = re.compile(r"^공개 확인:\s*예(?![가-힣])", re.MULTILINE)  # '예정'·'예외'는 통과 아님
SCOPE_TEST = re.compile(r"^공개 범위:\s*시험용", re.MULTILINE)
REAL_SCOPE = "nuScenes 개발용 장면 궤적·지도가 공개 묶음에 있음 — 약관 기록의 공개 범위는 시험용"
REAL_LEAK = ("nuScenes 실제 장면 궤적·지도가 공개 묶음에 있음 — 약관 확인 기록(docs/gates/nuscenes-license.md "
             "'공개 확인: 예') 없이 배포 불가")
SELF_CLAIM = "설명 글은 본인이"
OG_STALE = ("링크 미리보기 이미지(web/public/og.png)가 지금 성적표로 만든 것이 아님 — 숫자가 이미지에 박혀 있으므로 "
            "web에서 node scripts/og-image.mjs로 다시 만드세요")
API_KEY = re.compile(r"sk-ant-[A-Za-z0-9_-]{20,}")  # Claude API 키 모양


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
    problems += (_analysis_problems(site) + _key_problems(root, site) + _og_problems(root, site)
                 + _live_problems(site) + _camera_problems(site))
    for d in idx.get("drivers", []):
        if d.get("version", "").endswith("-dev"):
            problems.append(f"확정되지 않은 버전: {d['name']} {d['version']} (-dev)")
    if not any(s.get("split") == "test" for s in idx.get("scenes", [])):
        problems.append("시험용 세트 결과 없음 (버전 확정 후 run --split test --confirm-final)")
    return problems


MAX_VIDEO_BYTES = 1_000_000  # 카메라 영상 장면당 (작업 10)
MAX_VIDEO_TOTAL = 60_000_000  # 카메라 영상 합계


def _camera_problems(site: Path) -> list[str]:
    """E2E 카메라 영상: 장면당 1MB, 합계 60MB 한도 — 사이트 용량(배포 묶음)과 방문자 데이터를 지킨다."""
    videos = sorted(site.glob("camera/**/*.mp4"))
    sizes = {p: p.stat().st_size for p in videos}
    problems = [f"카메라 영상이 1MB를 넘음: {p.relative_to(site).as_posix()} ({n / 1e6:.2f}MB)"
                for p, n in sizes.items() if n > MAX_VIDEO_BYTES]
    dev = [p.relative_to(site).as_posix() for p in videos if p.name.startswith("dev-")]
    if dev:  # 재생 공개 범위는 시험용 장면만(nuScenes 약관 기록, 결정 기록 0014) — publish는 만들지 않지만 안전장치로
        problems.append(f"개발용 장면 카메라 영상이 공개 묶음에 있음({len(dev)}개): {', '.join(dev[:3])}"
                        f"{' 등' if len(dev) > 3 else ''} — 시험용 장면만 공개")
    total = sum(sizes.values())
    if total > MAX_VIDEO_TOTAL:
        problems.append(f"카메라 영상 합계가 60MB를 넘음: {total / 1e6:.1f}MB ({len(videos)}개)")
    return problems


LIVE_MISSING = "관제 보기 녹화본이 공개 묶음에 없음 — python -m avp live record 후 publish"
LIVE_WRONG = "관제 보기 녹화본 형식이 다름(avp.live-recording/1 아님) — python -m avp live record로 다시 만든 뒤 publish"


def _live_problems(site: Path) -> list[str]:
    """서버 호스팅이 없으므로 배포본의 관제 보기는 녹화본만 재생한다 — 없으면 화면이 빈다 (결정 기록 0013)."""
    path = site / "live" / "recording.json.gz"
    if not path.exists():
        return [LIVE_MISSING]
    try:
        rec = json.loads(gzip.decompress(path.read_bytes()).decode("utf-8"))
    except (OSError, ValueError):
        return [LIVE_WRONG]
    if not isinstance(rec, dict) or rec.get("schema") != "avp.live-recording/1" or not rec.get("entries"):
        return [LIVE_WRONG]
    return []


def _analysis_problems(site: Path) -> list[str]:
    """공개 묶음의 AI 실패 분석: 본인 검증 날짜가 있고 모든 주장에 확인된 근거가 있어야 한다 (결정 기록 0011)."""
    path = site / "analysis.json"
    if not path.exists():
        return []
    problems = []
    for g in json.loads(path.read_text("utf-8")).get("groups", []):
        if not g.get("verified_at"):
            problems.append(f"검증되지 않은 AI 분석이 공개 묶음에 있음: {g.get('id')}")
        if not g.get("claims"):
            problems.append(f"주장이 없는 AI 분석이 공개 묶음에 있음: {g.get('id')}")
        if any(not c.get("supported") or not any(e.get("ok") for e in c.get("evidence", [])) for c in g.get("claims", [])):
            problems.append(f"근거 없는 주장이 공개 묶음에 있음: {g.get('id')}")
    return problems


def _og_problems(root: Path, site: Path) -> list[str]:
    """링크 미리보기 카드(og.png)에는 첫 화면 숫자가 그림으로 박혀 있다. 만들 때 기록한 성적표 지문(web/og-image.json)이
    지금 공개 묶음의 성적표와 같아야 한다 — 다르면 미리보기가 낡은 숫자를 보여 준다."""
    scorecard = site / "scorecard.json"
    if not (root / "web/public/og.png").exists() or not scorecard.exists():
        return []
    try:
        made_from = json.loads((root / "web/og-image.json").read_text("utf-8")).get("scorecard_sha256")
    except (OSError, ValueError):
        made_from = None
    return [] if made_from == hashlib.sha256(scorecard.read_bytes()).hexdigest() else [OG_STALE]


def _key_problems(root: Path, site: Path) -> list[str]:
    """공개 묶음의 JSON과 git이 추적하는 파일에서 API 키 모양 문자열을 찾는다(문제 문장에 키는 쓰지 않음)."""
    files = sorted(site.rglob("*.json"))
    try:
        r = subprocess.run(["git", "ls-files", "-z"], cwd=root, capture_output=True, check=True)
        files += [root / f for f in r.stdout.decode("utf-8").split("\0") if f]
    except (OSError, subprocess.CalledProcessError):
        pass  # git 저장소가 아니면 공개 묶음만 본다
    problems = []
    for f in files:
        try:
            found = _has_key(f)
        except OSError:
            continue  # git이 추적하지만 지워진 파일 등
        if found:
            problems.append(f"API 키로 보이는 문자열이 있음: {f.relative_to(root) if f.is_relative_to(root) else f}")
    return problems


def _has_key(path: Path, chunk: int = 1 << 20) -> bool:
    """큰 파일도 건너뛰지 않고 1MB씩 읽는다. 조각 경계에 걸친 키를 놓치지 않게 앞 조각 끝 200자를 겹쳐 본다."""
    tail = ""
    with open(path, "rb") as fh:
        while block := fh.read(chunk):
            text = tail + block.decode("utf-8", errors="ignore")
            if API_KEY.search(text):
                return True
            tail = text[-200:]
    return False
