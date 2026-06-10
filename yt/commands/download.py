"""`yt download` — download one or more video URLs, split each by chapters."""

from pathlib import Path

from .. import core

NAME = "download"
HELP = "Download video URLs and split each into per-chapter mp4 files."


def add_parser(subparsers) -> None:
    p = subparsers.add_parser(NAME, help=HELP, description=HELP)
    p.add_argument("urls", nargs="+", metavar="URL", help="One or more video URLs")
    p.add_argument("-o", "--out", default="./downloads", help="Output directory (default: ./downloads)")
    p.add_argument("-q", "--quality", type=int, default=1080, help="Max video height (default: 1080)")
    p.add_argument("-d", "--delete", action="store_true",
                   help="Delete the full-length video after splitting (only if it had chapters)")
    p.set_defaults(func=run)


def run(args) -> None:
    core.check_deps()
    Path(args.out).mkdir(parents=True, exist_ok=True)

    for url in args.urls:
        print(f"==> Inspecting: {url}")
        chapters = core.count_chapters(url)
        if chapters == 0:
            print("    No chapters found — downloading the full video only.")
        else:
            print(f"    Found {chapters} chapters — will split after download.")

        title = core.video_title(url)
        ok = core.download_split(url, title or url, args.out, args.quality)

        if ok and args.delete and chapters > 0 and title:
            base = Path(args.out) / title
            chapters_dir = base / "chapters"
            full_files = [p for p in base.glob("*.mp4")] if base.is_dir() else []
            if full_files and chapters_dir.is_dir():
                full = full_files[0]
                print(f"    Deleting full-length file: {full}")
                full.unlink()

    print(f"\nAll downloads finished. Output in: {args.out}")
