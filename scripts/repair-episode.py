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
import runpy
import subprocess

# Persisted last_action values retain the original validation protocol prefix.
VALIDATION_PREFIX = "pav-"
CHECK_DONE = VALIDATION_PREFIX + "check DONE"
PROPOSAL_DONE = VALIDATION_PREFIX + "propose done"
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
    def __init__(self, code: str, status: int = 1, paths=None):
        self.code = code
        self.status = status
        self.paths = paths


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
        match = re.match(rf"^(?:\[composite\] )?({LEAF}) \| ", line)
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


def location(work: Path, *, attached: bool = True) -> dict:
    top = Path(git(work, "rev-parse", "--show-toplevel", code="not-a-repository").decode().rstrip("\n")).resolve()
    branch = git(work, "rev-parse", "--abbrev-ref", "HEAD").decode().strip()
    require(not attached or (branch != "HEAD" and matches(r"[^\s|;]+", branch)), "tree-changed")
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
    effort_keys = set()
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
            episodes[ep] = dict(opened=values, last=action, line=line, files=[], attempts={}, attempt=0, seq=0)
            continue
        entry = episodes.get(ep)
        require(entry and entry["last"] in PREVIOUS[action], BAD)
        if action == "finalized":
            require(entry["closed"][0] == "accepted" and (values[1] == "ready" or values[2] != "none"), BAD)
        if action == "classified":
            require(int(values[0]) > entry["seq"], BAD)
            entry["seq"] = int(values[0])
            entry["files"].append(("classifications", ep + ".C" + values[0], values[1], values))
        if number:
            at = ep + ".A" + number
            if action == "reserved":
                require(int(number) > entry["attempt"] and entry["classified"][3] == "yes", BAD)
                used = slots(entry)
                require(not used[values[0]]["used"] and not used["escalated"]["used"]
                        and not cancellation_stop(entry), BAD)
                if values[2] != "none":
                    require(values[2].startswith(leaf + ".implementer.") and values[2] not in effort_keys, BAD)
                    effort_keys.add(values[2])
                entry["attempts"][at] = dict(slot=values[0], model=values[1], effort=values[2])
                entry["attempt"] = int(number)
                entry["files"].append(("contracts", at, values[-1], values))
            else:
                require(int(number) == entry["attempt"], BAD)
                entry["attempts"][at][action] = values
                if action == "outcome":
                    entry["files"].append(("outcomes", at, values[-1], values))
        entry[action] = values
        entry["last"] = action
        entry["line"] = line
    for ep, entry in episodes.items():
        try:
            verify_saved(task, ep, entry, state)
        except (KeyError, TypeError, AttributeError, ValueError):
            raise Failure(BAD)
    return episodes


def verify_saved(task: Path, ep: str, entry: dict, state: str) -> None:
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
            if required and "outcomes" in entry:
                previous = entry["outcomes"]
                require(previous["next_action"] == "classify" and previous["review"]
                        and all(previous["review"][k] == record["review"][k]
                                for k in ("seq", "file_sha256", "verdict")), BAD)
            elif required:
                require((values[2], record["review"].get("file_sha256")) == entry["opened"][1:3], BAD)
            entry["classification"] = record
        else:
            require(record.get("attempt_id") == name, BAD)
            if directory == "outcomes":
                require(record.get("outcome") == values[0] and record.get("verdict_source") == values[2]
                        and record.get("progress") == values[3] and record["slot"] == entry["attempts"][name]["slot"]
                        and values[1] == (f"#{record['review']['seq']}" if record["review"] else "none"), BAD)
                if required and record["outcome"] == "accepted":
                    require(record["review"]["verdict"] == "DONE" and record["verdict_source"] == "review"
                            and record["progress"] == "resolved" and record["terminal"] == "accepted"
                            and record["detail"] == "recheck-done" and record["next_action"] == "continue", BAD)
            if directory == "contracts":
                require(record.get("slot") == values[0] and record.get("contract_digest") == entry["opened"][0], BAD)
                require(record["leaf_id"] == ep.split(".")[0] and record["task_id"] == task.name
                        and (record["start"]["branch"], record["start"]["worktree_id"]) == entry["opened"][4:6]
                        and matches("[0-9a-f]{40}|[0-9a-f]{64}", record["start"]["head"])
                        and record["frozen_tests_digest"] == digest(canonical(record["frozen_tests"])), BAD)
                if required:
                    classified = entry["classification"]
                    require(record["classification"] == dict(seq=classified["seq"], record_digest=classified["record_digest"])
                            and record["start"]["head"] == classified["review"]["subject_head"]
                            and record["review"] == {k: classified["review"][k] for k in ("seq", "file_sha256", "verdict")}, BAD)
                dispatch = record["dispatch"]
                effort = dispatch["effort"]
                require(model_name(dispatch["model"]) == values[1] and dispatch["model"]["actual"] is None
                        and (effort["decision_key"] if effort else "none") == values[2], BAD)
                if effort and required:
                    saved = task / "repairs/effort" / (name + ".json")
                    require(saved.resolve() == saved, BAD)
                    data = read(saved, BAD)
                    require(digest(data) == effort["envelope_sha256"], BAD)
                    try:
                        obj = envelope(data)
                    except Failure:
                        raise Failure(BAD)
                    decision = obj["decision"]
                    declared = (dispatch["escalation"] or {}).get("effort")
                    expected = dict(value=declared, reference=name) if declared else None
                    require(obj["key"] == values[2] and obj["request"]["escalation"] == expected
                            and obj["request"]["model"] == decision["model"] == values[1]
                            and obj["request"]["harness"] == decision["harness"]
                            and obj["request"]["dispatch"] == decision["dispatch"]
                            and decision["dispatch"]["scope"] == record["leaf_id"]
                            and decision["dispatch"]["role"] == "implementer"
                            and decision["outcome"] == effort["outcome"] and decision["resolved"] == effort["resolved"]
                            and effort_row(obj["key"], decision) in section(state, "## Effort Decisions", BAD).splitlines(), BAD)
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


def check_notes(block: dict, leaf: str) -> list:
    prefix = f"verification: review {leaf} check "
    return [item[len(prefix):] for item in notes(block) if item.startswith(prefix)]


def review(task: Path, leaf: str, block: dict, path: str, head: str) -> tuple:
    marker = (check_notes(block, leaf) or [""])[-1]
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


COMMIT_ENTRY = r"([a-f0-9]{7,64}) ([a-z]+)(?:\([^)]*\))?!?: .+"


def commit_entries(value: str) -> list[str]:
    """Split `commits:` without cutting a summary at its own commas."""
    entries = []
    for piece in value.split(", "):
        if entries and not matches(r"[0-9a-f]{40}|[0-9a-f]{64}", piece) and not re.match(COMMIT_ENTRY, piece):
            entries[-1] += ", " + piece
        else:
            entries.append(piece)
    return entries


def history(work: Path, value: str, length: int) -> list:
    code = "commits-invalid"
    entries = []
    if value in ("", "none", "—"):
        return []
    require(all(piece.strip() for piece in value.split(", ")), code)
    for entry in commit_entries(value):
        titled = re.match(COMMIT_ENTRY, entry)
        require(titled or matches(r"[0-9a-f]{%d}" % length, entry), code)
        entries.append(titled.groups() if titled else (entry, None))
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


def commit_diff(work: Path, sha: str, format_flag: str) -> bytes:
    """Include merge resolutions relative to the first parent and root additions."""
    header = git(work, "cat-file", "commit", sha, code="commits-invalid").partition(b"\n\n")[0]
    first = next((line[7:].decode() for line in header.splitlines() if line.startswith(b"parent ")), None)
    if first is not None:
        require(matches(r"[0-9a-f]{40}|[0-9a-f]{64}", first), "commits-invalid")
    return git(work, "diff-tree", "-r", "-z", "--no-commit-id", format_flag, "--no-renames",
               first or "--root", sha, code="commits-invalid")


def paths(work: Path, task: Path, leaf: str, all_blocks: dict, length: int) -> tuple:
    root = Path(git(work, "rev-parse", "--show-toplevel").decode().strip()).resolve()
    commits = history(work, all_blocks[leaf].get("commits", ""), length)
    frozen = set()
    for sha, kind in commits:
        if kind == "test":
            data = commit_diff(work, sha, "--name-only")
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
    tracked = set(git(root, "ls-files", "--cached", "-z").decode().split("\0"))
    allowed = {path for path in (targets & tracked) - frozen if (root / path).is_file()}
    return root, frozen, allowed, other, description, any(t == "test" for _, t in commits)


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


def slots(entry: dict) -> dict:
    return {slot: dict(used=sum(a["slot"] == slot and "cancelled" not in a
                               for a in entry["attempts"].values()), limit=1)
            for slot in ("local", "escalated")}


def cancellation_stop(entry: dict) -> str | None:
    refused = {"local": 0, "escalated": 0}
    for attempt in entry["attempts"].values():
        reason = attempt.get("cancelled", (None,))[0]
        if reason in ("provider-limit", "permission-denied"):
            return "provider-stopped" if reason == "provider-limit" else reason
        if reason == "spawn-refused":
            refused[attempt["slot"]] += 1
            if refused[attempt["slot"]] >= 2:
                return "dispatch-refused"
    return None


def next_slot(entry: dict, config: dict | None, harness: str) -> str | None:
    current = slots(entry)
    if (entry["last"] not in ("classified", "cancelled", "outcome") or cancellation_stop(entry)
            or not entry["classification"]["eligible"] or current["escalated"]["used"]):
        return None
    if not current["local"]["used"]:
        return config["start"] if config else "local"
    last = entry["outcomes"]
    if (not last["terminal"] and config and harness in config["escalation"] and
            (last["next_action"] == "reserve-escalated" or
             (last["next_action"] == "classify" and entry["classification"]["review"]["seq"] == last["review"]["seq"]))):
        return "escalated"
    return None


def model_name(report: dict) -> str:
    value = report["resolved"]
    return f"{value['provider']}/{value['id']}" if value else "session-default"


def resolution(path: str, harness: str) -> dict:
    code = "model-unresolved"
    report = decode(read(Path(path)), "json-invalid")
    require({"status", "requested", "resolved"} <= report.keys(), code)
    provider = "anthropic" if harness == "claude" else "openai"
    for value in (report["requested"], report["resolved"]):
        require(value is None or (fields(value, "provider id") and value["provider"] == provider
                                   and matches(r"[^\s|;]{1,256}", value["id"])), code)
    requested, resolved = report["requested"], report["resolved"]
    require((report["status"] == "session-default" and requested is None)
            or (report["status"] == "resolved" and resolved and requested == resolved)
            or (report["status"] == "fallback" and resolved), code)
    return {key: report[key] for key in ("status", "requested", "resolved")}


def effort_row(key: str, d: dict) -> str:
    meta, role = d["policy"], d["dispatch"]
    label = f"{meta['policy_id']}@{meta['policy_version']}" if meta else "none"
    audit = [meta and meta["sha256"], d["capability"]["sha256"], d["session_runtime_sha256"],
             ",".join(d["rules"]), d["baseline_resolved"]]
    return (f"- {key} | {d['harness']} | {role['role']}/{role['stage']} | model {d['model']} "
            f"| outcome {d['outcome']} | requested {d['requested']} | resolved {d['resolved'] or 'none'} "
            f"| source {d['source']} | policy {label} | reasons {','.join(d['reasons']) or 'none'} "
            "| audit " + " ".join(v or "none" for v in audit))


def envelope(data: bytes) -> dict:
    """Share the request grammar without executing a resolver decision."""
    obj = decode(data, "json-invalid")
    code = "json-invalid"
    require(fields(obj, "schema_version request decision key") and schema(obj)
            and matches(KEY, obj["key"]) and canonical(obj) == data, code, 2)
    req, d = obj["request"], obj["decision"]
    validator = runpy.run_path(str(Path(__file__).with_name("effort-policy.py")))
    try:
        validator["validate_request"](req, req["harness"])
        require(fields(d, "schema_version kind harness model dispatch baseline requested source resolved "
                       "resolved_parameter baseline_resolved escalation_check session_runtime_sha256 actual "
                       "outcome reasons rules policy capability dimension_source") and schema(d)
                and d["kind"] == "effort_decision" and d["actual"] == "unknown", code, 2)
        validator["validate_request"](dict(req, harness=d["harness"], model=d["model"], dispatch=d["dispatch"]),
                                      d["harness"])
        token = validator["token"]
        reason_order = validator["REASON_ORDER"]
        require(d["outcome"] in ("requested", "not-requested", "stop")
                and d["source"] in ("baseline", "recommendation", "policy-minimum", "policy-target", "escalation")
                and all(v == "harness-default" or token(v) for v in (d["baseline"], d["requested"]))
                and all(v is None or token(v) for v in (d["baseline_resolved"], d["resolved"]))
                and ((d["outcome"] == "requested" and d["resolved"] == d["requested"]
                      and validator["parameter"](d["resolved_parameter"]))
                     or (d["outcome"] != "requested" and d["resolved"] is d["resolved_parameter"] is None))
                and d["dimension_source"] == f"requested:{d['harness']}:{d['resolved'] or 'none'}"
                and d["reasons"] == sorted(set(d["reasons"]), key=reason_order.index)
                and d["rules"] == sorted(set(d["rules"])) and all(matches(PID, v) for v in d["rules"]), code, 2)
        meta, cap, check = d["policy"], d["capability"], d["escalation_check"]
        require(meta is None or (fields(meta, "policy_id policy_version sha256") and matches(PID, meta["policy_id"])
                                 and matches(VER, meta["policy_version"]) and matches("[a-f0-9]{64}", meta["sha256"])), code, 2)
        require(fields(cap, "state runtime verified sha256") and cap["state"] in ("yes", "no", "invalid", "unknown")
                and (cap["runtime"] is None or validator["runtime"](cap["runtime"]))
                and (cap["verified"] is None or matches(r"\d{4}-\d\d-\d\d", cap["verified"]))
                and all(v is None or matches("[a-f0-9]{64}", v)
                        for v in (cap["sha256"], d["session_runtime_sha256"])), code, 2)
        require(check is None or (fields(check, "declared_supported resolved_at_least_declared")
                                   and all(type(v) is bool for v in check.values())), code, 2)
    except (ValueError, KeyError, TypeError, AttributeError):
        raise Failure(code, 2)
    return obj


