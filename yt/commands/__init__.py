"""Subcommands. Each module exposes:

    add_parser(subparsers)  — register its argparse subparser (sets defaults func=run)
    run(args)               — execute the command

To add a command: drop a module here and register it in yt/__main__.py.
"""
