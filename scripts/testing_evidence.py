"""Private behavioral observations for the delivery coordinator.

The coordinator observes the native runner, complete output, effective command
and environment, qualified actors and isolated faults. Never execute submitted
commands here. Independently fingerprint the checkout and parse the raw report.
"""

from collections.abc import Callable
import hashlib
import os
from pathlib import Path
import re
import stat
import tempfile
from uuid import uuid4
from xml.etree import ElementTree as ET

from delivery_git import changes_between, commit_tree, encoded_tree_id, is_ancestor
from delivery_state import Blocked, Lease, file_digest, git, git_bytes, record_digest, refuse_credentials
from testing_methods import current_plan, participants, fields, require, text, unique
from testing_policy import AdvisoryBinding, verify


def checked_tree(root: Path) -> tuple[str, dict]:
    """Compare the index with raw file bytes, including ignored overlays."""
    require(root.is_absolute() and root.resolve() == root and
            git(root, "rev-parse", "--show-toplevel") == str(root), "expected physical Git root")
    algorithm = git(root, "rev-parse", "--show-object-format")
    index = {}
    for row in filter(None, git(root, "ls-files", "--stage", "-z").split("\0")):
        meta, name = row.split("\t", 1)
        mode, oid, stage = meta.split()
        require(stage == "0" and mode in ("100644", "100755"), "unsupported index entry")
        index[name] = (mode, oid)
    actual = {}
    def unreadable(error: OSError) -> None:
        raise Blocked("cannot inspect checkout") from error

    for directory_name, dirs, files in os.walk(root, onerror=unreadable):
        directory = Path(directory_name)
        if directory == root:
            if ".git" in dirs:
                dirs.remove(".git")
            elif ".git" in files:
                files.remove(".git")
        require(not any((directory / name).is_symlink() for name in dirs), "unexpected directory link")
        for name in files:
            path = directory / name
            relative = str(path.relative_to(root))
            info = path.lstat()
            require(relative in index and stat.S_ISREG(info.st_mode), "unexpected checkout overlay")
            digest = hashlib.new(algorithm, f"blob {info.st_size}\0".encode())
            with path.open("rb") as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(chunk)
            actual[relative] = ("100755" if info.st_mode & 0o100 else "100644", digest.hexdigest())
    require(index == actual, "working bytes differ from index")
    return encoded_tree_id(index, algorithm), index


def snapshot(root: Path, request: dict, expected_tree: str | None = None) -> dict:
    tree, index = checked_tree(root)
    require(expected_tree is None or tree == expected_tree, "unexpected candidate tree")
    argv, environment = request.get("argv"), request.get("environment")
    require(isinstance(argv, list) and argv and all(map(text, argv)), "missing command")
    runner = Path(argv[0])
    require(runner.is_absolute() and runner.is_file() and os.access(runner, os.X_OK), "unknown runner")
    require(isinstance(environment, dict) and all(map(text, environment))
            and all(isinstance(v, str) for v in environment.values()), "missing effective environment")
    fields(request, "cwd")
    cwd = root / request["cwd"]
    require(cwd.is_dir() and cwd.resolve() == cwd and cwd.is_relative_to(root)
            and not Path(request["cwd"]).is_absolute(), "invalid execution directory")
    tests, fixtures = request.get("tests"), request.get("fixtures")
    unique(tests)
    unique(fixtures)
    require(tests and not set(tests).intersection(fixtures) and set(tests + fixtures) <= index.keys(),
            "tests or material fixtures unavailable")
    inputs = dict(argv=argv, cwd=request["cwd"], environment=environment, runner=file_digest(runner),
                  tests=tests, fixtures=fixtures, files={p: list(index[p]) for p in tests + fixtures})
    result = dict(root=str(root), head=git(root, "rev-parse", "HEAD"), tree=tree, inputs=inputs)
    if "report" in request:
        require(request["report"] == "vitest-junit", "invalid report kind")
        fields(request, "lockfile")
        path = request["lockfile"]
        require(path in index, "untracked lockfile")
        inputs["report"] = request["report"]
        result["lockfile"] = dict(path=path, blob=index[path][1])
    return result


