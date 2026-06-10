# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

A single CLI (`yt`) for downloading YouTube videos split into per-chapter mp4 files via `yt-dlp` + `ffmpeg`. No build system, no dependencies beyond those two external binaries, no tests. The CLI is a Python package with one subcommand per file, designed for adding more commands over time.

## Running

Launch via the shim (`./yt-cli`) or `python3 -m yt`:

```bash
# Download specific URLs, split by chapter
./yt-cli download [-o DIR] [-q HEIGHT] [-d] URL [URL...]
#   -d deletes the full-length file after splitting (only if chapters existed)

# Browse a channel interactively, then download selections
./yt-cli browse CHANNEL [-n PAGE_SIZE] [-o DIR] [-q QUALITY]
#   CHANNEL = @handle, bare name, or full channel URL
```

Requires `yt-dlp` and `ffmpeg` on PATH (`brew install yt-dlp ffmpeg`). Every command calls `core.check_deps()` at startup and exits if missing.

## Architecture

```
yt/
  __main__.py        # CLI dispatch — registers each command in COMMANDS = (download, browse)
  core.py            # shared logic (see below)
  commands/
    download.py       # `download` subcommand
    browse.py         # `browse` subcommand
yt-cli               # bash shim: exec python3 -m yt "$@"
```

**`core.py` is the single home of the download/split logic** (previously duplicated across two scripts). `build_download_cmd()` is the one canonical `yt-dlp` invocation; `download_split()` runs it. Anything touching download behaviour — format selector `bv*[height<=Q][ext=mp4]+ba[ext=m4a]/b[height<=Q][ext=mp4]/b`, the `OUTDIR/<title>/<title>.mp4` + `OUTDIR/<title>/chapters/NN - <chapter>.mp4` layout, or the `--split-chapters`/`--windows-filenames`/`--no-overwrites` flags — changes here only.

`core.py` also holds: `check_deps`, `die`, `count_chapters`/`video_title` (used by `download -d`), and channel browsing helpers `channel_videos_url`, `fetch_page` (+ `PAGE_CACHE`), `human_views`.

### Adding a subcommand

Drop a module in `commands/` exposing `add_parser(subparsers)` (sets `func=run` via `set_defaults`) and `run(args)`, then add it to `COMMANDS` in `__main__.py`. Reuse `core` for any download/network work rather than re-invoking `yt-dlp` directly.

### browse internals

- Pagination uses `yt-dlp --flat-playlist --playlist-items START-END` against the channel's `/videos` URL — lazy, one page at a time, cached in `core.PAGE_CACHE` by page index.
- `fetch_page()` parses `yt-dlp --print` output split on `\x1f` (`core.SEP`, a unit separator safe in titles). A page with fewer rows than `page_size` signals end-of-list (next/prev guard against this).
- Interactive loop: `n`/`p` paginate, bare number(s) like `3` or `1,4,7` download, `o N` prints URLs, `q` quits.

## Notes

- `downloads/` is gitignored.
- `yt-cli` is executable; the package runs via `python3 -m yt` from the repo root.
