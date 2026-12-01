"""공개 전 검사: 아직 사실이 아닌 문구·확정 안 된 결과가 배포되지 않게."""
import json

from avp.release import release_problems


def make_repo(tmp_path, *, content_done=True, gates_passed=True, v1_version="1.0.0", has_test=True):
    content = tmp_path / "web/src/content/ko"
    content.mkdir(parents=True)
    (content / "v1-lane-keeping.md").write_text("내가 쓴 설명" if content_done else "_아직 작성 전입니다._")
    (content / "evaluation-method.md").write_text("내가 쓴 평가 방법")
    gates = tmp_path / "docs/gates"
    gates.mkdir(parents=True)
    for g in ("stage1-g1-v1.md", "stage1-g2-evaluation.md", "stage1-g3-web.md"):
        (gates / g).write_text("내용\n---\n통과: 2026-12-10\n" if gates_passed else "내용\n---\n통과:\n")
    site = tmp_path / "web/public/data"
    site.mkdir(parents=True)
    scenes = [{"scene_id": "dev-low-00000", "split": "dev"}] + ([{"scene_id": "test-low-10000", "split": "test"}] if has_test else [])
    (site / "index.json").write_text(json.dumps({"drivers": [{"name": "v1", "version": v1_version}], "scenes": scenes}))
    return tmp_path


def test_ready_repo_has_no_problems(tmp_path):
    assert release_problems(make_repo(tmp_path)) == []


def test_unwritten_content_blocks_release(tmp_path):
    probs = release_problems(make_repo(tmp_path, content_done=False))
    assert any("v1-lane-keeping.md" in p for p in probs)


def test_gate_without_pass_date_blocks_release(tmp_path):
    probs = release_problems(make_repo(tmp_path, gates_passed=False))
    assert sum("관문" in p for p in probs) == 3


def test_dev_version_and_missing_test_results_block_release(tmp_path):
    probs = release_problems(make_repo(tmp_path, v1_version="1.0.0-dev", has_test=False))
    assert any("-dev" in p for p in probs) and any("시험용" in p for p in probs)