def bind_effort(args: argparse.Namespace, task: Path, state: str, ident: str, model: str,
                declared: str | None) -> tuple:
    code = "effort-not-applied"
    leaf = ident.split(".")[0]
    journal = list(journal_files(task, leaf))
    tracked = journal and journal[-1][1]["episode_id"] == ident.split(".A")[0]
    if tracked:
        item = journal[-1][1]
        bound = item["source"]["kind"] == "effort-decision"
        require(bound == bool(args.effort), code)
        if bound:
            require(item["source"]["prospective"] == ident and item["after_sha256"] == digest(state.encode())
                    and not recover(task, Path(args.work), leaf)["pending_writes"], code)
    if not args.effort:
        require(not declared, code)
        return None, False
    data = read(Path(args.effort))
    obj = envelope(data)
    if tracked:
        require(item["source"]["envelope_sha256"] == digest(data), code)
    key, req, d = obj["key"], obj["request"], obj["decision"]
    role = dict(role="implementer", stage="execution", scope=leaf, leaf_kind="fix" if "-fix-" in leaf else "ordinary")
    expected = dict(reference=ident, value=declared) if declared else None
    require(req["harness"] == d["harness"] == args.harness and req["model"] == d["model"] == model
            and req["dispatch"] == d["dispatch"] == role and req["escalation"] == expected
            and d["outcome"] != "stop", code)
    prefix = leaf + ".implementer."
    rows = [line for line in section(state, "## Effort Decisions", code).splitlines()
            if line.startswith("- " + prefix)]
    require(rows and rows[-1] == effort_row(key, d) and key.startswith(prefix), code)
    allocated = [line for line in rows if not line.endswith(" | rejected-by-harness")]
    require(all(line.startswith(f"- {prefix}{n} | ") for n, line in enumerate(allocated, 1)), code)
    require(f" | effort {key} | " not in section(state, "## Repair Episodes"), code)
    for path in (task / "repairs/effort").glob("*.json"):
        require(path.resolve() == path and decode(read(path, code), code).get("key") != key, code)
    session = req["session"]
    runtime = hashlib.sha256(session["runtime"].encode()).hexdigest() if "runtime" in session else None
    require(runtime == d["session_runtime_sha256"], code)
    if d["outcome"] == "requested":
        require(session["parameter"] == "exposed" and session.get("parameter_name") == d["resolved_parameter"]
                and session["values"] and d["resolved"] in session["values"], code)
    check = d["escalation_check"]
    if declared:
        require(d["outcome"] == "requested" and "escalation-unverifiable" not in d["reasons"]
                and check and all(check.values()) and d["capability"]["state"] == "yes"
                and d["capability"]["runtime"] == session.get("runtime") and declared in session["values"]
                and (d["source"] != "escalation" or (d["resolved"] == declared
                     and "escalation-raised" in d["reasons"] and d["baseline_resolved"] != declared)), code)
    else:
        require(check is None and d["source"] != "escalation", code)
    return dict(decision_key=key, envelope_sha256=digest(data), outcome=d["outcome"],
                resolved=d["resolved"]), d["source"] == "escalation"


def dispatch_inputs(args: argparse.Namespace, task: Path, state: str, ident: str, config: dict | None) -> dict:
    escalated = args.slot == "escalated"
    require(escalated == bool(args.local_model), "usage", 2)
    entry = (config or {}).get("escalation", {}).get(args.harness) if escalated else None
    require(not escalated or entry, "escalation-unauthorized")
    model = resolution(args.model, args.harness)
    local = resolution(args.local_model, args.harness) if escalated else model
    declared = entry and entry["model"]
    if declared:
        require(model["status"] == "resolved" and model["requested"] == model["resolved"] == declared,
                "model-unresolved")
    else:
        require(model == local, "model-unresolved")
    effort, raised = bind_effort(args, task, state, ident, model_name(model), entry and entry["effort"])
    require(not escalated or raised or (declared and model["resolved"] != local["resolved"]), "escalation-identical")
    return dict(role="implementer", model=model | {"actual": None}, effort=effort, escalation=entry)


def answers(path: str | None, rows: list) -> dict:
    code = "context-answer-missing"
    questions = {r["finding"]: r["question"] for r in rows if r["class"] == "missing-context"}
    result = {}
    if path:
        try:
            items = json.loads(read(Path(path), code), object_pairs_hook=unique)
        except (ValueError, TypeError):
            raise Failure(code)
        require(isinstance(items, list), code)
        for item in items:
            require(fields(item, "finding question answer source"), code)
            key = item["finding"]
            require(isinstance(key, str) and key in questions and key not in result
                    and questions[key] == item["question"] and all(isinstance(item[k], str)
                    and item[k].strip() and item[k].splitlines() == [item[k]] for k in ("answer", "source")), code)
            result[key] = {k: item[k] for k in ("question", "answer", "source")}
    require(result.keys() == questions.keys(), code)
    return result


def check_reference(store: Path, item: dict) -> dict:
    rid = item["receipt_id"]
    gap = dict(check=item["check"], receipt_id=rid, mode=None, stdout_sha256=None, stderr_sha256=None,
               reference=None, artifact_id=None, manifest_sha256=None)
    if not matches(SHA, rid):
        return gap
    try:
        paths = list(store.glob("*/" + rid[7:] + ".json"))
        if len(paths) != 1 or paths[0].resolve() != paths[0]:
            return gap
        receipt = decode(read(paths[0]), BAD)
        # Validate the published receipt without opening any referenced output.
        verifier = runpy.run_path(str(Path(__file__).with_name("scoped_verification_engine.py")))
        if (receipt.get("check") != item["check"] or receipt.get("receipt_id") != rid
                or not verifier["valid_receipt"](receipt, paths[0], "sha256:" + paths[0].parent.name)):
            return gap
        output = receipt["output"]
        if output["mode"] == "direct":
            return gap | dict(mode="direct", stdout_sha256=(output["stdout"] or {}).get("sha256"),
                              stderr_sha256=(output["stderr"] or {}).get("sha256"))
        return gap | {k: output[k] for k in ("mode", "reference", "artifact_id", "manifest_sha256")}
    except (Failure, KeyError, OSError, TypeError, AttributeError, ValueError, OverflowError):
        pass
    return gap


def dirty_paths(root: Path, task: Path) -> dict:
    status = git(root, "status", "--porcelain=v1", "-z", "--untracked-files=all", "--no-renames")
    return {line[3:]: line[:2] for line in status.decode().split("\0")
            if line and not (root / line[3:]).is_relative_to(task.parents[2])}


def previous_attempts(entry: dict) -> list:
    result = []
    for ident, attempt in entry["attempts"].items():
        if "outcome" in attempt:
            outcome, _, _, progress, sha = attempt["outcome"]
            result.append(dict(attempt_id=ident, slot=attempt["slot"], outcome=outcome,
                               progress=progress, record_sha256=sha))
    return result


def reserve(args: argparse.Namespace, task: Path, ep: str, entry: dict, state: str, ref: dict,
            record: dict, scope: tuple, start: dict, test_mode: str) -> dict:
    """Validate the current candidate and bind every dispatch input before returning a reservation."""
    root, frozen, allowed, _, description, _ = scope
    p, label = args.policy_snapshot
    ident = ep + ".A" + str(next_number(task, ep, "A", entry["attempt"]))
    dispatch = dispatch_inputs(args, task, state, ident, p)
    counts = slots(entry)
    counts[args.slot]["used"] += 1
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
    context = answers(args.context_answers, rows)
    require(not dirty_paths(root, task), "tree-changed")
    description_path = description.relative_to(task).as_posix()
    description_digest = digest(read(description))
    design = section(state, "## Solution Design", raw=True)
    sources = [["task:" + description_path, description_digest]]
    for heading in ("Decision", "Invariants", "Off-limits"):
        raw = section(design, "### " + heading, raw=True)
        sources.append(["task:state.md → ## Solution Design → ### " + heading, digest(raw.encode()) if raw else None])
    require(digest(canonical(sources)) == ref["contract_digest"], "contract-changed")
    tests = []
    for path in sorted(frozen):
        file = root / path
        require(file.resolve() == file, "tree-changed")
        tests.append(dict(path=path, sha256=digest(read(file)) if file.exists() else None))
    findings = []
    obligations = {o["id"]: o for o in record["obligations"]}
    for f, row in zip(opened, rows):
        summary = {k: f[k] for k in ("severity", "title", "locations", "evidence", "check", "same_as")}
        summary["obligations"] = [{k: obligations[i][k] for k in ("id", "kind", "state")} for i in f["obligations"]]
        findings.append(summary | {k: row[k] for k in ("finding", "class", "reproduction", "expected")}
                        | {"context_answer": context.get(row["finding"])})
    runbook = task.parents[2] / "context/runbook.md"
    commands = section(read(runbook).decode(), "## Commands") if runbook.exists() else ""
    checks = []
    for name in ("test", "lint", "typecheck"):
        value = next((line[len(name) + 1:].strip() for line in commands.splitlines()
                      if line.startswith(name + ":")), "")
        if value and not value.startswith(("<", "(")):
            checks.append(name)
    store = Path(git(root, "rev-parse", "--path-format=absolute", "--git-common-dir").decode().strip())
    checks_by_name = {item["check"]: item for item in record["checks"]}
    evidence = []
    for name in dict.fromkeys(f["check"] for f in opened if f["check"]):
        require(name in checks_by_name, "review-invalid")
        evidence.append(check_reference(store / "orchestrail-verification/receipts", checks_by_name[name]))
    output = [n for n in notes(blocks(state)[leaf]) if n.startswith(("tdd: red output", "tdd: green output"))]
    file_policy = None if not p else dict(policy_id=p["policy_id"], policy_version=p["policy_version"],
                                           sha256=label.split()[-1])
    needs_red = any(row["reproduction"]["kind"] in ("coverage", "new-test") for row in rows)
    contract = dict(schema_version=1, kind="repair_contract", episode_id=ep, attempt_id=ident, slot=args.slot,
                    task_id=task.name, leaf_id=ep.split(".")[0], contract_digest=ref["contract_digest"],
                    policy=dict(name="bounded-local", version=1, file=file_policy),
                    description=dict(path=description_path, sha256=description_digest),
                    design_sha256=digest(design.encode()),
                    packet=dict(packet_digest=args.packet_digest, task_contract_hash=args.task_contract_hash),
                    review={k: ref[k] for k in ("seq", "file_sha256", "verdict")},
                    classification=dict(seq=classified["seq"], record_digest=classified["record_digest"]),
                    start=start, test_mode=test_mode, frozen_tests=tests, frozen_tests_digest=digest(canonical(tests)),
                    allowed_paths=sorted(allowed), required_checks=checks, findings=findings,
                    evidence_refs=dict(tdd_output=output, checks=evidence),
                    dispatch=dispatch,
                    slots=counts, previous_attempts=previous_attempts(entry),
                    blocker_codes=BLOCKERS, report_forms=["RED", "GREEN"] if needs_red else ["GREEN"])
    contract["record_digest"] = signature(contract)
    key = (dispatch["effort"] or {}).get("decision_key", "none")
    model = model_name(dispatch["model"])
    return dict(record=contract, record_path=f"repairs/contracts/{ident}.json",
                line=f"- {ident} | reserved | slot {args.slot} | model {model} | effort {key} | record {digest(canonical(contract))}")


def attempt_changes(root: Path, task: Path, block: dict, contract: dict, current: dict) -> tuple:
    """Check actual ancestry and per-commit paths, including edits later reverted."""
    start = contract["start"]
    head = current["head"]
    listed = dict(history(root, block.get("commits", ""), len(head)))
    foreign = (current["branch"] != start["branch"] or current["worktree_id"] != start["worktree_id"])
    try:
        git(root, "merge-base", "--is-ancestor", start["head"], head)
    except Failure as exc:
        if exc.status != 1:
            raise
        foreign = True
    commits = []
    scope = False
    frozen = {f["path"] for f in contract["frozen_tests"]}
    for sha in git(root, "rev-list", "--reverse", start["head"] + ".." + head).decode().split():
        kind = listed.get(sha)
        if kind not in ("test", "fix"):
            foreign = True
            if not kind:
                message = git(root, "cat-file", "commit", sha).partition(b"\n\n")[2]
                label = re.match(rb"([a-z]+)(?:\([^)]*\))?!?: ", message)
                kind = label[1].decode() if label else "unknown"
        changes = commit_diff(root, sha, "--name-status")
        pairs = changes.decode().split("\0")[:-1]
        names = []
        for code, name in zip(pairs[::2], pairs[1::2]):
            if (root / name).is_relative_to(task.parents[2]):
                continue
            names.append(name)
            if kind == "test":
                scope |= code != "A" or name in frozen or any(c["type"] == "fix" for c in commits)
            else:
                scope |= code == "A" or name not in contract["allowed_paths"]
        commits.append(dict(sha=sha, type=kind, paths=sorted(names)))
    return commits, foreign, scope


def check_marker(block: dict, contract: dict) -> tuple:
    markers = check_notes(block, contract["leaf_id"])
    answered = contract["review"]
    pattern = rf"#{answered['seq']} (full-leaf|finding-led) {answered['file_sha256']}"
    index = next((i for i, marker in enumerate(markers) if matches(pattern, marker)), None)
    require(index is not None, "review-invalid")
    return markers[index], markers[-1] if index + 1 < len(markers) else None


def green_note(block: dict, contract: dict) -> bool:
    prefix = "tdd: repair green — " + contract["attempt_id"] + " — "
    return any(item.startswith(prefix) for item in notes(block))


def validation_file(path: Path, code: str = "review-invalid") -> dict:
    require(path.resolve() == path, code)
    data = read(path, code)
    obj = decode(data, code)
    require(schema(obj) and canonical(obj) == data, code)
    return obj


def verify_check(task: Path, contract: dict, head: str, ref: dict | None, worker: str | None) -> None:
    """Bind published bytes to one independent dispatch, never just the candidate HEAD."""
    code = "review-invalid"
    ident = contract["attempt_id"]
    folder = task / "repairs/validation"
    intents = list(folder.glob(ident + ".check.*.intent.json"))
    require(len(intents) == 1, code)
    intent = validation_file(intents[0])
    seq = intent.get("seq")
    # A proven non-dispatch reuses the intent. A started check cannot be replaced.
    require(type(seq) is int and seq == 1, code)
    stem = f"{ident}.check.{seq}"
    answered = contract["review"]
    require(intents[0].name == stem + ".intent.json" and intent == dict(
        contract["start"], schema_version=1, attempt_id=ident, phase="check", seq=seq,
        head=head, review=f"#{answered['seq']} {answered['file_sha256']}"), code)
    dispatch_path = folder / (stem + ".dispatch.json")
    result_path = folder / (stem + ".result.json")
    if ref is None:
        require(not result_path.exists() and not result_path.is_symlink(), code)
        for path in (task / "verification/reviews" / contract["leaf_id"]).glob("*.json"):
            if matches(NUM, path.stem) and int(path.stem) > answered["seq"]:
                require(path.resolve() == path, code)
                published = decode(read(path, code), code)
                require(published.get("step") != "check", code)
        return
    dispatch = validation_file(dispatch_path)
    require(fields(dispatch, "schema_version intent_sha256 worker_ref") and
            dispatch["intent_sha256"] == digest(canonical(intent)), code)
    validator = dispatch["worker_ref"]
    require(validator is None or (matches("[A-Za-z0-9._:-]{1,128}", validator) and validator != worker), code)
    result = validation_file(result_path)
    require(fields(result, "schema_version dispatch_sha256 review leaf_delta proposal close")
            and result["dispatch_sha256"] == digest(canonical(dispatch))
            and result["review"] == f"#{ref['seq']} {ref['file_sha256']}"
            and result["proposal"] is None and result["close"] is None, code)
    delta = result["leaf_delta"]
    if delta is not None:
        require(isinstance(delta, dict) and delta.get("atomic-validation") ==
                ("in-progress" if ref["verdict"] == "DONE" else "failed")
                and delta.get("notes") == f"verification: review {contract['leaf_id']} check "
                f"#{ref['seq']} {ref['scope']} {ref['file_sha256']}", code)


