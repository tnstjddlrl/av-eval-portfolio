# 원인 분리 실험 A(개발용만): 신호·추종은 판 2 그대로, 수집 라벨만 판 1(고른 후보 궤적) — 이 폴더를 PYTHONPATH에 둘 때만.
# 데이터 파일·모델 기록의 rules는 2로 남는다(신호가 판 2라서). 라벨이 판 1이라는 것은 측정 기록에만 있다.
import avp.e2e.labels as _l

_orig = _l.teacher_waypoints


def teacher_waypoints(teacher, env, rules=1):
    return _orig(teacher, env, rules=1)


_l.teacher_waypoints = teacher_waypoints
