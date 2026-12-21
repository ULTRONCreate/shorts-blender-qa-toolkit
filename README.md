# shorts-blender-qa-toolkit

Modular Blender 5.x vertical-video staging, lightweight Photo-to-3D depth parallax, editing rhythm analysis, pre-master visual/audio QA, and public-domain audio search tools for short-form (`9:16`) video pipelines.

## What's Included

### `blender_8layer/` — Modular 8-Layer Blender 5.x Scene Template
Parameter-driven vertical `2160x3840 @ 60fps` scene architecture split into independent layers so you can rebuild any single layer fast:
- `config.py` — Master scene, camera, lighting, fog, bloom, and AgX color-grade parameters.
- `L1_camera_lock.py` — Vertical `9:16` render lock, focal length, DOF, and `TRACK_TO` target rig.
- `L2_stage_geometry.py` — Real-world scale architectural floor and backdrop blocking.
- `L3_surface_shaders.py` — Procedural PBR `Principled BSDF` base shaders.
- `L4_grime_wet_detail.py` — Procedural wet puddles and roughness breakup.
- `L5_light_linking.py` — Key/Rim area lights with Blender Light Linking collection setup.
- `L6_atmosphere_depth.py` — World tint and subtle volumetric haze.
- `L7_dynamic_props.py` — Hero/dynamic props collection anchor.
- `L8_bloom_grade.py` — Compositor `FOG_GLOW` bloom and AgX filmic grade.
- `build_scene.py` — Sequential runner supporting `--only L5` single-layer rebuilds.

### `tools/` — Standalone Automation Scripts
- `extract_reference_dna.py` — Analyzes a reference Short via `ffprobe`/`ffmpeg` to extract editing cadence (cut count, Average Shot Length, pacing tier) and audio silence/energy metrics into JSON + Markdown. Extracts rhythm metrics only.
- `run_critic_qa.py` — Generates a 12-frame labeled contact sheet, 3 zoomed crops (`crop_upper_hook.png`, `crop_face_center.png`, `crop_caption_zone.png`), freeze-frame detection, audio peak/silence checks, and `qa_report.json`.
- `photo_to_depth.py` — Lightweight CPU ONNX depth estimator using `Depth-Anything-V2-Small` (~95 MB auto-downloaded to `tools/models/`, no PyTorch/CUDA required). Outputs normalized grayscale depth PNGs at the source image's exact dimensions.
- `apply_depth_parallax_blender.py` — Loads any image + matching depth PNG onto a subdivided plane with a `DISPLACE` modifier and a `TRACK_TO` camera parallax move (Blender 5.x compatible).
- `openverse_audio_search.py` — Stdlib-only CLI querying the Openverse Audio API restricted strictly to commercial-safe open licenses (`license=cc0,pdm`), with optional `--download <index>` into `cache/openverse_audio/`.

## Requirements
- Python 3.10+
- `ffmpeg` and `ffprobe` on `PATH` (for `extract_reference_dna.py` and `run_critic_qa.py`)
- Blender 4.2+ / 5.x (for `blender_8layer/` and `apply_depth_parallax_blender.py`)

Install Python dependencies:
```bash
pip install -r requirements.txt
```

## Quick Start

### 1. Build the 8-Layer Blender Scene (or Rebuild One Layer)
```bash
blender --background --python blender_8layer/build_scene.py
blender --background --python blender_8layer/build_scene.py -- --only L5
```

### 2. Generate a Depth Map & Apply 2.5D Parallax in Blender
```bash
python tools/photo_to_depth.py --input scene.png --output scene_depth.png
blender --background --python tools/apply_depth_parallax_blender.py -- \
  --image scene.png \
  --depth scene_depth.png \
  --strength 0.65 \
  --subdivisions 6 \
  --save-blend parallax.blend
```

### 3. Extract Editing Rhythm DNA
```bash
python tools/extract_reference_dna.py --input reference.mp4 --out-dir ./dna_out
```

### 4. Run Pre-Master Visual & Audio QA
```bash
python tools/run_critic_qa.py --input draft.mp4 --out-dir ./qa_out
```

### 5. Search CC0 / Public-Domain Audio via Openverse
```bash
python tools/openverse_audio_search.py --query "grocery store ambience" --limit 5
python tools/openverse_audio_search.py --query "camera shutter" --limit 5 --download 1
```

## Running Tests
```bash
python -m unittest discover -s tests -v
```

## License
MIT License © 2026 Raghuveersinh Rajendrasinh Vaghela. See [LICENSE](LICENSE).
