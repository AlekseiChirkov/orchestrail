"""Read-only decomposition diagnostics. Run with python3 -I decomposition.py {verify,overhead} --task DIR."""

import importlib.util
import json
from pathlib import Path
import sys


def load_engine():
    sys.dont_write_bytecode = True
    path = Path(__file__).resolve().with_name("decomposition_engine.py")
    spec = importlib.util.spec_from_file_location("decomposition_engine", path)
    engine = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = engine
    spec.loader.exec_module(engine)
    return engine


def arguments(argv):
    if not argv or argv[0] not in ("verify", "overhead"):
        raise ValueError("command")
    valued = {"--task"}
    if argv[0] == "overhead":
        valued.update(("--controller-summary", "--context-records"))
    options = {}
    args = iter(argv[1:])
    for option in args:
        if option in options:
            raise ValueError(option)
        if argv[0] == "verify" and option == "--allow-pending-interface-questions":
            options[option] = True
        elif option in valued:
            value = next(args, None)
            if not value or value.startswith("--"):
                raise ValueError(option)
            options[option] = value
        else:
            raise ValueError("option")
    if "--task" not in options:
        raise ValueError("--task")
    return options


def main():
    if sys.version_info < (3, 11):
        print("unavailable: python", file=sys.stderr)
        return 3

    try:
        options = arguments(sys.argv[1:])
    except ValueError as exc:
        print("invalid-arguments:", exc, file=sys.stderr)
        return 2

    engine = load_engine()
    try:
        try:
            task = Path(options["--task"]).resolve()
        except (OSError, RuntimeError, ValueError):
            raise engine.InputError("task") from None
        if sys.argv[1] == "overhead":
            report = engine.overhead(task, options.get("--controller-summary"), options.get("--context-records"))
        else:
            report = engine.verify(task, "--allow-pending-interface-questions" in options)
    except engine.SummaryMismatch:
        print("summary-mismatch: controller-summary", file=sys.stderr)
        return 2
    except engine.InputError as exc:
        print("input-invalid:", exc, file=sys.stderr)
        return 2
    output = json.dumps(report, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    sys.stdout.buffer.write((output + "\n").encode("utf-8"))
    return int(report.get("status") == "fail")


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print("internal-error:", type(exc).__name__, file=sys.stderr)
        sys.exit(2)
