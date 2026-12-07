"""E2E 입력용 앞 카메라: 맥에서도 빠르게, 필요할 때만 찍는다(결정 기록 0014).

맥에서 MetaDrive는 화면 밖 렌더링을 지원하지 않아 1×1 창을 띄운 화면 모드로 바뀐다. 그러면
① 실시간 속도 제한(ForceFPS)이 켜져 물리 한 번(0.02초)마다 잠들고 ② 이미지 관측이 매 스텝 카메라를 렌더링한다.
그래서 "초당 약 10장, 해상도와 무관"이었다. 제한을 끄고, 관측은 상태만 받고, 카메라는 운전자가 필요할 때만 찍는다
→ v2 계산 포함 한 스텝 약 35ms, 한 장 약 20ms (M3, 2026-12-03 확인 실험).

메모리: 지형 셰이더가 도로·차선을 그리는 '의미 지도' 텍스처가 1024m × 22픽셀/m = 22528² float(약 2GB, GPU 사본 별도)라
작업자 하나가 약 4.6GB였다(16GB 맥에서 병렬 수집이 스왑으로 10배 느려짐). MetaDrive가 2048m 지역에 쓰는 11픽셀/m로
낮추면 약 2.9GB, env 생성 7.5→5.0초, 화면 차이 평균 0.5/255(차선 굵기는 int(ppm/11)픽셀로 같은 9cm) — 작업 8 확인.
"""
from __future__ import annotations

import numpy as np

CAM_W, CAM_H = 160, 96
CROP_TOP = 32  # 위 1/3은 하늘 — 잘라서 64×160만 모델에 넣는다
IMG_SHAPE = (CAM_H - CROP_TOP, CAM_W, 3)
CAM_POS = (0.0, 0.8, 1.5)  # 차 중심 기준 (옆, 앞, 위) m
CAM_HPR = (0.0, 0.0, 0.0)
SEMANTIC_PPM = 11  # 지형 의미 지도 픽셀/m (MetaDrive 기본 22 — 위 설명)

_camera_cls = None


def _mac_rgb_camera():
    """RGBCamera 하위 클래스: 후처리 버퍼의 멀티샘플(16, 하드코딩)을 0으로 — 맥이 큰 multisample을 거부한다."""
    global _camera_cls
    if _camera_cls is not None:
        return _camera_cls
    import panda3d.core as p3d
    from direct.filter.FilterManager import FilterManager
    from metadrive.component.sensors.rgb_camera import RGBCamera
    from metadrive.constants import CameraTagStateKey, Semantics
    from metadrive.third_party.simplepbr import _load_shader_str

    class MacRGBCamera(RGBCamera):
        def _setup_effect(self):
            from metadrive.engine.core.terrain import Terrain

            cam = self.get_cam().node()
            cam.setTagStateKey(CameraTagStateKey.RGB)
            cam.setTagState(Semantics.TERRAIN.label,
                            Terrain.make_render_state(self.engine, "terrain.vert.glsl", "terrain.frag.glsl"))
            self.manager = FilterManager(self.buffer, self.cam)
            fb = p3d.FrameBufferProperties()
            fb.float_color = True
            fb.set_rgba_bits(16, 16, 16, 16)
            fb.set_depth_bits(24)
            fb.set_multisamples(0)
            self.scene_tex = p3d.Texture()
            self.scene_tex.set_format(p3d.Texture.F_rgba16)
            self.scene_tex.set_component_type(p3d.Texture.T_float)
            self.tonemap_quad = self.manager.render_scene_into(colortex=self.scene_tex, fbprops=fb)
            shader = p3d.Shader.make(p3d.Shader.SL_GLSL, vertex=_load_shader_str("post.vert", {}),
                                     fragment=_load_shader_str("tonemap.frag", {}))
            self.tonemap_quad.set_shader(shader)
            self.tonemap_quad.set_shader_input("tex", self.scene_tex)
            self.tonemap_quad.set_shader_input("exposure", 1.0)

    _camera_cls = MacRGBCamera
    return MacRGBCamera


def _limit_semantic_map() -> None:
    """지형 의미 지도 해상도를 SEMANTIC_PPM으로. 지형을 그리는 env(카메라)에만 효과 — 화면 없는 평가는 지형 텍스처를 안 만든다."""
    from metadrive.constants import TerrainProperty

    TerrainProperty.get_semantic_map_pixel_per_meter = classmethod(lambda cls: SEMANTIC_PPM)


class AssetsMissing(ValueError):
    """MetaDrive 화면 자산(텍스처·셰이더 등, 패키지와 따로 받음)이 없거나 버전이 다름."""


ASSETS_HINT = ("MetaDrive 화면 자산(assets)이 없거나 버전이 다릅니다 — sim 폴더에서 "
               "`uv run python -m metadrive.pull_asset`으로 받으세요(카메라 운전자·영상에 필요)")


def check_assets() -> None:
    """화면을 그리기 전에 자산을 확인한다 — 없으면 셰이더 FileNotFoundError만 남아 원인을 알기 어렵다."""
    from metadrive.engine.asset_loader import AssetLoader

    try:
        stale = AssetLoader.should_update_asset()
    except Exception:  # noqa: BLE001 — 버전 파일조차 없음
        stale = True
    if stale:
        raise AssetsMissing(ASSETS_HINT)


def camera_env_config() -> dict:
    """카메라를 쓰는 운전자의 MetaDrive 설정 (make_env / make_real_env의 extra_config)."""
    from metadrive.obs.state_obs import LidarStateObservation

    check_assets()

    from avp.sim.mac_render import apply_mac_render_patch

    apply_mac_render_patch()
    _limit_semantic_map()
    return {
        "image_observation": True,  # 렌더링 엔진과 카메라 센서를 만들게 한다
        "agent_observation": LidarStateObservation,  # 관측은 상태만 — 매 스텝 카메라를 렌더링하지 않게
        "sensors": {"rgb_camera": (_mac_rgb_camera(), CAM_W, CAM_H)},
        "vehicle_config": {"image_source": "rgb_camera"},
        "stack_size": 1,
        "show_skybox": False,
        "show_interface": False,
        "show_logo": False,
        "show_fps": False,
        "interface_panel": [],
    }


class CameraRig:
    """env 하나에 붙은 앞 카메라. 만들 때 실시간 속도 제한을 끈다(reset 뒤에 만든다)."""

    def __init__(self, env):
        self.env = env
        env.engine.force_fps.disable()
        self.cam = env.engine.get_sensor("rgb_camera")

    def full_frame(self) -> np.ndarray:
        """(96, 160, 3) uint8 RGB — 사이트 영상용(모델이 본 화면 + 잘라낸 하늘)."""
        bgr = self.cam.perceive(to_float=False, new_parent_node=self.env.agent.origin, position=list(CAM_POS),
                                hpr=list(CAM_HPR))
        return np.ascontiguousarray(bgr[..., ::-1])

    def capture(self) -> np.ndarray:
        """(64, 160, 3) uint8 RGB — 모델 입력."""
        return np.ascontiguousarray(self.full_frame()[CROP_TOP:])
