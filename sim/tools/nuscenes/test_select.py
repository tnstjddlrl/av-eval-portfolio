"""장면 선정 규칙: 개발용은 공식 train에서 고정 시드 150개, 시험용은 공식 val 전부."""
from convert import DEV_COUNT, select_scenes

TRAIN = [f"scene-{i:04d}" for i in range(1, 701)]
VAL = [f"scene-{i:04d}" for i in range(2001, 2151)]


def test_dev_selection_is_fixed_and_from_train():
    a = select_scenes("dev", TRAIN, VAL)
    assert a == select_scenes("dev", list(reversed(TRAIN)), VAL)  # 입력 순서와 무관
    assert len(a) == DEV_COUNT == 150 and len(set(a)) == 150
    assert set(a) <= set(TRAIN) and a == sorted(a)


def test_test_selection_is_all_val():
    assert select_scenes("test", TRAIN, VAL) == sorted(VAL)
