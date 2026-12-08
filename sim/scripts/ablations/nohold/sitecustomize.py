# 원인 분리 실험 F(개발용만): 추종기의 정지 제동 유지(판 2)를 끈다 — 이 폴더를 PYTHONPATH에 둘 때만 적용된다.
import dataclasses

import avp.e2e.follow as _f

_orig = _f.follow_params
_f.follow_params = lambda rules: dataclasses.replace(_orig(rules), stop_hold=False)
