"""Verify every shard and frame, and optionally encode a silent MP4."""
import json
import os
from pathlib import Path
import subprocess

cfg = json.loads(os.environ["RENDER_CONFIG"])
matrix = json.loads(os.environ["RENDER_MATRIX"])["include"]
root = Path("downloaded-frames")
output = Path("final")
output.mkdir(exist_ok=True)
ext = ".png" if cfg["format"] == "PNG" else ".exr"
expected = {f"frame_{n:06d}{ext}" for n in range(cfg["start"], cfg["end"] + 1)}
actual = {p.name for p in root.glob(f"frame_*{ext}") if p.stat().st_size}
if actual != expected:
    raise SystemExit(f"Frame mismatch: missing={sorted(expected-actual)[:20]} extra={sorted(actual-expected)[:20]}")
metadata = []
for shard in matrix:
    data = json.loads((root / f"shard_{shard['id']:03d}.json").read_text())
    if data["shard"] != shard:
        raise SystemExit(f"Shard metadata mismatch: {shard}")
    metadata.append(data)
for key in ["fps", "version", "engine", "device"]:
    if len({m[key] for m in metadata}) != 1:
        raise SystemExit(f"Inconsistent {key} between shards")
if cfg["video"]:
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                    "-framerate", metadata[0]["fps"], "-start_number", str(cfg["start"]),
                    "-i", str(root / "frame_%06d.png"), "-frames:v", str(len(expected)),
                    "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2",
                    "-c:v", "libx264", "-crf", "18", "-preset", "medium",
                    "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                    str(output / "animation.mp4")], check=True)
(output / "manifest.json").write_text(json.dumps({
    "config": cfg, "frame_count": len(expected), "shards": metadata
}, indent=2) + "\n")
with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
    print(f"## Render complete\n\nVerified **{len(expected)} frames** across **{len(matrix)} shards**.\n", file=f)
    print("Download the render-result artifact and individual frames-* artifacts.", file=f)
