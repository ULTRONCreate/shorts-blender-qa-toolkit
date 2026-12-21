#!/usr/bin/env python3
"""Generate 12-frame contact sheet, 3 zoomed inspection crops, dead-frame & audio report for Critic AI 9+ Gate."""

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def run_cmd(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)


def probe_video(video_path: Path) -> dict:
    cmd = ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", "-show_streams", str(video_path)]
    res = run_cmd(cmd)
    if res.returncode != 0 or not res.stdout.strip():
        raise RuntimeError(f"ffprobe failed: {res.stderr.strip()}")
    data = json.loads(res.stdout)
    vs = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), {})
    fps_raw = vs.get("avg_frame_rate") or "0/1"
    try:
        n, d = fps_raw.split("/")
        fps = round(float(n) / float(d), 3) if float(d) != 0 else 0.0
    except Exception:
        fps = 0.0
    return {
        "width": int(vs.get("width") or 0),
        "height": int(vs.get("height") or 0),
        "fps": fps,
        "duration_sec": round(float(data.get("format", {}).get("duration") or vs.get("duration") or 0.0), 3),
    }


def extract_frames_and_crops(video_path: Path, duration: float, out_dir: Path) -> dict:
    count = 12
    step = duration / (count + 1) if duration > 0 else 1.0
    timestamps = [round(step * (i + 1), 2) for i in range(count)]

    tile_w, tile_h = 360, 640
    cols, rows = 4, 3
    sheet = Image.new("RGB", (tile_w * cols, tile_h * rows), (18, 18, 22))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.load_default(size=22)
    except TypeError:
        font = ImageFont.load_default()

    crop_paths = {}
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        for idx, ts in enumerate(timestamps):
            frame_file = tmp_path / f"frame_{idx:02d}.png"
            cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-ss", f"{ts:.3f}", "-i", str(video_path), "-frames:v", "1", "-y", str(frame_file)]
            run_cmd(cmd)
            if not frame_file.exists():
                continue

            with Image.open(frame_file) as im:
                im_rgb = im.convert("RGB")
                w, h = im_rgb.size
                if idx == 0:
                    p = out_dir / "crop_upper_hook.png"
                    im_rgb.crop((0, 0, w, int(h * 0.36))).save(p)
                    crop_paths["crop_upper_hook"] = str(p)
                if idx == 5:
                    p = out_dir / "crop_face_center.png"
                    im_rgb.crop((int(w * 0.15), int(h * 0.18), int(w * 0.85), int(h * 0.62))).save(p)
                    crop_paths["crop_face_center"] = str(p)
                if idx == 8:
                    p = out_dir / "crop_caption_zone.png"
                    im_rgb.crop((0, int(h * 0.58), w, h)).save(p)
                    crop_paths["crop_caption_zone"] = str(p)

                tile = im_rgb.resize((tile_w, tile_h), Image.Resampling.LANCZOS)
                r, c = divmod(idx, cols)
                x0, y0 = c * tile_w, r * tile_h
                sheet.paste(tile, (x0, y0))
                draw.rectangle([x0 + 8, y0 + 8, x0 + 145, y0 + 40], fill=(0, 0, 0))
                draw.text((x0 + 14, y0 + 12), f"#{idx+1:02d} {ts:05.2f}s", fill=(255, 235, 80), font=font)

    sheet_path = out_dir / "contact_sheet.png"
    sheet.save(sheet_path)
    return {"contact_sheet": str(sheet_path), "crops": crop_paths, "timestamps_sec": timestamps}


def check_freeze_and_audio(video_path: Path, freeze_dur: float) -> dict:
    f_cmd = ["ffmpeg", "-hide_banner", "-i", str(video_path), "-vf", f"scale=360:-2,freezedetect=n=0.003:d={freeze_dur}", "-f", "null", "-"]
    f_res = run_cmd(f_cmd)
    freezes = []
    cur_start = None
    for line in f_res.stderr.splitlines():
        s_m = re.search(r"freeze_start:\s*([0-9.]+)", line)
        e_m = re.search(r"freeze_end:\s*([0-9.]+)", line)
        d_m = re.search(r"freeze_duration:\s*([0-9.]+)", line)
        if s_m:
            cur_start = round(float(s_m.group(1)), 3)
        if d_m:
            dur = round(float(d_m.group(1)), 3)
            end_t = round(float(e_m.group(1)), 3) if e_m else round((cur_start or 0.0) + dur, 3)
            freezes.append({"start_sec": cur_start, "end_sec": end_t, "duration_sec": dur})
            cur_start = None

    a_cmd = ["ffmpeg", "-hide_banner", "-i", str(video_path), "-af", "silencedetect=noise=-35dB:d=0.25,volumedetect", "-f", "null", "-"]
    a_res = run_cmd(a_cmd)
    mean_m = re.search(r"mean_volume:\s*(-?[0-9.]+)\s*dB", a_res.stderr)
    max_m = re.search(r"max_volume:\s*(-?[0-9.]+)\s*dB", a_res.stderr)
    sil_count = len(re.findall(r"silence_end:", a_res.stderr))

    mean_db = float(mean_m.group(1)) if mean_m else None
    max_db = float(max_m.group(1)) if max_m else None

    warnings = []
    if len(freezes) > 0:
        warnings.append(f"STATIC_HOLD: {len(freezes)} frozen segment(s) >={freeze_dur}s detected")
    if max_db is not None and max_db > -1.0:
        warnings.append(f"AUDIO_HOT_PEAK: max_volume={max_db} dB (target <= -1.5 dBTP)")
    if sil_count == 0:
        warnings.append("NO_SILENCE_DROP: zero >=0.25s audio silence drops detected")

    return {
        "freeze_threshold_sec": freeze_dur,
        "freeze_count": len(freezes),
        "freezes": freezes,
        "audio_mean_db": mean_db,
        "audio_max_db": max_db,
        "audio_silence_drops": sil_count,
        "automated_warnings": warnings,
    }


def main():
    parser = argparse.ArgumentParser(description="Run Critic AI 9+ pre-master visual & audio QA.")
    parser.add_argument("--input", required=True, help="Path to rendered draft/master MP4")
    parser.add_argument("--out-dir", required=True, help="Directory to save contact sheet, crops, and qa_report.json")
    parser.add_argument("--freeze-dur", type=float, default=0.15, help="Min static hold duration to flag (default 0.15s)")
    args = parser.parse_args()

    video_path = Path(args.input).resolve()
    if not video_path.exists():
        print(f"ERROR: Video not found: {video_path}", file=sys.stderr)
        sys.exit(1)

    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    meta = probe_video(video_path)
    visuals = extract_frames_and_crops(video_path, meta["duration_sec"], out_dir)
    checks = check_freeze_and_audio(video_path, args.freeze_dur)

    report = {
        "input_video": str(video_path),
        "metadata": meta,
        "artifacts": visuals,
        "checks": checks,
        "gate_rule": "ALL_5_PILLARS_MUST_SCORE_9_PLUS_BEFORE_FINAL_4K60_MASTER",
    }
    report_path = out_dir / "qa_report.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(
        f"[QA OK] {video_path.name} | {meta['width']}x{meta['height']} {meta['fps']}fps | "
        f"freezes={checks['freeze_count']} | max_db={checks['audio_max_db']} | "
        f"warnings={len(checks['automated_warnings'])}"
    )


if __name__ == "__main__":
    main()