def reviewed_candidate(task: Path, block: dict, contract: dict, head: str, worker: str | None,
                       path: str | None = None) -> tuple:
    leaf = contract["leaf_id"]
    original, latest = check_marker(block, contract)
    directory = task / "verification/reviews" / leaf
    answered = contract["review"]
    previous, _ = review(task, leaf, {"notes": f"verification: review {leaf} check {original}"},
                         str(directory / f"{answered['seq']}.json"), contract["start"]["head"])
    require(previous["verdict"] == "NEEDS WORK" and
            previous["contract"]["contract_digest"] == contract["contract_digest"], "review-invalid")
    if latest is None:
        require(path is None, "review-invalid")
        return previous, None, None
    marker = re.fullmatch(rf"#({NUM}) (full-leaf|finding-led) ({SHA})", latest)
    require(marker and int(marker[1]) > answered["seq"], "review-invalid")
    record, ref = review(task, leaf, block, path or str(directory / (marker[1] + ".json")), head)
    check = record.get("recheck")
    prior = check.get("prior") if isinstance(check, dict) else None
    require(isinstance(prior, dict) and type(prior.get("seq")) is int and prior["seq"] == previous["seq"]
            and prior.get("record_digest") == previous["record_digest"]
            and record.get("minimum_scope") in ("full-leaf", "finding-led")
            and (record["minimum_scope"] != "full-leaf" or record["scope"] == "full-leaf"), "review-invalid")
    ref = dict(seq=ref["seq"], file_sha256=ref["file_sha256"], verdict=ref["verdict"],
               scope=record["scope"], minimum_scope=record["minimum_scope"])
    verify_check(task, contract, head, ref, worker)
    return previous, record, ref


def progress(task: Path, entry: dict, prior: dict | None, record: dict | None) -> dict:
    result = dict(progress="not-assessed", resolved=[], remains=[], withdrawn=[], owner_accepted=[],
                  new=[], repeats=[], regressed_obligations=[])
    if record is None:
        return result
    code = "review-invalid"
    pending = {f["id"] for f in prior["findings"] if f["status"] == "open"}
    require(isinstance(record.get("outcomes"), list), code)
    for row in record["outcomes"]:
        require(isinstance(row, dict) and matches(r"[^ ]+", row.get("finding")) and row["finding"] in pending
                and row.get("outcome") in ("resolved", "remains", "withdrawn", "owner-decision", "owner-accepted"), code)
        pending.remove(row["finding"])
        name = "remains" if row["outcome"] == "owner-decision" else row["outcome"].replace("-", "_")
        result[name].append(row["finding"])
    require(not pending, code)
    require({o["id"] for o in prior["obligations"]} == {o["id"] for o in record["obligations"]}, code)
    if record["verdict"] == "DONE":
        require(not result["remains"] and not any(f["status"] in ("open", "owner-decision")
                for f in record["findings"]) and all(o["state"] in ("verified", "carried")
                for o in record["obligations"]), code)
    seen = {f["id"] for f in prior["findings"]}
    leaf = entry["contracts"]["leaf_id"]
    folder = task / "verification/reviews" / leaf
    links = {}
    for path in folder.glob("*.json"):
        if not matches(NUM, path.stem) or int(path.stem) >= record["seq"]:
            continue
        require(path.resolve() == path, code)
        data = read(path, code)
        old = decode(data, code)
        require(old.get("scope_key") == leaf and old.get("seq") == int(path.stem) and
                old.get("record_digest") == signature(old) and isinstance(old.get("findings"), list), code)
        for finding in old["findings"]:
            require(isinstance(finding, dict) and matches(leaf + rf"/F{NUM}", finding.get("id")), code)
            if old["seq"] >= int(entry["opened"][1]):
                seen.add(finding["id"])
            if finding.get("same_as"):
                links[finding["id"]] = finding["same_as"]
    verified = {o["id"] for o in prior["obligations"] if o["state"] in ("verified", "carried")}
    result["regressed_obligations"] = [o["id"] for o in record["obligations"] if o["id"] in verified
                                       and o["state"] in ("failed", "unverified")]
    regression = bool(result["regressed_obligations"])
    for finding in record["findings"]:
        if finding["status"] != "open" or finding["id"] in seen:
            continue
        result["new"].append(finding["id"])
        link = finding.get("same_as")
        visited = set()
        while link is not None:
            require(matches(leaf + rf"/F{NUM}", link) and link not in visited, code)
            if link in seen:
                result["repeats"].append(finding["id"])
                break
            visited.add(link)
            link = links.get(link)
        else:
            regression |= finding["severity"] in ("critical", "important")
    result["progress"] = ("resolved" if record["verdict"] == "DONE" else "regression" if regression
                          else "progress" if result["resolved"] else "no-progress")
    return result


def outcome(args: argparse.Namespace, task: Path, state: str, entry: dict) -> dict:
    require(entry["last"] == "dispatched", "attempt-state")
    require((args.worker is None or args.worker in ("reported", "lost", "blocked", "provider-stopped"))
            and ((args.worker == "blocked") == (args.blocker is not None))
            and (args.blocker is None or args.blocker in BLOCKERS)
            and not (args.review and args.recheck_unrecorded), "usage", 2)
    config, label = policy(args)
    require(label == entry["opened"][3], "policy-changed")
    contract = entry["contracts"]
    leaf, ident, ep = contract["leaf_id"], contract["attempt_id"], contract["episode_id"]
    block = blocks(state)[leaf]
    worker = args.worker or ("reported" if green_note(block, contract) else "lost")
    root = Path(git(Path(args.work), "rev-parse", "--show-toplevel").decode().strip()).resolve()
    current = location(root, attached=False)
    commits, foreign, scope = attempt_changes(root, task, block, contract, current)
    stage = stage_check(argparse.Namespace(work=root, stage="green", attempt=ident), task, state, contract)
    clean = not stage["dirty"]
    terminal, detail, action = "stopped", None, "stop"
    source = "none"
    prior = record = ref = None
    if foreign:
        name, terminal = "foreign-change", "violation"
    elif stage["frozen_tests"] == "changed":
        name, terminal = "frozen-tests-changed", "violation"
    elif scope or (not clean and worker == "reported"):
        name, terminal = "scope-exceeded", "violation"
    elif "contract-changed" in stage["violations"]:
        name = terminal = "contract-changed"
    elif worker == "provider-stopped":
        name = worker
    elif worker == "blocked":
        name, detail = "worker-blocked", "worker-blocked-" + args.blocker
    elif not clean:
        name, detail = "worker-lost", "worker-lost-dirty"
    else:
        _, marker = check_marker(block, contract)
        blocked = block.get("blocker", "").startswith("verification check ") or marker == "none — blocked"
        if args.recheck_unrecorded:
            require(commits and not marker and not blocked, "attempt-state")
            verify_check(task, contract, current["head"], None, None)
        if blocked:
            name = "recheck-blocked"
        elif args.recheck_unrecorded or (commits and matches(
                "none — (unavailable|disabled|helper-error|multi-repository|native-required)", marker)):
            name = "recheck-unrecorded"
        else:
            require(commits or (not marker and not args.review), "review-invalid")
            prior, record, ref = reviewed_candidate(task, block, contract, current["head"],
                                                     entry["dispatched"][0], args.review)
            if commits:
                require(record, "review-required")
                source = "review"
                if record["contract"]["contract_digest"] != contract["contract_digest"]:
                    name = terminal = "contract-changed"
                elif ref["verdict"] == "DONE":
                    name, terminal, detail, action = "accepted", "accepted", "recheck-done", "continue"
                else:
                    name = "rejected"
            else:
                source = "unchanged-tree"
                ref = dict(contract["review"], scope=prior["scope"], minimum_scope=prior["minimum_scope"])
                name = "no-change" if worker == "reported" else "worker-lost"
            if name in ("no-change", "worker-lost", "rejected"):
                if config and args.harness in config["escalation"] and not slots(entry)["escalated"]["used"]:
                    terminal = None
                    action = "classify" if name == "rejected" else "reserve-escalated"
                else:
                    terminal, detail = "exhausted", contract["slot"]
    if terminal and not detail:
        detail = name
    result = dict(schema_version=1, kind="repair_outcome", attempt_id=ident, episode_id=ep, slot=contract["slot"],
                  worker=worker, blocker=args.blocker, commits=commits, tree_clean=clean,
                  frozen_tests=stage["frozen_tests"], review=ref, verdict_source=source, outcome=name,
                  terminal=terminal, detail=detail, next_action=action, **progress(task, entry, prior, record))
    result["record_digest"] = signature(result)
    review_id = f"#{ref['seq']}" if ref else "none"
    line = (f"- {ident} | outcome {name} | review {review_id} | source {source} | progress {result['progress']}"
            f" | record {digest(canonical(result))}")
    return dict(record=result, record_path=f"repairs/outcomes/{ident}.json", line=line,
                close_line=f"- {ep} | closed | {terminal} | {detail}" if terminal else None)


def plan_reviewed(task: Path, leaf: str) -> bool:
    table = section(read(task / "plan.md").decode(), "## Subtasks")
    rows = [[c.strip() for c in line.strip().strip("|").split("|")]
            for line in table.splitlines() if line.strip().startswith("|")]
    headers = [r for r in rows if r.count("ID") == r.count("Status") == 1]
    if len(headers) != 1:
        return False
    header = headers[0]
    return [r[header.index("Status")] for r in rows if len(r) == len(header)
            and r[header.index("ID")] == leaf] == ["reviewed"]


def outside(work: Path, task: Path, state: str, ep: str, entry: dict, block: dict) -> bool:
    leaf = ep.split(".")[0]
    if entry["last"] in ("reserved", "dispatched") or block.get("atomic-validation") != "complete":
        return False
    assumptions = section(section(state, "## Task Analysis"), "### Assumptions")
    claims = re.findall(rf"^- repair-resolved-outside: {re.escape(ep)} — ([0-9a-f]{{40}}|[0-9a-f]{{64}})"
                        rf" — review #({NUM}) ({SHA}) \(source: user\)$", assumptions, re.M)
    if len(claims) != 1 or not plan_reviewed(task, leaf):
        return False
    head, seq, sha = claims[0]
    current = location(work)
    opening = entry["opened"]
    if (current["head"] != head or (current["branch"], current["worktree_id"]) != opening[4:6]
            or block.get("branch") != current["branch"] or int(seq) <= int(opening[1])
            or any(int(seq) <= int(values[2]) for directory, _, _, values in entry["files"]
                   if directory == "classifications")):
        return False
    root = Path(git(work, "rev-parse", "--show-toplevel").decode().strip()).resolve()
    if dirty_paths(root, task):
        return False
    path = task / f"verification/reviews/{leaf}/{seq}.json"
    _, ref = review(task, leaf, block, str(path), head)
    return ref["file_sha256"] == sha and ref["verdict"] == "DONE" and ref["contract_digest"] == opening[0]


def dispatched_status(work: Path, task: Path, block: dict, entry: dict) -> str:
    contract = entry["contracts"]
    _, newer = check_marker(block, contract)
    if newer:
        return "outcome"
    root = Path(git(work, "rev-parse", "--show-toplevel").decode().strip()).resolve()
    if not dirty_paths(root, task):
        commits, foreign, scope = attempt_changes(root, task, block, contract, location(work, attached=False))
        if commits and not foreign and not scope:
            if not green_note(block, contract) and all(c["type"] == "test" for c in commits):
                return "red-checkpoint"
            return "recheck"
    return "dispatched-pending"


def accepted_candidate(work: Path, task: Path, state: str, entry: dict) -> dict:
    """Revalidate a saved acceptance before a resumed close or finalization."""
    contract = entry.get("contracts")
    saved = entry.get("outcomes")
    require(contract and saved and saved["outcome"] == "accepted", BAD)
    block = blocks(state)[contract["leaf_id"]]
    current = location(work)
    root = Path(git(work, "rev-parse", "--show-toplevel").decode().strip()).resolve()
    commits, foreign, scope = attempt_changes(root, task, block, contract, current)
    require(commits and commits == saved["commits"] and not foreign and not scope, "tree-changed")
    stage = stage_check(argparse.Namespace(work=root, stage="green", attempt=contract["attempt_id"]),
                        task, state, contract)
    require(stage["violations"] == ["nothing-to-stage"], "tree-changed")
    _, record, ref = reviewed_candidate(task, block, contract, current["head"], entry["dispatched"][0])
    require(ref and ref == saved["review"] and record["contract"]["contract_digest"] == contract["contract_digest"],
            "review-invalid")
    return current


def terminal(entry: dict) -> tuple | None:
    stopped = cancellation_stop(entry)
    if stopped:
        return "stopped", stopped
    if entry["last"] == "classified" and not entry["classification"]["eligible"]:
        return "ineligible", entry["classification"]["reasons"][0]
    if entry["last"] == "outcome" and entry["outcomes"]["terminal"]:
        return entry["outcomes"]["terminal"], entry["outcomes"]["detail"]
    return None


def close(args: argparse.Namespace, ep: str, entry: dict, resolved: bool = False) -> dict:
    result = ("resolved-outside", "leaf-complete") if resolved else terminal(entry)
    if args.terminal or args.detail:
        pair = args.terminal, args.detail
        require(pair in (("ineligible", "intent-unresolved"), ("stopped", "tree-changed"))
                or (args.terminal == "escalation-unavailable" and args.detail in (
                    "escalation-unauthorized", "escalation-identical", "model-unresolved",
                    "effort-not-applied", "resolver-unusable")), "usage", 2)
        require(not result and entry["last"] in ("classified", "cancelled", "outcome"), "attempt-state")
        if args.terminal == "ineligible":
            require(any(f["class"] == "missing-context" for f in entry["classification"]["findings"]), "attempt-state")
        result = pair
    require(result, "attempt-state")
    return dict(line=f"- {ep} | closed | {result[0]} | {result[1]}")


def owner_cancel(state: str, ident: str) -> bool:
    assumptions = section(section(state, "## Task Analysis"), "### Assumptions")
    return f"- repair-cancel: {ident} — not dispatched (source: user)" in assumptions.splitlines()


def status(args: argparse.Namespace, task: Path, state: str, block: dict, episodes: dict, prior: list) -> dict:
    require(args.harness and not args.recovery_only, "usage", 2)
    config, label = policy(args)
    ep = prior[-1] if prior else None
    entry = episodes.get(ep)
    result = dict(schema_version=1, kind="repair_status", leaf_id=args.leaf, episode=None, detail=None,
                  next_action="open" if block.get("atomic-validation") == "failed" else "none", next_attempt_id=None)
    if not entry:
        return result
    result["episode"] = dict(episode_id=ep, slots=slots(entry), last_line=entry["line"])
    if "closed" in entry:
        if entry["closed"][0] == "accepted" and "finalized" not in entry:
            require(entry["closed"][1] == "recheck-done", BAD)
            accepted_candidate(Path(args.work), task, state, entry)
            result["next_action"] = "finalize"
        return result
    require(label == entry["opened"][3], "policy-changed")
    last = entry["last"]
    if last == "reserved":
        if owner_cancel(state, ep + ".A" + str(entry["attempt"])):
            return result | dict(next_action="cancel")
        return result | dict(next_action="stop", detail="dispatch-unknown")
    if last == "dispatched":
        return result | dict(next_action=dispatched_status(Path(args.work), task, block, entry))
    if outside(Path(args.work), task, state, ep, entry, block):
        return result | dict(next_action="close", detail="resolved-outside")
    end = terminal(entry)
    if end:
        return result | dict(next_action="close", detail=end[1])
    if last == "opened" or (last == "outcome" and entry["outcomes"]["next_action"] == "classify"):
        return result | dict(next_action="classify")
    slot = next_slot(entry, config, args.harness)
    require(slot, "attempt-state")
    ident = ep + ".A" + str(next_number(task, ep, "A", entry["attempt"]))
    return result | dict(next_action="reserve-" + slot, next_attempt_id=ident)


