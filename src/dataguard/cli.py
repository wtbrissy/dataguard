import argparse
import json
import sys
from pathlib import Path

from .core import drift, load_contract, profile, validate


def main(argv=None):
    p = argparse.ArgumentParser(prog="dataguard")
    sub = p.add_subparsers(dest="command", required=True)
    check = sub.add_parser("check")
    check.add_argument("csv", type=Path)
    check.add_argument("--contract", type=Path, required=True)
    check.add_argument("--html", type=Path, help="Write standalone contract report")
    inspect = sub.add_parser("profile")
    inspect.add_argument("csv", type=Path)
    compare = sub.add_parser("drift")
    compare.add_argument("csv", type=Path)
    compare.add_argument("--baseline", type=Path, required=True)
    compare.add_argument("--null-delta", type=float, default=0.10)
    for cmd in (check, inspect, compare):
        cmd.add_argument("--output", type=Path)
    args = p.parse_args(argv)
    try:
        if args.command == "check":
            result = validate(args.csv, load_contract(args.contract))
        elif args.command == "profile":
            result = profile(args.csv)
        else:
            result = drift(json.loads(args.baseline.read_text(encoding="utf-8")),
                           profile(args.csv), args.null_delta)
        if args.command == "check" and args.html:
            from .report import render_html
            args.html.write_text(render_html(result), encoding="utf-8")
        serialized = json.dumps(result, indent=2, ensure_ascii=False)
        if args.output:
            args.output.write_text(serialized + "\n", encoding="utf-8")
        print(serialized)
        return 0 if result.get("passed", True) else 1
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"dataguard: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
