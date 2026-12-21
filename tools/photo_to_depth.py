"""Photo-to-3D Depth Engine (Depth-Anything-V2-Small ONNX).

Lightweight CPU ONNX inference (no PyTorch/CUDA required).
Auto-downloads depth-anything-v2-small (~95 MB) into 02_tools/models/ on first run.

Usage:
  python 02_tools/photo_to_depth.py --input path/to/image.png --output path/to/image_depth.png
  python 02_tools/photo_to_depth.py --input path/to/image.png --output path/to/depth.png --invert
"""
import argparse
import os
import sys
import urllib.request

import numpy as np
from PIL import Image

MODEL_URL = (
    "https://huggingface.co/onnx-community/depth-anything-v2-small/"
    "resolve/main/onnx/model.onnx"
)
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_MODEL_PATH = os.path.join(SCRIPT_DIR, "models", "depth_anything_v2_small.onnx")
INPUT_SIZE = 518  # 37 * 14 (multiple of patch size 14)

IMAGENET_MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
IMAGENET_STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)


def ensure_model(model_path=DEFAULT_MODEL_PATH, url=MODEL_URL):
    if os.path.isfile(model_path) and os.path.getsize(model_path) > 10_000_000:
        return model_path
    os.makedirs(os.path.dirname(model_path), exist_ok=True)
    tmp_path = model_path + ".downloading"
    print(f"[DEPTH] Downloading Depth-Anything-V2-Small ONNX -> {model_path}", flush=True)
    req = urllib.request.Request(url, headers={"User-Agent": "shorts-blender-qa-toolkit/1.0"})
    with urllib.request.urlopen(req, timeout=180) as resp:
        total = int(resp.headers.get("Content-Length") or 0)
        done = 0
        with open(tmp_path, "wb") as fh:
            while True:
                chunk = resp.read(1024 * 1024)
                if not chunk:
                    break
                fh.write(chunk)
                done += len(chunk)
    if done < 10_000_000:
        if os.path.isfile(tmp_path):
            os.remove(tmp_path)
        raise RuntimeError(f"Downloaded ONNX model looks too small ({done} bytes).")
    os.replace(tmp_path, model_path)
    if total:
        print(f"[DEPTH] Model cached ({done:,} / {total:,} bytes).", flush=True)
    else:
        print(f"[DEPTH] Model cached ({done:,} bytes).", flush=True)
    return model_path


def preprocess(pil_img, size=INPUT_SIZE):
    rgb = pil_img.convert("RGB").resize((size, size), Image.BICUBIC)
    arr = np.asarray(rgb, dtype=np.float32) / 255.0
    arr = (arr - IMAGENET_MEAN) / IMAGENET_STD
    chw = np.transpose(arr, (2, 0, 1))
    return np.expand_dims(chw, axis=0).astype(np.float32)


def run_depth(input_path, output_path, model_path=DEFAULT_MODEL_PATH, invert=False):
    import onnxruntime as ort

    if not os.path.isfile(input_path):
        raise FileNotFoundError(f"Input image not found: {input_path}")

    ensure_model(model_path)
    src_img = Image.open(input_path)
    orig_w, orig_h = src_img.size

    inp_tensor = preprocess(src_img, INPUT_SIZE)

    providers = ["CPUExecutionProvider"]
    sess_opts = ort.SessionOptions()
    sess_opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
    session = ort.InferenceSession(model_path, sess_options=sess_opts, providers=providers)
    input_name = session.get_inputs()[0].name
    outputs = session.run(None, {input_name: inp_tensor})
    depth = np.squeeze(outputs[0]).astype(np.float32)

    if depth.ndim != 2:
        raise RuntimeError(f"Unexpected depth output shape: {depth.shape}")

    d_min = float(np.min(depth))
    d_max = float(np.max(depth))
    if d_max - d_min < 1e-6:
        norm = np.zeros_like(depth, dtype=np.float32)
    else:
        norm = (depth - d_min) / (d_max - d_min)

    if invert:
        norm = 1.0 - norm

    depth_u8 = np.clip(np.round(norm * 255.0), 0, 255).astype(np.uint8)
    depth_img = Image.fromarray(depth_u8, mode="L").resize((orig_w, orig_h), Image.BICUBIC)

    out_dir = os.path.dirname(os.path.abspath(output_path))
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    depth_img.save(output_path, format="PNG")

    final_arr = np.asarray(depth_img, dtype=np.uint8)
    return {
        "input": input_path,
        "output": output_path,
        "width": orig_w,
        "height": orig_h,
        "raw_min": d_min,
        "raw_max": d_max,
        "px_min": int(final_arr.min()),
        "px_max": int(final_arr.max()),
        "invert": bool(invert),
    }


def main():
    parser = argparse.ArgumentParser(
        description="Generate a normalized grayscale depth PNG using Depth-Anything-V2-Small ONNX."
    )
    parser.add_argument("--input", "-i", required=True, help="Source image path")
    parser.add_argument("--output", "-o", required=True, help="Output grayscale depth PNG path")
    parser.add_argument(
        "--invert",
        action="store_true",
        help="Invert depth map polarity (near=black, far=white)",
    )
    parser.add_argument(
        "--model",
        default=DEFAULT_MODEL_PATH,
        help=f"Optional ONNX model path (default: {DEFAULT_MODEL_PATH})",
    )
    args = parser.parse_args()

    try:
        info = run_depth(args.input, args.output, model_path=args.model, invert=args.invert)
    except Exception as exc:
        print(f"[DEPTH ERROR] {exc}", file=sys.stderr)
        return 1

    print(
        f"[DEPTH OK] {info['output']} | {info['width']}x{info['height']} | "
        f"px={info['px_min']}..{info['px_max']} | raw={info['raw_min']:.4f}..{info['raw_max']:.4f} | "
        f"invert={info['invert']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