def stage_check(args: argparse.Namespace, task: Path, state: str, contract: dict) -> dict:
    root = Path(git(Path(args.work), "rev-parse", "--show-toplevel").decode().strip()).resolve()
    dirty = dirty_paths(root, task)
    frozen = {item["path"]: item["sha256"] for item in contract["frozen_tests"]}
    violations = set()
    description = task / contract["description"]["path"]
    design = section(state, "## Solution Design", raw=True)
    if (not description.is_file() or description.resolve() != description or not description.is_relative_to(task)
            or digest(read(description)) != contract["description"]["sha256"]
            or digest(design.encode()) != contract["design_sha256"]):
        violations.add("contract-changed")
    for name, expected in frozen.items():
        path = root / name
        if (not path.is_relative_to(root) or path.resolve() != path or path.is_symlink()
                or (digest(read(path)) if path.is_file() else None) != expected):
            violations.add("frozen-tests-changed")
    # A RED commit freezes its new tests for the rest of this attempt.
    for sha in git(root, "rev-list", "--reverse", contract["start"]["head"] + "..HEAD").decode().split():
        message = git(root, "cat-file", "commit", sha).partition(b"\n\n")[2]
        if re.match(rb"test(?:\([^)]*\))?!?: ", message):
            paths = commit_diff(root, sha, "--name-only")
            for name in paths.decode().split("\0"):
                if not name or (root / name).is_relative_to(task.parents[2]):
                    continue
                path = root / name
                if not path.is_file() or path.resolve() != path or read(path) != git(root, "cat-file", "blob", sha + ":" + name):
                    violations.add("frozen-tests-changed")
    for name, code in dirty.items():
        if args.stage == "red":
            allowed = code == "??" and name not in frozen
        else:
            allowed = code != "??" and "A" not in code and name in contract["allowed_paths"]
        if not allowed:
            violations.add("scope-exceeded")
    if not dirty:
        violations.add("nothing-to-stage")
    return dict(schema_version=1, kind="repair_stage_check", attempt_id=args.attempt, stage=args.stage,
                dirty=sorted(dirty), stage_paths=[] if violations else sorted(dirty), violations=sorted(violations),
                frozen_tests="changed" if "frozen-tests-changed" in violations else "intact")


def transition(cmd: str, args: argparse.Namespace, task: Path, state: str, episodes: dict) -> dict:
    ident = args.attempt
    ep = ident.rsplit(".", 1)[0]
    entry = episodes.get(ep)
    require(entry and ident in entry["attempts"], "attempt-unknown")
    require(ident == ep + ".A" + str(entry["attempt"]), "attempt-state")
    if cmd == "outcome":
        return outcome(args, task, state, entry)
    if cmd == "check":
        require(entry["last"] in ("reserved", "dispatched"), "attempt-state")
        start = location(Path(args.work))
        require((start["branch"], start["worktree_id"]) == entry["opened"][4:6], "tree-changed")
        return stage_check(args, task, state, entry["contracts"])
    require(entry["last"] == "reserved", "attempt-state")
    if rejected_effort(state, entry["contracts"]):
        require(cmd == "cancel" and args.reason == "spawn-refused", "attempt-state")
    if cmd == "dispatch":
        suffix = ""
        if args.worker_ref is not None:
            require(matches("[A-Za-z0-9._:-]{1,128}", args.worker_ref), "usage", 2)
            suffix = " | worker " + args.worker_ref
        return dict(line=f"- {ident} | dispatched{suffix}")
    require(matches(GRAMMAR["cancelled"], args.reason), "usage", 2)
    if args.reason == "owner-confirmed-undispatched":
        require(owner_cancel(state, ident), "cancel-unauthorized")
    return dict(line=f"- {ident} | cancelled | {args.reason}")



WORKER = r"[A-Za-z0-9._:-]{1,128}"
TREE = "tree-changed"
ATTEMPT = "attempt-state"


def file_hash(path):
    require(path.resolve() == path, BAD)
    return digest(read(path, BAD))


def journal_files(task, leaf):
    folder = task / "repairs/bookkeeping" / leaf
    paths = list(folder.glob("*"))
    expected = [folder / f"{n}.json" for n in range(1, len(paths) + 1)]
    require(set(paths) == set(expected), BAD)
    for path in expected:
        item = validation_file(path, BAD)
        require(fields(item, "schema_version leaf_id episode_id attempt_id branch worktree_id head path source "
                       "before_sha256 after_sha256 after_base64") and item["leaf_id"] == leaf
                and matches(leaf + rf"\.E{NUM}", item["episode_id"])
                and (item["attempt_id"] is None or matches(re.escape(item["episode_id"]) + rf"\.A{NUM}", item["attempt_id"]))
                and isinstance(item["source"], dict) and isinstance(item["source"].get("kind"), str)
                and matches(SHA, item["before_sha256"]) and matches(SHA, item["after_sha256"]), BAD)
        yield path, item


def phase_files(task, ident, phase, current, ref, result_hash=None):
    folder = task / "repairs/validation"
    intents = list(folder.glob(f"{ident}.{phase}.*.intent.json"))
    if not intents:
        require(not list(folder.glob(f"{ident}.{phase}.*")), BAD)
        return {}
    key = "episode_id" if matches(EP, ident) else "attempt_id"
    saved = {}
    for seq in range(1, len(intents) + 1):
        require(phase != "check" or key == "episode_id" or seq == 1, BAD)
        prefix = f"{ident}.{phase}.{seq}"
        saved = {}
        for kind in ("intent", "dispatch", "result", "applied", "retired"):
            path = folder / (prefix + f".{kind}.json")
            if not path.exists() and not path.is_symlink():
                continue
            obj = validation_file(path, BAD)
            if kind == "intent":
                candidate = current
                if key == "episode_id" and seq < len(intents):
                    candidate = {k: obj[k] for k in ("branch", "worktree_id", "head")}
                require(obj == dict(candidate, schema_version=1, phase=phase, seq=seq, review=ref, **{key: ident})
                        and type(obj["seq"]) is int, BAD)
            elif kind == "dispatch":
                require(fields(obj, "schema_version intent_sha256 worker_ref")
                        and obj["intent_sha256"] == saved["intent_hash"]
                        and (obj["worker_ref"] is None or matches(WORKER, obj["worker_ref"])), BAD)
            elif kind == "result":
                require(fields(obj, "schema_version dispatch_sha256 review leaf_delta proposal close")
                        and obj["dispatch_sha256"] == saved["dispatch_hash"]
                        and (phase == "check" or obj["review"] == ref)
                        and (phase == "propose" or obj["proposal"] is None)
                        and (phase == "close" or obj["close"] is None), BAD)
            else:
                require((kind == "applied" and phase == "close" or kind == "retired" and key == "episode_id")
                        and obj["result_sha256"] == saved["result_hash"], BAD)
            saved[kind] = obj
            saved[kind + "_hash"] = digest(canonical(obj))
        require("intent" in saved, BAD)
        if result_hash and saved.get("result_hash") == result_hash:
            require(all(saved["intent"][k] == v for k, v in current.items()), BAD)
            return saved
        if seq < len(intents):
            require("retired" in saved if key == "episode_id" else "dispatch" in saved and "result" not in saved, BAD)
    return saved


def prospective(task, ep, history):
    """Associate each retirement with its own initializer and terminal postimage."""
    import base64
    pending = False
    initial = None
    sequence = 0
    for item in history:
        source = item["source"]
        require(item["attempt_id"] is None and item["path"] == "state.md", BAD)
        data = base64.b64decode(item["after_base64"], validate=True)
        require(digest(data) == item["after_sha256"], BAD)
        if source["kind"] == "check-init":
            require(not pending, BAD)
            initial = item
            sequence += 1
            pending = True
            continue
        require(initial and pending and item["before_sha256"] == initial["after_sha256"]
                and source["kind"] in ("opening", "check-result"), BAD)
        if source["kind"] == "opening":
            continue
        candidate = {k: initial[k] for k in ("branch", "worktree_id", "head")}
        phase = phase_files(task, ep, "check", candidate, None, source["result_sha256"])
        require(phase.get("result_hash") == source["result_sha256"] and phase["intent"]["seq"] == sequence
                and all(item[k] == value for k, value in candidate.items()), BAD)
        if "retired" in phase:
            require(phase["retired"] == dict(schema_version=1, result_sha256=phase["result_hash"],
                                             applied_sha256=item["after_sha256"]), BAD)
            pending = False
    require(initial and len(list((task / "repairs/validation").glob(ep + ".check.*.intent.json"))) <= sequence, BAD)
    return pending


def scan(task, state, episodes):
    pending, stops = set(), set()
    store = task / "repairs"
    progress = blocks(state)
    for ep, entry in episodes.items():
        leaf = ep.split(".")[0]
        if "closed" not in entry or entry["closed"][0] == "accepted" and "finalized" not in entry:
            pending.add(leaf)
        if "finalized" in entry:
            head, release, parent, sha = entry["finalized"]
            if "outcomes" in entry:
                require(entry["outcomes"]["commits"] and head == entry["outcomes"]["commits"][-1]["sha"], BAD)
            applied = store / "validation"
            receipts = list(applied.glob(f"{ep}.A{entry['attempt']}.close.*.applied.json"))
            if receipts:
                require(len(receipts) == 1 and file_hash(receipts[0]) == sha, BAD)
            if release == "composite-stop" and not composite_resolved(task, state, leaf, parent, receipts):
                stops.add(leaf)
    require(not store.is_symlink(), BAD)
    for file in store.rglob("*"):
        require(not file.is_symlink(), BAD)
        if file.is_dir():
            continue
        relative = str(file.relative_to(store))
        if matches(rf"drafts/{LEAF}\.classification\.json", relative):
            require(file.name.split(".")[0] in progress, BAD)
            continue
        if relative.startswith("bookkeeping/"):
            require(matches(rf"bookkeeping/{LEAF}/{NUM}\.json", relative) and file.parent.name in progress, BAD)
            continue
        match = re.fullmatch(rf"(?:classifications/({EP})\.C{NUM}|(?:contracts|context|effort|outcomes)/({AT})"
                             rf"|continuations/({AT})\.(?:intent|sent)|validation/({AT}|{EP})\."
                             rf"(?:check|propose|close)\.{NUM}\.(?:intent|dispatch|result|retired|applied))\.json", relative)
        require(match, BAD)
        ident = next(v for v in match.groups() if v)
        ep = ident.split(".A")[0]
        leaf = ep.split(".")[0]
        if ep not in episodes:
            require(ident == ep and file.name.startswith(ep + ".check.") and
                    (store / f"bookkeeping/{leaf}").is_dir() and leaf in progress, BAD)
        elif match[3] or match[4]:
            require(ident == ep or ident in episodes[ep]["attempts"], BAD)
            if match[3]:
                intent = store / f"continuations/{ident}.intent.json"
                require(intent.is_file(), BAD)
                if file.name.endswith(".sent.json"):
                    require(validation_file(file, BAD) == dict(schema_version=1, intent_sha256=file_hash(intent)), BAD)
            else:
                prefix, kind, _ = file.name.rsplit(".", 2)
                intent = file.with_name(prefix + ".intent.json")
                require(intent.is_file(), BAD)
                phase = prefix.split(".")[-2]
                require((phase == "check" or matches(AT, ident))
                        and (kind != "retired" or matches(EP, ident))
                        and (kind != "applied" or phase == "close"), BAD)
                if kind == "intent":
                    obj = validation_file(file, BAD)
                    require(obj.get("attempt_id" if matches(AT, ident) else "episode_id") == ident
                            and obj.get("phase") == phase and str(obj.get("seq")) == prefix.split(".")[-1], BAD)
                else:
                    prior = {"dispatch": "intent", "result": "dispatch", "applied": "result", "retired": "result"}[kind]
                    require(validation_file(file, BAD).get(prior + "_sha256") ==
                            file_hash(file.with_name(prefix + "." + prior + ".json")), BAD)
    for leaf in progress:
        by_ep = {}
        for path, item in journal_files(task, leaf):
            by_ep.setdefault(item["episode_id"], []).append(item)
        for ep, history in by_ep.items():
            if ep in episodes:
                continue
            require(ep == f"{leaf}.E{1 + sum(e.startswith(leaf + '.') for e in episodes)}", BAD)
            if prospective(task, ep, history):
                pending.add(leaf)
    return dict(pending_leaves=sorted(pending), composite_stops=sorted(stops))


def recovery(task, state, episodes, leaf):
    found = scan(task, state, episodes)
    stop = leaf in found["pending_leaves"] or leaf in found["composite_stops"]
    return dict(schema_version=1, kind="repair_status", leaf_id=leaf, episode=None, next_attempt_id=None,
                next_action="stop" if stop else "none", detail="repair-recovery-required" if stop else None)


def check_event(path):
    data = read(Path(path))
    e = decode(data, "json-invalid")
    require(fields(e, "schema_version action attempt_id permission ownership delivery worker_ref")
            and canonical(e) == data and schema(e)
            and matches(r"(?:(?:prepare|spawn)-(?:implementer|check|propose|close)|continue-red|recover-dispatch|inactive-resume)", e["action"])
            and (e["attempt_id"] is None if e["action"] == "inactive-resume" else matches(AT, e["attempt_id"]))
            and e["permission"] in ("allowed", "unknown", "denied")
            and e["ownership"] in ("not-started", "live", "ended", "unknown")
            and e["delivery"] in (None, "not-sent", "acknowledged", "unknown")
            and (e["worker_ref"] is None or matches(WORKER, e["worker_ref"])), "json-invalid", 2)
    return e


def check_file_mode(file, indexed):
    require(file.resolve() == file and file.is_file() and len(indexed.splitlines()) == 1, TREE)
    require(indexed.split()[0] == (b"100755" if file.stat().st_mode & 0o111 else b"100644"), TREE)


def dispatch_preflight(task, work, leaf, state, entry, current, action):
    if not task.is_relative_to(work):
        return
    journal = list(journal_files(task, leaf))
    if journal and journal[-1][1]["head"] == current["head"]:
        require(not recover(task, work, leaf)["pending_writes"], BAD)
        if action in ("spawn-implementer", "prepare-check", "spawn-check"):
            _, _, values = leaf_plan_row(read(task / "plan.md").decode(), leaf)
            require(values["Status"] == "done", BAD)
        if action == "spawn-check":
            init = journal[-1][1]
            require(init["source"]["kind"] == "check-init"
                    and init["attempt_id"] == entry["contracts"]["attempt_id"], BAD)
        return
    rel = str((task / "state.md").relative_to(work))
    tracked = git(work, "ls-files", "--stage", "--", rel)
    if tracked:
        check_file_mode(task / "state.md", tracked)
    changes = git(work, "status", "--porcelain=v1", "-z", "--untracked-files=no", "--no-renames")
    if not changes:
        require(not tracked or action not in ("prepare-check", "spawn-check", "continue-red"), BAD)
        return
    require(tracked and changes == b" M " + os.fsencode(rel) + b"\0"
            and action in ("prepare-check", "continue-red", "spawn-check"), BAD)
    original, verified = prior_dispatch_state(work, task, leaf, current, journal,
                                             git(work, "cat-file", "blob", current["head"] + ":" + rel))
    suffix = commit_entries(blocks(state)[leaf]["commits"])[-1]
    expected = checked_commit(work, task, leaf, original.decode(), current, suffix, verified)
    # A coverage-only test commit can introduce the previously untracked task.
    # Its single acknowledged continuation may add the exact no-fix GREEN note.
    if action == "spawn-check" or expected != state:
        ident = entry["contracts"]["attempt_id"]
        sent = task / f"repairs/continuations/{ident}.sent.json"
        intent = task / f"repairs/continuations/{ident}.intent.json"
        diff = commit_diff(work, current["head"], "--name-status").decode().split("\0")[:-1]
        require(("A", rel) in zip(diff[::2], diff[1::2])
                and all(f["reproduction"]["kind"] == "coverage" for f in entry["classification"]["findings"])
                and validation_file(sent, BAD) == dict(schema_version=1, intent_sha256=file_hash(intent))
                and validation_file(intent, BAD) == dict(schema_version=1, attempt_id=ident,
                    worker_ref=entry["dispatched"][0], test_commit=current["head"]), BAD)
        findings = ",".join(f["finding"] for f in entry["classification"]["findings"])
        expected = update_leaf(expected, leaf, {"notes": f"tdd: repair green — {ident} — {findings}"})
    require(state == expected, BAD)