def native_suite(native: str) -> tuple[ET.Element, ET.Element]:
    """Read the root and the only suite of a native report."""
    require(isinstance(native, str) and "<!" not in native and "<?xml-stylesheet" not in native,
            "invalid native report")
    try:
        root = ET.fromstring(native)
    except (ET.ParseError, ValueError, LookupError) as error:
        raise Blocked("invalid native XML") from error
    require(root.tag == "testsuites" and len(root) == 1 and root[0].tag == "testsuite",
            "expected one native suite")
    suite = root[0]
    require(not any((value or "").strip() for value in (root.text, suite.text, suite.tail)),
            "unexpected suite output")
    return root, suite


def counted(root: ET.Element, suite: ET.Element, **counts: int) -> bool:
    """Compare the counts that the report declares with the counted cases."""
    return all(suite.get(k) == str(v) and root.get(k, str(v)) == str(v) for k, v in counts.items())


def frozen_sources(lease: Lease, run: dict) -> dict | None:
    inputs = run["inputs"]
    if "report" not in inputs:
        return None
    sources = {}
    for test in inputs["tests"]:
        blob = inputs["files"][test][1]
        data = git_bytes(lease.binding.root, "cat-file", "blob", blob).decode("utf-8")
        path = Path(run["root"]) / test
        sources[str(path)] = sources[os.path.relpath(path, Path(run["root"]) / inputs["cwd"])] = data
    return sources


def vitest_results(native: str, exit_code: int, sources: dict) -> dict:
    require(isinstance(native, str) and "<!" not in native and "<?xml-stylesheet" not in native,
            "invalid native report")
    try:
        root = ET.fromstring(native)
    except (ET.ParseError, ValueError, LookupError) as error:
        raise Blocked("invalid native XML") from error
    require(root.tag == "testsuites" and len(root) and not (root.text or "").strip(), "missing Vitest suites")
    results = {}
    for suite in root:
        require(suite.tag == "testsuite" and not (suite.text or "").strip() and not (suite.tail or "").strip(),
                "unexpected suite")
        failures = 0
        for case in suite:
            fields(case.attrib, "classname", "name")
            key = case.attrib["classname"] + "::" + case.attrib["name"]
            require(case.tag == "testcase" and len(case) <= 1 and key not in results
                    and not (case.text or "").strip() and not (case.tail or "").strip()
                    and not {"status", "result"}.intersection(case.attrib), "ambiguous Vitest result")
            assertion = ""
            if len(case):
                failure = case[0]
                require(failure.tag == "failure" and failure.get("type") == "AssertionError"
                        and not len(failure) and not (failure.tail or "").strip(), "unexpected Vitest failure")
                for line in (failure.text or "").splitlines():
                    match = re.search(r"(?:^|\s|\()([^()\n]+?):(\d+):\d+\)?\s*$", line.strip().removeprefix("❯ "))
                    if not match:
                        continue
                    path = match[1].strip().removeprefix("at ").removeprefix("file://")
                    if path not in sources:
                        continue
                    lines = sources[path].splitlines()
                    require(0 < int(match[2]) <= len(lines), "invalid failure location")
                    assertion = lines[int(match[2]) - 1].strip()
                    break
                require(any(token in assertion for token in ("expect(", "expect.", "assert")),
                        "no assertion in frozen tests")
                failures += 1
            results[key] = assertion
        require(counted(suite, suite, tests=len(suite), failures=failures, errors=0, skipped=0),
                "inconsistent file counts")
    failed = sum(map(bool, results.values()))
    require(results and root.get("tests") == str(len(results)) and root.get("failures") == str(failed)
            and root.get("errors") == "0" and root.get("skipped", "0") == "0"
            and type(exit_code) is int and exit_code == int(bool(failed)), "inconsistent Vitest counts")
    return results


