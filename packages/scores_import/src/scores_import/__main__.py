import argparse
import json
import sys
from .pipeline import run_full_pipeline


def main():
    p = argparse.ArgumentParser(prog="scores_import")
    p.add_argument("--force", action="store_true", help="Игнорировать modifiedTime")
    args = p.parse_args()

    try:
        result = run_full_pipeline(force=args.force)
        summary = {
            "skipped": result.get("skipped"),
            "db_path": result.get("db_path"),
            "counts": result.get("counts", {}),
        }
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    except Exception as e:
        print(f"Ошибка импорта: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()