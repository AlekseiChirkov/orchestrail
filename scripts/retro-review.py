#!/usr/bin/env python3
"""Run one operation of a retrospective review over its private journal.

    retro-review.py <operation> --policy <file> [--input <file>] [--expected-head <digest|empty>]

The operations are those of `retro_review`, with hyphens in their names. The input is one JSON
object with the parts of the operation by name. The draft is given there as text. The command
adds the present time and holds no rule of the review. It runs no trial, calls no model and
opens no connection, and it has no verifier of economic evidence, so it confirms no trial.

The last line of the output is the answer of the operation as one canonical JSON record. Each
escalation is a line of its own before it, and a short warning on the error stream. For this the
operation first runs up to its first record. If it wants to save, it runs again, and before each
record one more run looks for escalations of the present policy, journal and registry. A record is
saved only if this look also got as far as a record, and if all its escalations are printed. A look
that ends earlier, for example because the journal did not answer, saves nothing and gives the
answer of the call. An earlier record of the same call stays. If the first run does not want to
save, its answer is the answer of the call.

Exit codes. The first line that applies counts:

3  The effect is not known: the answer was not printed completely, the journal did not answer an
   operation that can write, the operation did not finish but the head has changed, or something
   unexpected happened.
2  Invalid input: arguments, the input file, its parts or an unusable policy file.
1  The operation did not finish. The answer names the refusal, the conflict or the gap.
4  The operation finished, and the answer has an escalation.
0  The operation finished without one. Its result can still name gaps.
"""
from __future__ import annotations

import argparse
from collections.abc import Callable
from pathlib import Path
import re
import sys
from typing import Any, BinaryIO, NamedTuple, NoReturn, TextIO

if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

IS_COMPLETE = True
try:
    import retro_observer as files  # Its readers of private files and strict JSON
    import retro_review as review
    import usage_telemetry_contract as contract
except ImportError:
    IS_COMPLETE = False
except KeyboardInterrupt:
    raise SystemExit(130) from None

Json = dict[str, Any]
Clock = Callable[[], str]

FINISHED, UNFINISHED, INVALID, UNKNOWN_EFFECT, ESCALATED = 0, 1, 2, 3, 4
EMPTY_HEAD = "empty"
_DIGEST = re.compile(r"[0-9a-f]{64}")
_JOURNAL_LOST = {"journal_unavailable", "journal_damaged"}
_POLICY_UNUSABLE = {"policy_invalid", "policy_unavailable"}
_OWN_PARTS = ("now", "expected_head")  # The command gives them, never the input.