def parse_native(native: str, exit_code: int, sources: dict | None = None) -> dict:
    if sources is not None:
        return vitest_results(native, exit_code, sources)
    """Read an entire pytest JUnit suite. Return the failing source assertion or empty text."""
    root, suite = native_suite(native)
    results = {}
    for case in suite:
        require(case.tag == "testcase" and len(case) <= 1 and not (case.text or "").strip()
                and not (case.tail or "").strip(),
                "incomplete or ambiguous result")
        fields(case.attrib, "classname", "name")
        key = case.attrib["classname"] + "::" + case.attrib["name"]
        require(key not in results and not {"status", "result"}.intersection(case.attrib),
                "ambiguous collected case")
        assertion = ""
        if len(case):
            failure = case[0]
            require(failure.tag == "failure" and not len(failure) and not (failure.tail or "").strip()
                    and failure.get("type", "AssertionError") == "AssertionError", "case skipped or errored")
            message = failure.get("message", "")
            body = (failure.text or "").strip()
            lines = re.findall(r"^>[ \t]+(.*)$", body, re.MULTILINE)
            if lines:
                assertion = lines[-1].strip()
                raises = assertion.startswith(("with pytest.raises(", "pytest.raises("))
                ordinary = assertion.startswith("assert ") and message.startswith(("AssertionError", "assert "))
                unit = assertion.startswith(("self.assert", "with self.assert"))
                require(((ordinary or (unit or raises) and message.startswith("AssertionError"))
                         and body.endswith(": AssertionError"))
                        or (raises and message.startswith("Failed: DID NOT RAISE") and body.endswith(": Failed")),
                        "unexpected failure type")
            else:
                require(body == message and message.startswith("assert "), "missing assertion")
                assertion = message
        results[key] = assertion
    failures = sum(bool(v) for v in results.values())
    require(results and counted(root, suite, tests=len(results), failures=failures, errors=0, skipped=0)
            and type(exit_code) is int and exit_code == int(bool(failures)), "inconsistent native counts")
    return results


def private_bytes(path: Path) -> bytes:
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and not info.st_mode & 0o077 and info.st_uid == os.getuid(),
            "invalid private artifact")
    return path.read_bytes()


def artifact(lease: Lease, digest: str) -> str:
    require(re.fullmatch("[0-9a-f]{64}", digest), "invalid artifact reference")
    try:
        data = private_bytes(lease.directory / ("native-" + digest))
        require(hashlib.sha256(data).hexdigest() == digest, "native evidence changed")
        return data.decode()
    except (OSError, UnicodeError) as error:
        raise Blocked("native evidence unavailable") from error


def publish(path: Path, data: bytes, place: Callable[[Path, Path], None]) -> None:
    """Write a complete private file under another name, then give it its own in one step."""
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".evidence-", delete=False) as stream:
        temporary = Path(stream.name)
        try:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
            place(temporary, path)
            directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(directory)
            finally:
                os.close(directory)
        finally:
            temporary.unlink(missing_ok=True)


def retain(lease: Lease, native: str) -> str:
    """Store evidence under the digest of its bytes.

    Parallel sessions may store the same evidence, so an existing file is never written in
    place. One with other bytes is damaged: it is copied under its own digest, then restored.
    """
    refuse_credentials(native)
    data = native.encode()
    digest = hashlib.sha256(data).hexdigest()
    path = lease.directory / ("native-" + digest)
    try:
        publish(path, data, os.link)
    except FileExistsError:
        found = private_bytes(path)
        if found != data:
            copy = lease.directory / ("damaged-" + hashlib.sha256(found).hexdigest())
            try:
                publish(copy, found, os.link)
            except FileExistsError:
                require(private_bytes(copy) == found, "the copy of damaged evidence changed")
            publish(path, data, os.replace)
    require(artifact(lease, digest) == native, "artifact mismatch")
    return digest


def checkout(lease: Lease, request: dict) -> Path:
    root = request.get("root", str(lease.binding.root))
    require(text(root), "invalid checkout")
    path = Path(root)
    if path != lease.binding.root:
        common = git(path, "rev-parse", "--path-format=absolute", "--git-common-dir")
        require(Path(common).resolve() == lease.binding.common_dir, "unexpected repository")
    return path


def designate(lease: Lease, plan: dict, request: dict) -> dict:
    rows = plan["guarantees"]
    cases = request.get("cases")
    needed = {name for name, row in rows.items() if row["behavior"] != "n-a"}
    require(isinstance(cases, dict) and cases.keys() == needed, "missing or extraneous designated cases")
    for mapping in cases.values():
        require(isinstance(mapping, dict) and mapping and all(map(text, mapping))
                and all(map(text, mapping.values())), "missing cases or predictions")
    root = checkout(lease, request)
    fields(request, "baseline")
    baseline = request["baseline"]
    require(is_ancestor(root, lease.binding.starting_tip, baseline), "baseline outside delivery")
    entry = dict(decision_digest=plan["digest"], baseline=baseline, cases=cases,
                 repository=lease.binding.identity, runs={}, reviews={}, latest={})
    if needed:
        frozen = snapshot(root, request)
        require(is_ancestor(root, baseline, frozen["head"])
                and frozen["tree"] == git(root, "rev-parse", "HEAD^{tree}"), "invalid baseline checkout")
        stubs = request.get("collection_stubs", {})
        require(isinstance(stubs, dict) and all(map(text, stubs.values())), "missing stub authorization")
        allowed = set(request["tests"] + request["fixtures"]) | stubs.keys()
        changes = changes_between(commit_tree(root, baseline), commit_tree(root, frozen["head"]))
        require(all(path in allowed and value for path, value in changes), "pre-change product drift")
        entry.update(frozen=frozen, collection_stubs=stubs)
    entry["designation"] = designation_digest(entry)
    return entry


