"""Openverse Public-Domain Audio Helper (CC0 / PDM only).

Lightweight stdlib-only CLI for searching https://api.openverse.org/v1/audio/
filtered strictly to commercial-safe public-domain licenses (license=cc0,pdm).

Usage:
  python 02_tools/openverse_audio_search.py --query "grocery store ambience" --limit 3
  python 02_tools/openverse_audio_search.py --query "camera shutter" --limit 5 --download 1
"""
import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

API_URL = "https://api.openverse.org/v1/audio/"
ALLOWED_LICENSES = "cc0,pdm"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
STUDIO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, ".."))
CACHE_DIR = os.path.join(STUDIO_ROOT, "cache", "openverse_audio")
USER_AGENT = "shorts-blender-qa-toolkit/1.0 (openverse audio search)"


def format_duration_ms(ms):
    if ms is None:
        return "unknown"
    try:
        secs = float(ms) / 1000.0
    except (TypeError, ValueError):
        return "unknown"
    if secs >= 60.0:
        mins = int(secs // 60)
        rem = secs - mins * 60
        return f"{mins}m{rem:04.1f}s ({secs:.2f}s)"
    return f"{secs:.2f}s"


def sanitize_filename(name):
    cleaned = re.sub(r"[^a-zA-Z0-9._-]+", "_", (name or "audio").strip())
    cleaned = cleaned.strip("._-")
    return cleaned[:80] or "audio"


def infer_extension(item, audio_url):
    filetype = (item.get("filetype") or "").strip().lower().lstrip(".")
    if filetype in {"wav", "mp3", "ogg", "flac", "m4a", "aac", "opus"}:
        return "." + filetype
    path = urllib.parse.urlparse(audio_url or "").path
    ext = os.path.splitext(path)[1].lower()
    if ext in {".wav", ".mp3", ".ogg", ".flac", ".m4a", ".aac", ".opus"}:
        return ext
    return ".mp3"


def search_openverse(query, limit=5, page=1, timeout=20):
    params = urllib.parse.urlencode(
        {
            "q": query,
            "license": ALLOWED_LICENSES,
            "page_size": max(1, min(20, int(limit))),
            "page": max(1, int(page)),
        }
    )
    url = f"{API_URL}?{params}"
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8", errors="replace")
    data = json.loads(raw)
    return data.get("results", []) or [], data.get("result_count", 0)


def download_result(item, out_dir=CACHE_DIR, timeout=60):
    audio_url = item.get("url")
    if not audio_url:
        raise RuntimeError("Selected Openverse result has no downloadable 'url'.")
    os.makedirs(out_dir, exist_ok=True)
    title_part = sanitize_filename(item.get("title") or item.get("id") or "openverse_audio")
    id_part = sanitize_filename(str(item.get("id") or ""))[:12]
    ext = infer_extension(item, audio_url)
    filename = f"{title_part}_{id_part}{ext}" if id_part else f"{title_part}{ext}"
    dest_path = os.path.join(out_dir, filename)

    req = urllib.request.Request(
        audio_url,
        headers={"User-Agent": USER_AGENT},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        content = resp.read()
    if not content:
        raise RuntimeError(f"Downloaded empty response from {audio_url}")
    with open(dest_path, "wb") as fh:
        fh.write(content)
    return dest_path, len(content)


def print_results(results):
    if not results:
        print("No CC0/PDM audio matches found.")
        return
    for idx, item in enumerate(results, start=1):
        title = item.get("title") or "(untitled)"
        dur = format_duration_ms(item.get("duration"))
        lic = (item.get("license") or "").upper()
        lic_ver = item.get("license_version") or ""
        lic_str = f"{lic} {lic_ver}".strip() or "UNKNOWN"
        url = item.get("url") or ""
        source = item.get("source") or ""
        print(f"[{idx}] {title}")
        print(f"    Duration: {dur} | License: {lic_str}" + (f" | Source: {source}" if source else ""))
        print(f"    URL: {url}")


def main():
    parser = argparse.ArgumentParser(
        description="Search Openverse audio (strictly license=cc0,pdm) and optionally download into cache/openverse_audio/."
    )
    parser.add_argument("--query", "-q", required=True, help="Search query string")
    parser.add_argument("--limit", "-l", type=int, default=5, help="Max results to display (1-20, default: 5)")
    parser.add_argument("--page", type=int, default=1, help="Result page number (default: 1)")
    parser.add_argument(
        "--download",
        type=int,
        default=None,
        help="1-based index of the displayed result to download into cache/openverse_audio/",
    )
    parser.add_argument(
        "--out-dir",
        default=CACHE_DIR,
        help=f"Optional override download directory (default: {CACHE_DIR})",
    )
    parser.add_argument("--json", action="store_true", help="Print raw matching metadata as JSON")
    args = parser.parse_args()

    try:
        results, total = search_openverse(args.query, limit=args.limit, page=args.page)
    except urllib.error.HTTPError as exc:
        print(f"[ERROR] Openverse API HTTP {exc.code}: {exc.reason}", file=sys.stderr)
        return 1
    except urllib.error.URLError as exc:
        print(f"[ERROR] Openverse API connection error: {exc.reason}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"[ERROR] Openverse search failed: {exc}", file=sys.stderr)
        return 1

    if args.json:
        summary = [
            {
                "index": i,
                "id": it.get("id"),
                "title": it.get("title"),
                "duration_ms": it.get("duration"),
                "license": it.get("license"),
                "license_version": it.get("license_version"),
                "source": it.get("source"),
                "url": it.get("url"),
                "foreign_landing_url": it.get("foreign_landing_url"),
            }
            for i, it in enumerate(results, start=1)
        ]
        print(json.dumps({"query": args.query, "license_filter": ALLOWED_LICENSES, "total_count": total, "results": summary}, indent=2))
    else:
        print(f"Openverse Audio Search (license={ALLOWED_LICENSES}): '{args.query}' | showing {len(results)} of {total}")
        print_results(results)

    if args.download is not None:
        idx = int(args.download)
        if idx < 1 or idx > len(results):
            print(f"[ERROR] --download index {idx} out of range (1..{len(results)}).", file=sys.stderr)
            return 1
        try:
            dest, nbytes = download_result(results[idx - 1], out_dir=args.out_dir)
            print(f"[DOWNLOADED] {dest} ({nbytes} bytes)")
        except Exception as exc:
            print(f"[ERROR] Download failed: {exc}", file=sys.stderr)
            return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
