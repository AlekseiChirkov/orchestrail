#!/usr/bin/env python3
"""Run one unittest program as `__main__` and record each test of its outermost run.

The test runner starts every `unittest` unit (or shard of one) through this bootstrap:

    <python> <the unit's interpreter flags> scripts/run_tests_unit.py \\
        --records <file> [--shard k/N] -- <source> [argument ...]

Contract:
- The program sees what direct execution with the same interpreter flags would show:
  `sys.argv` is `[<source>, argument ...]`; `sys.path[0]` is the source's directory, or is
  left alone when the flags put no script directory on the import path (`-I`, `-P` or
  `PYTHONSAFEPATH`); `__file__` and the code's file name are the source joined to the
  working directory without normalization, as direct execution sets them. The source runs
  as a fresh `__main__` module with the globals `runpy.run_path` gives a source file
  (`__package__` empty, no loader, spec or cached file), but without its replacement of
  `sys.argv[0]`. Coverage identities and shard selection use the source as written.
- Only the first `unittest.TextTestRunner.run` call of the process (the outermost run) is
  instrumented. Its suite is flattened in order and, for a shard, reduced to the tests whose
  coverage identity's SHA-256 digest, read from its first eight hexadecimal digits, is
  congruent to k modulo N. Runner calls made while or after it runs, such as nested runners
  inside a test, are neither filtered nor recorded.
- The record file is created before the program starts. After each test of the outermost run
  stops, one JSON line `{"id", "outcome", "duration_seconds"}` is appended and flushed;
  outcome is `pass`, `fail`, `error` or `skip`. A failing or erroring subtest makes its test
  `fail` or `error`, an expected failure is `pass` and an unexpected success is `fail`.
- `read_records` and `coverage_identity` are shared with the engine: the reader merges lines
  with the same id into one record with the worst outcome (`error`, `fail`, `skip`, `pass`)
  and reports whether every line was complete.

Exit codes: the program's own exit status (a shard that selects no test of a non-empty
suite exits 0 although `unittest.main` reports that no test ran); 2 for a usage error or a
source that cannot be opened. Standalone; Python 3.11+ standard library only.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import io
import re
import sys
import time
import types
from typing import Any, Callable, Iterator, TextIO
import unittest


OUTCOME_SEVERITY = {"pass": 0, "skip": 1, "fail": 2, "error": 3}
MAIN_PREFIX = "__main__."
NO_TESTS_EXIT_CODE = 5
SHARD_PATTERN = re.compile(r"^(0|[1-9][0-9]*)/([1-9][0-9]*)$")


def coverage_identity(source: str, test_id: str) -> str:
    """Return the coverage identity `<source>::<id without a leading "__main__.">`."""
    return f"{source}::{test_id.removeprefix(MAIN_PREFIX)}"


def shard_of(identity: str, shards: int) -> int:
    """Return the shard index that the identity's SHA-256 digest selects among `shards`."""
    return int(hashlib.sha256(identity.encode("utf-8")).hexdigest()[:8], 16) % shards


