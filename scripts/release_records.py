"""Validate committed release evidence against the candidate, never today's files."""
from datetime import date
import hashlib
import json
import re
import subprocess

FIELDS = ("Candidate commit", "Recorded on", "Operating system", "Shell", "Python", "Git",
          "Harness and version", "Environment", "Prerequisites ready (minutes)", "Install (minutes)",
          "Project setup (minutes)", "Waiting for external access (minutes)",
          "Total to first Discovery command (minutes)", "Blocking dependencies", "Target 15 minutes")
HASH = r"[0-9a-f]{40}"
VERSION = r"[0-9]+\.[0-9]+\.[0-9]+"
DIGEST = "59d8f0ba87ad9a2f1a431123c8d16646e5b89ba53653e818f16d136d77263c99"
OWNER = "owner-decision-pending"
AUDITS = "docs/audits/"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def git(root, *args):
    proc = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)
    require(proc.returncode == 0, f"missing Git evidence for {args[0]}")
    return proc.stdout


def valid_date(day):
    require(date.fromisoformat(day).isoformat() == day, "invalid calendar date")


def unique(pairs):
    require(len(pairs) == len(dict(pairs)), "duplicate approval key")
    return dict(pairs)


def approval(root, candidate, version, evidence, license_required):
    data = json.loads(evidence, object_pairs_hook=unique)
    fields = {"date", "version", "decision_ref"}
    if license_required:
        fields.add("holder_line")
    require(isinstance(data, dict) and data.keys() == fields and
            all(isinstance(v, str) and v.strip() and len(v.splitlines()) == 1 for v in data.values()),
            "invalid owner evidence")
    valid_date(data["date"])
    require(data["version"] == version == git(root, "show", f"{candidate}:VERSION").strip(),
            "authorization version mismatch")
    if license_required:
        marker = "END OF TERMS AND CONDITIONS"
        body, end, rest = git(root, "show", f"{candidate}:LICENSE").partition(marker)
        normalized = re.sub(r"\s+", " ", body + end, flags=re.ASCII).strip(" ")
        require(hashlib.sha256(normalized.encode()).hexdigest() == DIGEST, "incorrect Apache-2.0 text")
        holder = data["holder_line"]
        require([line for line in rest.splitlines() if line.strip()] == [holder] and
                not re.search(r"[<>\[\]{}]|\b(?:yyyy|tbd|todo|placeholder|name of copyright owner)\b",
                              holder, re.I), "incorrect holder line")


def rows(text):
    for line in text.splitlines():
        if line.startswith("|") and not re.fullmatch(r"[| :\-]+", line):
            require(line.endswith("|"), "incomplete table row")
            cells = [v.strip() for v in line[1:-1].split("|")]
            require(all(cells), "empty evidence cell")
            yield cells