def designation_digest(entry: dict) -> str:
    keys = ("decision_digest", "baseline", "repository", "cases", "frozen", "collection_stubs")
    return record_digest({key: entry[key] for key in keys if key in entry})


def observe_inputs(lease: Lease, entry: dict, request: dict) -> dict:
    root = checkout(lease, request)
    current = snapshot(root, request)
    require(current["inputs"] == entry["frozen"]["inputs"], "changed effective inputs")
    if root == lease.binding.root:
        require(current["tree"] == git(root, "rev-parse", "HEAD^{tree}"), "uncommitted tree")
    return current


def begin(lease: Lease, plan: dict, entry: dict, request: dict) -> dict:
    phase = request.get("phase")
    rows = plan["guarantees"]
    initial = "red" if any(r["behavior"] == "changed" for r in rows.values()) else "pinned"
    require(entry["cases"] and phase in (initial, "validation", "healthy", "fault"), "invalid phase")
    current = observe_inputs(lease, entry, request)
    slot = phase
    if phase == initial:
        require(not entry.get("continued") and current == entry["frozen"], "baseline changed")
    else:
        require(entry.get("continued"), "missing pre-change approval")
        reviewed(lease, entry, initial)
    run = dict(current, phase=phase, designation=entry["designation"], invocation=uuid4().hex)
    if phase in ("healthy", "fault"):
        critical = [name for name, row in rows.items() if row.get("critical")]
        target = request.get("target", critical[0] if len(critical) == 1 else None)
        require(target in critical and request.get("isolated") is True, "identify isolated critical trial")
        slot += ":" + target
        run.update(target=target, isolated=True)
        if phase == "fault":
            fields(request, "fault")
            control = reviewed(lease, entry, "healthy:" + target)
            require(control["tree"] != current["tree"], "fault did not change reference")
            affected = request.get("affected", list(entry["cases"][target]))
            unique(affected)
            require(affected and set(affected) <= entry["cases"][target].keys(), "invalid fault target")
            run.update(fault=request["fault"], affected=affected, control=record_digest(control))
    entry["latest"].pop(slot, None)
    entry.pop("accepted", None)
    entry["pending"] = dict(run, slot=slot)
    return entry["pending"]


def finish(lease: Lease, plan: dict, entry: dict, request: dict, run: dict) -> dict:
    require(request.get("complete") is True, "partial invocation")
    require(all(run[k] == v for k, v in observe_inputs(lease, entry, request).items()),
            "inputs changed during execution")
    native = parse_native(request.get("native"), request.get("exit_code"), frozen_sources(lease, run))
    covered = set()
    for name, cases in entry["cases"].items():
        changed = plan["guarantees"][name]["behavior"] == "changed"
        for case, prediction in cases.items():
            fails = (run["phase"] == "red" and changed) or case in run.get("affected", [])
            if fails and run.get("target", name) != name:
                continue
            require(native.get(case) == (prediction if fails else ""), "missing or wrong assertion")
            covered.add(case)
    require(not any(native[key] for key in native.keys() - covered), "unrelated failures")
    run.update(artifact=retain(lease, request["native"]), exit_code=request["exit_code"],
               results=native)
    return run


def reviewed(lease: Lease, entry: dict, slot: str) -> dict:
    digest = entry["latest"].get(slot)
    run = entry["runs"].get(digest)
    require(run and digest == record_digest(run) and run["designation"] == entry["designation"]
            and digest in entry["reviews"], "missing independent approval for " + slot)
    review = entry["reviews"][digest]
    require(review["digest"] == digest and review["verdict"] == "accept"
            and entry["designation"] == designation_digest(entry), "review binding changed")
    if "artifact" in run:
        require(parse_native(artifact(lease, run["artifact"]), run["exit_code"], frozen_sources(lease, run)) == run["results"],
                "native results changed")
    return run


