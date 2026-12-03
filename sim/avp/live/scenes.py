"""관제 장면: 규칙으로 고른 개발용 합성 장면 목록(scenes.json, 저장소에 커밋). 서버는 결과 폴더 없이 이 목록만 쓴다."""
from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from avp.live.run import LiveScene

PRESET_PATH = Path(__file__).with_name("scenes.json")


def write_preset(scenes: list[LiveScene], path: Path = PRESET_PATH) -> None:
    Path(path).write_text(json.dumps([asdict(s) for s in scenes], ensure_ascii=False, indent=1) + "\n", "utf-8")


def load_preset(path: Path = PRESET_PATH) -> list[LiveScene]:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"관제 장면 목록이 없습니다({path}) — python -m avp live scenes 를 먼저 실행하세요")
    return [LiveScene(**d) for d in json.loads(path.read_text("utf-8"))]