def next_action(task, work, leaf, state, episodes, event):
    action, ident = event["action"], event["attempt_id"]
    owner, worker, delivery = event["ownership"], event["worker_ref"], event["delivery"]
    phase = action.split("-")[-1]

    def decision(value, reason=None):
        return dict(decision=value, reason=reason, phase=phase if phase in ("check", "propose", "close") else None)

    try:
        if action == "inactive-resume":
            reason = "repair-recovery-required" if any(scan(task, state, episodes).values()) else None
            return decision("stop" if reason else "permit", reason)
        fence = scan(task, state, episodes)
        require(fence["pending_leaves"] == [leaf] and not fence["composite_stops"], BAD)
        ep = ident.split(".A")[0]
        require(ep.split(".")[0] == leaf and ep in episodes, BAD)
        entry = episodes[ep]
        current = location(work)
        require(entry["opened"][4:6] == (current["branch"], current["worktree_id"])
                and not dirty_paths(work, task) and "finalized" not in entry, BAD)
        block = blocks(state)[leaf]
        require(block["branch"] == current["branch"], BAD)
        dispatch_preflight(task, work, leaf, state, entry, current, action)
        if action != "prepare-implementer":
            require(ident == entry["contracts"]["attempt_id"], BAD)
        if entry["last"] == "reserved":
            require(not rejected_effort(state, entry["contracts"]), BAD)
        if action == "recover-dispatch":
            require(entry["last"] == "reserved", BAD)
            if worker and owner in ("live", "ended") and delivery == "acknowledged":
                return decision("record")
            return decision("stop", "repair-dispatch-unknown")
        if phase == "implementer" and action == "spawn-implementer" and delivery == "unknown":
            return decision("stop", "repair-dispatch-unknown")
        if owner == "unknown" or owner == "live" and not worker:
            return decision("stop", "repair-worker-unknown")
        if owner == "live" and action != "continue-red":
            return decision("wait")
        if action == "continue-red":
            require(entry["last"] == "dispatched" and owner == "live" and worker
                    and worker == entry["dispatched"][0] and dispatched_status(work, task, block, entry) == "red-checkpoint", BAD)
            prefix = task / "repairs/continuations" / ident
            intent = Path(f"{prefix}.intent.json")
            sent = Path(f"{prefix}.sent.json")
            require(validation_file(intent, BAD) == dict(schema_version=1, attempt_id=ident,
                    worker_ref=worker, test_commit=current["head"]), BAD)
            if sent.exists():
                require(validation_file(sent, BAD) == dict(schema_version=1, intent_sha256=file_hash(intent)), BAD)
                return decision("wait")
            if delivery == "acknowledged":
                return decision("record")
            if delivery != "not-sent":
                return decision("stop", "repair-continuation-unknown")
        if event["permission"] != "allowed":
            return decision("stop", "repair-permission-unavailable")
        prepare = action.startswith("prepare-")
        if phase == "implementer":
            require(block["atomic-validation"] == "failed" and block["atomic-execution"] == "complete"
                    and entry["classification"]["eligible"]
                    and current["head"] == entry["classification"]["review"]["subject_head"], BAD)
            if prepare:
                require(entry["last"] in ("classified", "cancelled", "outcome") and not terminal(entry)
                        and not cancellation_stop(entry) and not slots(entry)["escalated"]["used"]
                        and ident == ep + ".A" + str(next_number(task, ep, "A", entry["attempt"])), BAD)
            else:
                require(entry["last"] == "reserved" and entry["contracts"]["start"] == current
                        and owner == "not-started" and delivery in (None, "not-sent"), BAD)
        elif phase in ("check", "propose", "close"):
            if phase == "check":
                require(entry["last"] == "dispatched" and dispatched_status(work, task, block, entry)
                        in ("recheck", "red-checkpoint"), BAD)
                require(stage_check(argparse.Namespace(work=work, stage="green", attempt=ident),
                                    task, state, entry["contracts"])["violations"] == ["nothing-to-stage"], BAD)
                ref = entry["contracts"]["review"]
            else:
                require(entry.get("closed") == ("accepted", "recheck-done"), BAD)
                accepted_candidate(work, task, state, entry)
                ref = entry["outcomes"]["review"]
            reference = f"#{ref['seq']} {ref['file_sha256']}"
            if phase == "close":
                proposal = phase_files(task, ident, "propose", current, reference)
                proposal_effect(state, leaf, proposal["result"], applied=True, code=BAD)
                require(block["last_action"] == PROPOSAL_DONE and block["atomic-validation"] == "in-progress", BAD)
            if phase == "propose":
                require(block["last_action"] == CHECK_DONE and block["atomic-validation"] == "in-progress", BAD)
            receipts = phase_files(task, ident, phase, current, reference)
            if prepare:
                replacement = (phase == "close" and "dispatch" in receipts and "result" not in receipts)
                require(owner == "ended" and (not receipts or replacement), BAD)
            else:
                require(owner == "not-started" and delivery in (None, "not-sent") and set(receipts) == {"intent", "intent_hash"}, BAD)
        return decision("permit")
    except (Failure, KeyError, IndexError, ValueError, TypeError, OSError, AttributeError):
        return decision("stop", "repair-state")



def update_leaf(state, leaf, delta):
    """Apply only fields of this unique leaf in the progress section."""
    current = blocks(state)[leaf]
    portion = section(state, "## Subtask Progress", raw=True)
    line = re.search(rf"^(?:\[composite\] )?{re.escape(leaf)} \| [^\n]*(?:\n  [^\n]*)*", portion, re.M)
    require(line and state.count(line[0]) == 1, TREE)
    body = line[0]
    for field, value in delta.items():
        require(matches(r"[^\r\n]+", value), TREE)
        if field == "notes":
            rows = list(re.finditer(r"^  notes:[^\n]*(?:\n  (?![a-z_-]+:)[^\n]*)*", body, re.M))
            require(rows, TREE)
            pos = rows[-1].end()
            last = rows[-1][0][8:].split("\n")[-1].strip()
            body = body[:pos] + ("; " if last else " ") + value + body[pos:]
        else:
            old = field + ": " + current[field]
            require(old in body, TREE)
            body = body.replace(old, field + ": " + value, 1)
    result = state.replace(line[0], body, 1)
    require(all(blocks(result)[leaf][k] == v for k, v in delta.items() if k != "notes"), TREE)
    return result


def check_delta(task, current, leaf, result):
    change = result["leaf_delta"]
    if result["review"] is None and fields(change, "atomic-validation blocker notes"):
        require(change["atomic-validation"] == "in-progress"
                and change["notes"] == f"verification: review {leaf} check none — blocked"
                and matches(r"verification check [^\r\n]+ could not complete — [^\r\n]+", change["blocker"]), TREE)
        return change
    require(fields(change, "atomic-validation last_action notes"), TREE)
    reference = result["review"]
    if reference is None:
        require(matches(rf"verification: review {leaf} check none — "
                        r"(?:unavailable|disabled|helper-error|multi-repository|native-required)", change["notes"]), TREE)
        done = change["last_action"] == CHECK_DONE
    else:
        match = re.fullmatch(rf"#({NUM}) ({SHA})", reference)
        require(match, TREE)
        path = task / f"verification/reviews/{leaf}/{match[1]}.json"
        record, ref = review(task, leaf, change, str(path), current["head"])
        require(ref["file_sha256"] == match[2] and change["notes"] ==
                f"verification: review {leaf} check #{match[1]} {record['scope']} {match[2]}", TREE)
        done = ref["verdict"] == "DONE"
    require(change["atomic-validation"] == ("in-progress" if done else "failed")
            and change["last_action"] == (CHECK_DONE if done else "verification check NEEDS WORK"), TREE)
    return change


def initial_projection(task, current, state, ep, verdict, init):
    leaf = ep.split(".")[0]
    require(fields(verdict, "schema_version leaf_id branch worktree_id head review verdict_delta validator_ref initialization_sha256")
            and schema(verdict) and verdict["leaf_id"] == leaf and all(verdict[k] == v for k, v in current.items())
            and verdict["initialization_sha256"] == init and blocks(state)[leaf]["atomic-validation"] == "in-progress", TREE)
    phase = phase_files(task, ep, "check", current, None)
    require(phase["result_hash"] == verdict["validator_ref"] and "retired" not in phase
            and phase["result"]["review"] == verdict["review"] and verdict["review"] is not None, TREE)
    delta = check_delta(task, current, leaf, phase["result"])
    require(delta == verdict["verdict_delta"] and delta["atomic-validation"] == "failed", TREE)
    return update_leaf(state, leaf, delta)


def proposal_effect(state, leaf, result, *, applied=False, code=TREE):
    """Bind a single proposal append and its exact note summaries to the reviewed leaf."""
    operations = result["proposal"]
    delta = {"last_action": PROPOSAL_DONE}
    if operations == []:
        require(result["leaf_delta"] == delta, code)
        return state if applied else update_leaf(state, leaf, delta)
    require(isinstance(operations, list) and len(operations) == 1, code)
    op = operations[0]
    title = f"## Improvement Proposals ({leaf})"
    require(fields(op, "op section lines") and op["op"] == "section-append" and op["section"] == title
            and isinstance(op["lines"], list), code)
    groups = {"Do Now": [], "Do Later": [], "Optional": []}
    remaining = list(groups)
    group = None
    for line in op["lines"]:
        require(matches(r"[^\r\n\x00]*", line) and (not line or line.splitlines() == [line]), code)
        if not line.strip():
            continue
        if remaining and line == "### " + remaining[0]:
            group = remaining.pop(0)
        else:
            require(group and not line.lstrip().startswith(("#", "```", "~~~"))
                    and not re.fullmatch(r"[-=]+", line.strip()), code)
            groups[group].append(line.strip())
    require(not remaining and all(groups.values()), code)
    summaries = []
    for name, items in groups.items():
        if items == ["None"]:
            continue
        require("None" not in items, code)
        if name != "Do Now":
            require(all(";" not in item for item in items), code)
            summaries.append(f"{name}: " + " ".join(items))
    if summaries:
        delta["notes"] = "; ".join(summaries)
    require(result["leaf_delta"] == delta, code)
    body = section(state, title, code, raw=True)
    addition = "\n".join(op["lines"]) + "\n"
    if applied:
        require(body.rstrip("\n").endswith("\n" + addition.rstrip("\n"))
                and all(notes(blocks(state)[leaf]).count(note) == 1 for note in summaries), code)
        return state
    require(all(note not in notes(blocks(state)[leaf]) for note in summaries), code)
    updated = update_leaf(state, leaf, delta)
    if not body:
        separator = "" if updated.endswith("\n\n") else "\n" if updated.endswith("\n") else "\n\n"
        return updated + separator + title + "\n" + addition
    require(updated.count(body) == 1 and "\n" + addition not in body, code)
    end = updated.index(body) + len(body)
    if end < len(updated) and body.endswith("\n\n"):
        end -= 1
    elif end < len(updated):
        addition += "\n"
    return updated[:end] + ("" if updated[end - 1] == "\n" else "\n") + addition + updated[end:]


def close_results(task, entry, current, state):
    contract = entry["contracts"]
    ident = contract["attempt_id"]
    ref = entry["outcomes"]["review"]
    reference = f"#{ref['seq']} {ref['file_sha256']}"
    proposal = phase_files(task, ident, "propose", current, reference)
    proposal_effect(state, contract["leaf_id"], proposal["result"], applied=True, code=ATTEMPT)
    close = phase_files(task, ident, "close", current, reference)
    result = close["result"]
    require(fields(result["close"], "reviewed_delta composite")
            and result["close"]["reviewed_delta"] == {contract["leaf_id"]: "reviewed"}
            and fields(result["leaf_delta"], "atomic-validation last_action")
            and result["leaf_delta"]["atomic-validation"] == "complete"
            and matches(r"[^\r\n]+", result["leaf_delta"]["last_action"]), ATTEMPT)
    for phase in (proposal, close):
        worker = phase["dispatch"]["worker_ref"]
        require(worker is None or worker != entry["dispatched"][0], ATTEMPT)
    return close


def plan_rows(plan, *, allow_ordinary=False):
    table = section(plan, "## Subtasks", raw=True)
    rows = [line for line in table.splitlines() if line.startswith("|")]
    headers = [r for r in rows if {"ID", "Status"} <= {c.strip() for c in r.split("|")}]
    require(len(headers) == 1 and headers[0] == rows[0], TREE)
    columns = [c.strip() for c in headers[0].strip("|").split("|")]
    require(all(columns) and len(set(columns)) == len(columns), TREE)
    if "Type" not in columns:
        require(allow_ordinary and {"Name", "Key Steps (summary)", "Depends On"} <= set(columns), TREE)
    indexed = {}
    for row in rows:
        values = [v.strip() for v in row.strip("|").split("|")]
        require(len(values) == len(columns), TREE)
        fields_by_name = dict(zip(columns, values))
        ident = fields_by_name["ID"]
        if matches(LEAF, ident):
            require(ident not in indexed, TREE)
            indexed[ident] = (row, fields_by_name)
    return columns, indexed


def composite_description(task, parent):
    require(matches(LEAF, parent), TREE)
    paths = list(task.glob(parent + "-*/description.md"))
    require(len(paths) == 1 and paths[0].resolve() == paths[0], TREE)
    return paths[0]


def description_members(text):
    context = section(text, "## Context")
    require(re.findall(r"^(?:- )?type: (.+)$", context, re.M) == ["composite"], TREE)
    members = re.findall(r"^(?:- )?children: (.+)$", context, re.M)
    require(len(members) == 1, TREE)
    ids = members[0].split(", ")
    require(len(set(ids)) == len(ids) and all(matches(LEAF, child) for child in ids), TREE)
    return ids


