"""Executed by Blender, not system Python."""
import json
import os
from pathlib import Path
from fractions import Fraction
import bpy

def main():
    cfg = json.loads(os.environ["RENDER_CONFIG"])
    shard = json.loads(os.environ["RENDER_SHARD"])
    out = Path(os.environ["RENDER_OUTPUT"]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    if cfg["smoke"]:
        bpy.ops.wm.read_factory_settings(use_empty=False)
    scene = bpy.context.scene
    if scene.render.use_multiview:
        raise RuntimeError("Multiview/stereo output is not supported by the single-frame assembler")
    if cfg["engine"] == "CYCLES":
        scene.render.engine = "CYCLES"
        cycles = scene.cycles
        if cfg["samples"]:
            cycles.samples = cfg["samples"]
        if cfg["device"] == "CPU":
            cycles.device = "CPU"
        else:
            prefs = bpy.context.preferences.addons["cycles"].preferences
            prefs.compute_device_type = cfg["device"]
            prefs.refresh_devices()
            selected = []
            for dev in prefs.devices:
                dev.use = dev.type == cfg["device"]
                if dev.use:
                    selected.append(dev.name)
            if not selected:
                raise RuntimeError(f"No usable {cfg['device']} rendering devices")
            print("GPU devices:", selected, flush=True)
            cycles.device = "GPU"
        if cfg["denoiser"] != "SCENE":
            cycles.use_denoising = cfg["denoiser"] != "NONE"
            if cycles.use_denoising:
                cycles.denoiser = {"OIDN": "OPENIMAGEDENOISE", "OPTIX": "OPTIX"}[cfg["denoiser"]]
                if hasattr(cycles, "denoising_use_gpu"):
                    cycles.denoising_use_gpu = cfg["device"] != "CPU"
    else:
        try:
            scene.render.engine = "BLENDER_EEVEE"
        except TypeError:
            scene.render.engine = "BLENDER_EEVEE_NEXT"
        if cfg["samples"]:
            eevee = getattr(scene, "eevee", None)
            if eevee is None or not hasattr(eevee, "taa_render_samples"):
                raise RuntimeError("EEVEE sampling override unavailable; set Samples to 0 to preserve scene")
            eevee.taa_render_samples = cfg["samples"]
    if cfg["width"]:
        scene.render.resolution_x = cfg["width"]
        scene.render.resolution_y = cfg["height"]
    scene.render.resolution_percentage = cfg["scale"]
    if cfg["threads"]:
        scene.render.threads_mode = "FIXED"
        scene.render.threads = cfg["threads"]
    if cfg["fps"]:
        scene.render.fps = cfg["fps"]
        scene.render.fps_base = 1
    scene.render.image_settings.file_format = cfg["format"]
    if cfg["format"] == "PNG":
        scene.render.image_settings.color_mode = "RGBA" if scene.render.film_transparent else "RGB"
        scene.render.image_settings.color_depth = "8"
        ext = ".png"
    else:
        scene.render.image_settings.color_mode = "RGBA"
        scene.render.image_settings.color_depth = "16"
        ext = ".exr"
    scene.render.use_file_extension = True
    fps = str(Fraction(scene.render.fps / scene.render.fps_base).limit_denominator(100000))
    for frame in range(shard["start"], shard["end"] + 1):
        scene.frame_set(frame)
        target = out / f"frame_{frame:06d}{ext}"
        scene.render.filepath = str(target)
        result = bpy.ops.render.render(write_still=True, scene=scene.name)
        if "FINISHED" not in result or not target.is_file() or not target.stat().st_size:
            raise RuntimeError(f"Frame {frame} was not rendered: {target}")
        print(f"RENDERED {frame}: {target.name}", flush=True)
    (out / f"shard_{shard['id']:03d}.json").write_text(json.dumps({
        "shard": shard, "fps": fps, "version": bpy.app.version_string,
        "engine": scene.render.engine, "device": cfg["device"]
    }, indent=2) + "\n")

if __name__ == "__main__":
    main()
