"""
Non-Destructive UE 5.4.1 Engine.ini Graphics & Anti-Stutter Preset Manager.
Inspired by community UE5 Engine.ini config presets:
- Only writes inside a clearly marked sentinel block in <GameRoot>/SilverPalace/Saved/Config/WindowsClient/Engine.ini
- Never modifies game binaries, .pak files, or injects any DLL
- Creates a one-time backup (Engine.ini.sp_workbench.bak) before first edit and cleanly removes the block on uninstall.
"""
from __future__ import annotations
import os
import shutil
from typing import Dict, Any, List

BEGIN_MARK = "; >>> SP_WORKBENCH_ENGINE_TWEAKS_BEGIN"
END_MARK = "; <<< SP_WORKBENCH_ENGINE_TWEAKS_END"

ENGINE_PRESETS: Dict[str, Dict[str, Any]] = {
    "no_blur": {
        "id": "no_blur",
        "name": "纯净去模糊 (No Blur)",
        "fps_impact": "帧率基本不变",
        "summary": "关闭动态模糊、色差紫边、胶片颗粒与暗角晕影，保留原版光照与画质风格。",
        "lines": [
            "r.MotionBlurQuality=0",
            "r.SceneColorFringeQuality=0",
            "r.Tonemapper.GrainQuantization=0",
            "r.Tonemapper.Quality=1",
            "r.DepthOfFieldQuality=0",
        ],
    },
    "clarity": {
        "id": "clarity",
        "name": "清晰防卡顿 (Clarity + Anti-Stutter)",
        "fps_impact": "帧率相近 · 跑图更稳",
        "summary": "在去模糊基础上叠加轻度锐化、高各向异性过滤及着色器/贴图异步流式预热，减少切区卡顿。",
        "lines": [
            "r.MotionBlurQuality=0",
            "r.SceneColorFringeQuality=0",
            "r.Tonemapper.GrainQuantization=0",
            "r.Tonemapper.Quality=1",
            "r.DepthOfFieldQuality=0",
            "r.Tonemapper.Sharpen=0.6",
            "r.MaxAnisotropy=16",
            "r.CreateShadersOnLoad=1",
            "r.Streaming.LimitPoolSizeToVRAM=1",
            "r.Streaming.Boost=1.2",
            "s.AsyncLoadingThreadEnabled=1",
        ],
    },
    "performance": {
        "id": "performance",
        "name": "高帧流畅 (High FPS Performance)",
        "fps_impact": "显著提升帧率",
        "summary": "在清晰防卡顿基础上降低体积雾、阴影级联、镜头光晕与泛光开销，适合高刷或中低配显卡。",
        "lines": [
            "r.MotionBlurQuality=0",
            "r.SceneColorFringeQuality=0",
            "r.Tonemapper.GrainQuantization=0",
            "r.Tonemapper.Quality=1",
            "r.DepthOfFieldQuality=0",
            "r.Tonemapper.Sharpen=0.5",
            "r.CreateShadersOnLoad=1",
            "r.Streaming.LimitPoolSizeToVRAM=1",
            "r.VolumetricFog.GridPixelSize=16",
            "r.VolumetricFog.GridSizeZ=64",
            "r.LensFlareQuality=0",
            "r.BloomQuality=2",
            "r.Shadow.CSM.MaxCascades=2",
            "r.Shadow.RadiusThreshold=0.05",
            "r.AmbientOcclusionLevels=1",
        ],
    },
}


def _strip_existing_block(text: str) -> str:
    out: List[str] = []
    skipping = False
    for ln in text.splitlines():
        s = ln.strip()
        if s.startswith(BEGIN_MARK):
            skipping = True
            continue
        if s.startswith(END_MARK):
            skipping = False
            continue
        if not skipping:
            out.append(ln)
    return "\n".join(out).rstrip()


def get_engine_ini_status(saved_config_dir: str) -> Dict[str, Any]:
    ini_path = os.path.join(saved_config_dir, "Engine.ini") if saved_config_dir else ""
    bak_path = (ini_path + ".sp_workbench.bak") if ini_path else ""
    active_preset = ""
    installed = False
    if ini_path and os.path.isfile(ini_path):
        try:
            with open(ini_path, "r", encoding="utf-8", errors="ignore") as f:
                for ln in f:
                    s = ln.strip()
                    if s.startswith(BEGIN_MARK):
                        installed = True
                        if "preset=" in s:
                            active_preset = s.split("preset=", 1)[1].split(")", 1)[0].strip()
                        break
        except Exception:
            pass
    return {
        "ok": True,
        "engine_ini_path": ini_path,
        "config_dir_exists": bool(saved_config_dir and os.path.isdir(saved_config_dir)),
        "installed": installed,
        "active_preset": active_preset,
        "has_backup": bool(bak_path and os.path.isfile(bak_path)),
        "presets": [
            {
                "id": p["id"],
                "name": p["name"],
                "fps_impact": p["fps_impact"],
                "summary": p["summary"],
                "cvar_count": len(p["lines"]),
            }
            for p in ENGINE_PRESETS.values()
        ],
    }


def apply_engine_ini_preset(saved_config_dir: str, preset_id: str) -> Dict[str, Any]:
    pid = str(preset_id or "").strip()
    if pid not in ENGINE_PRESETS:
        return {"ok": False, "error": f"unknown_engine_preset: {pid}"}
    if not saved_config_dir:
        return {"ok": False, "error": "game_config_dir_unresolved"}

    os.makedirs(saved_config_dir, exist_ok=True)
    ini_path = os.path.join(saved_config_dir, "Engine.ini")
    bak_path = ini_path + ".sp_workbench.bak"

    existing = ""
    if os.path.isfile(ini_path):
        if not os.path.isfile(bak_path):
            shutil.copy2(ini_path, bak_path)
        with open(ini_path, "r", encoding="utf-8", errors="ignore") as f:
            existing = f.read()

    cleaned = _strip_existing_block(existing)
    preset = ENGINE_PRESETS[pid]
    block_lines = [
        f"{BEGIN_MARK} (preset={pid})",
        "[SystemSettings]",
        *preset["lines"],
        END_MARK,
    ]
    new_text = (cleaned + "\n\n" if cleaned else "") + "\n".join(block_lines) + "\n"
    with open(ini_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(new_text)

    st = get_engine_ini_status(saved_config_dir)
    st["applied_preset"] = preset["name"]
    return st


def unmount_engine_ini_tweaks(saved_config_dir: str) -> Dict[str, Any]:
    if not saved_config_dir:
        return {"ok": False, "error": "game_config_dir_unresolved"}
    ini_path = os.path.join(saved_config_dir, "Engine.ini")
    bak_path = ini_path + ".sp_workbench.bak"

    if os.path.isfile(ini_path):
        with open(ini_path, "r", encoding="utf-8", errors="ignore") as f:
            existing = f.read()
        cleaned = _strip_existing_block(existing).strip()
        if cleaned:
            with open(ini_path, "w", encoding="utf-8", newline="\n") as f:
                f.write(cleaned + "\n")
        elif os.path.isfile(bak_path):
            shutil.copy2(bak_path, ini_path)
            os.remove(bak_path)
        else:
            os.remove(ini_path)
    elif os.path.isfile(bak_path):
        shutil.copy2(bak_path, ini_path)
        os.remove(bak_path)

    return get_engine_ini_status(saved_config_dir)