def _parse_record(line: bytes) -> dict[str, Any] | None:
    """Return one record line as a record, or None when it is not a complete record."""
    try:
        record = json.loads(line.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        return None
    if not isinstance(record, dict) or set(record) != {"id", "outcome", "duration_seconds"}:
        return None
    duration = record["duration_seconds"]
    if (not isinstance(record["id"], str) or record["outcome"] not in OUTCOME_SEVERITY
            or isinstance(duration, bool) or not isinstance(duration, (int, float)) or duration < 0):
        return None
    return record


def read_records(path: str | os.PathLike[str]) -> tuple[list[dict[str, Any]], bool]:
    """Read a record file, merging lines with the same id into the worst outcome.

    Returns the records in the order their ids first appear and whether every line was a
    complete record; a truncated or malformed line is left out and makes the flag false.
    Raises OSError when the file cannot be read.
    """
    lines = Path(path).read_bytes().split(b"\n")
    complete = lines.pop() == b""
    merged: dict[str, dict[str, Any]] = {}
    for line in lines:
        record = _parse_record(line)
        if record is None:
            complete = False
            continue
        current = merged.get(record["id"])
        if current is None:
            merged[record["id"]] = dict(record)
            continue
        if OUTCOME_SEVERITY[record["outcome"]] > OUTCOME_SEVERITY[current["outcome"]]:
            current["outcome"] = record["outcome"]
        current["duration_seconds"] += record["duration_seconds"]
    return list(merged.values()), complete


def _flatten(test: unittest.TestSuite | unittest.TestCase) -> Iterator[unittest.TestCase]:
    if isinstance(test, unittest.TestSuite):
        for item in test:
            yield from _flatten(item)
    else:
        yield test


class Recorder:
    """Instruments the outermost runner call and writes one record per stopped test."""

    def __init__(self, stream: TextIO, source: str, shard: tuple[int, int] | None) -> None:
        self.stream = stream
        self.source = source
        self.shard = shard
        self.claimed = False
        self.emptied_by_shard = False
        self.current: dict[str, Any] | None = None

    def select(self, test: unittest.TestSuite | unittest.TestCase) -> unittest.TestSuite:
        tests = list(_flatten(test))
        if self.shard is not None:
            index, count = self.shard
            selected = [case for case in tests
                        if shard_of(coverage_identity(self.source, case.id()), count) == index]
            self.emptied_by_shard = bool(tests) and not selected
            tests = selected
        return unittest.TestSuite(tests)

    def write(self, test_id: str, outcome: str, duration: float) -> None:
        record = {"id": test_id, "outcome": outcome, "duration_seconds": round(max(duration, 0.0), 6)}
        self.stream.write(json.dumps(record, ensure_ascii=False) + "\n")
        self.stream.flush()

    def start(self, test: unittest.TestCase) -> None:
        self.current = {"id": test.id(), "outcome": "pass", "started": time.perf_counter()}

    def observe(self, test: unittest.TestCase, outcome: str) -> None:
        if self.current is None:
            # An error outside any test, such as a failing class or module fixture.
            self.write(test.id(), outcome, 0.0)
            return
        if OUTCOME_SEVERITY[outcome] > OUTCOME_SEVERITY[self.current["outcome"]]:
            self.current["outcome"] = outcome

    def stop(self) -> None:
        if self.current is not None:
            current, self.current = self.current, None
            self.write(current["id"], current["outcome"], time.perf_counter() - current["started"])

    def attach(self, result: unittest.TestResult) -> unittest.TestResult:
        """Wrap the result's reporting methods so that they also feed this recorder."""

        def wrap(name: str, before: Callable[..., None] | None = None,
                 after: Callable[..., None] | None = None) -> None:
            original = getattr(result, name)

            def method(*arguments: Any, **keywords: Any) -> Any:
                if before is not None:
                    before(*arguments, **keywords)
                value = original(*arguments, **keywords)
                if after is not None:
                    after(*arguments, **keywords)
                return value

            setattr(result, name, method)

        def sub_test(test: unittest.TestCase, subtest: unittest.TestCase, error: Any) -> None:
            if error is not None:
                failed = issubclass(error[0], test.failureException)
                self.observe(test, "fail" if failed else "error")

        wrap("startTest", before=self.start)
        wrap("stopTest", after=lambda *_: self.stop())
        wrap("addFailure", before=lambda test, *_: self.observe(test, "fail"))
        wrap("addError", before=lambda test, *_: self.observe(test, "error"))
        wrap("addSkip", before=lambda test, *_: self.observe(test, "skip"))
        wrap("addUnexpectedSuccess", before=lambda test, *_: self.observe(test, "fail"))
        wrap("addSubTest", before=sub_test)
        return result

    def install(self) -> None:
        """Instrument the first `TextTestRunner.run` call of the process."""
        original_run = unittest.TextTestRunner.run
        recorder = self

        def run(runner: unittest.TextTestRunner, test: Any) -> unittest.TestResult:
            if recorder.claimed:
                return original_run(runner, test)
            recorder.claimed = True
            make_result = runner._makeResult
            runner._makeResult = lambda: recorder.attach(make_result())  # type: ignore[method-assign]
            try:
                return original_run(runner, recorder.select(test))
            finally:
                del runner._makeResult

        unittest.TextTestRunner.run = run  # type: ignore[method-assign]


def parse_shard(value: str) -> tuple[int, int]:
    match = SHARD_PATTERN.match(value)
    if match is None or int(match.group(1)) >= int(match.group(2)):
        raise argparse.ArgumentTypeError(f"expected k/N with 0 <= k < N, got {value!r}")
    return int(match.group(1)), int(match.group(2))


def parse_command_line(arguments: list[str]) -> tuple[argparse.Namespace, str, list[str]]:
    parser = argparse.ArgumentParser(
        prog="run_tests_unit.py",
        usage="%(prog)s --records <file> [--shard k/N] -- <source> [argument ...]",
        description="Run a unittest program as __main__ and record its outermost tests.",
    )
    parser.add_argument("--records", required=True, help="record file to create")
    parser.add_argument("--shard", type=parse_shard, help="run only shard k of N")
    if "--" not in arguments:
        parser.error("expected -- followed by the source")
    separator = arguments.index("--")
    options = parser.parse_args(arguments[:separator])
    program = arguments[separator + 1:]
    if not program:
        parser.error("expected the source after --")
    return options, program[0], program[1:]


def run_as_main(path: str) -> None:
    """Execute a source file as a fresh `__main__` module whose `__file__` is `path`.

    Direct execution joins a relative script path to the working directory without
    normalizing it, so `__file__` stays valid after the program changes directory.
    `runpy.run_path` would set `__file__` the same way but also replace `sys.argv[0]` with
    the path, so the module is run here with the globals `runpy.run_path` gives a source file.
    """
    with io.open_code(path) as stream:
        code = compile(stream.read(), path, "exec", dont_inherit=True)
    module = types.ModuleType("__main__")
    module.__dict__.update(__file__=path, __cached__=None, __doc__=None, __loader__=None,
                           __package__="", __spec__=None)
    previous = sys.modules.get("__main__")
    sys.modules["__main__"] = module
    try:
        exec(code, module.__dict__)
    finally:
        if previous is None:
            del sys.modules["__main__"]
        else:
            sys.modules["__main__"] = previous


def main(arguments: list[str]) -> None:
    options, source, program_arguments = parse_command_line(arguments)
    if not os.path.isfile(source):
        print(f"{sys.executable}: can't open file {os.path.abspath(source)!r}: "
              "[Errno 2] No such file or directory", file=sys.stderr)
        raise SystemExit(2)
    if not sys.flags.safe_path:
        sys.path[0] = os.path.dirname(os.path.realpath(source))
    sys.argv = [source, *program_arguments]
    with open(options.records, "w", encoding="utf-8") as stream:
        recorder = Recorder(stream, source, options.shard)
        recorder.install()
        try:
            run_as_main(os.path.join(os.getcwd(), source))
        except SystemExit as stop:
            if recorder.emptied_by_shard and stop.code == NO_TESTS_EXIT_CODE:
                raise SystemExit(0) from None
            raise


if __name__ == "__main__":
    main(sys.argv[1:])
