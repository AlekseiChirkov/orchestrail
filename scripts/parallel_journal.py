"""Single-writer evidence store. A caller owns the project lease and all external effects."""

from __future__ import annotations

import fcntl
import json
import os
import re
import stat
from contextlib import ExitStack
from copy import deepcopy
from pathlib import Path
from tempfile import mkstemp
from uuid import UUID

from parallel_evidence import canonical, digest, named, require, sha

STOP = "reconciliation-required"
KINDS = frozenset(
    "dispatch green-authorize ref-update checkout-apply project-state push draft-pr promote-pr retarget-pr".split()
)
TRANSITIONS = {
    "reserved": {"running"},
    "running": {"red-paused"},
    "red-paused": {"implementing"},
    "implementing": {"submitted"},
    "submitted": {"candidate"},
    "candidate": {"integrating"},
    "integrating": {"accepted"},
    "quarantined": set(),
    "accepted": set(),
    "halted": set(),
}
GATES = {
    "reserved": {"running"},
    "running": {"pass", "fail"},
    "quarantined": set(),
    "halted": set(),
    "pass": set(),
    "fail": set(),
}
TERMINAL = {"accepted", "halted", "pass", "fail"}
MODELS = {"spec-run": "parallel-stack-v1", "execution": "checkout-v1"}
REASONS = frozenset(
    "owner-disabled rollout-disabled legacy repair-policy-serial unsupported-stack-order "
    "checkout-ineligible capability-unverified capacity-insufficient no-independent-pair "
    "parallel-ready reconciliation-required".split()
)


def initial(plan, task, entry, run_id, coordinator, time, repositories, decision):
    return dict(
        schema_version=1,
        revision=0,
        run_id=run_id,
        task=task,
        entry_point=entry,
        plan_revision=plan["plan_revision"],
        evidence_revision=plan["evidence_revision"],
        contract_revision=plan["contract_revision"],
        branch_model=MODELS[entry],
        mode=decision["mode"],
        reason=decision["reason"],
        coordinator=coordinator,
        repositories=repositories,
        attempts={},
        gate_attempts={},
        receipts={},
        pending=None,
        operations={},
        observations=[dict(index=0, time=time, kind="mode", subject=run_id, **decision)],
        started_at=time,
        ended_at=None,
        stop=None,
    )


def identity(value):
    require(isinstance(value, str) and str(UUID(value)) == value, STOP)


def operation(op):
    identity(op["id"])
    require(
        op["kind"] in KINDS
        and op["target"]
        and op["subject"]
        and op["new"] is not None
        and "old" in op
        and isinstance(op["artifacts"], list)
        and all(map(sha, op["artifacts"])),
        STOP,
    )
    if op["kind"] == "checkout-apply":
        require(op["paths"] and all({"path", "old", "new"} <= row.keys() for row in op["paths"]), STOP)


def intent(doc, op):
    operation(op)
    if op["id"] in doc["operations"]:
        require(doc["operations"][op["id"]]["digest"] == digest(op), STOP)
        return doc
    if doc["pending"] is not None:
        require(doc["pending"] == op, STOP)
        return doc
    return doc | dict(revision=doc["revision"] + 1, pending=deepcopy(op))


def finish(doc, op, result):
    record = dict(intent=deepcopy(op), digest=digest(op), result=result)
    if op["id"] in doc["operations"]:
        require(doc["operations"][op["id"]] == record, STOP)
        return doc
    require(doc["pending"] == op and result is not None, STOP)
    return doc | dict(
        revision=doc["revision"] + 1, pending=None, operations=doc["operations"] | {op["id"]: record}
    )


