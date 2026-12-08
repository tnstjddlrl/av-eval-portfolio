# 원인 분리 실험 X2(개발용만): 열린 고리 검증 분할을 1.0.0처럼 장면 단위로 — 이 폴더를 PYTHONPATH에 둘 때만.
# 학습 기록(train.json)의 split 칸도 'scene'으로 고쳐 적는다(지금 코드는 'map'으로 찍음).
import json
from pathlib import Path

import avp.e2e.train as _t

_t.scene_group = lambda scene_id: str(scene_id)
_orig_train = _t.train


def train(bundles, out, **kw):
    info = _orig_train(bundles, out, **kw)
    p = Path(out) / "train.json"
    rec = json.loads(p.read_text("utf-8"))
    p.write_text(json.dumps({**rec, "split": "scene"}, ensure_ascii=False, indent=1), "utf-8")
    return {**info, "split": "scene"}


_t.train = train