def composite_contract(task, state, leaf, comp):
    """Validate the returned decision against the reviewed membership, before new assignments."""
    require(fields(comp, "id integration-validation rollup blocker notes children description plan_status fixes issues"), TREE)
    parent, children, fixes = comp["id"], comp["children"], comp["fixes"]
    description = composite_description(task, parent)
    require(str(description.relative_to(task)) == comp["description"] and isinstance(children, list)
            and all(matches(LEAF, child) for child in children) and len(set(children)) == len(children)
            and leaf in children and parent not in children and isinstance(fixes, list), TREE)
    progress = blocks(state)
    require(re.search(rf"^\[composite\] {re.escape(parent)} \| ", section(state, "## Subtask Progress"), re.M), TREE)
    require(all(progress[c]["atomic-validation"] == "complete" and plan_reviewed(task, c) for c in children), TREE)
    require(matches(r"[^\r\n]+", comp["notes"]), TREE)
    notes_list = comp["notes"].split("; ")
    blocked = comp["integration-validation"] == "in-progress"
    if blocked:
        require(matches(r"verification check [^\r\n]+ could not complete — [^\r\n]+", comp["blocker"])
                and notes_list == [f"verification: review {parent} integration none — blocked"]
                and not fixes and comp["issues"] is None and comp["plan_status"] == "done", TREE)
    else:
        require(comp["blocker"] == "none" and len(notes_list) >= 3
                and matches(rf"verification: integration {parent} subject_digest={SHA} active_children="
                            + re.escape(",".join(sorted(children))), notes_list[-2]), TREE)
        marker = re.fullmatch(rf"verification: review {parent} integration (?:#({NUM}) full-integration ({SHA})"
                              r"|none — (?:unavailable|disabled|native-required|multi-repository|helper-error))", notes_list[-1])
        require(marker, TREE)
        if marker[1]:
            require(file_hash(task / f"verification/reviews/{parent}/{marker[1]}.json") == marker[2], TREE)
        if comp["integration-validation"] == "complete":
            require(comp["rollup"] == "done" and comp["plan_status"] == "reviewed" and not fixes
                    and comp["issues"] is None and notes_list[0].startswith("integration validation passed — "), TREE)
        else:
            require(comp["rollup"] == "in-progress" and comp["plan_status"] == ("in-progress" if fixes else "done")
                    and comp["integration-validation"] == ("not-started" if fixes else "failed"), TREE)
            issues = comp["issues"]
            require(isinstance(issues, str) and re.findall(r"^#{1,3} .+$", issues, re.M) ==
                    [f"## Integration Issues ({parent})", "### Approved", "### Deferred"], TREE)
            titles = re.findall(r"^\d+\. (.+)$", section(issues, "### Approved"), re.M)
            require(titles == [fix["title"] for fix in fixes] and len(set(titles)) == len(titles), TREE)
    letter = max((ord(c[-1]) for c in children if matches(parent + "[a-z]", c)), default=ord("a") - 1)
    for index, fix in enumerate(fixes, 1):
        require(fields(fix, "id title description sha256") and fix["id"] == parent + chr(letter + index)
                and matches(LEAF, fix["id"]) and matches(r"[^|\r\n]+", fix["title"])
                and matches(fix["id"] + r"-fix-[a-z0-9]+(?:-[a-z0-9]+)*/description\.md", fix["description"])
                and matches(SHA, fix["sha256"]), TREE)
    final = children + [f["id"] for f in fixes]
    require(description_members(read(description).decode()) in (children, final)
            and progress[parent]["children"].split(", ") in (children, final), TREE)
    return final


def fix_evidence(task, comp):
    for fix in comp["fixes"]:
        path = task / fix["description"]
        require(file_hash(path) == fix["sha256"], TREE)
        text = read(path).decode()
        require(all(section(text, "## " + name).strip() for name in
                    ("Goal", "Context", "Scope", "Steps", "Acceptance Criteria", "Test Plan"))
                and f"- Integration fix for: {comp['id']}" in section(text, "## Context").splitlines(), TREE)


def composite_state(task, text, leaf, comp, kind):
    parent = comp["id"]
    if fields(comp, "id integration-validation"):
        require(kind == "composite" and comp["integration-validation"] == "failed"
                and "children" not in blocks(text)[parent], TREE)
        after = update_leaf(text, parent, {"integration-validation": "failed"})
        require(leaf in description_members(read(composite_description(task, parent)).decode()), TREE)
        return after
    final = composite_contract(task, text, leaf, comp)
    current = blocks(text)[parent]
    require(current["children"].split(", ") == comp["children"], TREE)
    if kind == "composite":
        require(current["blocker"] == "none" or current["blocker"].startswith("verification check "), TREE)
        change = {key: comp[key] for key in ("integration-validation", "rollup", "blocker", "notes")}
        after = update_leaf(text, parent, change)
        if comp["issues"]:
            after += "\n" + comp["issues"]
        return after
    require(kind == "composite-fixes" and comp["fixes"] and comp["issues"] in text, TREE)
    fix_evidence(task, comp)
    result = update_leaf(text, parent, {"children": ", ".join(final)})
    progress = section(result, "## Subtask Progress", raw=True)
    added = ""
    for fix in comp["fixes"]:
        require(fix["id"] not in blocks(text), TREE)
        added += (f"{fix['id']} | {fix['title']} | atomic-tests: not-started | atomic-execution: not-started"
                  " | atomic-validation: not-started\n  last_action: not-started\n  target_files:\n"
                  "  blocker: none\n  notes:\n")
    result = result.replace(progress, progress.rstrip("\n") + "\n" + added + "\n", 1)
    prior = section(result, "## Fix-Tasks", raw=True)
    if prior:
        names = re.findall(r"^Created: (.+)$", prior, re.M)
        require(len(names) == 1, TREE)
        all_fixes = [] if names[0] == "none" else names[0].split(", ")
        require(re.findall(r"^fixes-count: (\d+)$", prior, re.M) == [str(len(all_fixes))], TREE)
        all_fixes.extend(Path(fix["description"]).parent.name for fix in comp["fixes"])
        require(len(all_fixes) == len(set(all_fixes)), TREE)
        updated = re.sub(r"^fixes-count: \d+$", f"fixes-count: {len(all_fixes)}", prior, flags=re.M)
        updated = updated.replace("Created: " + names[0], "Created: " + ", ".join(all_fixes))
        result = result.replace(prior, updated, 1)
    return result


def composite_file(task, text, state, item, current):
    source = item["source"]
    entry = ledger(task, state)[item["episode_id"]]
    require(entry["closed"] == ("accepted", "recheck-done") and fields(source, "kind result_sha256")
            and entry["contracts"]["attempt_id"] == item["attempt_id"], TREE)
    close = close_results(task, entry, current, state)
    require(close["result_hash"] == source["result_sha256"], TREE)
    comp = close["result"]["close"]["composite"]
    members = composite_contract(task, state, item["leaf_id"], comp)
    parent = comp["id"]
    fix_evidence(task, comp)
    if source["kind"] == "composite-description":
        require(comp["fixes"] and item["path"] == comp["description"] and description_members(text) == comp["children"], TREE)
        context = section(text, "## Context", raw=True)
        updated = re.sub(r"^((?:- )?children: ).+$", lambda m: m[1] + ", ".join(members), context, flags=re.M)
        return text.replace(context, updated, 1)
    require(source["kind"] == "composite-plan" and item["path"] == "plan.md"
            and blocks(state)[parent]["children"].split(", ") == members, TREE)
    columns, rows = plan_rows(text)
    line, values = rows[parent]
    require(values["Type"] == "composite" and values["Status"] == "done", TREE)
    parts = line.split("|")
    idx = columns.index("Status") + 1
    parts[idx] = parts[idx].replace("done", comp["plan_status"])
    table = section(text, "## Subtasks", raw=True)
    result = table.replace(line, "|".join(parts), 1)
    anchor = next(row for row in reversed(result.splitlines()) if row.startswith("|"))
    added = []
    for fix in comp["fixes"]:
        require(fix["id"] not in rows, TREE)
        values = {"ID": fix["id"], "Name": fix["title"], "Depends On": "—", "Type": "leaf", "Status": "not-started"}
        added.append("| " + " | ".join(values.get(c, "") for c in columns) + " |")
    if added:
        result = result.replace(anchor, "\n".join([anchor, *added]), 1)
    return text.replace(table, result, 1)


def parent_result(task, state, leaf, close, *, historical=False):
    comp = close["result"]["close"]["composite"]
    if comp is None:
        return "ready", "none"
    parent = comp["id"]
    path = composite_description(task, parent)
    members = description_members(read(path).decode())
    progress = blocks(state)
    block = progress[parent]
    _, rows = plan_rows(read(task / "plan.md").decode())
    require(leaf in members and rows[parent][1]["Type"] == "composite"
            and block["integration-validation"] == comp["integration-validation"], ATTEMPT)
    if fields(comp, "id integration-validation"):
        require(comp["integration-validation"] == "failed" and "children" not in block, TREE)
        return "composite-stop", parent
    require(members == composite_contract(task, state, leaf, comp) == block["children"].split(", ")
            and rows[parent][1]["Status"] == comp["plan_status"]
            and block["rollup"] == comp["rollup"] and block["blocker"] == comp["blocker"]
            and block["notes"].endswith(comp["notes"]), TREE)
    if comp["issues"]:
        require(comp["issues"] in state, TREE)
    fix_evidence(task, comp)
    for fix in comp["fixes"]:
        row = rows[fix["id"]][1]
        sibling = progress[fix["id"]]
        require(row["Type"] == "leaf" and row["Name"] == fix["title"], TREE)
        if historical and row["Status"] != "not-started":
            # Finalization already proved the pristine sibling. Ordinary work may now advance it.
            tests = sibling["atomic-tests"]
            execution, validation = sibling["atomic-execution"], sibling["atomic-validation"]
            phases = ("not-started", "in-progress", "complete", "blocked", "skipped", "failed")
            require(execution in phases and validation in phases
                    and tests in ("not-started", "red", "pinned", "green", "n-a", "failed")
                    and sibling["last_action"] and {"target_files", "blocker", "notes"} <= sibling.keys(), TREE)
            if row["Status"] in ("reviewed", "done"):
                require(execution == "complete" and (validation == "complete") == (row["Status"] == "reviewed"), TREE)
            else:
                require(row["Status"] in ("in-progress", "blocked") and validation != "complete", TREE)
            continue
        require(row["Status"] == "not-started"
                and all(sibling[k] == "not-started" for k in ("atomic-validation", "atomic-execution", "atomic-tests", "last_action"))
                and sibling["blocker"] == "none" and not sibling["target_files"] and not sibling["notes"], TREE)
    return ("ready" if comp["integration-validation"] == "complete" else "composite-stop"), parent


def composite_resolved(task, state, leaf, parent, receipts):
    try:
        if blocks(state)[parent]["integration-validation"] == "complete" and plan_reviewed(task, parent):
            return leaf in description_members(read(composite_description(task, parent)).decode())
        if len(receipts) != 1:
            return False
        applied = validation_file(receipts[0], BAD)
        result_path = receipts[0].with_name(receipts[0].name.replace(".applied.", ".result."))
        require(file_hash(result_path) == applied["result_sha256"], BAD)
        result = validation_file(result_path, BAD)
        comp = result["close"]["composite"]
        return bool(comp.get("fixes")) and parent_result(task, state, leaf, {"result": result}, historical=True)[1] == parent
    except (Failure, OSError, KeyError, TypeError, IndexError, ValueError, AttributeError):
        return False


def finalize(task, work, state, episodes, ep):
    try:
        entry = episodes[ep]
        leaf = ep.split(".")[0]
        require(entry["last"] == "closed" and entry["closed"] == ("accepted", "recheck-done"), ATTEMPT)
        current = accepted_candidate(work, task, state, entry)
        close = close_results(task, entry, current, state)
        require(plan_reviewed(task, leaf) and all(blocks(state)[leaf][k] == v
                for k, v in close["result"]["leaf_delta"].items()), ATTEMPT)
        release, parent = parent_result(task, state, leaf, close)
        require(close["applied"] == dict(schema_version=1, result_sha256=close["result_hash"],
                plan_sha256=file_hash(task / "plan.md"), task_state_sha256=digest(state.encode()),
                release=release, composite_id=parent), ATTEMPT)
        return dict(line=f"- {ep} | finalized | head {current['head']} | release {release}"
                    f" | composite {parent} | evidence {close['applied_hash']}")
    except (Failure, KeyError, TypeError, ValueError, OSError, AttributeError, IndexError):
        raise Failure(ATTEMPT)


def checked_commit(work, task, leaf, before, current, entry, verified=None):
    if not entry:
        require(verified is None, TREE)
        return before
    sha = current["head"]
    title = git(work, "cat-file", "commit", sha).partition(b"\n\n")[2].splitlines()[0].decode()
    require(entry in (sha, sha + " " + title) and matches(r"(?:test|feat|fix|refactor|perf|docs|chore)(?:\([^)]+\))?: .+", title), TREE)
    block = blocks(before)[leaf]
    require(sha not in block["commits"], TREE)
    allowed = set(block["target_files"].split(", "))
    raw = commit_diff(work, sha, "--raw").decode().split("\0")[:-1]
    product = []
    for metadata, path in zip(raw[::2], raw[1::2]):
        old, new, _, _, status = metadata.removeprefix(":").split()
        require(new in ("100644", "100755") and (old == new or old == "000000" and status == "A"), TREE)
        if not (work / path).is_relative_to(task):
            product.append(path)
    require(product, TREE)
    if verified is not None:
        require(sorted(product) == verified, TREE)
    else:
        require(all(p in allowed or title.startswith("test: ") and p.startswith("tests/") for p in product), TREE)
    return update_leaf(before, leaf, {"commits": block["commits"] + ", " + entry})


def append_ledger(text, line, heading="## Repair Episodes"):
    section_bytes = section(text, heading, raw=True)
    if not section_bytes:
        return text + "\n" + heading + "\n" + line + "\n"
    require(text.count(section_bytes) == 1, TREE)
    offset = text.index(section_bytes) + len(section_bytes.rstrip("\n"))
    return text[:offset] + "\n" + line + (text[offset:] or "\n")



