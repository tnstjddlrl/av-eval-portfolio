"""공개 전 검사: 아직 사실이 아닌 문구·확정 안 된 결과가 배포되지 않게."""
import gzip
import hashlib
import json

from avp.release import release_problems

RECORDING = {"schema": "avp.live-recording/1", "entries": [{"at_ms": 0, "dir": "in", "msg": {"type": "ready"}}]}


def make_repo(tmp_path, *, content_done=True, gates_passed=True, v1_version="1.0.0", has_test=True,
              disclosure="코드·실험·설명 글은 AI와 함께 작성했습니다.", live=RECORDING):
    content = tmp_path / "web/src/content/ko"
    content.mkdir(parents=True)
    (content / "ai-disclosure.md").write_text(disclosure)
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
    if live:
        (site / "live").mkdir()
        (site / "live/recording.json.gz").write_bytes(gzip.compress(json.dumps(live).encode()))
    return tmp_path


def test_ready_repo_has_no_problems(tmp_path):
    assert release_problems(make_repo(tmp_path)) == []


def test_unwritten_content_blocks_release(tmp_path):
    probs = release_problems(make_repo(tmp_path, content_done=False))
    assert any("v1-lane-keeping.md" in p for p in probs)


def test_unpassed_gates_do_not_block_when_disclosure_is_truthful(tmp_path):
    # 2026-12-01 사용자 결정: 관문 통과는 배포 조건이 아님
    assert release_problems(make_repo(tmp_path, gates_passed=False)) == []


def test_self_authorship_claim_without_passed_gates_blocks_release(tmp_path):
    probs = release_problems(make_repo(tmp_path, gates_passed=False,
                                       disclosure="설계 결정과 검증, 설명 글은 본인이 했습니다."))
    assert any("AI 사용 공개" in p for p in probs)
    assert release_problems(make_repo(tmp_path / "ok", gates_passed=True,
                                      disclosure="설계 결정과 검증, 설명 글은 본인이 했습니다.")) == []


def test_dev_version_and_missing_test_results_block_release(tmp_path):
    probs = release_problems(make_repo(tmp_path, v1_version="1.0.0-dev", has_test=False))
    assert any("-dev" in p for p in probs) and any("시험용" in p for p in probs)


def _add_real_episode(repo):
    ep = repo / "web/public/data/episodes/v2/test-real-00001.json.gz"
    ep.parent.mkdir(parents=True, exist_ok=True)
    ep.write_bytes(b"x")


def test_release_blocks_real_trajectories_without_license_record(tmp_path):  # Review Focus 5
    repo = make_repo(tmp_path)  # 기존 도우미
    _add_real_episode(repo)
    assert any("nuScenes 실제 장면" in p for p in release_problems(repo))
    (repo / "docs/gates/nuscenes-license.md").write_text("공개 확인: 예 (2026-12-10, 메일 답변)\n", "utf-8")
    assert not any("nuScenes 실제 장면" in p for p in release_problems(repo))


def test_release_blocks_real_scene_in_index_without_license_record(tmp_path):
    repo = make_repo(tmp_path)
    idx = repo / "web/public/data/index.json"
    d = json.loads(idx.read_text())
    d["scenes"].append({"scene_id": "dev-real-00061", "split": "dev", "density": "real"})
    idx.write_text(json.dumps(d))
    (repo / "docs/gates/nuscenes-license.md").write_text("공개 확인: 아니오 (숫자만 공개)\n", "utf-8")
    assert any("nuScenes 실제 장면" in p for p in release_problems(repo))


def test_license_line_must_say_yes_exactly(tmp_path):  # 최종 검토: '예정'으로 문이 열리면 안 됨
    repo = make_repo(tmp_path)
    _add_real_episode(repo)
    (repo / "docs/gates/nuscenes-license.md").write_text("공개 확인: 예정 (메일 대기)\n", "utf-8")
    assert any("nuScenes 실제 장면" in p for p in release_problems(repo))


def test_release_enforces_test_only_scope(tmp_path):  # 약관 기록의 공개 범위(시험용)를 넘는 파일을 막는다
    repo = make_repo(tmp_path)
    (repo / "docs/gates/nuscenes-license.md").write_text("공개 확인: 예 (2026-12-02)\n공개 범위: 시험용\n", "utf-8")
    test_ep = repo / "web/public/data/episodes/v2/test-real-00103.json.gz"
    test_ep.parent.mkdir(parents=True, exist_ok=True)
    test_ep.write_bytes(b"x")
    assert not any("nuScenes" in p for p in release_problems(repo))
    (repo / "web/public/data/maps").mkdir(parents=True, exist_ok=True)
    (repo / "web/public/data/maps/dev-real-00061.json.gz").write_bytes(b"x")
    assert any("공개 범위" in p for p in release_problems(repo))


def _site(repo):
    return repo / "web/public/data"


def test_release_flags_unverified_analysis(tmp_path):
    repo = make_repo(tmp_path)
    claim = {"text": "x", "supported": True, "evidence": [{"ok": True}]}
    group = {"id": "v2-pg-a", "verified_at": None, "claims": [claim]}
    (_site(repo) / "analysis.json").write_text(json.dumps({"groups": [group]}), "utf-8")
    assert any("검증되지 않은 AI 분석" in p for p in release_problems(repo))
    group.update(verified_at="2026-12-03", claims=[{**claim, "supported": False, "evidence": [{"ok": False}]}])
    (_site(repo) / "analysis.json").write_text(json.dumps({"groups": [group]}), "utf-8")
    assert any("근거 없는 주장" in p for p in release_problems(repo))
    group.update(claims=[claim])
    (_site(repo) / "analysis.json").write_text(json.dumps({"groups": [group]}), "utf-8")
    assert release_problems(repo) == []