def parse_measurement(text):
    table = list(rows(text))
    if table and table[0][0] not in FIELDS:
        table.pop(0)
    data = dict(table)
    require(len(table) == len(FIELDS) and data.keys() == set(FIELDS), "onboarding fields")
    commit, day = data[FIELDS[0]], data[FIELDS[1]]
    require(re.fullmatch(HASH, commit), "invalid onboarding commit")
    valid_date(day)
    for field in FIELDS[8:13]:
        require(re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", data[field]), field)
    target = data[FIELDS[-1]]
    if float(data[FIELDS[12]]) <= 15:
        require(target == "met", "onboarding result contradicts total")
    else:
        require(re.fullmatch(r"not met\b.*[A-Za-z0-9].*", target), "missing reason for delay")
    return commit, day


def parse_report(root, text):
    lines = [line.strip() for line in text.splitlines() if line.strip() and not line.startswith("# ")]
    require(len(lines) == 23 and lines[3] == "| Item | Status | Evidence |", "report structure")
    def field(index, name):
        require(lines[index].startswith(name + ": "), f"missing {name}")
        return lines[index][len(name) + 2:]
    candidate = field(0, "Candidate commit")
    version = field(1, "Intended version")
    day = field(2, "Recorded on")
    require(re.fullmatch(HASH, candidate) and re.fullmatch(VERSION, version), "candidate identity")
    valid_date(day)
    blockers = []
    n = 0
    for n, (item, status, evidence) in enumerate(rows("\n".join(lines[4:-2])), 1):
        require(n <= 16 and item == f"RC-{n:02}", "release item order")
        allowed = {"pass", "fail", "blocked", "not-verified"}
        if n in (10, 14, 15, 16):
            allowed.add(OWNER)
        if n in (14, 15):
            allowed = {OWNER, "pass"}
            if status == "pass":
                approval(root, candidate, version, evidence, n == 14)
        require(status in allowed and (n != 16 or status == OWNER), f"invalid {item} status")
        if n < 16 and status != "pass":
            blockers.append(item)
    require(n == 16, "incomplete checklist")
    require(field(-2, "Verdict") == ("not ready" if blockers else "ready"), "incorrect verdict")
    require([item.strip() for item in field(-1, "Blocking items").split(",")] == (blockers or ["none"]),
            "incorrect blockers")
    return candidate, day, version, "RC-09" not in blockers


def verify(root):
    paths = git(root, "ls-tree", "-r", "--name-only", "HEAD", "--", AUDITS).splitlines()
    paths = [p for p in paths if re.search(r"-(?:release-candidate-|onboarding-measurement)", p)]
    removed = git(root, "log", "--no-renames", "--diff-filter=D", "--name-only", "--format=",
                  "--", AUDITS + "*-release-candidate-*.md", AUDITS + "*-onboarding-measurement*.md")
    require(not removed.strip(), "removed or renamed audit")
    if not paths:
        return
    main = git(root, "for-each-ref", "--format=%(refname)", "refs/remotes/origin/main", "refs/heads/main")
    ref = "refs/remotes/origin/main" if "refs/remotes/origin/main" in main.splitlines() else "refs/heads/main"
    ancestry = set(git(root, "rev-list", "--first-parent", ref).splitlines())
    reports, measured = {}, {}
    for path in paths:
        try:
            content = git(root, "show", "HEAD:" + path)
            if "-release-candidate-" in path:
                candidate, day, version, passed = parse_report(root, content)
                require(candidate not in reports, "duplicate report")
                reports[candidate] = passed
                base = f"{day}-release-candidate-{version}"
            else:
                candidate, day = parse_measurement(content)
                require(candidate not in measured, "duplicate onboarding")
                measured[candidate] = path
                base = f"{day}-onboarding-measurement"
            require(path in (AUDITS + base + ".md", AUDITS + base + "-" + candidate + ".md"),
                    "record filename does not match identity")
            require(candidate in ancestry, "candidate outside first-parent main")
            history = git(root, "log", "--follow", "--name-status", "--format=%H", "--", path)
            require(not re.search(r"^R[0-9]+\t", history, re.M), "renamed audit")
            additions = git(root, "log", "--diff-filter=A", "--format=%H", "--", path).splitlines()
            require(len(additions) == 1, "cannot identify original audit commit")
            added = additions[0]
            require(candidate != added, "candidate must precede the audit commit")
            original = git(root, "show", f"{added}:{path}")
            identity = (parse_report(root, original) if "-release-candidate-" in path
                        else parse_measurement(original))
            require(identity[0] == candidate, "audit reassigned to another candidate")
            git(root, "merge-base", "--is-ancestor", candidate, added)
            changed = git(root, "diff", "--no-renames", "--name-only", "-z", candidate, added).split("\0")
            require(all(p.startswith(AUDITS) for p in changed if p), "non-audit delta")
        except ValueError as exc:
            raise ValueError(f"{path}: {exc}") from exc
    for candidate, passed in reports.items():
        require(passed == (candidate in measured), "onboarding evidence mismatch")
