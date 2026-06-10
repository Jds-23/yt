"""Shared core: dependency checks, channel/page fetching, and the single
canonical yt-dlp download/split invocation used by every subcommand.

If the download/split behaviour ever needs to change, change it here — this is
the one place it lives.
"""

import json
import shutil
import subprocess
import sys

# Unit separator — won't appear in titles, used to split yt-dlp --print output.
SEP = "\x1f"

# Lazily-fetched pages of a channel's videos, keyed by zero-based page index.
PAGE_CACHE: dict[int, list[dict]] = {}


def die(msg: str) -> None:
    print(f"Error: {msg}", file=sys.stderr)
    sys.exit(1)


def check_deps() -> None:
    for binary in ("yt-dlp", "ffmpeg"):
        if shutil.which(binary) is None:
            die(f"'{binary}' not found in PATH. Install it first.")


# --- the canonical download/split invocation ---------------------------------

def build_download_cmd(url: str, outdir: str, quality: int) -> list[str]:
    """Build the yt-dlp argument list that downloads a video and splits it by
    chapters. Output layout:
        OUTDIR/<title>/<title>.mp4                      (full video)
        OUTDIR/<title>/chapters/NN - <chapter>.mp4      (per chapter)
    """
    return [
        "yt-dlp",
        "--split-chapters",
        "-f", f"bv*[height<={quality}][ext=mp4]+ba[ext=m4a]/b[height<={quality}][ext=mp4]/b",
        "--merge-output-format", "mp4",
        "--windows-filenames",
        "--no-overwrites",
        "-P", outdir,
        "-o", "%(title)s/%(title)s.%(ext)s",
        "-o", "chapter:%(title)s/chapters/%(section_number)02d - %(section_title)s.%(ext)s",
        url,
    ]


def download_split(url: str, title: str, outdir: str, quality: int) -> bool:
    """Download and chapter-split a single video. Returns True on success."""
    print(f"\n--> Downloading & splitting: {title}")
    result = subprocess.run(build_download_cmd(url, outdir, quality))
    if result.returncode == 0:
        print(f"--> Done: {title}")
        return True
    print(f"--> Failed (exit {result.returncode}): {title}", file=sys.stderr)
    return False


def count_chapters(url: str) -> int:
    """Number of chapters the video declares (0 if none / on error)."""
    proc = subprocess.run(
        ["yt-dlp", "-J", "--no-warnings", url],
        capture_output=True, text=True,
    )
    if proc.returncode != 0 or not proc.stdout.strip():
        return 0
    try:
        data = json.loads(proc.stdout)
    except json.JSONDecodeError:
        return 0
    return len(data.get("chapters") or [])


def video_title(url: str) -> str:
    """The on-disk title yt-dlp will use (matches --windows-filenames layout)."""
    proc = subprocess.run(
        ["yt-dlp", "--print", "%(title)s", "--no-warnings", "--windows-filenames", url],
        capture_output=True, text=True,
    )
    return proc.stdout.strip().splitlines()[0] if proc.stdout.strip() else ""


# --- channel browsing --------------------------------------------------------

def channel_videos_url(channel: str) -> str:
    """Turn a handle/name/URL into the channel's /videos URL."""
    channel = channel.strip()
    if channel.startswith("http://") or channel.startswith("https://"):
        base = channel.rstrip("/")
        return base if base.endswith("/videos") else base + "/videos"
    handle = channel if channel.startswith("@") else f"@{channel}"
    return f"https://www.youtube.com/{handle}/videos"


def fetch_page(url: str, page: int, page_size: int) -> list[dict]:
    """Lazily fetch one page of videos using yt-dlp's flat playlist mode."""
    if page in PAGE_CACHE:
        return PAGE_CACHE[page]

    start = page * page_size + 1
    end = start + page_size - 1
    fmt = SEP.join(["%(id)s", "%(title)s", "%(duration_string|–)s", "%(view_count|–)s"])

    proc = subprocess.run(
        [
            "yt-dlp",
            "--flat-playlist",
            "--no-warnings",
            "--playlist-items", f"{start}-{end}",
            "--print", fmt,
            url,
        ],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0 and not proc.stdout.strip():
        last = proc.stderr.strip().splitlines()[-1] if proc.stderr.strip() else "unknown error"
        die(
            "couldn't fetch channel videos. Check the channel name/handle.\n"
            f"yt-dlp said: {last}"
        )

    videos = []
    for line in proc.stdout.strip().splitlines():
        parts = line.split(SEP)
        if len(parts) != 4:
            continue
        vid, title, duration, views = parts
        videos.append({
            "id": vid,
            "title": title,
            "duration": duration,
            "views": views,
            "url": f"https://www.youtube.com/watch?v={vid}",
        })

    PAGE_CACHE[page] = videos
    return videos


def human_views(raw: str) -> str:
    try:
        n = int(raw)
    except ValueError:
        return raw
    for limit, suffix in ((1_000_000_000, "B"), (1_000_000, "M"), (1_000, "K")):
        if n >= limit:
            return f"{n / limit:.1f}{suffix}".replace(".0", "")
    return str(n)
