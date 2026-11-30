#!/usr/bin/env python3
"""Build offline golden-run references."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SUCCESS = 0
CHECK_FAILED = 1
INVALID_INPUT = 2
ENVIRONMENT_UNAVAILABLE = 3
NOT_AUTHORIZED = 4
PREFLIGHT_FAILED = 5
STOPPED_BY_POLICY = 6
CANCELLED = 7
INCOMPLETE = 8
EXPERIMENT_BUSY = 9

SOURCE = Path(__file__).resolve().parents[1]


class Parser(argparse.ArgumentParser):
    """Send help and invocation diagnostics to stderr."""

    def error(self, message: str) -> None:
        raise ValueError(message)

    def print_help(self, file=None) -> None:
        super().print_help(sys.stderr if file is None else file)


def _arguments(argv: list[str] | None) -> argparse.Namespace:
    parser = Parser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("build-reference", help="Build one offline reference")
    build.add_argument("--case", required=True, help="Catalog case name or path to a case directory")
    build.add_argument("--workflow", required=True)
    build.add_argument("--out", required=True, type=Path)
    build.add_argument("--date-base")
    return parser.parse_args(argv)


def _diagnostic(code: int, reason: str, message: str) -> int:
    print(message, file=sys.stderr)
    print(json.dumps({"reason": reason, "schema_version": 1}, sort_keys=True, separators=(",", ":")))
    return code


def main(argv: list[str] | None = None) -> int:
    if sys.version_info < (3, 11):
        return _diagnostic(ENVIRONMENT_UNAVAILABLE, "python-unavailable", "Python 3.11 or newer is required")

    sys.path.insert(0, str(SOURCE / "scripts"))
    from golden_cases import (
        CASE_CATALOG_PATH, CaseInputError, EnvironmentUnavailable, WorkspaceLocationError,
        build_reference, canonical_json,
    )

    try:
        try:
            args = _arguments(argv)
        except SystemExit as help_exit:
            if help_exit.code != SUCCESS:
                raise
            print(canonical_json({"help": True, "schema_version": 1}).decode("utf-8"))
            return SUCCESS
        case = Path(args.case)
        if "/" not in args.case:
            case = SOURCE / CASE_CATALOG_PATH / case
        if not (case / "case.json").is_file():
            raise CaseInputError("unknown-case", f"unknown case {args.case!r}")
        result = build_reference(SOURCE, case, args.workflow, args.out, args.date_base)
    except CaseInputError as error:
        return _diagnostic(INVALID_INPUT, error.reason, str(error))
    except WorkspaceLocationError as error:
        return _diagnostic(PREFLIGHT_FAILED, "workspace-location", str(error))
    except (ValueError, OverflowError) as error:
        return _diagnostic(INVALID_INPUT, "invalid-input", str(error))
    except EnvironmentUnavailable as error:
        return _diagnostic(ENVIRONMENT_UNAVAILABLE, "environment-unavailable", str(error))
    except OSError as error:
        return _diagnostic(INCOMPLETE, "reference-incomplete", str(error))

    print(canonical_json(result).decode("utf-8"))
    return SUCCESS


if __name__ == "__main__":
    sys.exit(main())
