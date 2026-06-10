"""Preview or delete one BHS/company tree from SQLite."""

from __future__ import annotations

import argparse
import json
import sys

from sqlite_store import SQLiteStore


def configure_stdout() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Preview or purge one BHS from SQLite.")
    parser.add_argument("--ma-so-dn", required=True, help="Enterprise code / ma_so_dn.")
    parser.add_argument(
        "--delete",
        action="store_true",
        help="Actually delete the BHS. Without this flag, command runs in preview mode.",
    )
    return parser.parse_args()


def main() -> int:
    configure_stdout()
    args = parse_args()
    with SQLiteStore() as store:
        if args.delete:
            result = store.purge_bhs(args.ma_so_dn)
        else:
            result = store.preview_purge_bhs(args.ma_so_dn)
            result["mode"] = "preview"
            result["message"] = (
                "Preview only. Re-run with --delete to remove this BHS."
                if result.get("found")
                else result.get("message")
            )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
