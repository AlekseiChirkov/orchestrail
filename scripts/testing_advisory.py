"""Private planning and evidence outside the delivery authority boundary."""
from contextlib import contextmanager
from dataclasses import dataclass
import fcntl
import json
import os
from pathlib import Path
import re
import stat

from delivery_git import changes_between, commit_tree
from delivery_state import (RECORD_LIMIT, canonical_origin, git, git_bytes, record_digest,
                            replace_durably, working_repository)
from testing_methods import current_plan, fields, participants, plan, require, select, unique
from testing_policy import AdvisoryBinding, activation, declaration


@contextmanager
def locked(common, create=False):
    directory = common / "orchestrail-testing-advisory"
    if create:
        directory.mkdir(mode=0o700, exist_ok=True)
    require(directory.lstat().st_mode == stat.S_IFDIR | 0o700, "private advisory directory required")
    flags = os.O_RDWR | os.O_NOFOLLOW | (os.O_CREAT if create else 0)
    with os.fdopen(os.open(directory / "lock", flags, 0o600), "r+") as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        yield directory


def load(directory, key):
    require(re.fullmatch("[0-9a-f]{64}", key), "invalid advisory key")
    path = directory / (key + ".json")
    info = path.lstat()
    require(info.st_mode == stat.S_IFREG | 0o600 and info.st_nlink == 1
            and info.st_size <= RECORD_LIMIT, "invalid advisory file")
    record = json.loads(path.read_bytes())
    require(type(record.get("schema_version")) is int and record["schema_version"] == 1
            and record["mode"] == "advisory" and record_digest(record["identity"]) == key,
            "invalid advisory record")
    return record


@dataclass
class Session:
    binding: AdvisoryBinding
    directory: Path
    record: dict

    def read(self):
        return self.record

    def write(self, record):
        data = json.dumps(record, allow_nan=False).encode()
        require(len(data) <= RECORD_LIMIT, "advisory record too large")
        replace_durably(self.directory / (record_digest(record["identity"]) + ".json"), data)


def execute(args, request):
    import testing_evidence
    import testing_methods

    root, common = working_repository(args.root)
    task = args.task.resolve(strict=True)
    require(task.is_dir() and root == args.root.resolve() and root in task.parents, "invalid task or root")
    origin = canonical_origin(git(root, "remote", "get-url", "origin")) if "origin" in git(root, "remote").splitlines() else None
    identity = dict(origin=origin, root=str(root), task=str(task.relative_to(root)))
    key = record_digest(identity)
    action = request["action"]
    require(action in ("status", "renew", "testing-method", "testing-evidence")
            and request.get("op") != "adopt", "unsupported advisory action")
    with locked(common, True) as directory:
        head = git(root, "rev-parse", "--verify", "HEAD")
        exists = (directory / (key + ".json")).exists()
        record = load(directory, key) if exists else dict(
            schema_version=1, mode="advisory", identity=identity, resolving_commit=head, testing_history=[])
        require(identity == record["identity"], "advisory identity changed")
        binding = AdvisoryBinding(root, common, identity, record["resolving_commit"])
        declared = declaration(binding, head)
        renew = action == "renew"
        require(not renew or exists, "no advisory record to renew")
        require(not args.calibration or (not exists or renew) and not declared,
                "calibration only at creation or renewal without a declaration")
        if renew:
            record["testing_history"].append({k: record.pop(k) for k in list(record)
                                               if k.startswith("testing_") and k != "testing_history"})
        previous = record["testing_history"][-1] if renew else record
        calibration = declared or args.calibration or previous.get("testing_policy", {}).get("calibration", "no")
        policy = dict(activation(calibration), generation=len(record["testing_history"]), reviewed_digest=None)
        effective = "v1/" + declared if declared else "off"
        if exists and not renew:
            require(record["testing_policy"] == policy and record["declaration"] == effective,
                    "guide or declaration changed; renew required")
        session = Session(binding, directory, record)
        if not exists or renew:
            record.update(testing_policy=policy, declaration=effective)
            session.write(record)
        if action in ("status", "renew"):
            gates = {}
            for leaf, item in record.get("testing_methods", {}).items():
                evidence = record.get("testing_evidence", {}).get(leaf, {})
                gates[leaf] = next((name for name in ("accepted", "pending", "latest", "designation")
                                    if evidence.get(name)), "planned" if "digest" in item else
                                   "selected" if "method" in item else "open")
            return dict(record=key, testing_policy=policy, declaration=effective, leaves=gates)
        module = testing_methods if action == "testing-method" else testing_evidence
        return module.handle(session, request)


def compare_live(root, entry, paths):
    unique(paths)
    tree = commit_tree(root, entry["accepted"]["tree"])
    changed = dict(changes_between(commit_tree(root, entry["baseline"]), tree))
    missing = sorted(changed.keys() - set(paths))
    require(not missing, f"missing changed live paths: {missing!r}")
    for name in paths:
        path = root / name
        require(root in path.parents and str(path.relative_to(root)) == name and ".." not in path.parts
                and path.parent.resolve() == path.parent, f"unsafe live path: {name!r}")
        aimed = tree.get(name)
        if aimed is None:
            require(not os.path.lexists(path), f"expected deletion: {name!r}")
            continue
        mode, oid = aimed
        require(os.path.lexists(path), f"missing live file: {name!r}")
        info = path.lstat()
        require(stat.S_ISREG(info.st_mode) and mode == ("100755" if info.st_mode & 0o100 else "100644")
                and path.read_bytes() == git_bytes(root, "cat-file", "blob", oid), f"live file differs: {name!r}")


def adopt(binding, policy, target, request):
    source, confirmation = request["advisory"], request["confirmation"]
    fields(source, "record", "leaf", "digest")
    fields(confirmation, "actor", "reason")
    with locked(binding.common_dir) as directory:
        record = load(directory, source["record"])
        require(binding.origin and binding.origin == record["identity"]["origin"], "different origin")
        prior = current_plan(record, source["leaf"])
        require(source["digest"] == prior["digest"] and prior["scope"] == target["scope"]
                and record["testing_policy"]["source_digest"] == policy["source_digest"], "plan mismatch")
        require(confirmation.get("qualified") is True and confirmation.get("verdict") == "accept"
                and confirmation["actor"] not in participants(record), "independent confirmation required")
        target.update(assessments=prior["assessments"], exposed=prior["exposed"],
                      confirmation=confirmation, adopted_from=source)
        resolved = any("unresolved" in item["assessment"]["triggers"] for item in prior["assessments"].values())
        select(target, policy, dict(resolution=prior.get("resolution"),
                                    resolved_material_risk=resolved and "unresolved" not in prior["triggers"]))
        require(all(target[k] == prior[k] for k in ("method", "triggers")), "selection mismatch")
        plan(target, prior)
