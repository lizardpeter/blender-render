# Blender Render

Parallel headless Blender rendering through GitHub Actions.

## Quick start

1. In Blender, choose **File → External Data → Pack Resources** and save your scene. Commit any unpackable dependencies (linked libraries, video, image sequences, baked simulation caches) alongside it with relative paths.
2. Add your .blend to the repo, e.g. `scenes/my-animation.blend`. Git LFS is configured for .blend files; install Git LFS locally for large scenes. LFS quotas apply.
3. Open [Actions → Render Blender animation](https://github.com/lizardpeter/blender-render/actions/workflows/render.yml), select **Run workflow** on main and enter your settings.
4. Download the `frames-*` artifacts and `render-result` (manifest and optional silent MP4) when the run completes.

## Settings

| Input | Default | Notes |
|---|---|---|
| blend_file | scenes/scene.blend | Repository-relative .blend path |
| blender_version | 5.3.0 | Latest stable as of 2026-11-29; pinned for reproducibility |
| frame_start / frame_end | 1 / 250 | Inclusive, nonnegative frames |
| workers | 20 | Number of balanced frame shards (up to 256) |
| max_parallel | 20 | Concurrent job cap, subject to account quota |
| engine | CYCLES | EEVEE requires a suitable GPU runner |
| width / height | 1920 / 1080 | Both 0 preserves scene dimensions |
| scale | 100 | Resolution percentage |
| samples | 128 | 0 preserves scene samples |
| denoiser | OIDN | OIDN, OPTIX, NONE, SCENE (Cycles only) |
| device | CPU | CPU, CUDA, OPTIX, HIP, ONEAPI (Cycles only) |
| runner | ubuntu-24.04 | Standard CPU runner or configured Linux x64 runner label |
| format | PNG | 8-bit PNG or half-float OpenEXR |
| fps | 0 | Preserve scene FPS; nonzero overrides scene and video FPS |
| video | true | Silent MP4 from PNG only; disable for EXR |
| threads | 0 | Auto CPU thread count |

Camera, materials, geometry, lighting, compositor, motion blur, adaptive sampling and other non-overridden settings come from the active scene. Bake physics/simulations before splitting frames. Python auto-execution is disabled; scenes depending on scripts, custom drivers or add-ons may need preparation. Multiview/stereo is not supported. PNG retains alpha for transparent film; MP4 does not. Audio is not muxed.

## Parallelism and outputs

The planner creates up to 256 non-overlapping frame ranges. Each job downloads a checksum-verified official Blender release, renders its range, and uploads numbered frames plus metadata. The assembly job verifies frame coverage and consistent shard metadata before encoding an MP4. Failed shards do not cancel others; use **Re-run failed jobs** to retry. Artifacts expire after 14 days. Hosted jobs have a six-hour limit. Large scenes may exceed runner RAM/disk or LFS/artifact quotas; start with a small test.

For GPU rendering, enter a configured Linux x64 GPU runner label and select the appropriate Cycles device. GPU drivers and Blender runtime dependencies must be installed. GPU requests on the default standard runner are rejected. Avoid persistent self-hosted runners on public repositories; use a private repository or isolated ephemeral runners for trusted workloads.

Use GitHub-hosted runners for eligible software-project rendering such as test/reference images and project demonstrations, not unrelated production rendering. For general-purpose rendering use self-hosted runners or dedicated render services. See [GitHub Actions terms](https://docs.github.com/en/site-policy/github-terms/github-terms-for-additional-products-and-features).

## Smoke test

Changes to scripts or the workflow on main automatically trigger a 128×128, two-frame, two-sample factory-scene Cycles render split across two runners, exercising installation, rendering, artifacts and MP4 assembly. Normal renders are manually triggered.

## Product studio collection

[Run the product studio workflow](https://github.com/lizardpeter/blender-render/actions/workflows/product-studios.yml) to build four native Blender scenes and render each at 1280 × 960, 128 Cycles samples with OIDN. The generator lives in `scenes/product_studios.py`.

| Studio | Style | Placeholder |
|---|---|---|
| Pearl | White cyclorama, ivory arch, champagne accents | Élan perfume |
| Noir | Obsidian and bronze, warm dramatic lighting | Noir perfume |
| Blush | Dusty rose arch, cream tiers, crystal and blossoms | Rosé serum |
| Neon | Graphite and glass, cyan/magenta lighting | Pulse speaker |

Each artifact includes the editable .blend and actual PNG render. The final collection artifact combines all four. Collections separate architecture, props, replaceable product, lights and cameras. To replace a product, delete or hide the placeholder collection, place your object on the main podium, and adjust the hero camera and lighting as desired. A second wider camera is included for inspection. All materials and meshes are procedural/native; no external textures or assets are required.

Local generation: `STUDIO=pearl blender -b --factory-startup --python-exit-code 1 --python scenes/product_studios.py` (substitute noir, blush or neon). Output defaults to `studio-output/`.
