"""Main CLI entry point using argparse."""

from __future__ import annotations

import argparse
import sys


def create_parser() -> argparse.ArgumentParser:
    """Create the argument parser with subcommands."""
    parser = argparse.ArgumentParser(
        prog="egf",
        description="CLI tool for Edexia Grading File (.egf) format",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    # info command
    info_parser = subparsers.add_parser(
        "info",
        help="Show EGF file information",
    )
    info_parser.add_argument("file", help="Path to .egf file")

    # validate command
    validate_parser = subparsers.add_parser(
        "validate",
        help="Validate EGF file",
    )
    validate_parser.add_argument("file", help="Path to .egf file")
    validate_parser.add_argument(
        "--edf",
        metavar="PATH",
        help="Optional path to source EDF for cross-validation",
    )

    # view command
    view_parser = subparsers.add_parser(
        "view",
        help="Start web viewer for EGF file",
    )
    view_parser.add_argument("file", help="Path to .egf file")
    view_parser.add_argument(
        "-p",
        "--port",
        type=int,
        default=8080,
        help="Port to serve on (default: 8080)",
    )
    view_parser.add_argument(
        "--no-browser",
        action="store_true",
        help="Don't open browser automatically",
    )

    return parser


def main() -> int:
    """Main entry point."""
    parser = create_parser()
    args = parser.parse_args()

    if args.command == "info":
        from egf.cli.info import run_info

        return run_info(args.file)
    elif args.command == "validate":
        from egf.cli.validate import run_validate

        return run_validate(args.file, args.edf)
    elif args.command == "view":
        from egf.cli.view import run_view

        return run_view(args.file, args.port, not args.no_browser)

    return 1  # pragma: no cover - argparse requires command


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
