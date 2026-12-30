#!/usr/bin/env python3
"""Pin a runtime, save and settle worker intents, guard checks and show what a resumed task has open.

Usage: python3 -I scripts/recovery.py ACTION [options] < input.json

    pin      --pin FILE
    prepare  --pin FILE --work DIR
    settle   --work DIR
    check    --pin FILE --work DIR [--limit SECONDS]
    resume   --pin FILE --work DIR --task DIR --harness NAME [--policy FILE | --no-policy]
    decide

Every call reads one JSON object and prints one. Exit codes: 0 reuse, rerun or a completed step,
1 stop, or a check without evidence that counts, 2 invalid input, 3 a needed part is unavailable.
A refusal with 2 or 3 is a `recovery_refusal` and never holds a decision. The command works only
while ORCHESTRAIL_VERIFIED_RECOVERY is `on`. It sends no provider request, and no output of it is
a grant. docs/VERIFIED-RECOVERY.md describes input, output and limits.
"""
import json
import os
import sys

EXIT_DONE, EXIT_STOP, EXIT_INVALID, EXIT_UNAVAILABLE = range(4)
SWITCH = "ORCHESTRAIL_VERIFIED_RECOVERY"


def reply(document: dict) -> None:
    """Print one JSON object. Raises OSError when nobody can read it."""
    if sys.stdout is None:
        raise OSError("no standard output")
    text = json.dumps(document, sort_keys=True, separators=(",", ":")) + "\n"
    sys.stdout.buffer.write(text.encode("utf-8"))
    sys.stdout.buffer.flush()


def refusal(action: "str | None", code: str, message: str, **facts: object) -> dict:
    return {"schema_version": 1, "kind": "recovery_refusal", "action": action, "code": code,
            "message": message, "problems": [], "operations": [], "quarantined": None, **facts}


if sys.version_info < (3, 11):
    reply(refusal(None, "interpreter-unavailable", "Python 3.11 or newer is required"))
    sys.exit(EXIT_UNAVAILABLE)

import argparse  # noqa: E402
from collections.abc import Callable, Iterator  # noqa: E402
from pathlib import Path  # noqa: E402
import re  # noqa: E402
import signal  # noqa: E402
import stat  # noqa: E402
import subprocess  # noqa: E402
from typing import Any, NoReturn  # noqa: E402

SCRIPTS = Path(__file__).resolve().parent
# A compiled file would change a pinned directory.
sys.dont_write_bytecode = True
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

Json = dict[str, Any]

MAXIMUM_INPUT_BYTES = 4 * 1024 * 1024
STATUS_SECONDS = 60
LEAF = r"T-[0-9]{2,}[a-z]?(?:-fix-[a-z0-9]+(?:-[a-z0-9]+)*)?"
LEAF_ROW = re.compile(rf"^ {{0,3}}(?:[-*+] +)?(?:\[composite\] +)?[`*]*({LEAF})[`*]*[ \t]*\|", re.MULTILINE)
TASK_STORES = ("checkpoints", "repairs")
NOT_SUPPLIED = "not_supplied"
NO_PIN = "no pin is saved: the owner of the run creates it with the action pin"
COVERAGE_REASONS = (NOT_SUPPLIED, "coverage_invalid", "coverage_unavailable")
# These refusals of the journal are mistakes in the call. Every other one is an unavailable part.
INVALID_CODES = ("helper-not-pinned", "not-a-repository", "operation-missing", "revision-conflict")


