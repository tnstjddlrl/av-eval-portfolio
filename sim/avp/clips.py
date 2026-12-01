"""MetaDrive가 직접 렌더링한 영상 만들기 (Task 13b).

브라우저 재생은 기록을 다시 그린 것이므로, 규칙으로 고른 몇 장면은 MetaDrive 3인칭 화면을 영상으로 함께 싣는다.
다시 돌린 주행이 기록과 다르면(프레임 수·결과) 영상을 만들지 않는다 — 재생과 영상이 어긋나면 안 되기 때문.
"""
from __future__ import annotations

import subprocess
import tempfile
from collections.abc import Sequence
from pathlib import Path

from avp.publish import LATEST, pick_hero

REASONS = (("crash_vehicle", "첫 차량 충돌"), ("out_of_road", "첫 실선 침범·도로 이탈"))


class ClipMismatch(RuntimeError):
    """렌더링하며 다시 돌린 주행이 기록과 다름."""


def pick_clip_scenes(rows: Sequence[dict], driver: str = LATEST) -> list[dict]:
    """최신 운전자 · 시험용(없으면 개발용) · 교통량 중간에서 대표 장면, 첫 차량 충돌, 첫 실선 침범·이탈."""
    mine = [r for r in rows if r["driver"] == driver and r["density"] == "mid"]
    split = "test" if any(r["split"] == "test" for r in mine) else "dev"
    pool = sorted((r for r in mine if r["split"] == split), key=lambda r: r["seed"])
    picks: list[tuple[dict, str]] = []
    hero = pick_hero(pool, driver=driver)
    if hero is not None:
        picks.append((next(r for r in pool if r["scene_id"] == hero), "대표 장면"))
    for outcome, reason in REASONS:
        first = next((r for r in pool if r["outcome"] == outcome), None)
        if first is not None:
            picks.append((first, reason))
    keys = ("driver", "scene_id", "split", "density", "seed")
    return [{**{k: r[k] for k in keys}, "reason": reason} for r, reason in picks]


POSITION_TOLERANCE_M = 0.05  # 기록은 소수 2자리(1cm)로 반올림돼 있다


def _check_position(env, recorded_ego: list, k: int, scene_id: str) -> None:
    """매 프레임 내 차 위치가 기록과 같은지 — 같은 길이·결과라도 다른 길로 간 영상은 싣지 않는다."""
    x, y = env.agent.position
    d = ((x - recorded_ego[0]) ** 2 + (y - recorded_ego[1]) ** 2) ** 0.5
    if d > POSITION_TOLERANCE_M:
        raise ClipMismatch(f"{scene_id}: {k}번째 프레임 위치가 기록과 {d:.2f}m 다름")


def render_clip(pick: dict, recorded: dict, out_path: Path, max_seconds: float = 30.0,
                size: tuple[int, int] = (960, 540)) -> dict:
    from avp.drivers import DRIVERS
    from avp.sim.env import DT, HORIZON, make_env
    from avp.sim.extract import outcome_from_info
    from avp.sim.mac_render import apply_mac_render_patch

    apply_mac_render_patch()
    driver = DRIVERS[pick["driver"]]()
    expected = len(recorded["frames"]["t"])
    extra = {
        **driver.env_config(), "use_render": True, "show_skybox": False, "show_interface": False,
        "show_logo": False, "show_fps": False, "window_size": size,
        "vehicle_config": {"show_navi_mark": False, "show_dest_mark": False, "show_line_to_dest": False,
                           "show_line_to_navi_mark": False},
    }
    out_path = Path(out_path)
    with tempfile.TemporaryDirectory() as tmp:
        env = make_env(pick["split"], pick["density"], extra)
        frames, info, truncated = 0, {}, False
        try:
            env.reset(seed=pick["seed"])
            driver.reset(env)
            ego = recorded["frames"]["ego"]
            for _ in range(HORIZON + 1):
                if frames >= expected:
                    raise ClipMismatch(f"{pick['scene_id']}: 기록({expected}프레임)보다 길게 진행됨")
                _check_position(env, ego[frames], frames, pick["scene_id"])
                env.capture(f"{tmp}/f{frames:05d}.png")
                frames += 1
                action, _ = driver.act(env)
                _, _, terminated, truncated, info = env.step(action)
                if terminated or truncated:
                    if frames < expected:
                        _check_position(env, ego[frames], frames, pick["scene_id"])
                    env.capture(f"{tmp}/f{frames:05d}.png")
                    frames += 1
                    break
        finally:
            env.close()
        outcome = outcome_from_info(info, truncated)
        if frames != expected or outcome != recorded["outcome"]:
            raise ClipMismatch(f"{pick['scene_id']}: 렌더 {frames}프레임·{outcome} ≠ 기록 {expected}프레임·{recorded['outcome']}")
        start = max(0, frames - int(round(max_seconds / DT)))
        out_path.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(round(1 / DT)), "-start_number",
                        str(start), "-i", f"{tmp}/f%05d.png", "-frames:v", str(frames - start), "-c:v", "libx264",
                        "-pix_fmt", "yuv420p", "-crf", "28", "-movflags", "+faststart", str(out_path)], check=True)
    return {"frames": frames, "start_frame": start, "seconds": round((frames - start) * DT, 1)}
