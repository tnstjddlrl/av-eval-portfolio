# 3A-2단계: 실행·데이터 원장(계보) — 구현 계획

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 평가 실행마다 장면 세트·데이터·운전자 버전·코드 커밋·결과 파일 지문을 관계형 DB(SQLite)에 기록하고, 사이트 성적표의 숫자에서 "어느 실행·코드·데이터에서 나온 숫자인지"를 펼쳐 보게 한다.

**Architecture:**
- **원장:** `sim/avp/ledger.py`가 `data/ledger.sqlite`(파이썬 표준 `sqlite3`, 서버 없음)를 관리한다.
  - `python -m avp run`이 끝나면 그 실행을 기록한다.
  - 원장 도입 전 결과(2026-12-01~02 실행분)는 결과 파일의 meta로 실행을 **재구성**하고, 재구성했다고 표시한다.
- **사이트로 내보내기:** 공개 묶음을 만들 때 원장에서 성적표 그룹별 계보를 뽑아 `lineage.json`으로 싣는다. 사이트는 정적 그대로이고, 성적표의 장면 수(n)를 누르면 계보가 펼쳐진다.
- **실행 기록 화면:** `/runs`에서 모든 실행을 볼 수 있다.

**Tech Stack:** Python 3.11 표준 `sqlite3`·`hashlib`, 기존 publish·CLI. 웹은 기존 React·vitest·Playwright.

**Spec:** `docs/superpowers/specs/2026-12-01-av-portfolio-design.md`. 이 계획이 구현하는 부분은 다음과 같다.
- 5.5 "실행·데이터 원장 (3단계 — 4.3 보강 D)": 평가 실행마다 장면 세트, 코드 커밋, 모델·데이터 버전, 지표를 관계형 DB에 기록한다. 성적표의 숫자를 눌러 "어느 데이터·모델·코드에서 나온 숫자인지"를 거슬러 볼 수 있게 한다(계보, lineage).
- 4.1: 모든 화면은 서버 없이 동작한다.

현재 결과 파일(2026-12-02 확인): 2,856개 모두 meta에 운전자 버전·코드 커밋·MetaDrive 버전이 있고, 재구성하면 실행 16개가 된다.
- 합성 장면: 운전자 4종 × 분할 2, 커밋 `0f08932`
- 실제 장면: 운전자 4종 × 분할 2, 커밋 `9d1444c`

## Global Constraints