def attempts(doc, prior, key, table):
    old = prior[key] if prior else {}
    require(old.keys() <= doc[key].keys(), STOP)
    active = set()
    ordinals = set()
    for token, row in doc[key].items():
        identity(token)
        state = row["state"]
        require(
            token == row["id"]
            and state in table
            and named(row["workspace"])
            and {"dispatch", "validator", "deadline_at", "started_at", "ended_at"} <= row.keys(),
            STOP,
        )
        subject = row["leaf" if key == "attempts" else "gate"]
        if state not in TERMINAL:
            require(subject not in active, STOP)
            active.add(subject)
        if key == "attempts":
            ordinal = (subject, row["number"])
            require(ordinal not in ordinals, STOP)
            ordinals.add(ordinal)
        fixed = {"id", "workspace"}
        if key == "attempts":
            fixed.update(
                "leaf number repository description_digest inputs claims base_commit base_tree".split()
            )
            require(
                fixed <= row.keys()
                and row["repository"] in doc["repositories"]
                and type(row["number"]) is int
                and row["number"] > 0
                and row["reservation"] in {"held", "parked", "released"}
                and {
                    "worker",
                    "candidate_ref",
                    "red_gate",
                    "handoff",
                    "commit",
                    "tree",
                    "checkpoint",
                    "accepted_receipt",
                    "failure",
                }
                <= row.keys(),
                STOP,
            )
            if state in {"implementing", "submitted", "candidate", "integrating", "accepted"}:
                gate = row["red_gate"]
                require(gate and gate["operation"] in doc["operations"], STOP)
                authorization = doc["operations"][gate["operation"]]
                op = authorization["intent"]
                require(
                    op["kind"] == "green-authorize"
                    and op["subject"] == token
                    and authorization["result"] == gate["operation"]
                    and sha(gate["handoff"])
                    and gate["checkpoint"] == row["checkpoint"]
                    and op["new"] == dict(checkpoint=gate["checkpoint"], handoff=gate["handoff"]),
                    STOP,
                )
            if state == "accepted":
                receipt = doc["receipts"][row["accepted_receipt"]]
                require(
                    receipt["kind"] == "integrated"
                    and receipt["verdict"] == "pass"
                    and receipt["attempt"] == token
                    and receipt["subject"] == row["leaf"],
                    STOP,
                )
            elif state != "halted":
                require(
                    row["reservation"] == "held" or state == "candidate" and row["reservation"] == "parked",
                    STOP,
                )
        else:
            fixed.update(["gate", "tuple_digest"])
            require(sha(row["tuple_digest"]) and "receipt" in row, STOP)
            if state in {"pass", "fail"}:
                receipt = doc["receipts"][row["receipt"]]
                require(
                    receipt["kind"] == "composite"
                    and receipt["attempt"] == token
                    and receipt["subject"] == row["gate"]
                    and receipt["verdict"] == state
                    and digest(receipt["inputs"]) == row["tuple_digest"],
                    STOP,
                )
        if token not in old:
            require(not prior or state == "reserved", STOP)
            continue
        previous = old[token]
        stage = previous["state"]
        require(all(row[k] == previous[k] for k in fixed), STOP)
        if stage in TERMINAL:
            require(row == previous, STOP)
        elif stage == "quarantined":
            require(
                state == "quarantined"
                or sha(row.get("reconciliation"))
                and state in {"halted", previous["prior_state"]},
                STOP,
            )
        elif state == "quarantined":
            require(row["prior_state"] == stage, STOP)
        else:
            require(state in table[stage] | {stage, "halted"}, STOP)
        if previous.get("red_gate"):
            require(previous["red_gate"] == row["red_gate"], STOP)


def validate(doc, prior=None):
    identity(doc["run_id"])
    require(
        type(doc["schema_version"]) is int
        and doc["schema_version"] == 1
        and doc["branch_model"] == MODELS[doc["entry_point"]]
        and type(doc["revision"]) is int
        and doc["revision"] >= 0
        and doc["mode"] in {"parallel", "serial"}
        and doc["reason"] in REASONS
        and named(doc["coordinator"])
        and type(doc["started_at"]) is int
        and {"ended_at", "stop"} <= doc.keys()
        and all(sha(doc[k]) for k in ("plan_revision", "contract_revision", "evidence_revision")),
        STOP,
    )
    if prior:
        require(prior["repositories"].keys() == doc["repositories"].keys(), STOP)
    for name, repo in doc["repositories"].items():
        if prior:
            old = prior["repositories"][name]
            fixed = {"name", "checkout", "base_ref", "base_commit", "base_tree"}
            if doc["entry_point"] == "execution":
                fixed.update({"head", "index"})
            require(
                all(old[k] == repo[k] for k in fixed)
                and old["position"] <= repo["position"] <= old["position"] + 1
                and repo["units"][: old["position"]] == old["units"][: old["position"]],
                STOP,
            )
        require(
            repo["name"] == name
            and named(repo["checkout"])
            and "base_ref" in repo
            and 0 <= repo["position"] <= len(repo["units"])
            and len(repo["units"]) == len(set(repo["units"])),
            STOP,
        )
        length = len(repo["base_commit"])
        require(
            length in (40, 64)
            and all(
                len(repo[k]) == length and re.fullmatch("[0-9a-f]+", repo[k])
                for k in ("base_commit", "base_tree", "commit", "tree")
            ),
            STOP,
        )
        if doc["entry_point"] == "execution":
            require(repo["head"] == repo["base_commit"] and sha(repo["index"]), STOP)
    for rid, row in doc["receipts"].items():
        require(
            rid == digest(row)
            and row["kind"] in {"candidate", "integrated", "composite", "anchor"}
            and row["verdict"] in {"pass", "fail"}
            and row["checks"]
            and {"subject", "attempt", "inputs", "commit", "tree", "role", "profile"} <= row.keys(),
            STOP,
        )
        checks = row["checks"]
        require(
            isinstance(checks, list)
            and [check["id"] for check in checks] == row["inputs"]["checks"]
            and all(
                sha(check["id"]) and sha(check["artifact"]) and check["status"] in {"pass", "fail"}
                for check in checks
            )
            and (row["verdict"] == "fail" or all(check["status"] == "pass" for check in checks)),
            STOP,
        )
    for key, row in doc["operations"].items():
        identity(key)
        operation(row["intent"])
        require(
            row["intent"]["id"] == key
            and row["digest"] == digest(row["intent"])
            and row["result"] is not None,
            STOP,
        )
    if doc["pending"] is not None:
        operation(doc["pending"])
        require(doc["pending"]["id"] not in doc["operations"], STOP)
    for index, event in enumerate(doc["observations"]):
        require(
            event["index"] == index
            and named(event["subject"])
            and "time" in event
            and event["kind"]
            in {
                "mode",
                "role-start",
                "role-exit",
                "role-unknown",
                "run-pause",
                "run-resume",
                "integration-start",
                "integration-end",
                "retry",
            },
            STOP,
        )
    attempts(doc, prior, "attempts", TRANSITIONS)
    attempts(doc, prior, "gate_attempts", GATES)
    if prior:
        require(
            all(prior[k] == doc[k] for k in ("run_id", "task", "entry_point", "branch_model", "started_at")),
            STOP,
        )
        require(doc["observations"][: len(prior["observations"])] == prior["observations"], STOP)
        for k in ("receipts", "operations"):
            require(all(doc[k][i] == v for i, v in prior[k].items()), STOP)
        added = doc["operations"].keys() - prior["operations"].keys()
        pending = prior["pending"]
        if pending is not None and doc["pending"] is None:
            require(
                added == {pending["id"]} and doc["operations"][pending["id"]]["digest"] == digest(pending),
                STOP,
            )
        else:
            require(not added and (pending is None or pending == doc["pending"]), STOP)


