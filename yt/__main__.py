"""yt — top-level CLI dispatch.

Register a subcommand by importing its module and adding it to COMMANDS.
"""

import argparse

from . import __version__
from .commands import browse, download

COMMANDS = (download, browse)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="yt",
        description="Download YouTube videos split by chapters. Requires yt-dlp and ffmpeg.",
    )
    parser.add_argument("-V", "--version", action="version", version=f"%(prog)s {__version__}")
    subparsers = parser.add_subparsers(dest="command", metavar="<command>")
    subparsers.required = True
    for mod in COMMANDS:
        mod.add_parser(subparsers)
    return parser


def main(argv=None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