def acceptance(lease: Lease, plan: dict, entry: dict) -> dict:
    rows = plan["guarantees"]
    records = {}
    tree = None
    if entry["cases"]:
        require(entry.get("continued"), "missing continuation")
        reviewed(lease, entry, entry["continued"])
        tree = reviewed(lease, entry, "validation")["tree"]
    for name, row in rows.items():
        slot = "manual" if row["behavior"] == "n-a" else "validation"
        run = reviewed(lease, entry, slot)
        tree = tree or run["tree"]
        require(tree == run["tree"], "manual and native evidence differ")
        if row.get("critical"):
            control = reviewed(lease, entry, "healthy:" + name)
            fault = reviewed(lease, entry, "fault:" + name)
            require(control["tree"] == tree and fault["control"] == record_digest(control),
                    "critical reference changed")
        records[name] = dict(observation=record_digest(run), cases=entry["cases"].get(name, {}),
                             review=entry["reviews"][record_digest(run)])
    result = dict(tree=tree, guarantees=records, decision_digest=plan["digest"],
                  evidence=record_digest(dict(latest=entry["latest"], reviews=entry["reviews"])))
    return dict(result, digest=record_digest(result))


def accepted(lease: Lease, record: dict, leaf: str) -> dict:
    """Read back an accepted leaf after the caller verifies the live policy."""
    plan = current_plan(record, leaf)
    entry = record.get("testing_evidence", {}).get(leaf)
    require(entry and entry.get("accepted") and entry["decision_digest"] == plan["digest"]
            and entry["accepted"] == acceptance(lease, plan, entry), "missing or stale leaf acceptance")
    return entry["accepted"]


def handle(lease: Lease, request: dict) -> dict:
    record = lease.read()
    policy = verify(lease.binding, record)
    advisory = isinstance(lease.binding, AdvisoryBinding)
    require(policy and (advisory or record["stage"] in ("development", "integration")
            and (record["stage"] != "development" or record.get("intent"))
            and not record.get("pending_provider_effects")), "inactive or pending delivery")
    fields(request, "leaf", "decision_digest", "op")
    refuse_credentials(request)
    leaf, op = request["leaf"], request["op"]
    plan = current_plan(record, leaf)
    require(plan["digest"] == request["decision_digest"], "stale testing decision")
    evidence = record.setdefault("testing_evidence", {})
    entry = evidence.get(leaf)
    if op == "designate":
        require(not entry, "amend the plan before replacing designated cases")
        fields(request, "implementer")
        for previous in record.get("testing_superseded", []):
            if previous.get("entry", {}).get("leaf") == leaf and "testing_evidence" in previous:
                prior = previous["testing_evidence"]
                require(request.get("baseline") == prior["baseline"], "original baseline required")
                require(all(old.keys() <= request["cases"].get(key, {}).keys()
                            for key, old in prior["cases"].items()), "keep prior designated cases")
        entry = evidence[leaf] = designate(lease, plan, request)
        entry["implementers"] = [request["implementer"]]
        result = dict(designation=entry["designation"])
    else:
        require(entry and entry["decision_digest"] == plan["digest"]
                and entry["designation"] == designation_digest(entry), "missing or changed designation")
        if op == "review":
            fields(request, "actor")
            actor = request["actor"]
            require(actor not in plan["exposed"] and actor not in participants(record, leaf), "reviewer was an author or implementer")
            assigned = plan.get("confirmation") or plan["assessments"].get("reviewer")
            if assigned:
                require(actor == assigned["actor"], "assigned reviewer required")
            else:
                shared = {row["actor"] for key, item in evidence.items()
                          if not record["testing_methods"][key].get("confirmation")
                          and "reviewer" not in record["testing_methods"][key]["assessments"]
                          for row in item["reviews"].values()}
                require(not shared or shared == {actor}, "shared reviewer required")
        if op in ("continue", "reopen") and "implementer" in request:
            fields(request, "implementer")
            require(all(row["actor"] != request["implementer"] for row in entry["reviews"].values()),
                    "reviewer cannot implement")
            if request["implementer"] not in entry.setdefault("implementers", []):
                entry["implementers"].append(request["implementer"])
        if op == "reopen":
            fields(request, "head", "reason", "root")
            root = checkout(lease, request)
            head = git(root, "rev-parse", "HEAD")
            tree, _ = checked_tree(root)
            require(head == request["head"] and tree == git(root, "rev-parse", "HEAD^{tree}")
                    and is_ancestor(root, entry["baseline"], head) and "pending" not in entry, "invalid repair head")
            reference = entry.get("accepted", {}).get("tree")
            if not reference:
                reference = entry.get("last_observation_tree")
            if not reference:
                reference = next((item["tree"] for item in reversed(list(entry["runs"].values()))
                                  if item["slot"] in ("manual", "validation")
                                  and record_digest(item) in entry["latest"].values()), None)
            require(reference, "no post-implementation evidence")
            require(reference != tree, "no change since the last observation")
            entry.setdefault("reopened", []).append(dict(head=head, reason=request["reason"],
                                                        latest=entry["latest"], accepted=entry.pop("accepted", None)))
            entry.pop("last_observation_tree", None)
            entry["latest"] = {k: v for k, v in entry["latest"].items() if k in ("red", "pinned")}
            retired = record.pop("testing_candidate", None)
            if retired:
                record.setdefault("testing_superseded", []).append(dict(testing_candidate=retired))
            result = dict(reopened=leaf)
        elif op == "finish":
            # Consume even an invalid report. Retrying requires a new observed invocation.
            run = entry.pop("pending", None)
            require(run and request.get("invocation") == run["invocation"], "stale invocation")
            lease.write(record)
            result = store_run(entry, finish(lease, plan, entry, request, run))
        else:
            result = advance(lease, plan, entry, request)
    lease.write(record)
    return result