def worker_projection(task, work, current, text, entry, source, committed_paths):
    """Recompute one tracked worker delta from its dispatch and live or committed stage evidence."""
    require(fields(source, "kind worker_ref contract_sha256 check leaf_delta sent_sha256"), TREE)
    contract = entry["contracts"]
    at, leaf = contract["attempt_id"], contract["leaf_id"]
    block = blocks(text)[leaf]
    stage = source["kind"].removeprefix("worker-")
    red = stage == "red"
    require(stage.upper() in contract["report_forms"] and entry["last"] == "dispatched"
            and source["worker_ref"] == entry["dispatched"][0] and source["worker_ref"]
            and source["contract_sha256"] == file_hash(task / f"repairs/contracts/{at}.json")
            and block["atomic-validation"] == "failed" and block["atomic-execution"] == "complete"
            and not green_note(block, contract), TREE)
    if committed_paths is None:
        check = stage_check(argparse.Namespace(work=work, stage=stage, attempt=at), task, text, contract)
    else:
        check = dict(schema_version=1, kind="repair_stage_check", attempt_id=at, stage=stage, dirty=committed_paths,
                     stage_paths=committed_paths, violations=[], frozen_tests="intact")
    require(source["check"] == dict(check, ok=True, subcommand="check"), TREE)
    paths = check["stage_paths"]
    findings = contract["findings"]
    if paths:
        require(not check["violations"] and (red or set(paths) <= set(contract["allowed_paths"])), TREE)
    else:
        require(not red and check["violations"] == ["nothing-to-stage"]
                and all(row["reproduction"]["kind"] == "coverage" for row in findings), TREE)
    delta = source["leaf_delta"]
    require(fields(delta, "notes" if red else "notes last_action target_files")
            and isinstance(delta["notes"], list), TREE)
    red_notes = [note for note in notes(block) if note.startswith(f"tdd: repair red — {at} — ")]
    continued = not red and "RED" in contract["report_forms"]
    if continued:
        prefix = task / "repairs/continuations" / at
        intent, sent = Path(f"{prefix}.intent.json"), Path(f"{prefix}.sent.json")
        require(file_hash(sent) == source["sent_sha256"]
                and validation_file(sent, TREE) == dict(schema_version=1, intent_sha256=file_hash(intent))
                and validation_file(intent, TREE) == dict(schema_version=1, attempt_id=at,
                    worker_ref=source["worker_ref"], test_commit=current["head"]), TREE)
        commits, foreign, scope = attempt_changes(work, task, block, contract, current)
        require(not foreign and not scope and len(commits) == 1 and commits[0]["type"] == "test", TREE)
        new_tests = commits[0]["paths"]
        require(new_tests and len(delta["notes"]) == 1, TREE)
    else:
        require(not red_notes and source["sent_sha256"] is None and current == contract["start"], TREE)
        new_tests = []
        red_notes = delta["notes"] if red else delta["notes"][:-1]
    require(len(red_notes) == len(findings), TREE)
    for note, finding in zip(red_notes, findings):
        method = finding["reproduction"]["kind"]
        expected = f"tdd: repair red — {at} — {finding['finding']} — {method} → "
        require(matches(re.escape(expected) + r"[^;\r\n]+", note), TREE)
        if method not in ("inspection", "coverage"):
            require(re.search(r"\b(?:failed|fails)\b", note[len(expected):].split(" — OUTPUT ")[0]), TREE)
    change = {"notes": "; ".join(delta["notes"])}
    if not red:
        ids = ",".join(row["finding"] for row in findings)
        require(delta["notes"] and matches(re.escape(f"tdd: repair green — {at} — {ids}") +
                                          r"(?: — OUTPUT [^;\r\n]+)?", delta["notes"][-1]), TREE)
        targets = list(dict.fromkeys(block["target_files"].split(", ") + new_tests + paths))
        require(delta["target_files"] == targets and matches(re.escape(f"repair {at} complete — ") + r"[^\r\n]+",
                delta["last_action"]), TREE)
        change.update(last_action=delta["last_action"], target_files=", ".join(targets))
    return update_leaf(text, leaf, change)



def effort_projection(task, current, text, item, entry):
    """Reproduce only the next keyed decision or its single pre-dispatch refusal."""
    source = item["source"]
    leaf, ep, ident = item["leaf_id"], item["episode_id"], item["attempt_id"]
    block = blocks(text)[leaf]
    require(entry and ep.split(".")[0] == leaf and block["atomic-validation"] == "failed"
            and block["atomic-execution"] == "complete" and block["branch"] == current["branch"]
            and entry["opened"][4:6] == (current["branch"], current["worktree_id"])
            and entry["classification"]["review"]["subject_head"] == current["head"], TREE)
    heading = "## Effort Decisions"
    prefix = leaf + ".implementer."
    rows = [line for line in section(text, heading, TREE).splitlines() if line.startswith("- " + prefix)]
    if source["kind"] == "effort-rejected":
        require(ident and fields(source, "kind key contract_sha256") and entry["last"] == "reserved"
                and entry["contracts"]["start"] == current
                and file_hash(task / f"repairs/contracts/{ident}.json") == source["contract_sha256"], TREE)
        effort = entry["contracts"]["dispatch"]["effort"]
        key = source["key"]
        require(effort and effort["outcome"] == "requested" and effort["decision_key"] == key
                and rows and rows[-1].startswith(f"- {key} | ") and " | outcome requested | " in rows[-1], TREE)
        return append_ledger(text, f"- {key} | rejected-by-harness", heading)

    require(ident is None and fields(source, "kind prospective envelope envelope_sha256")
            and entry["last"] in ("classified", "cancelled", "outcome") and not terminal(entry)
            and entry["classification"]["eligible"] and not cancellation_stop(entry)
            and not slots(entry)["escalated"]["used"], TREE)
    prospective = source["prospective"]
    require(matches(re.escape(ep) + rf"\.A{NUM}", prospective), TREE)
    number = int(prospective.rsplit(".A", 1)[1])
    require(number > entry["attempt"], TREE)
    if number > entry["attempt"] + 1:
        require(any((task / "repairs" / folder / f"{ep}.A{number - 1}.json").is_file()
                    for folder in ("contracts", "outcomes", "effort")), TREE)
    data = canonical(source["envelope"])
    require(digest(data) == source["envelope_sha256"], TREE)
    try:
        obj = envelope(data)
    except Failure:
        raise Failure(TREE)
    req, decision = obj["request"], obj["decision"]
    role = dict(role="implementer", stage="execution", scope=leaf, leaf_kind="fix" if "-fix-" in leaf else "ordinary")
    require(req["dispatch"] == decision["dispatch"] == role and req["model"] == decision["model"]
            and req["harness"] == decision["harness"]
            and (not req["escalation"] or req["escalation"]["reference"] == prospective), TREE)
    allocated = [row for row in rows if not row.endswith(" | rejected-by-harness")]
    require(all(row.startswith(f"- {prefix}{n} | ") for n, row in enumerate(allocated, 1))
            and obj["key"] == prefix + str(len(allocated) + 1), TREE)
    if entry["last"] == "cancelled" and rows and rows[-1].endswith(" | rejected-by-harness"):
        prior = entry["contracts"]
        previous = validation_file(task / "repairs/effort" / (prior["attempt_id"] + ".json"), TREE)
        session = req["session"]
        old = previous["decision"]
        floor = old["baseline_resolved"] if old["baseline_resolved"] != old["resolved"] else None
        require(rows[-1] == f"- {previous['key']} | rejected-by-harness"
                and entry["cancelled"][0] == "spawn-refused" and session["parameter"] == "absent"
                and session.get("parameter_name") is None and session.get("values") is None
                and req.get("retry_floor") == floor and req["harness"] == old["harness"]
                and req["model"] == old["model"], TREE)
    return append_ledger(text, effort_row(obj["key"], decision), heading)


def rejected_effort(state, contract):
    effort = contract["dispatch"]["effort"]
    return effort and f"- {effort['decision_key']} | rejected-by-harness" in section(
        state, "## Effort Decisions", BAD).splitlines()


def projected_state(task, work, current, text, item, init, committed_paths=None):
    """Rebuild a single authorized replacement from the prior bytes and immutable evidence."""
    leaf, ep, at = item["leaf_id"], item["episode_id"], item["attempt_id"]
    source = item["source"]
    kind = source["kind"]
    block = blocks(text)[leaf]
    episodes = ledger(task, text)
    entry = episodes.get(ep)
    if at and kind != "reserved":
        require(entry and at == entry["contracts"]["attempt_id"], TREE)
    if kind in ("effort-decision", "effort-rejected"):
        return effort_projection(task, current, text, item, entry)
    if kind in ("worker-red", "worker-green"):
        require(at, TREE)
        return worker_projection(task, work, current, text, entry, source, committed_paths)
    if kind == "green-no-fix":
        require(at and fields(source, "kind commit sent_sha256") and source["commit"] == current["head"]
                and not any(note.startswith(f"tdd: repair red — {at} — ") for note in notes(block))
                and entry["last"] == "dispatched" and entry["dispatched"][0]
                and dispatched_status(work, task, block, entry) == "red-checkpoint", TREE)
        prefix = task / "repairs/continuations" / at
        intent, sent = Path(f"{prefix}.intent.json"), Path(f"{prefix}.sent.json")
        require(file_hash(sent) == source["sent_sha256"]
                and validation_file(sent, TREE) == dict(schema_version=1, intent_sha256=file_hash(intent))
                and validation_file(intent, TREE) == dict(schema_version=1, attempt_id=at,
                    worker_ref=entry["dispatched"][0], test_commit=current["head"]), TREE)
        findings = entry["classification"]["findings"]
        require(findings and all(row["reproduction"]["kind"] == "coverage" for row in findings)
                and stage_check(argparse.Namespace(work=work, stage="green", attempt=at), task, text,
                                entry["contracts"])["violations"] == ["nothing-to-stage"], TREE)
        answered = ",".join(row["finding"] for row in findings)
        return update_leaf(text, leaf, {"notes": f"tdd: repair green — {at} — {answered}"})
    if kind == "check-init":
        require(set(source) <= {"kind", "commit"} and block["atomic-execution"] == "complete"
                and block["branch"] == current["branch"] and block["atomic-validation"] in
                ("failed", "not-started", "in-progress"), TREE)
        if at:
            answer = entry["contracts"]["review"]
            receipts = phase_files(task, at, "check", current, f"#{answer['seq']} {answer['file_sha256']}")
            require(entry["last"] == "dispatched" and "intent" in receipts, TREE)
        else:
            require(not entry and ep == f"{leaf}.E{1 + sum(e.startswith(leaf + '.') for e in episodes)}", TREE)
        delta = {"atomic-validation": "in-progress"}
        if block["atomic-validation"] != "not-started":
            delta["last_action"] = "verification check pending"
        if block.get("blocker", "").startswith("verification check "):
            delta["blocker"] = "none"
        return update_leaf(text, leaf, delta)
    if kind == "opening":
        require(not at and not entry and fields(source, "kind verdict output") and init, TREE)
        projected = initial_projection(task, current, text, ep, source["verdict"], init)
        ref = source["verdict"]["review"]
        seq = ref.split()[0][1:]
        record, meta = review(task, leaf, blocks(projected)[leaf], str(task / f"verification/reviews/{leaf}/{seq}.json"),
                              current["head"])
        require(meta["verdict"] == "NEEDS WORK", TREE)
        line = source["output"]["line"]
        after = append_ledger(projected, line)
        parsed = ledger(task, after)[ep]
        require(fields(source["output"], "ok subcommand line") and source["output"]["ok"] is True
                and source["output"]["subcommand"] == "open" and "\n" not in line
                and parsed["opened"][:3] == (meta["contract_digest"], seq, meta["file_sha256"])
                and parsed["opened"][4:6] == (current["branch"], current["worktree_id"]), TREE)
        return after
    if kind == "check-result":
        require(init and fields(source, "kind result_sha256") and block["atomic-validation"] == "in-progress", TREE)
        ref = None
        if at:
            answer = entry["contracts"]["review"]
            ref = f"#{answer['seq']} {answer['file_sha256']}"
        phase = phase_files(task, at or ep, "check", current, ref, source["result_sha256"])
        require(phase["result_hash"] == source["result_sha256"], TREE)
        delta = check_delta(task, current, leaf, phase["result"])
        require(at or not phase["result"]["review"] or delta["last_action"] == CHECK_DONE, TREE)
        return update_leaf(text, leaf, delta)
    require(at or kind in ("classified", "closed"), TREE)
    if kind in ("classified", "reserved", "dispatched", "cancelled", "outcome", "closed", "finalized"):
        require(fields(source, "kind output"), TREE)
        output = source["output"]
        command = {"classified": "classify", "reserved": "reserve", "dispatched": "dispatch",
                   "cancelled": "cancel", "outcome": "outcome", "closed": "close", "finalized": "finalize"}[kind]
        require(output["ok"] is True and output["subcommand"] == command and matches(r"[^\r\n]+", output["line"]), TREE)
        after = append_ledger(text, output["line"])
        verified = ledger(task, after)[ep]
        require(verified["line"] == output["line"] and verified["last"] == kind, TREE)
        if kind == "classified":
            require(output["record"] == verified["classification"]
                    and verified["classification"]["review"]["subject_head"] == current["head"], TREE)
        elif kind == "reserved":
            require(output["record"] == verified["contracts"] and verified["contracts"]["start"] == current
                    and at == verified["contracts"]["attempt_id"] and block["atomic-validation"] == "failed", TREE)
            effort = output["record"]["dispatch"]["effort"]
            decisions = [i for _, i in journal_files(task, leaf) if i["source"]["kind"] == "effort-decision"
                         and i["source"]["prospective"] == at]
            if effort or decisions:
                require(effort and len(decisions) == 1 and decisions[0]["after_sha256"] == item["before_sha256"]
                        and decisions[0]["source"]["envelope_sha256"] == effort["envelope_sha256"], TREE)
        elif kind in ("dispatched", "cancelled"):
            require(entry["last"] == "reserved" and entry["contracts"]["start"] == current, TREE)
            if rejected_effort(text, entry["contracts"]):
                require(kind == "cancelled" and verified["cancelled"][0] == "spawn-refused", TREE)
            if kind == "cancelled" and verified["cancelled"][0] == "owner-confirmed-undispatched":
                require(owner_cancel(text, at), TREE)
        elif kind == "outcome":
            require(entry["last"] == "dispatched" and verified["last"] == "outcome"
                    and output["record"] == verified["outcomes"] and output["record_path"] == f"repairs/outcomes/{at}.json", TREE)
            if output["record"]["outcome"] == "accepted":
                accepted_candidate(work, task, text, verified)
        elif kind == "closed":
            require(terminal(entry) == verified["closed"] and verified["last"] == "closed", TREE)
        else:
            require(finalize(task, work, text, episodes, ep)["line"] == output["line"], TREE)
        return after
    require(entry.get("closed") == ("accepted", "recheck-done") and fields(source, "kind result_sha256"), TREE)
    if kind == "propose":
        ref = entry["outcomes"]["review"]
        phase = phase_files(task, at, "propose", current, f"#{ref['seq']} {ref['file_sha256']}")
        require(block["last_action"] == CHECK_DONE and phase["result_hash"] == source["result_sha256"], TREE)
        return proposal_effect(text, leaf, phase["result"])
    close = close_results(task, entry, current, text)
    require(close["result_hash"] == source["result_sha256"], TREE)
    if kind == "close":
        require(block["last_action"] == PROPOSAL_DONE and block["atomic-validation"] == "in-progress", TREE)
        return update_leaf(text, leaf, close["result"]["leaf_delta"])
    require(kind in ("composite", "composite-fixes") and block["atomic-validation"] == "complete", TREE)
    composite = close["result"]["close"]["composite"]
    return composite_state(task, text, leaf, composite, kind)


def reviewed_plan(text, state, item, task, current):
    leaf = item["leaf_id"]
    source = item["source"]
    entry = ledger(task, state)[item["episode_id"]]
    require(source["kind"] == "reviewed" and item["attempt_id"] == entry["contracts"]["attempt_id"]
            and blocks(state)[leaf]["atomic-validation"] == "complete"
            and source["result_sha256"] == close_results(task, entry, current, state)["result_hash"], TREE)
    return plan_transition(text, leaf, "done", "reviewed")


def restored_plan(text, state, item, task, work, current):
    source = item["source"]
    leaf, ident = item["leaf_id"], item["attempt_id"]
    entry = ledger(task, state)[item["episode_id"]]
    contract = entry["contracts"]
    require(fields(source, "kind phase contract_sha256 commit") and item["path"] == "plan.md"
            and ident == contract["attempt_id"] and leaf == contract["leaf_id"]
            and file_hash(task / f"repairs/contracts/{ident}.json") == source["contract_sha256"], TREE)
    block = blocks(state)[leaf]
    require(block["atomic-validation"] == "failed" and block["atomic-execution"] == "complete", TREE)
    if source["phase"] == "reserved":
        require(source["commit"] is None and entry["last"] == "reserved" and contract["start"] == current, TREE)
    else:
        require(source["phase"] == "recheck" and entry["last"] == "dispatched"
                and source["commit"] == commit_entries(block["commits"])[-1]
                and source["commit"].split(" ")[0] == current["head"]
                and dispatched_status(work, task, block, entry) == "recheck", TREE)
    return plan_transition(text, leaf, "blocked", "done")