- 사이트는 서버 없이 동작한다. 원장(SQLite)은 공개 묶음에 싣지 않고, 계보 요약(`lineage.json`)만 싣는다.
- `data/`는 git에 넣지 않는다(원장 파일 포함).
- 실제 장면(nuScenes)의 공개 범위는 지금 결정을 따른다: 시험용만 재생, 개발용은 숫자만. 계보에는 장면 목록을 싣지 않는다(장면 수·선정 규칙·목록 파일 지문만).
- 재구성한 실행은 사이트와 터미널 모두에서 "결과 파일 정보로 재구성(원장 도입 전)"이라고 표시한다. 실행 시각을 지어내지 않는다(파일 수정 시각임을 밝힌다).
- 회귀 시험(`nrt`)과 테스트는 원장에 기록하지 않는다. 기록은 `python -m avp run` 명령만 한다.
- 코드 식별자 영어, 주석·문서·커밋·화면 문구 한국어. 커밋 끝에 `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. 작업 브랜치 `stage3a-ledger`(main에서).

## Review Focus

1. **한 성적표 그룹의 결과가 여러 실행·커밋에서 온 경우**(일부 장면만 다시 돌린 경우) → 계보가 실행마다 에피소드 수와 커밋을 모두 보여 준다. 하나로 뭉뚱그리지 않는다. (Task 2: `test_lineage_lists_every_contributing_run`)
2. **원장에 없는 결과 파일**(원장 도입 전, 또는 원장 없이 돌린 결과) → 가져오기로 재구성되고, 두 번 가져와도 중복되지 않는다. 공개 때 아직 기록이 없는 파일 수가 `unrecorded`로 드러난다. (Task 1: `test_import_is_idempotent`, Task 2: `test_lineage_counts_unrecorded_files`)
3. **`-dirty` 커밋이나 커밋이 아닌 값**(픽스처의 `fixture`) → 사이트가 GitHub 링크를 만들지 않거나 작업 중 변경 표시와 함께 기준 커밋으로 건다. 깨진 링크가 없다. (Task 4: `commitLink` 단위 테스트)
4. **원장이 없는 상태**(새로 내려받은 저장소에서 publish) → 공개 묶음은 그대로 만들어지고, 사이트는 "계보 정보 없음"을 보여 주며 깨지지 않는다. (Task 2: `test_publish_without_ledger_has_no_lineage`, Task 4: e2e 404 처리)
5. **실행 도중 실패**(MetaDrive 예외로 `run`이 중단) → 반쪽 실행이 원장에 남지 않는다(끝까지 쓴 결과만 기록, 트랜잭션). (Task 3: `test_run_is_recorded_only_after_success`)

---

## File Structure

```
sim/avp/ledger.py            # 원장 스키마·기록·재구성·계보 질의 (sqlite3)
sim/tests/test_ledger.py
sim/avp/publish.py           # lineage.json 내보내기
sim/avp/__main__.py          # run 뒤 자동 기록, ledger import / ledger runs 명령
sim/avp/fixtures.py          # 웹 테스트 픽스처에 계보 포함
web/src/data/types.ts, load.ts, lineage.ts(+test)   # 계보 자료형·불러오기·문구 도우미
web/src/pages/Scorecard.tsx  # n을 누르면 계보 펼치기
web/src/pages/Runs.tsx       # /runs 실행 기록 표
web/src/App.tsx, i18n/ko.ts, content/ko/run-ledger.md
docs/decisions/0010-run-ledger.md
```

---

### Task 1: 원장 스키마·기록·재구성

**Files:**
- Create: `sim/avp/ledger.py`, `sim/tests/test_ledger.py`

**Interfaces:**
- Produces (`avp.ledger`):
  - `SCHEMA_VERSION = 1`
  - `connect(path: Path) -> sqlite3.Connection` — 없으면 만들고 스키마를 적용한다. `PRAGMA foreign_keys=ON`, `row_factory=sqlite3.Row`. 테이블(그대로):
    - `meta(key TEXT PRIMARY KEY, value TEXT)` — `schema_version`
    - `datasets(id TEXT PRIMARY KEY, kind TEXT NOT NULL, version TEXT NOT NULL, detail TEXT NOT NULL)` — detail은 JSON 문자열
    - `scene_sets(id TEXT PRIMARY KEY, suite TEXT NOT NULL, split TEXT NOT NULL, n INTEGER NOT NULL, description TEXT NOT NULL)`
    - `runs(id INTEGER PRIMARY KEY AUTOINCREMENT, origin TEXT NOT NULL CHECK(origin IN ('recorded','reconstructed')), command TEXT, started_at TEXT NOT NULL, finished_at TEXT NOT NULL, driver TEXT NOT NULL, driver_version TEXT NOT NULL, code_commit TEXT NOT NULL, metadrive_version TEXT NOT NULL, scene_set_id TEXT NOT NULL REFERENCES scene_sets(id), dataset_id TEXT NOT NULL REFERENCES datasets(id))`
    - `episodes(run_id INTEGER NOT NULL REFERENCES runs(id), scene_id TEXT NOT NULL, file TEXT NOT NULL, file_sha256 TEXT NOT NULL UNIQUE, outcome TEXT NOT NULL, failure_kind TEXT, metrics TEXT NOT NULL, PRIMARY KEY (run_id, scene_id))`
  - `scene_set_for(scene_ids: Sequence[str], suite: str, split: str, description: str) -> dict`
    - 반환: `{"id", "suite", "split", "n", "description"}`
    - id = `"ss-" + sha256("\n".join(sorted(scene_ids)))[:12]`
  - `dataset_for(meta: dict, data_dir: Path) -> dict` — 반환 `{"id", "kind", "version", "detail"}`
    - 합성 장면: kind `metadrive-pg`, version = metadrive_version, detail `{"map_blocks": 3, "seeds": {"dev": "0–99", "test": "10000–10099"}}`, id `ds-pg-<metadrive_version>`
    - 실제 장면: kind `nuscenes`, version `v1.0-trainval`, detail `{"split": <분할>, "rule": selection.json의 rule, "scenes_json_sha256": <data_dir/nuscenes/<분할>/scenes.json 지문>, "converter": "ScenarioNet d4acdb5"}`, id `ds-nuscenes-<분할>-<지문 앞 8자>`
    - scenes.json이 없으면 지문 `"unknown"`
  - `record_run(conn, *, origin: str, command: str | None, started_at: str, finished_at: str, episode_paths: Sequence[Path], data_dir: Path) -> int`
    - 파일들의 meta가 운전자·버전·분할·장면 묶음·커밋·MetaDrive 버전에서 모두 같아야 한다. 섞이면 `ValueError("한 실행의 결과는 운전자·버전·분할·장면 묶음·커밋이 같아야 합니다")`.
    - 장면 세트와 데이터셋을 `INSERT OR IGNORE`로 넣고, 실행 하나와 에피소드들을 **한 트랜잭션**으로 넣는다. 반환값은 실행 id.
    - 장면 세트 설명(그대로):
      - 합성: `"{분할 라벨} 합성 장면 {n}개 (교통량 {있는 것을 낮음·중간·높음 순으로 가운뎃점으로 이음})"`
      - 실제: `"nuScenes {분할 라벨} 실제 장면 {n}개"`
      - 분할 라벨: dev → 개발용, test → 시험용
  - `import_existing(conn, data_dir: Path) -> list[int]`
    - `data_dir/runs/*/*.json.gz` 중 지문이 원장에 없는 파일만 대상으로 한다.
    - (운전자, 운전자 버전, 분할, 장면 묶음, 커밋, MetaDrive 버전)으로 묶어 묶음마다 `record_run(origin="reconstructed", command=None, ...)`을 부른다.
    - started_at·finished_at = 묶음 파일 수정 시각의 최소·최대(ISO 8601, UTC).
    - 반환: 새 실행 id 목록.
  - `list_runs(conn) -> list[dict]` — id 순서. 실행 필드 + 에피소드 수 + 장면 세트 설명.

- [ ] **Step 1: 실패하는 테스트 작성** (`test_ledger.py`. 결과 파일은 `avp.fixtures._episode`로 합성해 `tmp_path/data/runs/<운전자>/`에 쓴다)

```python
def test_schema_and_recorded_run(tmp_path):
    data = _data(tmp_path, [("v2", "test", "mid", 10000, "abc1234"), ("v2", "test", "mid", 10001, "abc1234")])
    conn = connect(data / "ledger.sqlite")
    rid = record_run(conn, origin="recorded", command="run --driver v2 --split test", started_at="2026-12-02T00:00:00+00:00",
                     finished_at="2026-12-02T00:01:00+00:00", episode_paths=sorted(data.glob("runs/v2/*.json.gz")), data_dir=data)
    run = list_runs(conn)[0]
    assert (run["id"], run["origin"], run["driver_version"], run["code_commit"], run["episodes"]) == (rid, "recorded", "1.0.0", "abc1234", 2)
    assert run["scene_set"] == "시험용 합성 장면 2개 (교통량 중간)"
    assert conn.execute("select value from meta where key='schema_version'").fetchone()[0] == "1"

def test_mixed_files_are_not_one_run(tmp_path):
    data = _data(tmp_path, [("v2", "test", "mid", 10000, "abc1234"), ("v2", "test", "mid", 10001, "def5678")])
    with pytest.raises(ValueError, match="같아야 합니다"):
        record_run(connect(data / "ledger.sqlite"), origin="recorded", command=None, started_at="t", finished_at="t",
                   episode_paths=sorted(data.glob("runs/v2/*.json.gz")), data_dir=data)

def test_import_is_idempotent(tmp_path):  # Review Focus 2
    data = _data(tmp_path, [("v1", "dev", "low", 0, "abc1234"), ("v2", "dev", "low", 0, "abc1234"), ("v2", "dev", "low", 1, "def5678")])
    conn = connect(data / "ledger.sqlite")
    assert len(import_existing(conn, data)) == 3   # (v1, abc) · (v2, abc) · (v2, def)
    assert import_existing(conn, data) == []
    assert {r["origin"] for r in list_runs(conn)} == {"reconstructed"}

def test_real_dataset_records_selection_and_list_hash(tmp_path):
    data = _data(tmp_path, [("v2", "test", "real", 103, "abc1234")])
    (data / "nuscenes/test").mkdir(parents=True)
    (data / "nuscenes/test/selection.json").write_text('{"rule": "nuScenes 공식 val 전부(이름순)"}', "utf-8")
    (data / "nuscenes/test/scenes.json").write_text('{"scenes": []}', "utf-8")
    ds = dataset_for(read_gz_json(next(data.glob("runs/v2/*.json.gz")))["meta"], data)
    assert ds["kind"] == "nuscenes" and ds["detail"]["rule"] == "nuScenes 공식 val 전부(이름순)"
    assert ds["id"].startswith("ds-nuscenes-test-") and len(ds["detail"]["scenes_json_sha256"]) == 64
```

(`_data(tmp_path, rows)`는 테스트 파일 안의 도우미다. 행 형식은 `(운전자, 분할, 교통량 또는 "real", 시드, 커밋)`이고, `_episode`로 만든 뒤 meta의 `code_commit`을 바꿔 쓴다. 실제 장면 행은 `location`·`source_scene`을 채우고 scene_id는 `<분할>-real-<번호>` 형식이다.)

- [ ] **Step 2:** `cd sim && uv run pytest tests/test_ledger.py -q` → Expected: FAIL (`No module named 'avp.ledger'`)
- [ ] **Step 3: `ledger.py` 구현.**
- [ ] **Step 4:** `uv run pytest tests/test_ledger.py -q` → Expected: `4 passed`
- [ ] **Step 5: Commit** — `feat(sim): 실행·데이터 원장(SQLite) — 기록, 결과 파일로 재구성`

### Task 2: 계보 질의와 공개 묶음의 lineage.json

**Files:**
- Modify: `sim/avp/ledger.py`, `sim/avp/publish.py`
- Test: `sim/tests/test_ledger.py`, `sim/tests/test_publish.py`

**Interfaces:**
- Consumes: Task 1
- Produces:
  - `lineage(conn, data_dir: Path) -> dict`. 현재 `data_dir/runs`의 파일을 지문으로 원장의 실행에 잇는다. 반환(그대로 JSON):
    ```
    {"schema": "avp.lineage/1",
     "groups": {"<운전자>|<분할>|<교통량>": [{"run": <id>, "episodes": <수>}]},
     "runs": {"<id>": {origin, command, started_at, finished_at, driver, driver_version, code_commit, metadrive_version, scene_set_id, dataset_id}},
     "scene_sets": {"<id>": {suite, split, n, description}},
     "datasets": {"<id>": {kind, version, detail}},
     "unrecorded": <원장에 없는 현재 파일 수>}
    ```
    - 그룹 키의 교통량은 성적표 그룹(`aggregate`)과 같다: low·mid·high·real, 그리고 합성 장면 전체 `all`.
  - `build_site_data(..., ledger_path: Path | None = None)` — 기본값은 `data_dir / "ledger.sqlite"`. 파일이 있으면 `out_dir/lineage.json`을 쓰고, 없으면 쓰지 않는다.

- [ ] **Step 1: 실패하는 테스트 작성**

```python
def test_lineage_lists_every_contributing_run(tmp_path):  # Review Focus 1
    data = _data(tmp_path, [("v2", "test", "mid", 10000, "abc1234"), ("v2", "test", "mid", 10001, "abc1234")])
    conn = connect(data / "ledger.sqlite")
    import_existing(conn, data)
    _rewrite(data, "v2", "test-mid-10001", commit="def5678")          # 한 장면만 새 커밋으로 다시 돌린 셈
    import_existing(conn, data)
    g = lineage(conn, data)["groups"]["v2|test|mid"]
    assert sorted(x["episodes"] for x in g) == [1, 1] and len({x["run"] for x in g}) == 2
    assert lineage(conn, data)["groups"]["v2|test|all"] == g

def test_lineage_counts_unrecorded_files(tmp_path):  # Review Focus 2
    data = _data(tmp_path, [("v1", "dev", "low", 0, "abc1234")])
    conn = connect(data / "ledger.sqlite")
    assert lineage(conn, data)["unrecorded"] == 1 and lineage(conn, data)["groups"] == {}

def test_publish_writes_lineage_and_without_ledger_has_none(tmp_path):  # Review Focus 4
    data = _data_with_real(tmp_path)                       # 기존 도우미(합성 + 실제 장면)
    build_site_data(data, tmp_path / "a")
    assert not (tmp_path / "a/lineage.json").exists()
    import_existing(connect(data / "ledger.sqlite"), data)
    build_site_data(data, tmp_path / "b")
    lin = json.loads((tmp_path / "b/lineage.json").read_text())
    assert lin["schema"] == "avp.lineage/1" and lin["unrecorded"] == 0 and "v2|dev|real" in lin["groups"]
    assert "scene_ids" not in json.dumps(lin)              # 장면 목록은 싣지 않는다
```

(`_rewrite(data, driver, scene_id, commit)`은 그 파일의 meta 커밋만 바꿔 다시 쓰는 도우미 — 내용이 바뀌므로 지문도 바뀐다.)

- [ ] **Step 2:** `uv run pytest tests/test_ledger.py tests/test_publish.py -q` → Expected: FAIL (`cannot import name 'lineage'`)
- [ ] **Step 3: 구현.**
- [ ] **Step 4:** `uv run pytest -q` → Expected: 전체 통과
- [ ] **Step 5: Commit** — `feat(sim): 성적표 그룹별 계보를 공개 묶음에(lineage.json)`

### Task 3: 명령 — run 뒤 자동 기록, ledger import·runs

**Files:**
- Modify: `sim/avp/__main__.py`
- Test: `sim/tests/test_ledger.py`

**Interfaces:**
- Consumes: Task 1
- Produces:
  - `run` 명령에 `--ledger`(기본 `<--out>/ledger.sqlite`)를 둔다. 실행이 **성공적으로 끝난 뒤에만** `record_run(origin="recorded", command=<실제 인자 문자열>, started_at=<시작 UTC>, finished_at=<끝 UTC>, episode_paths=<이번에 쓴 파일들>, data_dir=<--out>)`을 부른다. 출력은 `원장 기록: 실행 #{id} ({n}개 장면)`.
  - `ledger import [--data ../data]` → `재구성한 실행 {k}개 (원장 도입 전 결과)`.
  - `ledger runs [--data ../data]` → 실행 표. 열은 `#`, 날짜, 운전자@버전, 분할, 장면 세트, 커밋, 출처(기록/재구성).

- [ ] **Step 1: 실패하는 테스트 작성**

```python
def test_run_is_recorded_only_after_success(tmp_path, monkeypatch):  # Review Focus 5
    from avp import __main__ as cli
    def boom(*a, **k):
        raise RuntimeError("MetaDrive 예외")
    monkeypatch.setattr("avp.runner.run_suite", boom)
    with pytest.raises(RuntimeError):
        cli.main(["run", "--driver", "v1", "--split", "dev", "--density", "low", "--limit", "1", "--out", str(tmp_path)])
    assert not (tmp_path / "ledger.sqlite").exists() or list_runs(connect(tmp_path / "ledger.sqlite")) == []

@pytest.mark.metadrive
def test_run_command_records_a_run(tmp_path, capsys):
    from avp import __main__ as cli
    cli.main(["run", "--driver", "v1", "--split", "dev", "--density", "low", "--limit", "1", "--workers", "1", "--out", str(tmp_path)])
    assert "원장 기록: 실행 #1 (1개 장면)" in capsys.readouterr().out
    run = list_runs(connect(tmp_path / "ledger.sqlite"))[0]
    assert run["origin"] == "recorded" and "--driver v1" in run["command"]
```

- [ ] **Step 2:** `uv run pytest tests/test_ledger.py -q` → Expected: FAIL
- [ ] **Step 3: 구현.**
- [ ] **Step 4:** `uv run pytest -q` → Expected: 전체 통과
- [ ] **Step 5: Commit** — `feat(sim): run 뒤 원장 자동 기록, ledger import·runs 명령`

### Task 4: 웹 — 성적표에서 계보 펼치기, 실행 기록 화면

**Files:**
- Create: `web/src/data/lineage.ts`, `web/src/data/lineage.test.ts`, `web/src/pages/Runs.tsx`, `web/src/content/ko/run-ledger.md`
- Modify: `web/src/data/types.ts`, `web/src/data/load.ts`, `web/src/pages/Scorecard.tsx`, `web/src/App.tsx`, `web/src/i18n/ko.ts`, `web/src/pages/About.tsx`, `sim/avp/fixtures.py`, `web/e2e/site.spec.ts`

**Interfaces:**
- Consumes: `lineage.json`(Task 2 형식)
- Produces:
  - `types.ts`: `LineageJson`(Task 2 형식 그대로)
  - `load.ts`: `loadLineage(): Promise<LineageJson | null>` — 404면 null(다른 오류는 기존 방식대로)
  - `lineage.ts`:
    - `REPO_URL = 'https://github.com/tnstjddlrl/av-eval-portfolio'`
    - `commitLink(commit: string): { href: string | null; label: string; dirty: boolean }`
      - 7~40자리 16진수면 `${REPO_URL}/commit/${commit}`
      - `-dirty`로 끝나면 앞부분으로 링크를 걸고 dirty=true
      - 그 밖(예: `fixture`)이면 링크를 null로
    - `groupLineage(lin: LineageJson, driver: string, split: string, density: string): { run: LineageRun; episodes: number; sceneSet: …; dataset: … }[]`
    - `originLabel(origin)`: recorded → `실행 기록`, reconstructed → `결과 파일 정보로 재구성(원장 도입 전)`
  - 성적표: 각 행의 n 칸이 버튼(`aria-expanded`, 이름 `"{n} — 이 숫자의 출처 보기"`)이 된다. 누르면 바로 아래에 펼침 행을 보여 준다.
    - 펼침 행 첫 줄: `이 숫자의 출처`
    - 실행마다 한 줄: `실행 #{id} · {에피소드 수}개 장면 · {운전자} {버전} · 코드 {커밋 링크}{dirty면 ' (작업 중 변경 포함)'} · MetaDrive {버전} · {장면 세트 설명} · 데이터 {데이터셋 요약} · {날짜} · {출처 라벨}`
    - 계보가 없으면 `계보 정보 없음(원장 없이 만든 공개 묶음)`
    - 성적표 안내 끝에 `<a href="/runs">실행 기록 전체 보기</a>`
  - `/runs` 화면(`Runs.tsx`, 경로 추가)
    - 제목: `실행 기록`
    - 설명: `run-ledger.md` 첫 문단
    - 표 열: `#`, 날짜, 운전자·버전, 분할, 장면 세트, 코드, 데이터, 출처
    - `unrecorded > 0`이면 경고: `원장에 기록되지 않은 결과 파일 {n}개`
  - `run-ledger.md` 내용
    - 원장이 무엇을 기록하나
    - 왜 SQLite인가(서버 없이 관계형 질의, 공개 묶음에는 요약만)
    - 재구성 표시의 뜻
    - 터미널 명령(`ledger runs`)
    - 소개 페이지 섹션 `실행·데이터 원장`
  - `fixtures.py`: 합성 데이터 디렉터리에 `import_existing`을 돌려 원장을 만든 뒤 `build_site_data`를 부른다. 그래서 픽스처 묶음에 `lineage.json`이 생긴다(커밋은 `fixture` → 링크 없음).

- [ ] **Step 1: 실패하는 테스트 작성**

```ts
// lineage.test.ts — Review Focus 3
test('커밋 링크: 16진수·dirty·그 밖', () => {
  expect(commitLink('0f08932').href).toBe('https://github.com/tnstjddlrl/av-eval-portfolio/commit/0f08932')
  expect(commitLink('0f08932-dirty')).toMatchObject({ href: 'https://github.com/tnstjddlrl/av-eval-portfolio/commit/0f08932', dirty: true })
  expect(commitLink('fixture').href).toBeNull()
})
test('그룹 계보는 실행마다 에피소드 수와 함께', () => {
  const rows = groupLineage(LIN, 'v2', 'test', 'mid')
  expect(rows.map((r) => [r.run.id, r.episodes])).toEqual([[1, 1], [2, 1]])
})
// e2e/site.spec.ts
test('성적표 숫자에서 출처 펼치기', async ({ page }) => {
  await page.goto('/scorecard')
  const btn = page.getByRole('button', { name: /이 숫자의 출처 보기/ }).first()
  await btn.click()
  await expect(btn).toHaveAttribute('aria-expanded', 'true')
  await expect(page.getByText(/실행 #\d+ · \d+개 장면/).first()).toBeVisible()
})
test('실행 기록 화면', async ({ page }) => {
  await page.goto('/runs')
  await expect(page.getByRole('heading', { name: '실행 기록' })).toBeVisible()
  await expect(page.getByText('결과 파일 정보로 재구성(원장 도입 전)').first()).toBeVisible()
})
```

(`LIN`은 테스트 안의 작은 계보 객체: 실행 2개, 그룹 `v2|test|mid`에 각 1개.)

- [ ] **Step 2:** `cd web && pnpm vitest run src/data/lineage.test.ts` → Expected: FAIL(모듈 없음). 픽스처를 다시 만든 뒤(`cd sim && uv run python -m avp fixture`) `pnpm build && pnpm exec playwright test -g "출처 펼치기|실행 기록"` → Expected: FAIL
- [ ] **Step 3: 구현.** 계보 불러오기 실패나 404는 성적표 숫자를 가리지 않는다. 계보만 "계보 정보 없음"으로 보인다.
- [ ] **Step 4:** `pnpm vitest run && pnpm build && pnpm exec playwright test` → Expected: 전체 통과. 화면을 데스크톱·휴대폰 폭으로 직접 확인한다(펼침 행이 표 밖으로 넘치지 않음).
- [ ] **Step 5: Commit** — `feat(web): 성적표 숫자에서 출처(계보) 펼치기, 실행 기록 화면`

### Task 5: 실제 원장 만들기·기록·배포

**Files:**
- Create: `docs/decisions/0010-run-ledger.md`
- Modify: `web/src/i18n/ko.ts`(결정 기록 목록에 0010), `README.md`

- [ ] **Step 1: 원장 만들기.** `cd sim && uv run python -m avp ledger import && uv run python -m avp ledger runs`
  - Expected: `재구성한 실행 16개 (원장 도입 전 결과)`
  - 표 16줄: 합성은 커밋 0f08932로 8줄(운전자 4종 × 분할 2), 실제는 9d1444c로 8줄
- [ ] **Step 2: 공개 묶음.** `uv run python -m avp publish --others-hz 2.5 --real test` 뒤 `lineage.json`을 확인한다.
  - Expected: `unrecorded = 0`, 그룹 키에 `v2|test|all`·`v2|test|real` 있음
  - Expected: 공개 전 검사 통과, `du -sh ../web/public/data`가 90MB 이하
- [ ] **Step 3: 0010 결정 기록.** 다음을 적는다.
  - 무엇을
    - SQLite 스키마 5개 테이블
    - 기록 시점: `run` 성공 뒤, 한 트랜잭션
    - 재구성 규칙과 표시
    - 계보는 파일 지문으로 잇는다
  - 대안
    - 서버 DB(PostgreSQL): 서버 없는 원칙과 비용 때문에 버림
    - 결과 파일 meta만 쓰기: 실행 단위·명령·장면 세트 관계를 질의할 수 없어 버림
    - 원장 파일 공개: 크기와 개발용 실제 장면 목록 때문에 버림
  - 비용
    - 원장 도입 전 실행은 명령·정확한 시각을 모른다.
    - 원장은 로컬 파일이라 다른 컴퓨터와 공유되지 않는다.
- [ ] **Step 4: 검사·배포.**
  - 검사: `cd sim && uv run pytest -q`, `cd ../web && pnpm vitest run && pnpm build && pnpm exec playwright test`
  - 배포: 지금까지와 같은 방식
  - 배포 뒤: 운영 주소 브라우저 테스트, 성적표에서 시험용 v2 그룹의 출처가 "실행 #… · 300개 장면 · v2 1.0.0 · 코드 0f08932 …"로 보이는지 확인
- [ ] **Step 5: Commit·push** — `docs: 실행·데이터 원장 결정 기록 0010`, `git push -u origin stage3a-ledger`
