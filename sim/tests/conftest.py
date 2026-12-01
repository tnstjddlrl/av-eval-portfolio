"""테스트 공용 픽스처. MetaDrive 엔진은 프로세스당 하나라서 env를 반드시 닫는다."""
import pytest


class _EnvFactory:
    def __init__(self):
        self._envs = []

    def __call__(self, split, density, extra=None):
        from avp.sim.env import make_env

        self.close_all()  # 엔진 싱글턴: 새 env 전에 이전 env를 닫는다
        env = make_env(split, density, extra)
        self._envs.append(env)
        return env

    def close_all(self):
        while self._envs:
            self._envs.pop().close()


@pytest.fixture
def md_env():
    factory = _EnvFactory()
    try:
        yield factory
    finally:
        factory.close_all()