def leaf_plan_row(text, leaf):
    columns, indexed = plan_rows(text, allow_ordinary=True)
    require(leaf in indexed, TREE)
    line, values = indexed[leaf]
    require(values.get("Type", "leaf") == "leaf", TREE)
    return columns, line, values


def plan_transition(text, leaf, old, new):
    columns, line, values = leaf_plan_row(text, leaf)
    require(values["Status"] == old and text.count(line) == 1, TREE)
    parts = line.split("|")
    index = columns.index("Status") + 1
    parts[index] = parts[index].replace(old, new)
    return text.replace(line, "|".join(parts), 1)


def prior_dispatch_state(work, task, leaf, current, journal, committed, depth=0):
    """Return the pre-commit state and paths proven by replay of a bound worker report."""
    import base64
    require(depth <= 1, TREE)
    prior = [(path, item) for path, item in journal if item["head"] != current["head"]]
    boundary = prior[-1][1]["source"]["kind"] if prior else None
    if boundary not in ("dispatched", "worker-red", "worker-green"):
        # A later initializer cannot replace the worker report that produced a completion.
        block = blocks(committed.decode()).get(leaf, {})
        if matches(rf"repair {AT} complete — .+", block.get("last_action")):
            require(not any(note.startswith("tdd: repair green — ") for note in notes(block)), TREE)
        return committed, None
    previous = prior[-1][1]["head"]
    require(matches(r"[0-9a-f]{40}|[0-9a-f]{64}", previous), TREE)
    head = git(work, "cat-file", "commit", current["head"])
    header, _, message = head.partition(b"\n\n")
    kind = re.match(rb"(test|fix)(?:\([^)]+\))?!?: ", message)
    require(kind and (boundary == "dispatched" or kind[1] == (b"fix" if boundary == "worker-green" else b"test")), TREE)
    require([row[7:].decode() for row in header.splitlines() if row.startswith(b"parent ")] == [previous], TREE)
    rel = str((task / "state.md").relative_to(work))
    original = git(work, "cat-file", "blob", previous + ":" + rel)
    plan_rel = str((task / "plan.md").relative_to(work))
    restored = [i for _, i in prior if i["head"] == previous and i["path"] == "plan.md"]
    require(len(restored) <= 1, TREE)
    product = None
    if boundary != "dispatched":
        diff = commit_diff(work, current["head"], "--name-status").decode().split("\0")[:-1]
        product = []
        for code, path in zip(diff[::2], diff[1::2]):
            if path == rel or (restored and path == plan_rel):
                require(code == "M", TREE)
            else:
                require(code == ("A" if kind[1] == b"test" else "M") and not (work / path).is_relative_to(task), TREE)
                product.append(path)
        require(product, TREE)
        product.sort()
    data = original
    init = None
    before = dict(current, head=previous)
    if boundary == "worker-green" and prior[-1][1]["source"]["sent_sha256"]:
        earlier = [(p, i) for p, i in prior if i["head"] != previous]
        require(earlier and earlier[-1][1]["source"]["kind"] == "worker-red", TREE)
        data, verified = prior_dispatch_state(work, task, leaf, before, earlier, original, depth + 1)
        data = checked_commit(work, task, leaf, data.decode(), before, previous, verified).encode()
    for path, item in prior:
        if item["head"] != previous:
            continue
        require(all(item[k] == v for k, v in before.items()) and item["leaf_id"] == leaf, TREE)
        if item["path"] == "plan.md":
            require(item["source"]["kind"] == "plan-done" and item["source"]["phase"] == "reserved", TREE)
            plan = git(work, "cat-file", "blob", previous + ":" + plan_rel)
            expected = restored_plan(plan.decode(), data.decode(), item, task, work, before).encode()
            require(digest(plan) == item["before_sha256"] and digest(expected) == item["after_sha256"]
                    and base64.b64encode(expected).decode() == item["after_base64"]
                    and git(work, "cat-file", "blob", current["head"] + ":" + plan_rel) == expected, TREE)
            continue
        require(item["path"] == "state.md", TREE)
        if item["source"]["kind"] == "check-init" and init is None:
            data = checked_commit(work, task, leaf, data.decode(), before, item["source"].get("commit")).encode()
        require(digest(data) == item["before_sha256"], TREE)
        data = projected_state(task, work, before, data.decode(), item, init,
                               product if path == prior[-1][0] else None).encode()
        require(len(data) <= LIMIT and digest(data) == item["after_sha256"]
                and base64.b64encode(data).decode() == item["after_base64"], TREE)
        if item["source"]["kind"] == "check-init":
            init = file_hash(path)
    require(committed in (original, data), TREE)
    return data, product


def report_base(task, work, leaf, current, journal):
    """Prove an interrupted worker commit before a new intent exists."""
    path = task / "state.md"
    rel = str(path.relative_to(work))
    check_file_mode(path, git(work, "ls-files", "--stage", "--", rel))
    kind = journal[-1][1]["source"]["kind"]
    require(kind in ("dispatched", "worker-red", "worker-green"), TREE)
    committed = git(work, "cat-file", "blob", current["head"] + ":" + rel)
    before, verified = prior_dispatch_state(work, task, leaf, current, journal, committed)
    live = read(path, TREE).decode()
    suffix = commit_entries(blocks(live)[leaf]["commits"])[-1]
    require(checked_commit(work, task, leaf, before.decode(), current, suffix, verified) == live, TREE)
    entry = ledger(task, live)[journal[-1][1]["episode_id"]]
    action = dispatched_status(work, task, blocks(live)[leaf], entry)
    require(entry["last"] == "dispatched" and action in ("red-checkpoint", "recheck")
            and (kind == "dispatched" or (action == "recheck") == (kind == "worker-green")), TREE)


def recover(task, work, leaf):
    """Prove the ordered chain against Git objects without editing the index or the worktree."""
    import base64
    failed = {"state.md"}
    try:
        current = location(work)
        require(task.is_relative_to(work) and work.resolve() == work, TREE)
        changes = git(work, "status", "--porcelain=v1", "-z", "--untracked-files=no", "--no-renames")
        dirty = set()
        for row in changes.decode().split("\0"):
            if row:
                failed = {row[3:]}
                require(row[:3] == " M " and (work / row[3:]).is_relative_to(task), TREE)
                dirty.add(str((work / row[3:]).relative_to(task)))
        failed = dirty or {"state.md"}
        paths, images = {}, {}
        pending = []
        init = None
        journal = list(journal_files(task, leaf))
        require(journal, TREE)
        if journal[-1][1]["head"] != current["head"]:
            require(dirty == {"state.md"}, TREE)
            report_base(task, work, leaf, current, journal)
            return dict(current, authorized_paths=["state.md"], pending_writes=[])
        ancestors = set()
        for path, item in journal:
            if item["head"] != current["head"]:
                require(not paths and matches(r"[0-9a-f]{40}|[0-9a-f]{64}", item["head"]), TREE)
                if item["head"] not in ancestors:
                    git(work, "merge-base", "--is-ancestor", item["head"], current["head"])
                    ancestors.add(item["head"])
                continue
            require(all(current[key] == item[key] for key in current), TREE)
            name = item["path"]
            require(name in ("state.md", "plan.md") or (item["source"]["kind"] == "composite-description"
                    and matches(rf"{LEAF}-[a-z0-9-]+/description\.md", name)), TREE)
            failed = {name}
            file = task / name
            if item["source"]["kind"] == "plan-done" and "state.md" not in paths:
                require(item["source"]["phase"] == "recheck", TREE)
                state_file = task / "state.md"
                state_rel = str(state_file.relative_to(work))
                check_file_mode(state_file, git(work, "ls-files", "--stage", "--", state_rel))
                committed = git(work, "cat-file", "blob", current["head"] + ":" + state_rel)
                prior, verified = prior_dispatch_state(work, task, leaf, current, journal, committed)
                paths["state.md"] = checked_commit(work, task, leaf, prior.decode(), current,
                                                   item["source"]["commit"], verified).encode()
                images["state.md"] = file_hash(state_file)
            if name not in paths:
                require(file.resolve() == file and file.is_file(), TREE)
                rel = str(file.relative_to(work))
                check_file_mode(file, git(work, "ls-files", "--stage", "--", rel))
                before = git(work, "cat-file", "blob", current["head"] + ":" + rel)
                if name == "state.md" and item["source"]["kind"] in ("check-init", "green-no-fix", "worker-green"):
                    before, verified = prior_dispatch_state(work, task, leaf, current, journal, before)
                    suffix = current["head"] if item["source"]["kind"] == "worker-green" else item["source"].get("commit")
                    before = checked_commit(work, task, leaf, before.decode(), current, suffix, verified).encode()
                paths[name] = before
                images[name] = file_hash(file)
            before = paths[name]
            require(digest(before) == item["before_sha256"], TREE)
            if name == "state.md":
                after = projected_state(task, work, current, before.decode(), item, init)
            elif item["source"]["kind"] == "plan-done":
                after = restored_plan(before.decode(), paths["state.md"].decode(), item, task, work, current)
            elif item["source"]["kind"] in ("composite-plan", "composite-description"):
                after = composite_file(task, before.decode(), paths["state.md"].decode(), item, current)
            else:
                after = reviewed_plan(before.decode(), paths["state.md"].decode(), item, task, current)
            data = after.encode()
            require(len(data) <= LIMIT and base64.b64encode(data).decode() == item["after_base64"]
                    and digest(data) == item["after_sha256"], TREE)
            if item["source"]["kind"] == "check-init":
                init = file_hash(path)
            paths[name] = data
        last = journal[-1][1]
        for name, data in paths.items():
            if images[name] != digest(data):
                require(name == last["path"] and images[name] == last["before_sha256"], TREE)
                pending.append(str(journal[-1][0].relative_to(task)))
        failed = dirty - paths.keys()
        require(not failed, TREE)
        return dict(current, authorized_paths=sorted(paths), pending_writes=pending)
    except Failure as exc:
        if exc.status in (2, 3):
            raise
        raise Failure(TREE, paths=sorted(failed))
    except (KeyError, TypeError, ValueError, OSError, AttributeError, IndexError, StopIteration):
        raise Failure(TREE, paths=sorted(failed))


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
    if cmd == "next-action":
        event = check_event(args.event)
        try:
            return next_action(task, Path(args.work), args.leaf, state, ledger(task, state), event)
        except Failure as exc:
            if event["action"] == "inactive-resume" or exc.status != 1:
                raise
            phase = event["action"].split("-")[-1]
            return dict(decision="stop", reason="repair-state", phase=phase if phase in ("check", "propose", "close") else None)
    episodes = ledger(task, state)
    if cmd == "pending":
        return scan(task, state, episodes)
    if cmd == "status" and args.recovery_only:
        return recovery(task, state, episodes, args.leaf)
    work = Path(args.work)
    require(work.is_absolute() and work.is_dir(), "path-invalid", 2)
    work = work.resolve()
    if cmd == "recover-bookkeeping":
        return recover(task, work, args.leaf)
    if cmd == "finalize":
        return finalize(task, work, state, episodes, args.episode)
    if cmd in ("dispatch", "cancel", "check", "outcome"):
        return transition(cmd, args, task, state, episodes)
    all_blocks = blocks(state)
    leaf = args.leaf if cmd in ("open", "status") else args.episode.split(".")[0]
    block = all_blocks.get(leaf, {})
    prior = [key for key in episodes if key.startswith(leaf + ".")]
    if cmd == "status":
        return status(args, task, state, block, episodes, prior)
    if cmd == "open":
        require(not prior or "closed" in episodes[prior[-1]], "episode-open")
        if args.initial_verdict:
            try:
                proof = recover(task, work, leaf)
                path, init = list(journal_files(task, leaf))[-1]
                require(not proof["pending_writes"] and init["source"]["kind"] == "check-init"
                        and init["attempt_id"] is None and init["after_sha256"] == digest(state.encode()), TREE)
                projected = initial_projection(task, location(work), state, init["episode_id"],
                                               validation_file(Path(args.initial_verdict), TREE), file_hash(path))
                block = blocks(projected)[leaf]
            except (Failure, KeyError, TypeError, IndexError, ValueError):
                raise Failure("leaf-state")
    else:
        ep = args.episode
        if cmd == "reserve":
            require(block.get("atomic-validation") == "failed", "leaf-state")
        entry = episodes.get(ep)
        require(entry and "closed" not in entry, "attempt-state")
        if cmd == "close":
            if terminal(entry) == ("accepted", "recheck-done"):
                accepted_candidate(work, task, state, entry)
            return close(args, ep, entry, outside(work, task, state, ep, entry, block))
    if cmd == "reserve":
        args.policy_snapshot = policy(args)
        config, label = args.policy_snapshot
        require(label == entry["opened"][3], "policy-changed")
    require(block.get("atomic-execution") == "complete" and block.get("atomic-validation") == "failed", "leaf-state")
    start = location(work)
    require(block.get("branch") == start["branch"], "tree-changed")
    if cmd == "reserve":
        require(entry["last"] not in ("reserved", "dispatched"), "attempt-pending")
        require(not slots(entry)[args.slot]["used"], "slot-exhausted")
        require(not (args.slot == "local" and slots(entry)["escalated"]["used"]), "slot-order")
        slot = next_slot(entry, config, args.harness)
        require(slot, "attempt-state")
        require(slot == args.slot, "slot-order")
        require(entry["classification"]["review"]["subject_head"] == start["head"], "tree-changed")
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
    else:
        last = entry["outcomes"]
        require(not last["terminal"] and last["review"] and
                all(last["review"][k] == ref[k] for k in ("seq", "file_sha256", "verdict")), "review-invalid")
        if cmd == "classify":
            require(last["next_action"] == "classify", "attempt-state")
            _, _, checked = reviewed_candidate(task, block, entry["contracts"], start["head"], entry["dispatched"][0], path)
            require(checked == last["review"], "review-invalid")
    scope = paths(work, task, leaf, all_blocks, len(start["head"]))
    if cmd == "reserve":
        return reserve(args, task, ep, entry, state, ref, record, scope, start, mode(block))
    require(entry["last"] in ("opened", "outcome"), "attempt-state")
    rows = draft(Path(args.draft), leaf, ref, [f for f in record["findings"] if f["status"] == "open"])
    return classification(task, ep, entry, ref, evaluate(record, rows, mode(block), scope))


def main() -> int:
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    paths = None
    try:
        result = decide(cmd, arguments(cmd))
        sys.stdout.buffer.write(canonical(dict(ok=True, subcommand=cmd, **result)))
        return 0
    except Failure as exc:
        code, status = exc.code, exc.status
        paths = exc.paths
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError, RuntimeError):
        code, status = "json-invalid", 2
    detail = "repair request refused"
    print(f"{code}: {detail}", file=sys.stderr)
    error = dict(reasons=[code]) if status == 1 else dict(error=code, detail=detail)
    if paths:
        error["failing_paths"] = paths
    sys.stdout.buffer.write(canonical(dict(ok=False, subcommand=cmd, **error)))
    return status


if __name__ == "__main__":
    sys.exit(main())
