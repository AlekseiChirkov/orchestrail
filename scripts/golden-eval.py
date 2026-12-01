#!/usr/bin/env python3
"""Build and inspect golden-run references and authorize experiment runs."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from golden_cases import JsonValue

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
    check = commands.add_parser("check", help="Inspect a finished offline workspace")
    check.add_argument("--case", required=True, help="Catalog case name or path to a case directory")
    check.add_argument("--workflow", required=True)
    check.add_argument("--workspace", required=True, type=Path)
    check.add_argument("--run-log", type=Path)
    check.add_argument("--out", type=Path)
    check.add_argument("--update", action="store_true")
    accept = commands.add_parser("accept-expected", help="Accept a reviewed golden candidate")
    accept.add_argument("--candidate", required=True, type=Path)
    accept.add_argument("--reason", required=True)
    accept.add_argument("--reviewed-by", required=True)
    manifest = commands.add_parser("validate-manifest", help="Validate a golden experiment manifest")
    manifest.add_argument("--manifest", type=Path, required=True)
    manifest.add_argument("--print-current", action="store_true")
    approve = commands.add_parser("approve", help="Approve a golden experiment configuration from a terminal")
    approve.add_argument("--manifest", type=Path, required=True)
    approve.add_argument("--approved-by", required=True)
    approve.add_argument("--out", type=Path, required=True)
    run = commands.add_parser("run", help="Run a golden experiment with an approved manifest")
    run.add_argument("--manifest", type=Path)
    run.add_argument("--case")
    run.add_argument("--workflow")
    run.add_argument("--artifact-root", type=Path)
    run.add_argument("--update", action="store_true")
    run.add_argument("--dry-run", action="store_true")
    run.add_argument("--resume", type=Path)
    run.add_argument("--retry-incomplete", action="store_true")
    recorded = commands.add_parser("import-recorded", help="Capture and evaluate a recorded workspace")
    recorded.add_argument("--manifest", required=True, type=Path)
    recorded.add_argument("--unit", required=True)
    recorded.add_argument("--workspace", required=True, type=Path)
    recorded.add_argument("--metadata", required=True, type=Path)
    recorded.add_argument("--run-log", type=Path)
    recorded.add_argument("--artifact-root", type=Path)
    usage = commands.add_parser("attach-usage", help="Attach usage evidence to an existing attempt")
    usage.add_argument("--experiment", required=True, type=Path)
    usage.add_argument("--attempt", required=True)
    usage.add_argument("--usage", required=True, type=Path)
    evaluation = commands.add_parser("evaluate", help="Record an independent evaluation of a finished attempt")
    evaluation.add_argument("--experiment", required=True, type=Path)
    evaluation.add_argument("--attempt", required=True)
    evaluation.add_argument("--evaluator", required=True)
    evaluation.add_argument("--reason", required=True)
    actions = evaluation.add_mutually_exclusive_group(required=True)
    actions.add_argument("--verdict", choices=("accepted", "rejected"))
    actions.add_argument("--late-defect")
    actions.add_argument("--resolve-dispute", choices=("accepted", "rejected"))
    actions.add_argument("--exclude")
    evaluation.add_argument("--severity")
    report = commands.add_parser("report", help="Report observed experiment metrics")
    report.add_argument("--experiment", required=True, type=Path)
    report.add_argument("--reveal-holdout", action="store_true")
    calculate = commands.add_parser("calculate", help="Calculate hypothetical strategy costs")
    calculate.add_argument("--scenario", required=True, type=Path)
    return parser.parse_args(argv)


def _diagnostic(code: int, reason: str, message: str) -> int:
    print(message, file=sys.stderr)
    print(json.dumps({"reason": reason, "schema_version": 1}, sort_keys=True, separators=(",", ":")))
    return code


def _check(case_root: Path, args: argparse.Namespace) -> tuple[int, dict[str, JsonValue]]:
    from golden_capture import WorkspaceEvaluation, evaluate_workspace

    return evaluate_workspace(WorkspaceEvaluation(
        source=SOURCE, case_root=case_root, workflow=args.workflow, workspace=args.workspace,
        run_log=args.run_log, out=args.out, update=args.update,
    ))


def _accept(args: argparse.Namespace) -> tuple[int, dict[str, JsonValue]]:
    from golden_normalize import CandidateRefused, accept_expected

    try:
        return SUCCESS, accept_expected(
            SOURCE, args.candidate, reason=args.reason, reviewed_by=args.reviewed_by,
        )
    except CandidateRefused as error:
        print(error, file=sys.stderr)
        return CHECK_FAILED, {"schema_version": 1, "reason": "candidate-refused"}


def _validate_manifest(args: argparse.Namespace) -> tuple[int, dict[str, JsonValue]]:
    from golden_cases import EnvironmentUnavailable
    from golden_manifest import ManifestError, current_sources, validate_manifest

    result: dict[str, JsonValue] = {"valid": False, "runnable": False, "missing": [], "errors": []}
    try:
        validation = validate_manifest(args.manifest, source=SOURCE)
        result["missing"] = list(validation.missing)
        if args.print_current:
            result.update(current_sources(validation, source=SOURCE))
    except ManifestError as error:
        print(error, file=sys.stderr)
        result["errors"] = [error.as_json()]
        return INVALID_INPUT, result
    except EnvironmentUnavailable as error:
        print(error, file=sys.stderr)
        result["errors"] = [{"path": "$.sources.source_revision", "reason": "environment-unavailable", "message": str(error)}]
        return ENVIRONMENT_UNAVAILABLE, result
    result.update(valid=True, runnable=validation.runnable)
    return SUCCESS, result


def _confirm_approval(digest: str) -> None:
    from golden_manifest import AuthorizationError

    print(f"Configuration SHA-256 {digest}", file=sys.stderr)
    print("Type the first 12 hexadecimal characters to approve.", file=sys.stderr, flush=True)
    try:
        reply = sys.stdin.readline(14)
    except (OSError, UnicodeError) as error:
        raise AuthorizationError("approval-refused", "the terminal confirmation could not be read") from error
    if reply.removesuffix("\n") != digest[:12]:
        raise AuthorizationError("approval-refused", "the confirmation does not match the configuration hash")


def _approve(args: argparse.Namespace) -> tuple[int, dict[str, JsonValue]]:
    from golden_manifest import AuthorizationError, approve_manifest

    if not (sys.stdin and sys.stdout and sys.stdin.isatty() and sys.stdout.isatty()):
        raise AuthorizationError("approval-refused", "approval requires a terminal on standard input and output")
    return SUCCESS, approve_manifest(args.manifest, args.out, args.approved_by, _confirm_approval, source=SOURCE)


def _run(args: argparse.Namespace) -> tuple[int, dict[str, JsonValue]]:
    from golden_manifest import authorize_run

    authorization = authorize_run(args.manifest, source=SOURCE)
    from golden_runner import ExperimentBusy, PreflightError, execute_run, prepare_run

    result: dict[str, JsonValue] = {
        "schema_version": 1, "experiment_id": authorization.manifest.document["experiment_id"],
        "authorized": True, "launched": False,
    }
    try:
        with prepare_run(
            authorization, source=SOURCE, manifest=args.manifest, artifact_root=args.artifact_root,
            case=args.case, workflow=args.workflow, write_experiment=not args.dry_run,
            resume=args.resume, retry_incomplete=args.retry_incomplete,
        ) as planned:
            if args.dry_run:
                return SUCCESS, {**result, "preflight": planned.preflight, "plan": planned.plan}
            code, launched = execute_run(planned, update=args.update)
            return code, {**result, "launched": launched}
    except ExperimentBusy as error:
        print(error, file=sys.stderr)
        return EXPERIMENT_BUSY, {"schema_version": 1, "reason": "busy"}
    except PreflightError as error:
        print(error, file=sys.stderr)
        return PREFLIGHT_FAILED, {"schema_version": 1, "reason": error.reason}


def _recorded_operation(args: argparse.Namespace) -> tuple[int, dict[str, JsonValue]]:
    from golden_manifest import authorize_run
    from golden_runner import ExperimentBusy, PreflightError, RecordedImport, attach_usage, import_recorded

    try:
        if args.command == "attach-usage":
            return SUCCESS, attach_usage(args.experiment, args.attempt, args.usage, source=SOURCE)
        authorization = authorize_run(args.manifest, source=SOURCE, recorded_import=True)
        request = RecordedImport(args.manifest, args.unit, args.workspace, args.metadata, args.run_log, args.artifact_root)
        return import_recorded(request, authorization, source=SOURCE)
    except ExperimentBusy as error:
        print(error, file=sys.stderr)
        return EXPERIMENT_BUSY, {"schema_version": 1, "reason": "busy"}
    except PreflightError as error:
        print(error, file=sys.stderr)
        return PREFLIGHT_FAILED, {"schema_version": 1, "reason": error.reason}


def _evaluate(args: argparse.Namespace) -> tuple[int, dict[str, JsonValue]]:
    from golden_evaluation import record_evaluation
    from golden_runner import ExperimentBusy

    if (args.late_defect is None) != (args.severity is None):
        raise ValueError("--late-defect and --severity must be supplied together")
    if args.verdict is not None:
        kind, status = "review", args.verdict
    elif args.resolve_dispute is not None:
        kind, status = "dispute-resolution", args.resolve_dispute
    elif args.exclude is not None:
        kind, status = "exclusion", None
    else:
        kind, status = "late-defect", "defect"
    action = {"evaluator": args.evaluator, "kind": kind, "status": status, "defect_id": args.late_defect,
              "severity": args.severity, "rule_id": args.exclude, "reason": args.reason}
    try:
        return SUCCESS, record_evaluation(args.experiment, args.attempt, action, source=SOURCE)
    except ExperimentBusy as error:
        print(error, file=sys.stderr)
        return EXPERIMENT_BUSY, {"schema_version": 1, "reason": "busy"}


def _report(args: argparse.Namespace) -> tuple[int, dict[str, JsonValue]]:
    from golden_report import write_report
    from golden_runner import ExperimentBusy

    try:
        return SUCCESS, write_report(args.experiment, reveal_holdout=args.reveal_holdout, source=SOURCE)
    except ExperimentBusy as error:
        print(error, file=sys.stderr)
        return EXPERIMENT_BUSY, {"schema_version": 1, "reason": "busy"}


def main(argv: list[str] | None = None) -> int:
    if sys.version_info < (3, 11):
        return _diagnostic(ENVIRONMENT_UNAVAILABLE, "python-unavailable", "Python 3.11 or newer is required")

    sys.dont_write_bytecode = True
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
        if args.command == "accept-expected":
            code, result = _accept(args)
        elif args.command == "validate-manifest":
            code, result = _validate_manifest(args)
        elif args.command == "evaluate":
            code, result = _evaluate(args)
        elif args.command == "report":
            code, result = _report(args)
        elif args.command == "calculate":
            from golden_calculator import calculate

            code, result = SUCCESS, calculate(args.scenario)
        elif args.command in ("approve", "run", "import-recorded", "attach-usage"):
            from golden_manifest import AuthorizationError

            handlers = {"approve": _approve, "run": _run, "import-recorded": _recorded_operation,
                        "attach-usage": _recorded_operation}
            try:
                code, result = handlers[args.command](args)
            except AuthorizationError as error:
                return _diagnostic(NOT_AUTHORIZED, error.reason, str(error))
        else:
            case = Path(args.case)
            if "/" not in args.case:
                case = SOURCE / CASE_CATALOG_PATH / case
            if not (case / "case.json").is_file():
                raise CaseInputError("unknown-case", f"unknown case {args.case!r}")
            if args.command == "check":
                code, result = _check(case, args)
            else:
                code, result = SUCCESS, build_reference(SOURCE, case, args.workflow, args.out, args.date_base)
    except CaseInputError as error:
        return _diagnostic(INVALID_INPUT, error.reason, str(error))
    except WorkspaceLocationError as error:
        return _diagnostic(PREFLIGHT_FAILED, "workspace-location", str(error))
    except (ValueError, OverflowError) as error:
        return _diagnostic(INVALID_INPUT, "invalid-input", str(error))
    except EnvironmentUnavailable as error:
        return _diagnostic(ENVIRONMENT_UNAVAILABLE, "environment-unavailable", str(error))
    except OSError as error:
        reason = {
            "check": "check-incomplete", "accept-expected": "acceptance-incomplete",
            "build-reference": "reference-incomplete", "approve": "approval-incomplete", "run": "run-incomplete",
            "import-recorded": "import-incomplete", "attach-usage": "attachment-incomplete",
            "evaluate": "evaluation-incomplete", "report": "report-incomplete",
            "calculate": "calculate-incomplete",
        }[args.command]
        if args.command not in ("run", "import-recorded"):
            return _diagnostic(INCOMPLETE, reason, str(error))
        from golden_runner import LedgerWriteError

        if not isinstance(error, LedgerWriteError):
            return _diagnostic(INCOMPLETE, reason, str(error))
        print(error, file=sys.stderr)
        code, result = INCOMPLETE, {
            "schema_version": 1, "reason": reason, "outcome": "technically-incomplete",
            "steps": {"ledger": {"status": "error", "reason": "ledger-write-failed"}},
        }

    print(canonical_json(result).decode("utf-8"))
    return code


if __name__ == "__main__":
    sys.exit(main())