def _sync(directory):
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _regular(path):
    require(stat.S_ISREG(path.lstat().st_mode) and path.stat().st_nlink == 1, STOP)
    return path.read_bytes()


def _persist(path, data, immutable=False):
    fd, temp = mkstemp(prefix=".parallel-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        if immutable:
            os.link(temp, path)
            os.unlink(temp)
        else:
            os.replace(temp, path)
        _sync(path.parent)
    finally:
        Path(temp).unlink(missing_ok=True)


class Store:
    """Hold across the entire coordinator session. Dry runs must never construct this store."""

    def __init__(self, root, task):
        self.root = Path(root).resolve(strict=True)
        self.task = self.root / Path(task).absolute().relative_to(Path(root).absolute())
        require(self.task.resolve(strict=True) == self.task and self.root in self.task.parents, STOP)
        self.file = self.task / "parallel-run.json"
        self.artifacts = self.task / "parallel-artifacts"
        self.locks = None

    def __enter__(self):
        require(self.locks is None, STOP)
        with ExitStack() as locks:
            for path in (self.root / ".parallel-coordinator.lock", self.task / ".parallel-run.lock"):
                fd = os.open(path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
                locks.callback(os.close, fd)
                require(stat.S_ISREG(os.fstat(fd).st_mode) and os.fstat(fd).st_nlink == 1, STOP)
                try:
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError as exc:
                    raise ValueError(STOP) from exc
            self.locks = locks.pop_all()
        return self

    def __exit__(self, *args):
        self.locks.close()
        self.locks = None

    def put(self, data):
        require(self.locks and isinstance(data, bytes), STOP)
        if not os.path.lexists(self.artifacts):
            self.artifacts.mkdir(mode=0o700)
            _sync(self.task)
        require(stat.S_ISDIR(self.artifacts.lstat().st_mode), STOP)
        key = digest(data)
        path = self.artifacts / key
        if not os.path.lexists(path):
            _persist(path, data, True)
        require(_regular(path) == data, STOP)
        return key

    def get(self, key):
        require(self.locks and sha(key) and stat.S_ISDIR(self.artifacts.lstat().st_mode), STOP)
        data = _regular(self.artifacts / key)
        require(digest(data) == key, STOP)
        return data

    def _verify(self, doc, prior=None):
        try:
            require(doc["task"] == self.task.relative_to(self.root).as_posix(), STOP)
            validate(doc, prior)
            if doc["pending"]:
                for key in doc["pending"]["artifacts"]:
                    self.get(key)
        except (KeyError, TypeError, ValueError, AttributeError, OSError) as exc:
            raise ValueError(STOP) from exc

    def read(self):
        require(self.locks, STOP)
        if not os.path.lexists(self.file):
            return None
        raw = _regular(self.file)
        result = json.loads(raw)
        require(raw == canonical(result), STOP)
        self._verify(result)
        return result

    def cas(self, expected, doc):
        old = self.read()
        require(
            (old is None and expected is None and doc["revision"] == 0)
            or (old is not None and expected == old["revision"] and doc["revision"] == expected + 1),
            STOP,
        )
        self._verify(doc, old)
        _persist(self.file, canonical(doc))
