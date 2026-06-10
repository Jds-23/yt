#!/usr/bin/env bash
#
# yt-chapters.sh — Download YouTube videos and split them into per-chapter mp4 files.
#
# Usage:
#   ./yt-chapters.sh [options] URL [URL...]
#
# Options:
#   -o DIR     Output directory (default: ./downloads)
#   -q HEIGHT  Max video height, e.g. 1080, 720 (default: 1080)
#   -d         Delete the full-length video after splitting (default: keep it)
#   -h         Show help
#
# Requirements: yt-dlp, ffmpeg
#   brew install yt-dlp ffmpeg        (macOS)
#   pipx install yt-dlp / apt install ffmpeg  (Linux)

set -euo pipefail

OUTDIR="./downloads"
QUALITY=1080
DELETE_ORIGINAL=false

usage() { sed -n '2,16p' "$0" | sed 's/^# \{0,1\}//'; exit 0; }

while getopts ":o:q:dh" opt; do
  case "$opt" in
    o) OUTDIR="$OPTARG" ;;
    q) QUALITY="$OPTARG" ;;
    d) DELETE_ORIGINAL=true ;;
    h) usage ;;
    \?) echo "Unknown option: -$OPTARG" >&2; exit 1 ;;
    :)  echo "Option -$OPTARG requires an argument" >&2; exit 1 ;;
  esac
done
shift $((OPTIND - 1))

if [[ $# -eq 0 ]]; then
  echo "Error: no URLs given. Run with -h for usage." >&2
  exit 1
fi

# --- dependency checks -------------------------------------------------------
for bin in yt-dlp ffmpeg; do
  if ! command -v "$bin" >/dev/null 2>&1; then
    echo "Error: '$bin' not found in PATH. Install it first." >&2
    exit 1
  fi
done

mkdir -p "$OUTDIR"

# --- per-URL processing ------------------------------------------------------
for url in "$@"; do
  echo "==> Inspecting: $url"

  # Count chapters up front so we can warn when there are none.
  chapter_count=$(yt-dlp -J --no-warnings "$url" 2>/dev/null \
    | python3 -c 'import sys, json; d = json.load(sys.stdin); print(len(d.get("chapters") or []))' \
    || echo 0)

  if [[ "$chapter_count" -eq 0 ]]; then
    echo "    No chapters found — downloading the full video only."
  else
    echo "    Found $chapter_count chapters — will split after download."
  fi

  # Full video goes to:    OUTDIR/<title>/<title>.mp4
  # Chapter files go to:   OUTDIR/<title>/chapters/NN - <chapter title>.mp4
  yt-dlp \
    --split-chapters \
    -f "bv*[height<=${QUALITY}][ext=mp4]+ba[ext=m4a]/b[height<=${QUALITY}][ext=mp4]/b" \
    --merge-output-format mp4 \
    --windows-filenames \
    -P "$OUTDIR" \
    -o "%(title)s/%(title)s.%(ext)s" \
    -o "chapter:%(title)s/chapters/%(section_number)02d - %(section_title)s.%(ext)s" \
    --no-overwrites \
    "$url"

  # Optionally delete the full-length file, keeping only chapter splits.
  if $DELETE_ORIGINAL && [[ "$chapter_count" -gt 0 ]]; then
    title=$(yt-dlp --print "%(title)s" --no-warnings --windows-filenames "$url" 2>/dev/null | head -n1)
    full_file=$(find "$OUTDIR/$title" -maxdepth 1 -type f -name "*.mp4" 2>/dev/null | head -n1)
    if [[ -n "${full_file:-}" && -d "$OUTDIR/$title/chapters" ]]; then
      echo "    Deleting full-length file: $full_file"
      rm -f -- "$full_file"
    fi
  fi

  echo "==> Done: $url"
  echo
done

echo "All downloads finished. Output in: $OUTDIR"