class Stop(Exception):
    """End the command before an operation runs."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class OutputFailed(Exception):
    """The caller did not get the complete output."""


# Arguments

class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> NoReturn:
        raise Stop("arguments_invalid")


class _Once(argparse.Action):
    """Accept an option exactly once."""

    def __call__(self, parser: argparse.ArgumentParser, namespace: argparse.Namespace,
                 values: Any, option_string: str | None = None) -> None:
        if getattr(namespace, self.dest) is not None:
            parser.error("repeated option")
        setattr(namespace, self.dest, values)


def _path(value: str) -> str:
    if not value or "\0" in value:
        raise ValueError("unusable path")
    return value


def _head(value: str) -> str:
    if value != EMPTY_HEAD and not _DIGEST.fullmatch(value):
        raise ValueError("invalid head")
    return value


def _parse_arguments(arguments: list[str]) -> argparse.Namespace:
    parser = _Parser(add_help=False, allow_abbrev=False)
    operations = parser.add_subparsers(dest="operation", required=True)
    for name, operation in review._OPERATIONS.items():
        command = operations.add_parser(name.replace("_", "-"), add_help=False,
                                        allow_abbrev=False)
        command.set_defaults(name=name)
        command.add_argument("--policy", action=_Once, type=_path, required=True)
        if operation.parts:
            command.add_argument("--input", action=_Once, type=_path, required=True)
        command.add_argument("--expected-head", action=_Once, type=_head)
    return parser.parse_args(arguments)


# Private files

def _read_parts(path: str) -> Json:
    """Return the parts of an operation from a private file."""
    try:
        parts = files._decode(files._read_private(path))
    except OSError:
        raise Stop("input_unavailable") from None
    except ValueError:
        raise Stop("input_invalid") from None
    if not isinstance(parts, dict):
        raise Stop("input_invalid")
    # Under another name the operation refuses such a part, but warns about the others.
    parts = {f"input {name}" if name in _OWN_PARTS else name: value
             for name, value in parts.items()}
    if isinstance(parts.get("draft"), str):
        try:
            parts["draft"] = parts["draft"].encode("utf-8")
        except UnicodeEncodeError:
            raise Stop("input_invalid") from None
    return parts


def _read_policy(path: str) -> Any:
    """Return the present policy, or None if there is none."""
    try:
        return files._decode(files._read_private(path))
    except FileNotFoundError:
        return None


# Output

def _print(stdout: BinaryIO, record: Any) -> None:
    remaining = memoryview(contract.canonical_bytes(record) + b"\n")
    try:
        while remaining:
            written = stdout.write(remaining)
            if not written:
                raise OutputFailed
            remaining = remaining[written:]
        stdout.flush()
    except (OSError, ValueError):
        raise OutputFailed from None


def _note(stderr: TextIO, text: str) -> None:
    try:
        stderr.write(f"retro-review: {text}\n")
        stderr.flush()
    except Exception:
        pass  # The output and the exit code still say it.


class _Warnings:
    """The escalations that were shown, each of them once."""

    def __init__(self, stdout: BinaryIO, stderr: TextIO) -> None:
        self.stdout, self.stderr = stdout, stderr
        self.shown: list[Json] = []

    def show(self, escalations: list[Json]) -> None:
        """Warn on the error stream first, because the output can be closed."""
        new = [row for row in escalations if row not in self.shown]
        for row in new:
            _note(self.stderr, f"escalation {row['reason']}")
        for row in new:
            _print(self.stdout, row)
            self.shown.append(row)


# Operation

class _Run(NamedTuple):
    answer: Json
    wants_record: bool


def _operate(options: argparse.Namespace, parts: Json, now: str, warnings: _Warnings, *,
             may_write: bool, policy: Callable[[], Any]) -> _Run:
    """Run the operation and show its escalations. Without `may_write` it saves nothing.

    This relies on how the operations read the policy: once at their start, and then again directly
    before each record. The second question therefore marks the first record, and a run that may
    not write ends there. The suite counts the runs and records of every operation to notice a
    change.

    A run that may write answers such a question only after a look, which is one more run that may
    not. The look has to reach its own first record and to show all its escalations. If it ends
    earlier, for whatever reason, it has not seen everything, so this run ends too and gives the
    answer of the look. A record follows only the head that was read before it. So if another caller
    saves something in between, the operation reads the journal and asks again.
    """
    asked = 0
    ended: Json | None = None
    failure: Exception | None = None

    def read_policy() -> Any:
        nonlocal asked, ended, failure
        asked += 1
        if asked > 1 and not may_write:
            raise OSError("no record is permitted yet")
        present = policy()
        if asked > 1:
            try:
                look = _operate(options, parts, now, warnings, may_write=False,
                                policy=lambda: present)
            except Exception as error:  # The operation hides it, but then saves no record.
                failure = error
                raise
            if not look.wants_record:
                ended = look.answer
                raise OSError("the look has not reached a record")
        return present

    head = {} if options.expected_head is None else {
        "expected_head": None if options.expected_head == EMPTY_HEAD else options.expected_head}
    answer = getattr(review.Review(read_policy), options.name)(now=now, **head, **parts)
    if failure is not None:
        raise failure
    warnings.show(answer["escalations"])
    if ended is not None:
        # A look that was refused for its policy has read no journal, but this run has.
        answer = ended if ended["head"]["reason"] != "not_read" else {
            **answer, "status": ended["status"], "reasons": ended["reasons"]}
    return _Run(answer, asked > 1)


def _exit_code(name: str, answer: Json, head: Json) -> int:
    """Map an answer to its exit code. `head` is the head before the operation could write."""
    status, reasons = answer["status"], set(answer["reasons"])
    if status in ("done", "unchanged"):
        return ESCALATED if answer["escalations"] else FINISHED
    is_unread = answer["head"]["reason"] == "not_read"
    has_moved = not is_unread and answer["head"] != head and status != "conflict"
    if review.OPERATIONS[name] and (reasons & _JOURNAL_LOST or has_moved):
        return UNKNOWN_EFFECT
    if status == "invalid" or reasons & _POLICY_UNUSABLE:
        return INVALID
    return UNFINISHED


# Command

def _refusal(reason: str) -> Json:
    return {"status": "invalid", "reasons": [reason], "result": None, "escalations": [],
            "head": {"value": None, "reason": "not_read"}}


def _run(arguments: list[str], stdout: BinaryIO, stderr: TextIO, clock: Clock) -> int:
    try:
        options = _parse_arguments(arguments)
        parts = _read_parts(options.input) if "input" in options else {}
    except Stop as stop:
        _print(stdout, _refusal(stop.reason))
        return INVALID
    now, warnings = clock(), _Warnings(stdout, stderr)

    def policy() -> Any:
        return _read_policy(options.policy)

    first = _operate(options, parts, now, warnings, may_write=False, policy=policy)
    answer, head = first.answer, first.answer["head"]
    if first.wants_record:
        answer = _operate(options, parts, now, warnings, may_write=True, policy=policy).answer
    _print(stdout, answer)
    return _exit_code(options.name, answer, head)


def main(arguments: list[str], stdout: BinaryIO, stderr: TextIO, clock: Clock) -> int:
    """Run one operation, print its answer and return the exit code."""
    if not IS_COMPLETE:
        _note(stderr, "module_unavailable")
        return UNKNOWN_EFFECT
    try:
        return _run(arguments, stdout, stderr, clock)
    except OutputFailed:
        _note(stderr, "output_failed")
    except Exception:  # Nobody can tell what happened, and the text could be private.
        _note(stderr, "unexpected_failure")
    return UNKNOWN_EFFECT


def _main() -> int:
    if None in (sys.stdin, sys.stdout, sys.stderr):
        return UNKNOWN_EFFECT  # A file opened later would take the place of the closed stream.
    # Without a buffer nothing is left to fail while the interpreter shuts down.
    with open(sys.stdout.fileno(), "wb", buffering=0, closefd=False) as stdout:
        return main(sys.argv[1:], stdout, sys.stderr, files._now if IS_COMPLETE else str)


if __name__ == "__main__":
    try:
        sys.exit(_main())
    except KeyboardInterrupt:
        # A traceback could show private paths of the operation that was interrupted.
        raise SystemExit(130) from None
