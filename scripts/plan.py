"""Validate dispatch settings and split an inclusive frame range into balanced shards."""
import json
import os
import re
from pathlib import Path

def integer(name, low, high):
    raw = os.environ[name]
    try:
        value = int(raw)
    except ValueError:
        raise SystemExit(f"{name} must be an integer: {raw!r}")
    if not low <= value <= high:
        raise SystemExit(f"{name} must be between {low} and {high}")
    return value

def choice(name, choices):
    value = os.environ[name]
    if value not in choices:
        raise SystemExit(f"{name} must be one of {choices}")
    return value

def split_frames(start, end, workers):
    count = end - start + 1
    if count < 1 or not 1 <= workers <= 256:
        raise ValueError("Invalid frame range or worker count")
    n = min(count, workers)
    q, r = divmod(count, n)
    shards = []
    cursor = start
    for i in range(n):
        length = q + (i < r)
        shards.append({"id": i, "start": cursor, "end": cursor + length - 1})
        cursor += length
    assert cursor == end + 1
    return shards

def main():
    smoke = os.environ.get("SMOKE") == "true"
    scene = os.environ["SCENE"]
    if not smoke:
        p = Path(scene)
        if p.is_absolute() or ".." in p.parts or p.suffix.lower() != ".blend" or not p.is_file():
            raise SystemExit("SCENE must be an existing repository-relative .blend file")
        if not p.resolve().is_relative_to(Path.cwd().resolve()):
            raise SystemExit("Scene resolves outside repository")
    version = os.environ["VERSION"]
    if not re.fullmatch(r"(?:[3-9]|[1-9][0-9])\.[0-9]+\.[0-9]+", version):
        raise SystemExit("VERSION must be an exact release, e.g. 5.3.0")
    start = integer("START", 0, 999999)
    end = integer("END", start, 999999)
    workers = integer("WORKERS", 1, 256)
    parallel = integer("PARALLEL", 1, 256)
    device = choice("DEVICE", ["CPU", "CUDA", "OPTIX", "HIP", "ONEAPI"])
    engine = choice("ENGINE", ["CYCLES", "EEVEE"])
    denoiser = choice("DENOISER", ["OIDN", "OPTIX", "NONE", "SCENE"])
    fmt = choice("FORMAT", ["PNG", "OPEN_EXR"])
    if engine == "CYCLES" and device == "CPU" and denoiser == "OPTIX":
        raise SystemExit("OptiX denoising requires an NVIDIA GPU")
    if engine == "EEVEE" and os.environ["RUNNER"] == "ubuntu-24.04":
        raise SystemExit("EEVEE requires a configured GPU-capable runner")
    if device != "CPU" and os.environ["RUNNER"] == "ubuntu-24.04":
        raise SystemExit("GPU rendering requires a configured GPU runner")
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", os.environ["RUNNER"]):
        raise SystemExit("RUNNER must be a single Linux x64 runner label")
    video = os.environ["VIDEO"] == "true"
    if video and fmt != "PNG":
        raise SystemExit("MP4 assembly requires PNG output; disable VIDEO for EXR")
    config = dict(scene=scene, version=version, start=start, end=end, engine=engine,
                  width=integer("WIDTH", 0, 32768), height=integer("HEIGHT", 0, 32768),
                  scale=integer("SCALE", 1, 100), samples=integer("SAMPLES", 0, 65536),
                  denoiser=denoiser, device=device, format=fmt,
                  fps=integer("FPS", 0, 240), video=video, smoke=smoke,
                  runner=os.environ["RUNNER"], threads=integer("THREADS", 0, 256))
    if bool(config["width"]) != bool(config["height"]):
        raise SystemExit("Set both width and height, or both to zero to preserve scene dimensions")
    shards = split_frames(start, end, workers)
    with open(os.environ["GITHUB_OUTPUT"], "a") as f:
        for key, value in [("matrix", {"include": shards}), ("config", config),
                           ("parallel", min(parallel, len(shards))), ("runner", config["runner"])]:
            print(f"{key}={json.dumps(value, separators=(',', ':'))}", file=f)
    print(json.dumps(dict(config=config, shards=shards), indent=2))

if __name__ == "__main__":
    main()
