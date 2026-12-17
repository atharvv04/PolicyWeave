"""Public CLI. Every analysis command uses only bundled examples or stdin."""
import argparse
import json
from pathlib import Path
import sys

from . import __version__
from .resource import cases, reproduce, witness


def main(argv=None):
    parser = argparse.ArgumentParser(prog="policyweave", description=__doc__)
    parser.add_argument("--version", action="version", version=__version__)
    cmd = parser.add_subparsers(dest="command", required=True)
    show = cmd.add_parser("cases", help="print complete fixture records as JSON")
    show.add_argument("--suite", choices=["phase3", "phase4", "phase5", "phase6"])
    show.add_argument("--id", help="select one case identifier")
    one = cmd.add_parser("witness", help="compare both bounded methods for a W6 fixture")
    one.add_argument("id")
    run = cmd.add_parser("reproduce", help="run the published suites and comparators")
    run.add_argument("--output", type=Path, help="save all predictions to a NEW JSON file")
    cmd.add_parser("inspect", help="read one demo scenario JSON object from stdin")
    demo = cmd.add_parser("demo", help="start the local policy workbench")
    demo.add_argument("--port", type=int, default=7860)
    args = parser.parse_args(argv)
    if args.command == "demo":
        from .demo import serve
        if not 1 <= args.port <= 65535:
            parser.error("expected port 1–65535")
        serve(port=args.port)
        return
    if args.command == "inspect":
        from .demo import inspect_policy
        try:
            raw = sys.stdin.buffer.read(32769)
            if len(raw) > 32768:
                raise ValueError
            payload = json.loads(raw.decode("utf-8"))
            if not isinstance(payload, dict):
                raise ValueError
            result = inspect_policy(payload)
        except (ValueError, TypeError, KeyError, RecursionError):
            parser.error("expected a valid bounded JSON scenario on stdin (see guide/usage.md)")
    elif args.command == "reproduce":
        report = reproduce()
        if args.output:
            try:
                with args.output.open("x", encoding="utf-8") as stream:
                    json.dump(report, stream, indent=2)
                    stream.write("\n")
            except OSError as exc:
                parser.error(str(exc))
        result = report["summary"]
    else:
        selected = cases("phase6") if args.command == "witness" else (
            cases(args.suite) if args.suite else cases())
        if args.id is not None:
            selected = [r for r in selected if r["id"] == args.id]
            if len(selected) != 1:
                parser.error("unknown or ambiguous case ID")
        result = witness(selected[0]) if args.command == "witness" else selected
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
