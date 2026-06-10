"""`yt browse` — paginate a channel's videos and download selected ones."""

import shutil
import sys
from pathlib import Path

from .. import core

NAME = "browse"
HELP = "Browse a channel's videos in a paginated view and download selections."


def add_parser(subparsers) -> None:
    p = subparsers.add_parser(NAME, help=HELP, description=HELP)
    p.add_argument("channel", help="Channel handle (@name), name, or URL")
    p.add_argument("-n", "--page-size", type=int, default=10, help="Videos per page (default: 10)")
    p.add_argument("-o", "--out", default="./downloads", help="Download output directory (default: ./downloads)")
    p.add_argument("-q", "--quality", type=int, default=1080, help="Max video height for downloads (default: 1080)")
    p.set_defaults(func=run)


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
        print(f"  {i:>3}  {title:<{title_w}}  {v['duration']:>8}  {core.human_views(v['views']):>7}")
    print("-" * width)
    print("  [n]ext  [p]rev  [number] download  [o N] show URL  [q]uit")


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


def run(args) -> None:
    core.check_deps()
    Path(args.out).mkdir(parents=True, exist_ok=True)

    url = core.channel_videos_url(args.channel)
    page = 0

    print(f"Fetching videos from {url} ...")
    videos = core.fetch_page(url, page, args.page_size)
    if not videos:
        core.die("no videos found for that channel.")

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
            nxt = core.fetch_page(url, page + 1, args.page_size)
            if nxt:
                page += 1
                videos = nxt
            else:
                print("  (no more videos)")

        elif choice == "p":
            if page > 0:
                page -= 1
                videos = core.fetch_page(url, page, args.page_size)
            else:
                print("  (already on the first page)")

        elif choice.startswith("o "):
            for i in parse_selection(choice[2:], len(videos)):
                print(f"  {videos[i]['url']}")

        elif choice and choice[0].isdigit():
            for i in parse_selection(choice, len(videos)):
                v = videos[i]
                core.download_split(v["url"], v["title"], args.out, args.quality)

        elif choice == "":
            continue
        else:
            print("  Unknown command.")

    print("Bye.")
