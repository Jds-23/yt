# yt

A small command-line tool for downloading YouTube videos and splitting each one
into per-chapter `.mp4` files. It wraps [`yt-dlp`](https://github.com/yt-dlp/yt-dlp)
and `ffmpeg` behind two subcommands:

- **`yt download`** — download one or more video URLs, split by chapter.
- **`yt browse`** — page through a channel's videos in your terminal and download
  the ones you pick.

## Requirements

- macOS with [Homebrew](https://brew.sh)
- Python 3.9+
- `yt-dlp` and `ffmpeg` (external binaries — installed below)

## Install

Run these once on a fresh Mac.

**1. Install the external binaries:**

```bash
brew install yt-dlp ffmpeg
```

**2. Install pipx** (isolates the CLI in its own environment):

```bash
brew install pipx
pipx ensurepath
```

Then **restart your terminal** (or `source` your shell profile) so the updated
`PATH` takes effect.

**3. Install the `yt` CLI** — either directly from GitHub:

```bash
pipx install git+https://github.com/Jds-23/yt
```

…or from a local clone:

```bash
git clone https://github.com/Jds-23/yt
cd yt
pipx install .
```

### Verify

```bash
yt --version     # -> yt 0.1.0
yt -h            # lists the download and browse commands
```

## Usage

### Download specific videos

```bash
yt download "https://www.youtube.com/watch?v=VIDEO_ID" [more URLs...]
```

Options:

| Flag | Default | Meaning |
|------|---------|---------|
| `-o, --out DIR` | `./downloads` | Output directory |
| `-q, --quality H` | `1080` | Max video height (e.g. `720`, `480`) |
| `-d, --delete` | off | Delete the full-length file after splitting (only if the video had chapters) |

Example — download two videos at 720p into `~/Videos`, keeping only the chapter splits:

```bash
yt download -o ~/Videos -q 720 -d "https://youtu.be/AAA" "https://youtu.be/BBB"
```

### Browse a channel

```bash
yt browse @SomeChannel
```

`CHANNEL` may be an `@handle`, a bare name, or a full channel URL. Options:
`-n/--page-size` (default 10), `-o/--out`, `-q/--quality` (same as above).

Inside the interactive browser:

| Key | Action |
|-----|--------|
| `n` / `p` | next / previous page |
| `3` | download video #3 on the current page (split by chapters) |
| `1,4,7` | download several at once |
| `o 3` | print the URL of video #3 |
| `q` | quit |

## Output layout

Each video is saved under the output directory like this:

```
downloads/
└── <video title>/
    ├── <video title>.mp4          # the full video
    └── chapters/
        ├── 01 - <chapter title>.mp4
        ├── 02 - <chapter title>.mp4
        └── ...
```

Videos with no chapters produce just the full `.mp4`.

## Upgrade / uninstall

```bash
pipx upgrade yt
pipx uninstall yt
```

## Run without installing (development)

From a clone, you can run the CLI directly without pipx:

```bash
./yt-cli download "https://youtu.be/AAA"
# or
python3 -m yt download "https://youtu.be/AAA"
```

You still need `yt-dlp` and `ffmpeg` on your `PATH`.
