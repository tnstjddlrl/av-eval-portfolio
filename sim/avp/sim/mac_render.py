"""macOS(Apple Silicon)에서 MetaDrive 0.4.3의 3D 렌더링을 켜는 우회 (설계 문서 부록 A).

맥에서만, 한 번만 적용한다. 화면 없는 평가(use_render=False)에는 필요 없다.
1. 안티에일리어싱 샘플 수를 0으로 (맥이 큰 multisample 요청을 거부해 창이 안 열림)
2. OpenGL core profile(gl-version 3 2) + simplepbr GLSL 330 (기본 구형 컨텍스트에서 지형 셰이더가 실패 → 도로가 하얗게 나옴)
3. 셰이더의 `texture2D(`를 `texture(`로 치환 (맥 core profile은 GLSL 330에서 texture2D를 거부)
4. 하늘(skybox) 셰이더는 GLSL 120이라 core profile에서 실패 → 렌더링 설정에서 show_skybox=False로 끈다
"""
from __future__ import annotations

import pathlib
import shutil
import sys
import tempfile

_applied = False


def apply_mac_render_patch() -> None:
    global _applied
    if _applied or sys.platform != "darwin":
        return
    import panda3d.core as p3d
    from panda3d.core import loadPrcFileData

    import metadrive.engine.core.engine_core as ec
    import metadrive.engine.core.terrain as terrain_mod
    import metadrive.third_party.simplepbr as spbr
    from metadrive.engine.asset_loader import AssetLoader

    loadPrcFileData("", "framebuffer-multisample 0\nmultisamples 0\ngl-version 3 2")

    orig_init = ec.init

    def _init(**kw):
        kw["msaa_samples"] = 0
        kw["use_330"] = True
        return orig_init(**kw)

    ec.init = _init

    orig_load = spbr._load_shader_str

    def _load_shader_str(shaderpath, defines=None):
        defines = dict(defines or {})
        defines["USE_330"] = ""
        return orig_load(shaderpath, defines).replace("texture2D(", "texture(")

    spbr._load_shader_str = _load_shader_str

    src = pathlib.Path(AssetLoader.file_path("../shaders", "terrain.frag.glsl")).parent
    dst = pathlib.Path(tempfile.mkdtemp(prefix="avp_md_shaders_"))
    for f in src.iterdir():
        if not f.is_file():
            continue
        if f.suffix == ".glsl":
            (dst / f.name).write_text(f.read_text(errors="ignore").replace("texture2D(", "texture("))
        else:
            shutil.copy(f, dst / f.name)

    class _ShaderProxy:
        def __getattr__(self, name):
            return getattr(p3d.Shader, name)

        def load(self, lang, *paths):
            paths = [str(dst / pathlib.Path(p).name) if pathlib.Path(p).parent == src else p for p in paths]
            return p3d.Shader.load(lang, *paths)

    terrain_mod.Shader = _ShaderProxy()
    _applied = True
