from __future__ import annotations

import argparse
from pathlib import Path

from .backup import create_backup
from .csv_reporter import write_sales_report
from .file_organizer import organize_files
from .html_report import render_organize_html_report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="autotutor",
        description="Beginner-friendly Python automation tutorial commands.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    organize_parser = subparsers.add_parser(
        "organize",
        help="Organize files into folders by type.",
    )
    organize_parser.add_argument("folder", type=Path, help="Folder to organize.")
    organize_parser.add_argument(
        "--apply",
        action="store_true",
        help="Move files. Without this flag, the command only previews changes.",
    )
    organize_parser.add_argument(
        "--format",
        choices=("text", "html"),
        default="text",
        help="Dry-run output format. 'html' prints a read-only HTML report to stdout.",
    )

    report_parser = subparsers.add_parser(
        "report",
        help="Generate a Markdown sales report from CSV data.",
    )
    report_parser.add_argument("csv_path", type=Path, help="Input sales CSV path.")
    report_parser.add_argument("output_path", type=Path, help="Output Markdown path.")

    backup_parser = subparsers.add_parser(
        "backup",
        help="Create a timestamped zip backup of a folder.",
    )
    backup_parser.add_argument("source_dir", type=Path, help="Folder to back up.")
    backup_parser.add_argument("backup_dir", type=Path, help="Folder for backup zips.")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "organize":
        if args.format == "html" and args.apply:
            parser.error("--format html cannot be used with --apply.")

        if args.format == "html":
            plans = organize_files(args.folder, apply_changes=False)
            print(render_organize_html_report(plans), end="")
            return 0

        plans = organize_files(args.folder, apply_changes=args.apply)
        if not plans:
            print("No files to organize.")
            return 0

        action = "Moved" if args.apply else "Would move"
        for plan in plans:
            print(f"{action}: {plan.source} -> {plan.destination}")
        return 0

    if args.command == "report":
        output_path = write_sales_report(args.csv_path, args.output_path)
        print(f"Created report: {output_path}")
        return 0

    if args.command == "backup":
        backup_path = create_backup(args.source_dir, args.backup_dir)
        print(f"Created backup: {backup_path}")
        return 0

    parser.print_help()
    return 1

