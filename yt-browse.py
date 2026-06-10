#!/usr/bin/env python3
"""
yt-browse.py — Browse a YouTube channel's videos in a paginated terminal view,
and download selected videos split by chapters.

Usage:
    ./yt-browse.py CHANNEL [options]

    CHANNEL can be:
      - a handle:        @TJDeVries  (or just "TJDeVries")
      - a channel URL:   https://www.youtube.com/@TJDeVries

Options:
    -n, --page-size N   Videos per page (default: 10)
    -o, --out DIR       Download output directory (default: ./downloads)
    -q, --quality H     Max video height for downloads (default: 1080)

In the browser:
    n / p        next / previous page
    <number>     download that video (split by chapters), e.g. "3"
    1,4,7        download multiple
    o <number>   open video URL (just prints it)
    q            quit

Requirements: yt-dlp, ffmpeg
"""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

PAGE_CACHE: dict[int, list[dict]] = {}


def die(msg: str) -> None:
    print(f"Error: {msg}", file=sys.stderr)
    sys.exit(1)


def check_deps() -> None:
    for binary in ("yt-dlp", "ffmpeg"):
        if shutil.which(binary) is None:
            die(f"'{binary}' not found in PATH. Install it first.")


def channel_videos_url(channel: str) -> str:
    """Turn a handle/name/URL into the channel's /videos URL."""
    channel = channel.strip()
    if channel.startswith("http://") or channel.startswith("https://"):
        return channel.rstrip("/") if channel.rstrip("/").endswith("/videos") \
            else channel.rstrip("/") + "/videos"
    handle = channel if channel.startswith("@") else f"@{channel}"
    return f"https://www.youtube.com/{handle}/videos"


def fetch_page(url: str, page: int, page_size: int) -> list[dict]:
    """Lazily fetch one page of videos using yt-dlp's flat playlist mode."""
    if page in PAGE_CACHE:
        return PAGE_CACHE[page]

    start = page * page_size + 1
    end = start + page_size - 1
    sep = "\x1f"  # unit separator — won't appear in titles
    fmt = sep.join(["%(id)s", "%(title)s", "%(duration_string|–)s", "%(view_count|–)s"])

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
        die(
            "couldn't fetch channel videos. Check the channel name/handle.\n"
            f"yt-dlp said: {proc.stderr.strip().splitlines()[-1] if proc.stderr.strip() else 'unknown error'}"
        )

    videos = []
    for line in proc.stdout.strip().splitlines():
        parts = line.split(sep)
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


def render_page(channel: str, page: int, videos: list[dict], page_size: int) -> None:
    width = shutil.get_terminal_size((100, 24)).columns
    title_w = max(30, width - 32)

    print("\n" + "=" * width)
    print(f"  {channel}  —  page {page + 1}  (videos {page * page_size + 1}–{page * page_size + len(videos)})")
    print("=" * width)
    print(f"  {'#':>3}  {'Title':<{title_w}}  {'Length':>8}  {'Views':>7}")
    print("-" * width)
    for i, v in enumerate(videos, start=1):
        title = v["title"]
        if len(title) > title_w:
            title = title[: title_w - 1] + "…"
        print(f"  {i:>3}  {title:<{title_w}}  {v['duration']:>8}  {human_views(v['views']):>7}")
    print("-" * width)
    print("  [n]ext  [p]rev  [number] download  [o N] show URL  [q]uit")


def download_split(video: dict, outdir: str, quality: int) -> None:
    """Download a video and split it by chapters (same logic as yt-chapters.sh)."""
    print(f"\n--> Downloading & splitting: {video['title']}")
    cmd = [
        "yt-dlp",
        "--split-chapters",
        "-f", f"bv*[height<={quality}][ext=mp4]+ba[ext=m4a]/b[height<={quality}][ext=mp4]/b",
        "--merge-output-format", "mp4",
        "--windows-filenames",
        "--no-overwrites",
        "-P", outdir,
        "-o", "%(title)s/%(title)s.%(ext)s",
        "-o", "chapter:%(title)s/chapters/%(section_number)02d - %(section_title)s.%(ext)s",
        video["url"],
    ]
    result = subprocess.run(cmd)
    if result.returncode == 0:
        print(f"--> Done: {video['title']}")
    else:
        print(f"--> Failed (exit {result.returncode}): {video['title']}", file=sys.stderr)


def parse_selection(token: str, count: int) -> list[int]:
    """Parse '3' or '1,4,7' into zero-based indices, ignoring invalid entries."""
    indices = []
    for part in token.split(","):
        part = part.strip()
        if part.isdigit():
            i = int(part)
            if 1 <= i <= count:
                indices.append(i - 1)
            else:
                print(f"  (ignoring {i}: not on this page)")
    return indices


def main() -> None:
    parser = argparse.ArgumentParser(description="Browse a YouTube channel and download chapter-split videos.")
    parser.add_argument("channel", help="Channel handle, name, or URL")
    parser.add_argument("-n", "--page-size", type=int, default=10)
    parser.add_argument("-o", "--out", default="./downloads")
    parser.add_argument("-q", "--quality", type=int, default=1080)
    args = parser.parse_args()

    check_deps()
    Path(args.out).mkdir(parents=True, exist_ok=True)

    url = channel_videos_url(args.channel)
    page = 0

    print(f"Fetching videos from {url} ...")
    videos = fetch_page(url, page, args.page_size)
    if not videos:
        die("no videos found for that channel.")

    while True:
        render_page(args.channel, page, videos, args.page_size)
        try:
            choice = input("\n> ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if choice == "q":
            break

        elif choice == "n":
            nxt = fetch_page(url, page + 1, args.page_size)
            if nxt:
                page += 1
                videos = nxt
            else:
                print("  (no more videos)")

        elif choice == "p":
            if page > 0:
                page -= 1
                videos = fetch_page(url, page, args.page_size)
            else:
                print("  (already on the first page)")

        elif choice.startswith("o "):
            idx = parse_selection(choice[2:], len(videos))
            for i in idx:
                print(f"  {videos[i]['url']}")

        elif choice and (choice[0].isdigit()):
            for i in parse_selection(choice, len(videos)):
                download_split(videos[i], args.out, args.quality)

        elif choice == "":
            continue
        else:
            print("  Unknown command.")

    print("Bye.")


if __name__ == "__main__":
    main()
