#!/usr/bin/env python3
"""Read-only decisions and canonical evidence for sequential local repair."""
import sys

if sys.version_info < (3, 11):
    print("runtime-unavailable: Python 3.11 required", file=sys.stderr)
    print('{"detail":"Python 3.11 required","error":"runtime-unavailable","ok":false,"subcommand":'
          + __import__("json").dumps(sys.argv[1] if len(sys.argv) > 1 else "") + '}')
    sys.exit(3)

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

LIMIT = 1048576
LEAF = r"T-[0-9]{2,}[a-z]?(?:-fix-[a-z0-9]+(?:-[a-z0-9]+)*)?"
NUM = r"[1-9][0-9]*"
EP = rf"{LEAF}\.E{NUM}"
AT = rf"{EP}\.A{NUM}"
SHA = r"sha256:[a-f0-9]{64}"
PID = r"[a-z0-9][a-z0-9-]{0,63}"
VER = r"[0-9]+(?:\.[0-9]+){0,3}"
MODEL = r"(?:anthropic|openai)/[^\s|;]{1,256}|session-default"
KEY = rf"(?:{LEAF}|task)\.(?:validator|implementer|arbiter)\.{NUM}"
CLASSES = "local-defect test-missing missing-context test-basis infrastructure contract-divergence hard-stop".split()
REPRO = "frozen-test failing-check new-test coverage inspection".split()
OUTCOMES = ("accepted rejected no-change worker-lost worker-blocked provider-stopped scope-exceeded "
            "frozen-tests-changed foreign-change contract-changed recheck-blocked recheck-unrecorded").split()
TERMINALS = "accepted exhausted ineligible escalation-unavailable violation contract-changed stopped resolved-outside".split()
BLOCKERS = ("contract-mismatch not-reproduced infrastructure evidence-gap red-not-established repair-scope "
            "test-basis contract-question").split()
REGISTRY = {"Repair policies": ["bounded-local"], "Repair slots": ["local 1", "escalated 1"],
            "Repair classes": CLASSES, "Repair reproductions": REPRO, "Repair outcomes": OUTCOMES,
            "Repair terminals": TERMINALS, "Repair blockers": BLOCKERS,
            "Repair disable": ["ORCHESTRAIL_REPAIR_POLICY=off"],
            "Repair exit codes": ["0 completed", "1 refused", "2 invalid-invocation", "3 unavailable", "4 disabled"]}
SCHEMAS = {name: 1 for name in ("repair_classification_draft", "repair_classification", "repair_contract",
                                 "repair_stage_check", "repair_outcome", "repair_status")}


class Failure(Exception):
    def __init__(self, code: str, status: int = 1):
        self.code = code
        self.status = status


def require(condition: object, code: str, status: int = 1) -> None:
    if not condition:
        raise Failure(code, status)


