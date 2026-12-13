"""Command line entry point: `panda onboard|sync|doctor <owner/repo>`."""

import argparse
import sys

from . import commands
from .gh import CommandError

DEFAULT_FACTORY = "ReinerKnudsen/panda-software-factory"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="panda", description="Panda Software Factory")
    sub = parser.add_subparsers(dest="command", required=True)

    for name, help_text in [
        ("onboard", "connect a repo to the factory (opens a pull request)"),
        ("sync", "update the factory-managed files in a repo (opens a pull request)"),
    ]:
        cmd = sub.add_parser(name, help=help_text)
        cmd.add_argument("repo", help="owner/name of the repo")
        cmd.add_argument("--factory", default=DEFAULT_FACTORY, help="owner/name of the factory repo")
        cmd.add_argument("--ref", default="main", help="factory branch or tag the repo should use")

    cmd = sub.add_parser("doctor", help="check that a repo is ready for the factory")
    cmd.add_argument("repo", help="owner/name of the repo")

    args = parser.parse_args(argv)
    try:
        if args.command == "onboard":
            commands.onboard(args.repo, args.factory, args.ref)
        elif args.command == "sync":
            commands.sync(args.repo, args.factory, args.ref)
        elif args.command == "doctor":
            return 0 if commands.doctor(args.repo) else 1
    except CommandError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
