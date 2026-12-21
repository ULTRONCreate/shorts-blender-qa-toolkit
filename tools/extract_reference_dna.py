#!/usr/bin/env python3
"""Extract editing rhythm, shot cadence (ASL), and audio silence/energy DNA from a reference video.
Strictly extracts STYLE & PACING mathematics - never copies topic, facts, or script.
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path


def run_cmd(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)


def probe_video(video_path: Path) -> dict:
    cmd = ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", "-show_streams", str(video_path)]
    res = run_cmd(cmd)
    if res.returncode != 0 or not res.stdout.strip():
        raise RuntimeError(f"ffprobe failed for {video_path}: {res.stderr.strip()}")
    data = json.loads(res.stdout)
    vstream = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), {})
    astream = next((s for s in data.get("streams", []) if s.get("codec_type") == "audio"), {})
    fps_raw = vstream.get("avg_frame_rate") or vstream.get("r_frame_rate") or "0/1"
    try:
        num, den = fps_raw.split("/")
        fps = round(float(num) / float(den), 3) if float(den) != 0 else 0.0
    except Exception:
        fps = 0.0
    duration = float(data.get("format", {}).get("duration") or vstream.get("duration") or 0.0)
    bitrate_kbps = round(float(data.get("format", {}).get("bit_rate") or 0) / 1000.0, 1)
    return {
        "width": int(vstream.get("width") or 0),
        "height": int(vstream.get("height") or 0),
        "fps": fps,
        "duration_sec": round(duration, 3),
        "bitrate_kbps": bitrate_kbps,
        "video_codec": vstream.get("codec_name", "unknown"),
        "audio_codec": astream.get("codec_name", "none"),
        "audio_sample_rate": int(astream.get("sample_rate") or 0),
    }


def detect_cuts(video_path: Path, scene_thresh: float, duration: float) -> dict:
    vf = f"scale=480:-2,select='gt(scene,{scene_thresh})',showinfo"
    cmd = ["ffmpeg", "-hide_banner", "-i", str(video_path), "-vf", vf, "-f", "null", "-"]
    res = run_cmd(cmd)
    times = [round(float(m), 3) for m in re.findall(r"pts_time:([0-9]+(?:\.[0-9]+)?)", res.stderr)]
    dedup = []
    for t in times:
        if not dedup or (t - dedup[-1]) >= 0.15:
            dedup.append(t)

    boundaries = [0.0] + [t for t in dedup if 0.0 < t < duration] + [round(duration, 3)]
    shot_lengths = [round(boundaries[i + 1] - boundaries[i], 3) for i in range(len(boundaries) - 1)]
    shot_lengths = [s for s in shot_lengths if s > 0.05]

    asl = round(sum(shot_lengths) / len(shot_lengths), 3) if shot_lengths else round(duration, 3)
    cuts_per_10s = round((len(dedup) / duration) * 10.0, 2) if duration > 0 else 0.0

    if asl < 1.8:
        pacing_tier = "hyper-fast (<1.8s ASL)"
    elif asl <= 2.8:
        pacing_tier = "viral-sweet-spot (1.8-2.8s ASL)"
    elif asl <= 4.5:
        pacing_tier = "moderate-narrative (2.8-4.5s ASL)"
    else:
        pacing_tier = "slow-continuous (>4.5s ASL)"

    return {
        "scene_threshold": scene_thresh,
        "cut_count": len(dedup),
        "cut_timestamps_sec": dedup,
        "shot_count": len(shot_lengths),
        "avg_shot_length_sec": asl,
        "fastest_shot_sec": min(shot_lengths) if shot_lengths else round(duration, 3),
        "longest_shot_sec": max(shot_lengths) if shot_lengths else round(duration, 3),
        "cuts_per_10s": cuts_per_10s,
        "pacing_tier": pacing_tier,
    }


def detect_audio_dna(video_path: Path, silence_db: float, min_silence: float) -> dict:
    af = f"silencedetect=noise={silence_db}dB:d={min_silence},volumedetect"
    cmd = ["ffmpeg", "-hide_banner", "-i", str(video_path), "-af", af, "-f", "null", "-"]
    res = run_cmd(cmd)
    stderr = res.stderr
    mean_m = re.search(r"mean_volume:\s*(-?[0-9.]+)\s*dB", stderr)
    max_m = re.search(r"max_volume:\s*(-?[0-9.]+)\s*dB", stderr)

    silences = []
    cur_start = None
    for line in stderr.splitlines():
        s_m = re.search(r"silence_start:\s*([0-9.]+)", line)
        e_m = re.search(r"silence_end:\s*([0-9.]+)\s*\|\s*silence_duration:\s*([0-9.]+)", line)
        if s_m:
            cur_start = round(float(s_m.group(1)), 3)
        if e_m:
            end_t = round(float(e_m.group(1)), 3)
            dur_t = round(float(e_m.group(2)), 3)
            start_t = cur_start if cur_start is not None else round(max(0.0, end_t - dur_t), 3)
            silences.append({"start_sec": start_t, "end_sec": end_t, "duration_sec": dur_t})
            cur_start = None

    return {
        "mean_volume_db": float(mean_m.group(1)) if mean_m else None,
        "max_volume_db": float(max_m.group(1)) if max_m else None,
        "silence_threshold_db": silence_db,
        "min_silence_sec": min_silence,
        "silence_drop_count": len(silences),
        "silence_drops": silences,
    }


def build_blueprint_md(stem: str, dna: dict) -> str:
    m, c, a = dna["metadata"], dna["cuts"], dna["audio"]
    lines = [
        f"# Reference Style & Pacing DNA: `{stem}`",
        "",
        "> **FIREWALL RULE:** Use ONLY the pacing, cut cadence, and audio pause timings below.",
        "> NEVER copy the reference video's topic, facts, characters, or script.",
        "",
        "## Video Specs",
        f"- Resolution: `{m['width']}x{m['height']}` @ `{m['fps']} fps`",
        f"- Duration: `{m['duration_sec']}s` (`{m['bitrate_kbps']} kbps`)",
        "",
        "## Visual Cut Cadence",
        f"- Detected Hard Cuts: `{c['cut_count']}` (`{c['cuts_per_10s']}` cuts per 10s)",
        f"- Average Shot Length (ASL): `{c['avg_shot_length_sec']}s` - **{c['pacing_tier']}**",
        f"- Fastest / Longest Shot: `{c['fastest_shot_sec']}s` / `{c['longest_shot_sec']}s`",
        "",
        "## Audio Energy & Pause Rhythm",
        f"- Mean / Max Volume: `{a['mean_volume_db']} dB` / `{a['max_volume_db']} dB`",
        f"- Strategic Silence Drops (`>={a['min_silence_sec']}s`): `{a['silence_drop_count']}`",
        "",
        "## Production Application",
        f"- Target visual shift interval for next episode: `{min(max(c['avg_shot_length_sec'], 1.6), 2.6):.2f}s`",
        "- Keep MotionMaxxing Gate G2 active (zero unintentional static frames >0.12s).",
        "- Place a `0.35s` hard BGM silence drop before the main emotional twist / deadpan button.",
        "",
    ]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Extract Rhythm & Pacing DNA from a reference Short.")
    parser.add_argument("--input", required=True, help="Path to reference MP4/MOV video")
    parser.add_argument("--out-dir", default="", help="Output directory (defaults to input folder)")
    parser.add_argument("--scene-thresh", type=float, default=0.28, help="FFmpeg scene threshold (default 0.28)")
    parser.add_argument("--silence-db", type=float, default=-35.0, help="Silence threshold in dB (default -35)")
    parser.add_argument("--min-silence", type=float, default=0.25, help="Min silence duration in sec (default 0.25)")
    args = parser.parse_args()

    video_path = Path(args.input).resolve()
    if not video_path.exists():
        print(f"ERROR: Input video not found: {video_path}", file=sys.stderr)
        sys.exit(1)

    out_dir = Path(args.out_dir).resolve() if args.out_dir else video_path.parent
    out_dir.mkdir(parents=True, exist_ok=True)

    meta = probe_video(video_path)
    cuts = detect_cuts(video_path, args.scene_thresh, meta["duration_sec"])
    audio = detect_audio_dna(video_path, args.silence_db, args.min_silence)

    dna = {
        "source_file": video_path.name,
        "firewall_note": "STYLE_AND_RHYTHM_ONLY_DO_NOT_COPY_TOPIC_OR_SCRIPT",
        "metadata": meta,
        "cuts": cuts,
        "audio": audio,
    }

    json_path = out_dir / f"{video_path.stem}_dna.json"
    md_path = out_dir / f"{video_path.stem}_blueprint.md"
    json_path.write_text(json.dumps(dna, indent=2), encoding="utf-8")
    md_path.write_text(build_blueprint_md(video_path.stem, dna), encoding="utf-8")

    print(
        f"[DNA OK] {video_path.name} | {meta['width']}x{meta['height']} {meta['fps']}fps {meta['duration_sec']}s | "
        f"cuts={cuts['cut_count']} ASL={cuts['avg_shot_length_sec']}s ({cuts['pacing_tier']}) | "
        f"silences={audio['silence_drop_count']} mean={audio['mean_volume_db']}dB max={audio['max_volume_db']}dB"
    )


if __name__ == "__main__":
    main()