class Refused(Exception):
    """A call that ends without a decision."""

    def __init__(self, status: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status, self.code = status, code


def require(holds: bool, message: str) -> None:
    if not holds:
        raise ValueError(message)


# Input

def parsed(data: bytes) -> Any:
    """Read JSON without repeated keys and without numbers that JSON does not have."""
    def pairs(items: list[tuple[str, Any]]) -> Json:
        result = dict(items)
        require(len(result) == len(items), "an object repeats a key")
        return result

    def constant(_: str) -> NoReturn:
        raise ValueError("a number is not finite")

    try:
        return json.loads(data.decode("utf-8"), object_pairs_hook=pairs, parse_constant=constant)
    except (UnicodeError, json.JSONDecodeError, RecursionError):
        raise ValueError("expected one JSON object in UTF-8") from None


def read_input() -> Any:
    require(sys.stdin is not None, "expected one JSON object on standard input")
    data = sys.stdin.buffer.read(MAXIMUM_INPUT_BYTES + 1)
    require(len(data) <= MAXIMUM_INPUT_BYTES, "the input is too large")
    return parsed(data)


def opened(document: Any, kind: str, fields: tuple[str, ...]) -> Json:
    """Return the fields of an input of one kind without its version and kind."""
    from recovery_decision import _fields, _version
    _version(document, kind)
    _fields(document, ("schema_version", "kind", *fields))
    return {name: document[name] for name in fields}


# Pin

def saved_pin(path: Path) -> Json | None:
    """Return the pin of the run, or None when no pin was saved."""
    from recovery_runtime import _validate_pin
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        return None
    except OSError:
        raise ValueError("the pin file cannot be read") from None
    try:
        with open(descriptor, "rb", buffering=0) as file:
            data = file.read(MAXIMUM_INPUT_BYTES + 1) or b""
    except OSError:
        raise ValueError("the pin file cannot be read") from None
    require(len(data) <= MAXIMUM_INPUT_BYTES, "the pin file is too large")
    pin = parsed(data)
    _validate_pin(pin)
    return pin


def requested_rows(rows: Any) -> list[Json]:
    return sorted(({name: row[name] for name in ("component_id", "kind", "location")}
                   for row in rows), key=lambda row: row["component_id"])


def same_request(pin: Json, request: Json) -> bool:
    from recovery_decision import _text
    from recovery_runtime import _components, _requested
    _text(request["release"])
    _components(request["components"], _requested)
    return (pin["release"] == request["release"]
            and requested_rows(pin["components"]) == requested_rows(request["components"]))


def save_pin(path: Path, pin: Json) -> None:
    """Publish the pin as a whole and never over another file."""
    from recovery_records import _encoded, _publish
    try:
        is_new = _publish(path.parent, path.name, _encoded(pin))
    except OSError:
        raise Refused(EXIT_UNAVAILABLE, "not-saved", "the pin cannot be saved") from None
    if not is_new:
        raise Refused(EXIT_UNAVAILABLE, "busy", "another call saved a pin at the same time")


def pin_action(options: argparse.Namespace, document: Any) -> tuple[int, Json]:
    from recovery_records import HELPER, utc_now
    from recovery_runtime import create_pin, probe_version
    request = opened(document, "recovery_pin_request", ("release", "components"))
    saved = saved_pin(options.pin)
    if saved is not None:
        if not same_request(saved, request):
            raise Refused(EXIT_INVALID, "pin-exists", "the run already has another pin")
        return EXIT_DONE, saved
    pin = create_pin(request["components"], release=request["release"], now=utc_now(),
                     probe=probe_version)
    if not any(row["kind"] == "helper" and row["location"] == str(HELPER)
               for row in pin["components"]):
        raise Refused(EXIT_INVALID, "helper-not-pinned",
                      "the pin does not name the verification helper beside this command")
    save_pin(options.pin, pin)
    return EXIT_DONE, pin


def pinned_runtime(path: Path) -> Json:
    """Return the pin and the helper files that this process uses, as the journal expects them."""
    from delivery_controller import program_paths
    pin = saved_pin(path)
    return {"pin": pin, "loaded": {} if pin is None else program_paths(pin)}


# Workers and checks

def journal_request(options: argparse.Namespace, document: Any, kind: str,
                    fields: tuple[str, ...]) -> Json:
    own = tuple(name for name in fields if name not in ("pin", "loaded"))
    return {**opened(document, kind, own), **pinned_runtime(options.pin)}


def explained(result: Json, request: Json) -> Json:
    """Say how a run gets its pin when there is none. No action but `pin` creates one."""
    return result if request["pin"] is not None else {**result, "message": NO_PIN}


def decided(decision: Json) -> int:
    return EXIT_STOP if decision["decision"] == "stop" else EXIT_DONE


def prepare_action(options: argparse.Namespace, document: Any) -> tuple[int, Json]:
    import recovery_records
    request = journal_request(options, document, "recovery_worker_request",
                              recovery_records._WORKER_FIELDS)
    result = recovery_records.prepare_operation(options.work, request)
    return decided(result["decision"]), explained(result, request)


def settle_action(options: argparse.Namespace, document: Any) -> tuple[int, Json]:
    from recovery_records import settle_operation
    request = opened(document, "recovery_settlement",
                     ("identity", "expected_revision", "state", "evidence"))
    return EXIT_DONE, settle_operation(options.work, *request.values())


def check_action(options: argparse.Namespace, document: Any) -> tuple[int, Json]:
    import recovery_records
    request = journal_request(options, document, "recovery_check_request",
                              recovery_records._CHECK_FIELDS)
    result = recovery_records.run_check(options.work, request, limit=options.limit)
    counts = result["evidence"] == "current" and result["blocker"] is None
    return EXIT_DONE if counts else EXIT_STOP, explained(result, request)


def decide_action(_: argparse.Namespace, document: Any) -> tuple[int, Json]:
    from recovery_decision import decide
    decision = decide(document)
    return decided(decision), decision


# Resume

def missing(reason: str) -> Json:
    return {"document": None, "digest": None, "reason": reason}


def supplied(document: Any) -> Json:
    from recovery_resume import _digest
    return {"document": document, "digest": _digest(document), "reason": None}


def status_of(script: str, *arguments: str) -> Json:
    """Return what a read-only status command prints, also when it refuses."""
    try:
        answer = subprocess.run([sys.executable, "-I", "-B", str(SCRIPTS / script), *arguments],
                                stdin=subprocess.DEVNULL, capture_output=True, timeout=STATUS_SECONDS)
        return supplied(parsed(answer.stdout))
    except (OSError, ValueError, subprocess.SubprocessError):
        return missing(f"{script} gave no answer")


def listed(directory: Path) -> list[str] | None:
    """Return the names in a directory, or None only if nothing exists under its name.

    Everything else raises OSError: a closed directory, a file in its place and also a link.
    """
    try:
        if not stat.S_ISDIR(directory.lstat().st_mode):
            raise NotADirectoryError(directory)
        return sorted(os.listdir(directory))
    except FileNotFoundError:
        return None


def is_readable_task(task: Path) -> bool:
    """Look into every directory, because the status commands take a closed one for an empty one."""
    def refuse(error: OSError) -> NoReturn:
        raise error

    try:
        for store in TASK_STORES:
            for name in listed(task / store) or []:
                if "." not in name:  # Every part of a store is a directory, and a file has a suffix.
                    listed(task / store / name)
        for _ in os.walk(task, onerror=refuse):
            pass
    except OSError:
        return False
    return True


def task_text(task: Path) -> str | None:
    try:
        return (task / "state.md").read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None


def leaves_of(text: str | None, checkpoint: Json) -> list[str]:
    """Name every leaf of the progress list, in any form of a list row, and of the checkpoints."""
    found = set(LEAF_ROW.findall(text or ""))
    events = checkpoint["document"].get("events") if isinstance(checkpoint["document"], dict) else None
    for event in events if isinstance(events, list) else []:
        attempt = event.get("attempt_id") if isinstance(event, dict) else None
        match = re.match(rf"({LEAF})\.", attempt) if isinstance(attempt, str) else None
        if match:
            found.add(match[1])
    return sorted(found)


def classification_of(task: Path, status: Json) -> Json:
    """Return the last classification of the episode that the ledger shows."""
    document = status["document"]
    episode = document.get("episode") if isinstance(document, dict) else None
    name = episode.get("episode_id") if isinstance(episode, dict) else None
    if not isinstance(name, str) or re.fullmatch(rf"{LEAF}\.E[1-9][0-9]*", name) is None:
        return missing("no classification")
    directory = task / "repairs/classifications"
    try:
        numbers = [int(match[1]) for entry in listed(directory) or []
                   if (match := re.fullmatch(rf"{re.escape(name)}\.C([1-9][0-9]*)\.json", entry))]
        if not numbers:
            return missing("no classification")
        return supplied(parsed((directory / f"{name}.C{max(numbers)}.json").read_bytes()))
    except (OSError, ValueError):
        return supplied({"problem": "the classification cannot be read"})


def specification_of(root: Path, text: str) -> str | None:
    """Return the specification of a task as a path below the work tree, or None if it names none.

    A delivery accepts only physical paths, so a path that leads through a link below the root names
    none. The root itself may be named through a link.
    """
    from finalization_support import Refusal, field
    try:
        value = field(text, "spec_path", top=True)
    except Refusal:
        return None
    if not value:
        return None
    path = Path(os.path.normpath(root / value))
    above = next((place for place in path.parents
                  if place.exists() and os.path.samefile(place, root)), None)
    if above is None:
        return None
    name = path.relative_to(above)
    if os.path.realpath(root / value) != str(root / name) or (root / name).is_symlink():
        return None  # A link that leads back to itself resolves to its own path.
    return name.as_posix()


def fitting_delivery(root: Path, text: str | None, records: list[Json]) -> Json | None:
    """Return the delivery of the specification of a task, or None if it never had one.

    Raises ValueError when the task or the records do not show which one it is.
    """
    from delivery_locks import spec_identity, spec_locations
    from delivery_state import Work, touches_specification
    name = None if text is None else specification_of(root, text)
    require(name is not None, "the task names no specification")
    assert name is not None
    found = [record for record in records
             if touches_specification(Work("write", root, spec=name), record)]
    if not found:
        require(any(os.path.lexists(root / place) for place in spec_locations(spec_identity(name))),
                "the specification of the task does not exist")
        return None
    live = [record for record in found if "abandonment" not in record] or found
    require(len(live) == 1, "several deliveries fit")
    return live[0]


def delivery_of(root: Path, common: Path, text: str | None) -> Json:
    """Return the delivery of the task, and `missing` only when there never was one.

    What cannot be read or told apart is supplied as a document that cannot be used. It may hide
    an open request, which concerns every role.
    """
    from delivery_state import GATE_DIRECTORY, Blocked, load_filed_record
    place = common / GATE_DIRECTORY
    try:
        records = [load_filed_record(place / name) for name in listed(place) or []
                   if name.endswith(".json")]
        record = fitting_delivery(root, text, records) if records else None
    except (Blocked, OSError, ValueError):
        return supplied({"problem": "the delivery of the task cannot be determined"})
    return missing("never_started") if record is None else supplied(record)


def journal_of(options: argparse.Namespace, request: Json) -> Json:
    from recovery_records import JournalRefused, list_operations
    try:
        return supplied(list_operations(options.work, project_id=request["project_id"],
                                        task_id=request["task_id"]))
    except JournalRefused as error:
        if error.code == "not-a-repository":
            raise
        return missing(error.code)
    except OSError:
        return missing("store-unsafe")


def runtime_of(path: Path) -> Json:
    """Measure the runtime. A damaged pin is a hold, because it must not hide a read-back."""
    from recovery_runtime import measure, probe_version
    try:
        found = pinned_runtime(path)
        return supplied(measure(found["pin"], probe_version, found["loaded"]))
    except ValueError:
        return missing("pin_unusable")


def coverage_of(value: Any) -> Json:
    from recovery_decision import _fields
    _fields(value, ("document", "reason"))
    if value["document"] is None:
        require(value["reason"] in COVERAGE_REASONS, f"expected one of {COVERAGE_REASONS}")
        return missing(value["reason"])
    require(value["reason"] is None, "a coverage record has no reason")
    return supplied(value["document"])


def grants_of(rows: Any) -> dict[tuple[str, str], Json]:
    """Return the grants of the caller by operation and target."""
    from recovery_decision import _validate_grant
    require(isinstance(rows, list), "expected a list of grants")
    result = {}
    for row in rows:
        _validate_grant(row)
        require(row is not None, "expected a grant")
        name = (row["operation"], row["target"])
        require(name not in result, "two grants are for one operation and target")
        result[name] = row
    return result


def saved_records(delivery: Json, journal: Json, request: Json) -> Iterator[Json]:
    """Yield every valid record of the task. The projection reports the other ones."""
    from recovery_decision import validate_record
    rows = list(journal["document"] or [])
    operations = (delivery["document"] or {}).get("recovery_operations")
    if isinstance(operations, dict):
        rows += operations.values()
    for row in rows:
        try:
            validate_record(row)
        except ValueError:
            continue
        if all(row["identity"][name] == request[name] for name in ("project_id", "task_id")):
            yield row


def requests_of(records: dict[str, Json], request: Json, grants: dict[tuple[str, str], Json],
                runtime: Json) -> list[Json]:
    """Return the facts of every operation that is open or was proven to have had no effect."""
    from recovery_decision import SNAPSHOT_FIELDS
    from recovery_records import _input_changes, _used_grants, utc_now
    from recovery_resume import _Attempts, _request_of
    groups: dict[str, list[str]] = {}
    for key in sorted(records, key=lambda name: (records[name]["prepared_at"], name)):
        groups.setdefault(_request_of(records[key]), []).append(key)
    result = []
    for keys in groups.values():
        attempts = _Attempts(keys, records)
        for record in (records[key] for key in keys):
            if record["state"] == "applied":
                continue
            operation = record["operation"]
            is_check = operation["type"] == "check"
            review = [row for row in records.values() if row["operation"]["type"] == "check"
                      and row["review"] == record["review"]]
            result.append({
                "schema_version": 1, "kind": "recovery_request", "project_id": request["project_id"],
                "operation": operation, "record": record, "used_grant_ids":
                _used_grants([row for row in records.values() if row is not record]),
                "snapshot": dict.fromkeys(SNAPSHOT_FIELDS, {"value": None, "reason": NOT_SUPPLIED}),
                "policy_generation": request["policy_generation"], "runtime": runtime["document"],
                "receipt": None,
                "grants": {"submit": grants.get(("submit", operation["target"])),
                           "read_back": grants.get(("read-back", operation["target"]))},
                "counters": {"launches": attempts.launches if is_check else 0,
                             "attempts": len(keys) + attempts.lost,
                             "input_changes": _input_changes(
                                 sorted(review, key=lambda row: row["prepared_at"]),
                                 record["snapshot"], record["policy_generation"]) if is_check else 0},
                "purpose": request["purpose"], "new_risk": False, "now": utc_now(),
                "remaining_reservation": request["remaining_reservation"]})
    return result


def resume_action(options: argparse.Namespace, document: Any) -> tuple[int, Json]:
    from recovery_decision import PURPOSES, _amount, _choice, _observation, _positive, _text
    from recovery_decision import operation_key
    from recovery_records import _repository
    from recovery_resume import project
    request = opened(document, "recovery_resume_request", (
        "project_id", "task_id", "policy_generation", "purpose", "remaining_reservation", "grants",
        "coverage"))
    _text(request["project_id"])
    _text(request["task_id"])
    _observation(request["policy_generation"], _positive)
    _choice(request["purpose"], PURPOSES)
    _observation(request["remaining_reservation"], _amount)
    grants, coverage = grants_of(request["grants"]), coverage_of(request["coverage"])
    root, common = _repository(options.work)
    task = Path(os.path.realpath(options.task))
    require(task.is_dir() and task.is_relative_to(root), "expected a task directory below --work")
    text = task_text(task)
    closed = None if is_readable_task(task) else supplied(
        {"problem": "a directory of the task cannot be read"})
    checkpoint = closed or status_of("controller-step.py", "reconcile", "--work", str(root),
                                     "--task", str(task))
    policy = (["--policy", str(options.policy)] if options.policy
              else ["--no-policy"] if options.no_policy else [])
    repair = []
    for leaf in leaves_of(text, checkpoint):
        status = closed or status_of("repair-episode.py", "status", "--work", str(root), "--task",
                                     str(task), "--leaf", leaf, "--harness", options.harness, *policy)
        repair.append({"leaf_id": leaf, "status": status,
                       "classification": classification_of(task, status)})
    delivery, journal = delivery_of(root, common, text), journal_of(options, request)
    runtime = runtime_of(options.pin)
    records = {operation_key(row["identity"]): row
               for row in saved_records(delivery, journal, request)}
    return EXIT_DONE, project({
        "schema_version": 1, "kind": "recovery_documents", "project_id": request["project_id"],
        "task_id": request["task_id"], "checkpoint": checkpoint, "delivery": delivery,
        "journal": journal, "coverage": coverage, "runtime": runtime, "repair": repair,
        "requests": requests_of(records, request, grants, runtime)})


# Command line

ACTIONS: dict[str, tuple[Callable[[argparse.Namespace, Any], tuple[int, Json]], tuple[str, ...]]] = {
    "pin": (pin_action, ("pin",)),
    "prepare": (prepare_action, ("pin", "work")),
    "settle": (settle_action, ("work",)),
    "check": (check_action, ("pin", "work", "limit")),
    "resume": (resume_action, ("pin", "work", "task", "harness", "policy")),
    "decide": (decide_action, ())}


class Parser(argparse.ArgumentParser):
    def error(self, message: str) -> NoReturn:
        raise ValueError("the action or its options are not valid")


def absolute(value: str) -> Path:
    if not os.path.isabs(value) or "\0" in value:
        raise ValueError
    return Path(value)


def arguments(values: list[str]) -> tuple[str, argparse.Namespace]:
    require(bool(values) and values[0] in ACTIONS, f"expected one of the actions {tuple(ACTIONS)}")
    names = ACTIONS[values[0]][1]
    parser = Parser(allow_abbrev=False, add_help=False)
    for name in ("pin", "work", "task"):
        if name in names:
            parser.add_argument(f"--{name}", type=absolute, required=True)
    if "limit" in names:
        from recovery_records import CHECK_SECONDS
        parser.add_argument("--limit", type=float, default=CHECK_SECONDS)
    if "harness" in names:
        parser.add_argument("--harness", choices=("claude", "codex"), required=True)
        group = parser.add_mutually_exclusive_group()
        group.add_argument("--policy", type=absolute)
        group.add_argument("--no-policy", action="store_true")
    return values[0], parser.parse_args(values[1:])


def answer(values: list[str]) -> tuple[int, Json]:
    """Return the exit code and the one object to print."""
    action = values[0] if values and values[0] in ACTIONS else None
    if os.environ.get(SWITCH) != "on":
        return EXIT_UNAVAILABLE, refusal(action, "switched-off", f"{SWITCH} is not on")
    try:
        name, options = arguments(values)
        return ACTIONS[name][0](options, read_input())
    except Refused as error:
        return error.status, refusal(action, error.code, str(error))
    except ImportError:
        return EXIT_UNAVAILABLE, refusal(action, "part-unavailable", "a file of the command is missing")
    except ValueError as error:
        return EXIT_INVALID, refusal(action, "invalid-input", str(error))
    except Exception as error:
        journal = sys.modules.get("recovery_records")
        if journal is None or not isinstance(error, journal.JournalRefused):
            return EXIT_UNAVAILABLE, refusal(action, "failed", "the call ended without a result")
        status = EXIT_INVALID if error.code in INVALID_CODES else EXIT_UNAVAILABLE
        return status, refusal(action, error.code, str(error), problems=error.problems,
                               operations=error.operations, quarantined=error.quarantined)


def main(values: list[str] | None = None) -> int:
    # An inherited setting would hide the exit codes of the programs that a call starts.
    signal.signal(signal.SIGCHLD, signal.SIG_DFL)
    status, document = answer(sys.argv[1:] if values is None else values)
    try:
        reply(document)
    except (OSError, ValueError):
        return EXIT_UNAVAILABLE
    return status


if __name__ == "__main__":
    code = main()
    if code == EXIT_UNAVAILABLE and sys.stdout is not None:
        # What could not be written is not tried again at the end of the process.
        os.dup2(os.open(os.devnull, os.O_WRONLY), 1)
    sys.exit(code)
