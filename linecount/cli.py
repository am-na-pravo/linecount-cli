"""Command line interface for the line counter."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Sequence

from .counter import count_path, normalize_extensions, totals
from .store import connect, save_run


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="linecount", description="Count code, comment, and blank lines.")
    parser.add_argument("root", nargs="?", default=".", help="file or directory to scan")
    parser.add_argument("--ext", action="append", default=[], help="comma separated extensions, e.g. py,sh")
    parser.add_argument("--db", default="linecount.sqlite3", help="sqlite database path")
    parser.add_argument("--json", action="store_true", help="print a JSON report")
    parser.add_argument("--no-save", action="store_true", help="skip sqlite persistence")
    return parser


def _print_table(counts: list, summary: dict[str, int]) -> None:
    print(f"{'file':40} {'code':>6} {'comment':>8} {'blank':>6}")
    for item in counts:
        print(f"{item.path[-40:]:40} {item.code:6} {item.comment:8} {item.blank:6}")
    print(f"{'total':40} {summary['code']:6} {summary['comment']:8} {summary['blank']:6}")


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    extensions = normalize_extensions(args.ext or ["py"])
    if not extensions:
        print("no extensions supplied")
        return 2
    root = Path(args.root)
    counts = count_path(root, extensions)
    summary = totals(counts)
    run_id = None
    if not args.no_save:
        conn = connect(args.db)
        try:
            run_id = save_run(conn, str(root), extensions, counts)
        finally:
            conn.close()
    if args.json:
        payload = {
            "root": str(root),
            "extensions": list(extensions),
            "run_id": run_id,
            "totals": summary,
            "files": [
                {"path": item.path, "code": item.code, "comment": item.comment, "blank": item.blank}
                for item in counts
            ],
        }
        print(json.dumps(payload, indent=2))
    else:
        _print_table(counts, summary)
        if run_id is not None:
            print(f"saved run {run_id} to {args.db}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
