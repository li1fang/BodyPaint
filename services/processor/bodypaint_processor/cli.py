from __future__ import annotations

import argparse
import json
import sys

from bodypaint_processor.errors import BodyPaintError
from bodypaint_processor.processor import process_manifest


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="bodypaint")
    subparsers = parser.add_subparsers(dest="command", required=True)
    process_parser = subparsers.add_parser("process", help="Process one toy-yard BodyPaint input manifest")
    process_parser.add_argument("--manifest", required=True)
    process_parser.add_argument("--blender-exe", default=None)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "process":
        try:
            result = process_manifest(args.manifest, blender_exe=args.blender_exe)
        except BodyPaintError as exc:
            print(json.dumps({"status": "failed", "code": exc.code, "message": str(exc)}, ensure_ascii=False), file=sys.stderr)
            return 2
        except Exception as exc:
            print(json.dumps({"status": "failed", "code": "unexpected_error", "message": str(exc)}, ensure_ascii=False), file=sys.stderr)
            return 1
        print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
        return 0
    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