def canonical(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def digest(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def signature(record: dict) -> str:
    return digest(canonical({k: v for k, v in record.items() if k != "record_digest"})[:-1])


def read(path: Path, code: str = "path-invalid") -> bytes:
    try:
        if not path.is_file():
            raise OSError
        with path.open("rb") as stream:
            data = stream.read(LIMIT + 1)
    except OSError:
        raise Failure(code, 2 if code == "path-invalid" else 1)
    require(len(data) <= LIMIT, "input-too-large", 2)
    return data


def unique(items: list) -> dict:
    if len(items) != len(dict(items)):
        raise ValueError
    return dict(items)


def decode(data: bytes, code: str) -> dict:
    try:
        value = json.loads(data.decode(), object_pairs_hook=unique)
        canonical(value)
        if isinstance(value, dict):
            return value
    except (ValueError, RecursionError):
        pass
    raise Failure(code, 2 if code == "json-invalid" else 1)


def matches(pattern: str, value: object) -> bool:
    return isinstance(value, str) and re.fullmatch(pattern, value) is not None


def fields(obj: object, names: str) -> bool:
    return isinstance(obj, dict) and set(obj) == set(names.split())


def schema(obj: dict) -> bool:
    return type(obj.get("schema_version")) is int and obj["schema_version"] == 1


def policy(args: argparse.Namespace) -> tuple:
    if args.no_policy:
        return None, "none"
    config = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    path = Path(args.policy) if args.policy else config / "orchestrail/repair-policy.json"
    if not args.policy and not path.exists() and not path.is_symlink():
        return None, "none"
    code = "policy-invalid"
    try:
        data = read(path, code)
    except Failure:
        raise Failure(code)
    p = decode(data, code)
    require(fields(p, "schema_version policy_id policy_version start escalation") and schema(p)
            and matches(PID, p["policy_id"]) and matches(VER, p["policy_version"])
            and p["start"] in ("local", "escalated") and isinstance(p["escalation"], dict), code)
    for name, entry in p["escalation"].items():
        require(name in ("claude", "codex") and fields(entry, "model effort"), code)
        model, effort = entry["model"], entry["effort"]
        require(model is not None or effort is not None, code)
        require(effort is None or matches(r"[A-Za-z0-9][A-Za-z0-9._-]{0,31}", effort), code)
        if model is not None:
            require(fields(model, "provider id") and matches(r"[^\s|;]+", model["id"])
                    and model["provider"] == ("openai" if name == "codex" else "anthropic"), code)
    return p, f"{p['policy_id']}@{p['policy_version']} {digest(data)}"


def section(text: str, title: str, code: str = "leaf-state", raw: bool = False) -> str:
    """Find a unique heading outside code fences, preserving source bytes for digests."""
    depth = title.index(" ")
    selected = False
    found = False
    fence = ""
    result = []
    for line in text.splitlines(keepends=True):
        value = line.rstrip("\r\n")
        opener = re.match(r"^ {0,3}(`{3,}|~{3,})", value)
        if fence or opener:
            if fence and re.fullmatch(r" {0,3}" + fence[0] + "{" + str(len(fence)) + r",}\s*", value):
                fence = ""
            elif not fence:
                fence = opener[1]
            if selected and raw:
                result.append(line)
            continue
        if re.match(r"^#{1," + str(depth) + "} ", value):
            selected = value == title
            if selected:
                require(not found, code)
                found = True
                if raw:
                    result.append(line)
            continue
        if selected:
            result.append(line)
    return "".join(result)


def blocks(text: str) -> dict:
    result = {}
    current = None
    for line in section(text, "## Subtask Progress").splitlines():
        match = re.match(rf"^({LEAF}) \| ", line)
        if match:
            require(match[1] not in result, "leaf-state")
            current = result[match[1]] = {}
            for item in line.split(" | ")[2:]:
                key, _, value = item.partition(": ")
                require(key not in current, "leaf-state")
                current[key] = value
            notes = False
        elif current is not None and line.startswith("  "):
            field = re.fullmatch(r"  ([a-z_-]+):\s*(.*)", line)
            if field:
                key, value = field.groups()
                notes = key == "notes"
                if notes and key in current:
                    current[key] += "; " + value
                else:
                    require(key not in current, "leaf-state")
                    current[key] = value
            elif notes:
                current["notes"] += "; " + line.strip()
        else:
            current = None
    return result


def git(work: Path, *args: str, code: str = "tree-changed") -> bytes:
    env = dict(PATH=os.environ.get("PATH", ""), HOME=str(Path.home()), LC_ALL="C",
               GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0", GIT_PAGER="cat", GIT_NO_REPLACE_OBJECTS="1")
    if "XDG_CONFIG_HOME" in os.environ:
        env["XDG_CONFIG_HOME"] = os.environ["XDG_CONFIG_HOME"]
    try:
        proc = subprocess.run(["git", *args], cwd=work, env=env, capture_output=True, stdin=subprocess.DEVNULL)
    except OSError:
        raise Failure("git-unavailable", 3)
    require(proc.returncode == 0, code, 3 if code == "not-a-repository" else 1)
    return proc.stdout


def location(work: Path) -> dict:
    top = Path(git(work, "rev-parse", "--show-toplevel", code="not-a-repository").decode().rstrip("\n")).resolve()
    branch = git(work, "rev-parse", "--abbrev-ref", "HEAD").decode().strip()
    require(branch != "HEAD" and matches(r"[^\s|;]+", branch), "tree-changed")
    return dict(branch=branch, head=git(work, "rev-parse", "HEAD").decode().strip(),
                worktree_id=digest(os.fsencode(top)))


BAD = "ledger-invalid"
GRAMMAR = {
    "opened": rf"contract ({SHA}) \| review #({NUM}) ({SHA}) \| policy bounded-local@1 file (none|{PID}@{VER} {SHA}) "
              rf"\| branch ([^\s|;]+) \| worktree ({SHA}) \| prior (none|{EP}(?:,{EP})*)",
    "classified": rf"C({NUM}) record ({SHA}) \| review #({NUM}) \| eligible (yes|no) \| reasons ([a-z-]+(?:,[a-z-]+)*)",
    "reserved": rf"slot (local|escalated) \| model ({MODEL}) \| effort (none|{KEY}) \| record ({SHA})",
    "dispatched": r"(?: \| worker ([A-Za-z0-9._:-]{1,128}))?",
    "cancelled": r"(spawn-refused|provider-limit|owner-confirmed-undispatched|permission-denied)",
    "outcome": rf"({'|'.join(OUTCOMES)}) \| review (none|#{NUM}) \| source (review|unchanged-tree|none) "
               rf"\| progress (resolved|progress|no-progress|regression|not-assessed) \| record ({SHA})",
    "closed": rf"({'|'.join(TERMINALS)}) \| ([a-z-]+)",
    "finalized": rf"head ([a-f0-9]{{40}}|[a-f0-9]{{64}}) \| release (ready|composite-stop) \| composite (none|{LEAF}) \| evidence ({SHA})",
}
PREVIOUS = {"classified": ("opened", "outcome", "cancelled", "classified"),
            "reserved": ("classified", "cancelled", "outcome"), "dispatched": ("reserved",),
            "cancelled": ("reserved",), "outcome": ("dispatched",),
            "closed": ("opened", "classified", "cancelled", "outcome"), "finalized": ("closed",)}


def ledger(task: Path, state: str) -> dict:
    episodes = {}
    for line in section(state, "## Repair Episodes", BAD).splitlines():
        if not line.strip():
            continue
        row = re.fullmatch(rf"- (({LEAF})\.E{NUM})(?:\.A({NUM}))? \| ([a-z]+)(.*)", line)
        require(row and row[4] in GRAMMAR, BAD)
        ep, leaf, number, action, rest = row.groups()
        prefix = {"dispatched": "", "outcome": " "}.get(action, " | ")
        payload = re.fullmatch(re.escape(prefix) + GRAMMAR[action], rest)
        require(payload and bool(number) == (action in ("reserved", "dispatched", "cancelled", "outcome")), BAD)
        values = payload.groups()
        if action == "opened":
            prior = [e for e in episodes if e.startswith(leaf + ".")]
            require(ep == f"{leaf}.E{len(prior)+1}" and values[-1] == (",".join(prior) or "none")
                    and all(episodes[e].get("closed") for e in prior), BAD)
            episodes[ep] = dict(opened=values, last=action, files=[], attempt=0, seq=0)
            continue
        entry = episodes.get(ep)
        require(entry and entry["last"] in PREVIOUS[action], BAD)
        if action == "finalized":
            require(entry["closed"][0] == "accepted" and ((values[1] == "ready") == (values[2] == "none")), BAD)
        if action == "classified":
            require(int(values[0]) > entry["seq"], BAD)
            entry["seq"] = int(values[0])
            entry["files"].append(("classifications", ep + ".C" + values[0], values[1], values))
        if number:
            at = ep + ".A" + number
            if action == "reserved":
                require(int(number) > entry["attempt"] and entry["classified"][3] == "yes", BAD)
                entry["attempt"] = int(number)
                entry["files"].append(("contracts", at, values[-1], values))
            else:
                require(int(number) == entry["attempt"], BAD)
                if action == "outcome":
                    entry["files"].append(("outcomes", at, values[-1], values))
        entry[action] = values
        entry["last"] = action
    for ep, entry in episodes.items():
        try:
            verify_saved(task, ep, entry)
        except (KeyError, TypeError, AttributeError, ValueError):
            raise Failure(BAD)
    return episodes


def verify_saved(task: Path, ep: str, entry: dict) -> None:
    required = "closed" not in entry or (entry["closed"][0] == "accepted" and "finalized" not in entry)
    for directory, name, expected, values in entry["files"]:
        path = task / "repairs" / directory / (name + ".json")
        if not required and not path.exists() and not path.is_symlink():
            continue
        require(path.resolve() == path, BAD)
        data = read(path, BAD)
        require(digest(data) == expected, BAD)
        record = decode(data, BAD)
        kind = {"classifications": "repair_classification", "contracts": "repair_contract",
                "outcomes": "repair_outcome"}[directory]
        require(schema(record) and record.get("kind") == kind and record.get("episode_id") == ep
                and record.get("record_digest") == signature(record), BAD)
        if directory == "classifications":
            require(record.get("seq") == int(values[0]) and record.get("eligible") is (values[3] == "yes")
                    and isinstance(record.get("review"), dict) and record["review"].get("seq") == int(values[2])
                    and record["review"].get("contract_digest") == entry["opened"][0]
                    and isinstance(record.get("reasons"), list)
                    and record["reasons"] == ([] if values[4] == "none" else values[4].split(",")), BAD)
            require(isinstance(record.get("findings"), list)
                    and record["eligible"] is (not record["reasons"])
                    and (not record["eligible"] or record["findings"]), BAD)
            if "outcome" not in entry:
                require((values[2], record["review"].get("file_sha256")) == entry["opened"][1:3], BAD)
            entry["classification"] = record
        else:
            require(record.get("attempt_id") == name, BAD)
            if directory == "outcomes":
                require(record.get("outcome") == values[0] and record.get("verdict_source") == values[2]
                        and record.get("progress") == values[3], BAD)
            if directory == "contracts":
                require(record.get("slot") == values[0] and record.get("contract_digest") == entry["opened"][0], BAD)
            entry[directory] = record


def next_number(task: Path, episode: str, marker: str, current: int) -> int:
    dirs = ("classifications",) if marker == "C" else ("contracts", "outcomes", "effort")
    for directory in dirs:
        for path in (task / "repairs" / directory).glob(episode + "." + marker + "*"):
            match = re.match(re.escape(episode + "." + marker) + rf"({NUM})(?:\.|$)", path.name)
            if match:
                current = max(current, int(match[1]))
    return current + 1


def notes(block: dict) -> list:
    return [item.strip() for item in block.get("notes", "").split("; ")]


def review(task: Path, leaf: str, block: dict, path: str, head: str) -> tuple:
    prefix = f"verification: review {leaf} check "
    marker = next((s[len(prefix):] for s in reversed(notes(block)) if s.startswith(prefix)), "")
    require(marker and not marker.startswith("none "), "review-unavailable")
    code = "review-invalid"
    ref = re.fullmatch(rf"#({NUM}) (full-leaf|finding-led) ({SHA})", marker)
    require(ref, code)
    expected = task / f"verification/reviews/{leaf}/{ref[1]}.json"
    require(Path(path).absolute() == expected == expected.resolve(), code)
    data = read(expected, code)
    require(digest(data) == ref[3], code)
    r = decode(data, code)
    require(schema(r) and r.get("kind") == "review_record" and r.get("level") == "leaf"
            and r.get("step") == "check" and r.get("scope_key") == leaf and r.get("scope") == ref[2]
            and type(r.get("seq")) is int and r["seq"] == int(ref[1])
            and r.get("record_digest") == signature(r) and r.get("verdict") in ("NEEDS WORK", "DONE")
            and isinstance(r.get("contract"), dict) and isinstance(r.get("subject"), dict)
            and r["subject"].get("head") == head and isinstance(r.get("obligations"), list)
            and isinstance(r.get("findings"), list), code)
    contract = r["contract"]
    require(matches(SHA, contract.get("contract_digest")), code)
    if "sources" in contract:
        require(isinstance(contract["sources"], list)
                and digest(canonical(contract["sources"])) == contract["contract_digest"], code)
    ids = set()
    for item in r["obligations"]:
        require(isinstance(item, dict) and matches(r"[^\s]+", item.get("id")) and item["id"] not in ids
                and item.get("state") in ("failed", "verified", "unverified", "carried")
                and isinstance(item.get("risks"), list)
                and all(x in ("security", "data-integrity", "migration", "contract", "shared-dependency", "uncertain")
                        for x in item["risks"]), code)
        ids.add(item["id"])
    found = set()
    for f in r["findings"]:
        require(isinstance(f, dict) and matches(leaf + rf"/F{NUM}", f.get("id")) and f["id"] not in found
                and f.get("status") in ("open", "owner-decision", "resolved", "withdrawn", "owner-accepted")
                and f.get("severity") in ("critical", "important", "optional")
                and isinstance(f.get("obligations"), list) and all(isinstance(i, str) and i in ids for i in f["obligations"])
                and isinstance(f.get("locations"), list)
                and all(isinstance(loc, dict) and matches(r"[^\n]+", loc.get("path"))
                        and not Path(loc["path"]).is_absolute() and ".." not in Path(loc["path"]).parts
                        for loc in f["locations"]), code)
        found.add(f["id"])
    return r, dict(seq=r["seq"], file_sha256=ref[3], verdict=r["verdict"],
                   contract_digest=contract["contract_digest"], subject_head=head)


def mode(block: dict) -> str:
    if "atomic-tests" not in block:
        return "pre-tdd"
    if block["atomic-tests"] == "n-a":
        return "n-a"
    return "characterize" if any(n.startswith("tdd: characterize — ") for n in notes(block)) else "ordinary"


def history(work: Path, value: str, length: int) -> list:
    code = "commits-invalid"
    entries = []
    if value in ("", "none", "—"):
        return []
    for piece in value.split(", "):
        legacy = re.match(r"^([a-f0-9]{7,40}) ([a-z]+)(?:\([^)]*\))?: .+", piece)
        if matches(r"[0-9a-f]{%d}" % length, piece):
            entries.append((piece, None))
        elif legacy:
            entries.append(legacy.groups())
        else:
            require(piece.strip() and entries and entries[-1][1], code)
    result = []
    for oid, label in entries:
        sha = git(work, "rev-parse", "--verify", "--quiet", oid + "^{commit}", code=code).decode().strip()
        message = git(work, "cat-file", "commit", sha, code=code).partition(b"\n\n")[2]
        subject = re.match(rb"([a-z]+)(?:\([^\n)]*\))?!?: .+", message)
        require(subject, code)
        kind = subject[1].decode()
        require(kind in "test feat fix chore docs refactor perf build ci style revert".split()
                and (label is None or label == kind), code)
        result.append((sha, kind))
    return result


def paths(work: Path, task: Path, leaf: str, all_blocks: dict, length: int) -> tuple:
    root = Path(git(work, "rev-parse", "--show-toplevel").decode().strip()).resolve()
    commits = history(work, all_blocks[leaf].get("commits", ""), length)
    frozen = set()
    for sha, kind in commits:
        if kind == "test":
            data = git(work, "diff-tree", "-r", "-z", "--no-commit-id", "--name-only", "--no-renames",
                       sha, code="commits-invalid")
            for name in data.decode().split("\0"):
                if name and not (root / name).is_relative_to(task.parents[2]):
                    frozen.add(name)
    targets, other = set(), set()
    description = None
    for key, block in all_blocks.items():
        # A fix directory's entire name is its ID, including the issue slug.
        exact = task / key / "description.md"
        candidates = [exact] if exact.is_file() else []
        if "-fix-" not in key:
            candidates.extend(path for path in task.glob(key + "-*/description.md")
                              if not path.parent.name.startswith(key + "-fix-"))
        require(len(candidates) <= 1, "leaf-state")
        base = work
        listed = block.get("target_files", "").split(",")
        if candidates:
            path = candidates[0]
            require(path.resolve() == path, "leaf-state")
            text = read(path).decode()
            context = section(text, "## Context")
            directory = re.search(r"^(?:- )?working_dir:\s*(.+)$", context, re.M)
            if directory:
                base = path.parent / directory[1].strip()
            if key == leaf:
                description = path
                for line in section(text, "## Scope").splitlines():
                    if line.startswith("Target files:"):
                        listed.extend(line.partition(":")[2].split(","))
        for token in listed:
            path = (base / token.strip()).resolve()
            if token.strip() and path.is_relative_to(root):
                (targets if key == leaf else other).add(path.relative_to(root).as_posix())
    require(description, "leaf-state")
    return root, frozen, targets - frozen, other, description, any(t == "test" for _, t in commits)


def draft(path: Path, leaf: str, ref: dict, opened: list) -> list | None:
    try:
        d = decode(read(path, "draft-invalid"), "draft-invalid")
    except Failure as exc:
        if exc.status == 2:
            raise
        return None
    return valid_rows(d, leaf, ref, opened)


def valid_rows(d: dict, leaf: str, ref: dict, opened: list) -> list | None:
    if not (fields(d, "schema_version kind leaf_id review findings") and schema(d)
            and d["kind"] == "repair_classification_draft" and d["leaf_id"] == leaf
            and d["review"] == {k: ref[k] for k in ("seq", "file_sha256")}
            and type(d["review"]["seq"]) is int and isinstance(d["findings"], list)
            and len(d["findings"]) == len(opened)):
        return None
    for row, source in zip(d["findings"], opened):
        if not (fields(row, "finding class reproduction expected question") and row["finding"] == source["id"]
                and row["class"] in CLASSES and matches(r"[^\r\n]+", row["expected"]) and row["expected"].strip()
                and fields(row["reproduction"], "kind test check")):
            return None
        rep = row["reproduction"]
        if rep["kind"] not in REPRO or any(v is not None and not matches(r"[^\r\n]+", v)
                                           for v in (rep["test"], rep["check"])):
            return None
        if row["class"] == "missing-context":
            if not matches(r"[^\r\n]+", row["question"]) or not row["question"].strip():
                return None
        elif row["question"] is not None:
            return None
    return d["findings"]


def reproduction(rep: dict, finding: dict, kind: str, test_mode: str, root: Path, frozen: set) -> bool:
    test, check = rep["test"], rep["check"]
    if kind == "test-missing":
        return test_mode in ("ordinary", "pre-tdd") and rep["kind"] == "coverage" and test is check is None
    if rep["kind"] == "failing-check":
        return test is None and bool(check) and check == finding.get("check")
    if rep["kind"] == "frozen-test":
        path, _, name = (test or "").partition("::")
        return (test_mode in ("ordinary", "characterize") and check is None and bool(name)
                and path in frozen and (root / path).is_file() and (root / path).resolve() == root / path)
    return test is check is None and ((rep["kind"] == "new-test" and test_mode in ("ordinary", "pre-tdd"))
                                      or (rep["kind"] == "inspection" and test_mode == "n-a"))


def evaluate(record: dict, rows: list | None, test_mode: str, scope: tuple) -> dict:
    root, frozen, allowed, other, _, test_commit = scope
    reasons = set()
    findings = []
    opened = [f for f in record["findings"] if f["status"] == "open"]
    obligations = {o["id"]: o for o in record["obligations"]}
    unmet = [k for k, o in obligations.items() if o["state"] in ("failed", "unverified")]
    if set(unmet).difference(*(f["obligations"] for f in opened)):
        reasons.add("unlinked-obligation")
    if any(f["status"] == "owner-decision" for f in record["findings"]):
        reasons.add("owner-decision-pending")
    if not opened:
        reasons.add("no-open-finding")
    if not test_commit and test_mode in ("ordinary", "characterize"):
        reasons.add("frozen-set-unknown")
    if record["verdict"] != "NEEDS WORK":
        reasons.add("verdict-not-needs-work")
    if rows is None:
        reasons.add("draft-invalid")
    for source, row in zip(opened, rows or []):
        ids = source["obligations"]
        risks = {risk for key in ids for risk in obligations[key]["risks"]}
        locations = {item["path"] for item in source["locations"]}
        overrides = {}
        if source["severity"] == "critical":
            overrides["critical-severity"] = "hard-stop"
        if any(i.startswith(("INV-", "OFF-")) for i in ids):
            overrides["invariant-or-off-limits"] = "hard-stop"
        if risks & {"security", "data-integrity"}:
            overrides["risk-hard"] = "hard-stop"
        if risks & {"contract", "migration", "shared-dependency", "uncertain"}:
            overrides["risk-contract"] = "contract-divergence"
        if locations & other:
            overrides["cross-leaf"] = "contract-divergence"
        kind = max([row["class"], *overrides.values()], key=CLASSES.index)
        if kind not in CLASSES[:3]:
            reasons.add("class-ineligible")
        else:
            if kind != "test-missing" and locations and not locations & allowed:
                reasons.add("frozen-location")
            if not reproduction(row["reproduction"], source, kind, test_mode, root, frozen):
                reasons.add("reproduction-invalid")
        findings.append(row | {"draft_class": row["class"], "class": kind, "severity": source["severity"],
                               "overrides": sorted(overrides)})
    return dict(test_mode=test_mode, findings=findings, unmet_obligations=unmet,
                eligible=not reasons, reasons=sorted(reasons))


def classification(task: Path, ep: str, entry: dict, ref: dict, result: dict) -> dict:
    seq = next_number(task, ep, "C", entry["seq"])
    record = dict(schema_version=1, kind="repair_classification", episode_id=ep, seq=seq, review=ref, **result)
    record["record_digest"] = signature(record)
    reasons = record["reasons"]
    line = (f"- {ep} | classified | C{seq} record {digest(canonical(record))} | review #{ref['seq']}"
            f" | eligible {'no' if reasons else 'yes'} | reasons {','.join(reasons) or 'none'}")
    return dict(record=record, line=line, record_path=f"repairs/classifications/{ep}.C{seq}.json",
                close_line=f"- {ep} | closed | ineligible | {reasons[0]}" if reasons else None)


def reserve(args: argparse.Namespace, task: Path, ep: str, entry: dict, state: str, ref: dict,
            record: dict, scope: tuple, start: dict, test_mode: str) -> dict:
    """Build a first local contract only after re-evaluating the published classification."""
    root, frozen, allowed, _, description, _ = scope
    p, label = policy(args)
    require(label == entry["opened"][3], "policy-changed")
    require(entry["last"] not in ("reserved", "dispatched"), "attempt-pending")
    require(entry["last"] == "classified" and entry["attempt"] == 0, "attempt-state")
    require(args.slot == "local" and (not p or p["start"] == "local"), "slot-order")
    require(not any((args.local_model, args.effort, args.context_answers)), "attempt-state")
    model = decode(read(Path(args.model)), "json-invalid")
    require(model == {"status": "session-default", "requested": None, "resolved": None}, "model-unresolved")
    classified = entry["classification"]
    require(classified["eligible"] and classified["review"] == ref, "attempt-state")
    rows = [{k: item[k] for k in ("finding", "reproduction", "expected", "question")} |
            {"class": item["draft_class"]} for item in classified["findings"]]
    opened = [f for f in record["findings"] if f["status"] == "open"]
    leaf = ep.split(".")[0]
    stored = dict(schema_version=1, kind="repair_classification_draft", leaf_id=leaf, findings=rows,
                  review=dict(seq=ref["seq"], file_sha256=ref["file_sha256"]))
    require(valid_rows(stored, leaf, ref, opened) is not None, BAD)
    checked = evaluate(record, rows, test_mode, scope)
    require(all(classified[k] == v for k, v in checked.items()), BAD)
    require(all(row["class"] != "missing-context" for row in rows), "context-answer-missing")
    status = git(root, "status", "--porcelain=v1", "-z", "--untracked-files=all", "--no-renames")
    for line in status.decode().split("\0"):
        require(not line or (root / line[3:]).is_relative_to(task.parents[2]), "tree-changed")
    tests = []
    for path in sorted(frozen):
        file = root / path
        require(file.resolve() == file, "tree-changed")
        tests.append(dict(path=path, sha256=digest(read(file)) if file.exists() else None))
    ident = ep + ".A" + str(next_number(task, ep, "A", entry["attempt"]))
    findings = []
    obligations = {o["id"]: o for o in record["obligations"]}
    for f, row in zip(opened, rows):
        summary = {k: f[k] for k in ("severity", "title", "locations", "evidence", "check", "same_as")}
        summary["obligations"] = [{k: obligations[i][k] for k in ("id", "kind", "state")} for i in f["obligations"]]
        findings.append(summary | {k: row[k] for k in ("finding", "class", "reproduction", "expected")}
                        | {"context_answer": None})
    runbook = section(read(task.parents[2] / "context/runbook.md").decode(), "## Commands")
    checks = [name for name in ("test", "lint", "typecheck") if re.search(
        rf"^{name}:[ \t]*(?!\(none\))[^\s].*$", runbook, re.M)]
    evidence = []
    for item in record["checks"]:
        if any(f["check"] == item["check"] for f in opened):
            evidence.append(dict(check=item["check"], receipt_id=item["receipt_id"], mode=None,
                                 stdout_sha256=None, stderr_sha256=None, reference=None,
                                 artifact_id=None, manifest_sha256=None))
    file_policy = None if not p else dict(policy_id=p["policy_id"], policy_version=p["policy_version"],
                                           sha256=label.split()[-1])
    needs_red = any(row["reproduction"]["kind"] in ("coverage", "new-test") for row in rows)
    contract = dict(schema_version=1, kind="repair_contract", episode_id=ep, attempt_id=ident, slot="local",
                    task_id=task.name, leaf_id=ep.split(".")[0], contract_digest=ref["contract_digest"],
                    policy=dict(name="bounded-local", version=1, file=file_policy),
                    description=dict(path=description.relative_to(task).as_posix(), sha256=digest(read(description))),
                    design_sha256=digest(section(state, "## Solution Design", raw=True).encode()),
                    packet=dict(packet_digest=args.packet_digest, task_contract_hash=args.task_contract_hash),
                    review={k: ref[k] for k in ("seq", "file_sha256", "verdict")},
                    classification=dict(seq=classified["seq"], record_digest=classified["record_digest"]),
                    start=start, test_mode=test_mode, frozen_tests=tests, frozen_tests_digest=digest(canonical(tests)),
                    allowed_paths=sorted(allowed), required_checks=checks, findings=findings,
                    evidence_refs=dict(tdd_output=[], checks=evidence),
                    dispatch=dict(role="implementer", model=model | {"actual": None}, effort=None, escalation=None),
                    slots=dict(local=dict(used=1, limit=1), escalated=dict(used=0, limit=1)), previous_attempts=[],
                    blocker_codes=BLOCKERS, report_forms=["RED", "GREEN"] if needs_red else ["GREEN"])
    contract["record_digest"] = signature(contract)
    return dict(record=contract, record_path=f"repairs/contracts/{ident}.json",
                line=f"- {ident} | reserved | slot local | model session-default | effort none | record {digest(canonical(contract))}")


def close(args: argparse.Namespace, ep: str, entry: dict) -> dict:
    require(entry["last"] == "classified", "attempt-state")
    current = entry["classification"]
    if args.terminal or args.detail:
        require((args.terminal, args.detail) == ("ineligible", "intent-unresolved"), "usage", 2)
        require(any(f["class"] == "missing-context" for f in current["findings"]), "attempt-state")
        detail = args.detail
    else:
        require(not current["eligible"] and current["reasons"], "attempt-state")
        detail = current["reasons"][0]
    return dict(line=f"- {ep} | closed | ineligible | {detail}")


COMMANDS = {
    "version": "", "check-policy": "policy", "pending": "task", "status": "work task leaf",
    "recover-bookkeeping": "work task leaf", "next-action": "work task leaf event", "finalize": "work task episode",
    "open": "work task leaf review", "classify": "work task episode review draft",
    "reserve": "work task episode slot harness model", "dispatch": "work task attempt",
    "check": "work task attempt stage", "outcome": "work task attempt harness",
    "cancel": "work task attempt reason", "close": "work task episode",
}
OPTIONAL = {"check-policy": "harness", "status": "harness recovery-only", "open": "initial-verdict",
            "reserve": "local-model effort context-answers packet-digest task-contract-hash",
            "dispatch": "worker-ref", "outcome": "worker blocker review recheck-unrecorded", "close": "terminal detail"}


class Parser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise Failure("usage", 2)


def arguments(cmd: str) -> argparse.Namespace:
    require(cmd in COMMANDS, "usage", 2)
    parser = Parser(allow_abbrev=False, add_help=False)
    parser.set_defaults(no_policy=False)
    if cmd in ("status", "open", "reserve", "outcome"):
        group = parser.add_mutually_exclusive_group()
        group.add_argument("--policy")
        group.add_argument("--no-policy", action="store_true")
    required = COMMANDS[cmd].split()
    for key in required + OPTIONAL.get(cmd, "").split():
        action = "store_true" if key in ("recovery-only", "recheck-unrecorded") else "store"
        parser.add_argument("--" + key, required=key in required, action=action)
    args = parser.parse_args(sys.argv[2:])
    for key, pattern in (("leaf", LEAF), ("episode", EP), ("attempt", AT), ("slot", "local|escalated"),
                         ("harness", "claude|codex"), ("stage", "red|green"), ("packet_digest", SHA),
                         ("task_contract_hash", SHA)):
        value = getattr(args, key, None)
        require(value is None or matches(pattern, value), "usage", 2)
    return args


def decide(cmd: str, args: argparse.Namespace) -> dict:
    if cmd == "version":
        return dict(schema_version=1, record_schemas=SCHEMAS, registries=REGISTRY)
    if cmd == "check-policy":
        _, label = policy(args)
        return dict(policy=label)
    if os.environ.get("ORCHESTRAIL_REPAIR_POLICY", "") not in ("", "on"):
        exempt = cmd == "pending" or (cmd == "status" and args.recovery_only)
        if cmd == "next-action":
            exempt = decode(read(Path(args.event)), "json-invalid").get("action") == "inactive-resume"
        require(exempt, "disabled", 4)
    task = Path(args.task).resolve()
    require(task.is_dir() and len(task.parents) >= 3 and not (task / "state.md").is_symlink(), "path-invalid", 2)
    state = read(task / "state.md").decode()
    episodes = ledger(task, state)
    require(cmd in ("open", "classify", "reserve", "close"), "attempt-state")
    work = Path(args.work)
    require(work.is_absolute() and work.is_dir(), "path-invalid", 2)
    work = work.resolve()
    all_blocks = blocks(state)
    leaf = args.leaf if cmd == "open" else args.episode.split(".")[0]
    block = all_blocks.get(leaf, {})
    prior = [key for key in episodes if key.startswith(leaf + ".")]
    if cmd == "open":
        require(not prior or "closed" in episodes[prior[-1]], "episode-open")
        require(not args.initial_verdict, "leaf-state")
    else:
        ep = args.episode
        entry = episodes.get(ep)
        require(entry and "closed" not in entry, "attempt-state")
        if cmd == "close":
            return close(args, ep, entry)
    require(block.get("atomic-execution") == "complete" and block.get("atomic-validation") == "failed", "leaf-state")
    start = location(work)
    require(block.get("branch") == start["branch"], "tree-changed")
    if cmd == "reserve":
        require(entry["last"] not in ("reserved", "dispatched"), "attempt-pending")
        require("classification" in entry, "attempt-state")
        path = str(task / "verification" / "reviews" / leaf / f"{entry['classification']['review']['seq']}.json")
    else:
        path = args.review
    record, ref = review(task, leaf, block, path, start["head"])
    if cmd == "open":
        require(ref["verdict"] == "NEEDS WORK", "review-invalid")
        _, label = policy(args)
        if prior:
            last = episodes[prior[-1]]
            if last["closed"][0] not in ("accepted", "resolved-outside") and last["opened"][0] == ref["contract_digest"]:
                assumptions = section(section(state, "## Task Analysis"), "### Assumptions")
                require(any(matches(r"- repair-reopen: " + re.escape(prior[-1]) + r" — .+ \(source: user\)", line)
                            for line in assumptions.splitlines()), "reopen-required")
        return dict(line=f"- {leaf}.E{len(prior)+1} | opened | contract {ref['contract_digest']}"
                    f" | review #{ref['seq']} {ref['file_sha256']} | policy bounded-local@1 file {label}"
                    f" | branch {start['branch']} | worktree {start['worktree_id']} | prior {','.join(prior) or 'none'}")
    opening = entry["opened"]
    require(opening[4:6] == (start["branch"], start["worktree_id"]), "tree-changed")
    require(ref["contract_digest"] == opening[0], "contract-changed")
    if "outcome" not in entry:
        require((str(ref["seq"]), ref["file_sha256"]) == opening[1:3], "review-invalid")
    scope = paths(work, task, leaf, all_blocks, len(start["head"]))
    if cmd == "reserve":
        return reserve(args, task, ep, entry, state, ref, record, scope, start, mode(block))
    require(entry["last"] in ("opened", "outcome"), "attempt-state")
    rows = draft(Path(args.draft), leaf, ref, [f for f in record["findings"] if f["status"] == "open"])
    return classification(task, ep, entry, ref, evaluate(record, rows, mode(block), scope))


def main() -> int:
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        result = decide(cmd, arguments(cmd))
        sys.stdout.buffer.write(canonical(dict(ok=True, subcommand=cmd, **result)))
        return 0
    except Failure as exc:
        code, status = exc.code, exc.status
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError, RuntimeError):
        code, status = "json-invalid", 2
    detail = "repair request refused"
    print(f"{code}: {detail}", file=sys.stderr)
    error = dict(reasons=[code]) if status == 1 else dict(error=code, detail=detail)
    sys.stdout.buffer.write(canonical(dict(ok=False, subcommand=cmd, **error)))
    return status


if __name__ == "__main__":
    sys.exit(main())