def store_run(entry: dict, run: dict) -> dict:
    digest = record_digest(run)
    if run["slot"] in ("manual", "validation"):
        entry["last_observation_tree"] = run["tree"]
    entry["runs"][digest] = run
    entry["latest"][run["slot"]] = digest
    return dict(digest=digest, observation=run)


def advance(lease: Lease, plan: dict, entry: dict, request: dict) -> dict:
    op = request["op"]
    if op == "begin":
        return begin(lease, plan, entry, request)
    if op == "manual":
        require(any(row["behavior"] == "n-a" for row in plan["guarantees"].values()),
                "mandatory testable guarantee")
        fields(request, "justification", "observation")
        root = checkout(lease, request)
        tree, _ = checked_tree(root)
        head = git(root, "rev-parse", "HEAD")
        require(is_ancestor(root, entry["baseline"], head)
                and tree == git(root, "rev-parse", head + "^{tree}"), "invalid manual checkout")
        run = dict(slot="manual", root=str(root), head=head, tree=tree, designation=entry["designation"],
                   justification=request["justification"], observation=request["observation"])
        entry.pop("accepted", None)
        return store_run(entry, run)
    if op == "review":
        fields(request, "actor", "digest")
        digest, actor = request["digest"], request["actor"]
        reasons = request.get("reasons")
        require(actor != plan["assessments"]["author"]["actor"] and actor not in plan["exposed"]
                and request.get("qualified") is True and request.get("verdict") == "accept"
                and digest in entry["latest"].values() and digest not in entry["reviews"]
                and isinstance(reasons, dict) and reasons.keys() == plan["guarantees"].keys()
                and all(map(text, reasons.values())), "independent review required")
        entry["reviews"][digest] = dict(actor=actor, reasons=reasons, verdict="accept", digest=digest)
        reviewed(lease, entry, entry["runs"][digest]["slot"])
        return dict(approved=digest)
    if op == "continue":
        require("pending" not in entry and entry["cases"] and observe_inputs(lease, entry, request) == entry["frozen"], "baseline changed")
        phase = "red" if any(r["behavior"] == "changed" for r in plan["guarantees"].values()) else "pinned"
        reviewed(lease, entry, phase)
        entry["continued"] = phase
        return dict(approved=entry["latest"][phase])
    if op == "accept":
        require("pending" not in entry, "incomplete observation")
        entry["accepted"] = acceptance(lease, plan, entry)
        if isinstance(lease.binding, AdvisoryBinding):
            from testing_advisory import compare_live
            compare_live(lease.binding.root, entry, request.get("live_paths"))
        return entry["accepted"]
    raise Blocked("unknown testing evidence operation")