def test_release_flags_api_key(tmp_path):  # Review Focus 4
    repo = make_repo(tmp_path)
    fake = "sk-ant-" + "api03" + "Z" * 30
    (_site(repo) / "analysis.json").write_text(json.dumps({"groups": [], "note": fake}), "utf-8")
    probs = release_problems(repo)
    assert any("API 키로 보이는 문자열" in p and "analysis.json" in p for p in probs)
    assert all(fake not in p for p in probs)  # 문제 문장에도 키를 그대로 쓰지 않는다


def test_release_flags_group_without_claims(tmp_path):  # 사소 항목
    repo = make_repo(tmp_path)
    (_site(repo) / "analysis.json").write_text(json.dumps({"groups": [{"id": "g", "verified_at": "d", "claims": []}]}))
    assert any("주장이 없는 AI 분석" in p for p in release_problems(repo))


def test_release_scans_large_files(tmp_path):  # 사소 항목: 20MB가 넘어도 건너뛰지 않는다
    repo = make_repo(tmp_path)
    fake = "sk-ant-" + "api03" + "Q" * 30
    (_site(repo) / "big.json").write_text('{"x":"' + "a" * 21_000_000 + fake + '"}', "utf-8")
    assert any("API 키로 보이는 문자열" in p and "big.json" in p for p in release_problems(repo))


def test_release_flags_key_in_git_tracked_file(tmp_path):  # 사소 항목(테스트 빈틈): git 추적 파일 검사
    import subprocess

    repo = make_repo(tmp_path)
    (repo / "notes.txt").write_text("키: " + "sk-ant-" + "api03" + "W" * 30, "utf-8")
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    subprocess.run(["git", "add", "notes.txt"], cwd=repo, check=True)
    assert any("notes.txt" in p for p in release_problems(repo))


def _og(repo, scorecard=b'{"groups":[]}', made_from=b'{"groups":[]}', record=True):
    (_site(repo) / "scorecard.json").write_bytes(scorecard)
    (repo / "web/public/og.png").write_bytes(b"\x89PNG")
    if record:
        (repo / "web/og-image.json").write_text(json.dumps({"scorecard_sha256": hashlib.sha256(made_from).hexdigest()}))
    return repo


def test_release_flags_stale_link_preview(tmp_path):  # 사소 항목: 미리보기 카드 숫자는 이미지에 박혀 있어 저절로 안 바뀐다
    assert release_problems(_og(make_repo(tmp_path / "same"))) == []
    stale = release_problems(_og(make_repo(tmp_path / "stale"), scorecard=b'{"groups":[1]}'))
    assert any("링크 미리보기" in p and "og-image.mjs" in p for p in stale)
    unknown = release_problems(_og(make_repo(tmp_path / "unknown"), record=False))
    assert any("링크 미리보기" in p for p in unknown)


def test_release_flags_missing_or_wrong_live_recording(tmp_path):  # 관제 보기 화면이 비지 않게
    missing = release_problems(make_repo(tmp_path / "missing", live=None))
    assert any("관제 보기 녹화본" in p and "live record" in p for p in missing)
    wrong = release_problems(make_repo(tmp_path / "wrong", live={"schema": "x", "entries": []}))
    assert any("관제 보기 녹화본" in p for p in wrong)


def test_release_limits_camera_video_sizes(tmp_path):  # 작업 10: 카메라 영상은 장면당 ≤1MB, 합계 ≤60MB
    repo = make_repo(tmp_path)
    cam = repo / "web/public/data/camera/e2e"
    cam.mkdir(parents=True)
    with open(cam / "test-low-10000.mp4", "wb") as f:
        f.truncate(1_000_001)
    probs = release_problems(repo)
    assert any("camera/e2e/test-low-10000.mp4" in p for p in probs) and not any("60MB" in p for p in probs)
    (cam / "test-low-10000.mp4").unlink()
    for i in range(61):  # 하나하나는 한도 안(1,000,000바이트), 합계 61MB
        with open(cam / f"test-low-{10000 + i}.mp4", "wb") as f:
            f.truncate(1_000_000)
    probs = release_problems(repo)
    assert any("60MB" in p for p in probs) and not any(".mp4" in p for p in probs)
    for f in list(cam.glob("*.mp4"))[:2]:
        f.unlink()
    assert release_problems(repo) == []


def test_release_check_blocks_dev_camera_videos(tmp_path):  # 최종 검토 Minor 10: 카메라 영상도 시험용 장면만 공개
    repo = make_repo(tmp_path)
    cam = repo / "web/public/data/camera/e2e"
    cam.mkdir(parents=True)
    (cam / "test-real-00003.mp4").write_bytes(b"x")
    assert not any("개발용 장면 카메라 영상" in p for p in release_problems(repo))
    (cam / "dev-real-00001.mp4").write_bytes(b"x")
    (cam / "dev-low-00002.mp4").write_bytes(b"x")
    probs = [p for p in release_problems(repo) if "개발용 장면 카메라 영상" in p]
    assert len(probs) == 1 and "camera/e2e/dev-real-00001.mp4" in probs[0] and "2개" in probs[0]
