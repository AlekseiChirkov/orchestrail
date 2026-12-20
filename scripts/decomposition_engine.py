"""Offline projection of a decomposition plan, its source criteria and descriptions."""

from collections import Counter, defaultdict
from pathlib import Path
import re


ID = r"T-[0-9]{2,}[a-z]?(?:-fix-[a-z0-9]+(?:-[a-z0-9]+)*)?"
HEADING = re.compile(r"^(#{1,6})[ \t]+(.+)$")
PHASE = re.compile(r"^#{2,3} Phase ([0-9]+)\b")
ITEM = re.compile(r"^(?:[-*+]|[0-9]+[.)]) (.*)")
WITHDRAWAL = re.compile(
    r"AC-[0-9]+[*_`]*\s*"
    r"(?:\(\s*REQ-[0-9]+(?:\s*,\s*REQ-[0-9]+)*\s*\)\s*)?"
    r"[—:]\s*(?i:Withdrawn)\b"
)
COVERAGE = "## Coverage"
SUBTASKS = "## Subtasks"
INTERFACES = "## Interfaces"
DECISIONS = "## Decomposition Decisions"


class InputError(Exception):
    """Only use fixed input kinds in messages that can reach stderr."""


def read(path, kind):
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, ValueError):
        raise InputError(kind) from None


def markdown(text):
    """Hide fenced examples before looking for headings, tables or fields."""
    lines = []
    fence = None
    for line in text.splitlines():
        if fence:
            if fence.fullmatch(line):
                fence = None
        elif match := re.match(r"^ {0,3}(`{3,}|~{3,})", line):
            marker = match[1]
            fence = re.compile(r" {0,3}" + marker[0] + "{%d,}\\s*" % len(marker))
        else:
            line = line.rstrip()
            if HEADING.match(line):
                line = re.sub(r"[ \t]+#+$", "", line)
            lines.append(line)
            continue
        lines.append("")
    return lines


def sections(lines, pattern):
    """Yield (heading index, body) for each ATX heading matching the full pattern."""
    for index, line in enumerate(lines):
        heading = HEADING.match(line)
        if heading and re.fullmatch(pattern, line):
            end = index + 1
            while end < len(lines):
                other = HEADING.match(lines[end])
                if other and len(other[1]) <= len(heading[1]):
                    break
                end += 1
            yield index, lines[index + 1:end]


def section(lines, *names):
    for name in names:
        bodies = [body for _, body in sections(lines, re.escape(name))]
        if len(bodies) > 1:
            raise InputError("ambiguous section")
        lines = bodies[0] if bodies else []
    return lines


def items(lines):
    current = []
    for line in lines:
        if current and (not line or line[0].isspace()):
            current.append(line)
            continue
        if current:
            yield "\n".join(current).rstrip()
        match = ITEM.match(line)
        current = [match[1]] if match else []
    if current:
        yield "\n".join(current).rstrip()


def field(state, key, default=None):
    values = []
    for line in state:
        if HEADING.match(line):
            break
        if line.startswith(key + ":"):
            values.append(line.partition(":")[2].strip())
    if len(values) > 1 or values == [""]:
        raise InputError(key)
    return values[0] if values else default


def source_items(lines, notes):
    for _, body in sections(lines, r"(?i)#{1,6}\s+(?:[0-9]+\. )?Acceptance Criteria"):
        entries = list(items(body))
        if not entries and any(body):
            notes.add("unstructured")
            yield None
        for item in entries:
            label = re.sub(r"^\[[ xX]\] ", "", item).lstrip("*_`")
            if WITHDRAWAL.match(label):
                continue
            match = re.match(r"AC-[0-9]+(?![^\W_])", label)
            yield match[0] if match else None


class Criteria:
    def __init__(self, spec, state):
        self.assumptions = list(items(section(state, "## Task Analysis", "### Assumptions")))
        self.active = field(state, "active_phase")
        phases = [(i, match[1]) for i, line in enumerate(spec) if (match := PHASE.match(line))]
        self.phases = [name for _, name in phases]
        notes = set()
        if self.active is None:
            keys = list(source_items(spec, notes))
            preamble = 0
        else:
            if self.phases.count(self.active) != 1:
                raise InputError("active_phase")
            start = phases[self.phases.index(self.active)][0]
            end = next((i for i, _ in phases if i > start), len(spec))
            keys = list(source_items(spec[:phases[0][0]], notes))
            preamble = len(keys)
            keys.extend(source_items(spec[start:end], notes))

        duplicate = any(count > 1 for key, count in Counter(keys).items() if key)
        if duplicate:
            notes.add("duplicate-ids")
        if not keys:
            keys = list(dict.fromkeys(m[0] for item in self.assumptions
                                      if (m := re.match(r"DC-[0-9]+(?![A-Za-z0-9-])", item))))
            source = "derived" if keys else "none"
        elif duplicate or None in keys:
            keys = [f"SPEC-{i + 1}" for i in range(len(keys))]
            source = "spec-ordinals"
        else:
            source = "spec-ids"
        self.preamble = set(keys[:preamble])
        self.ids = keys
        self.report = dict(source=source, scope=f"phase {self.active}" if self.active else "whole",
                           ids=keys, notes=sorted(notes))

    def deferred(self, ref, later, state):
        if ref not in self.preamble or self.phases.count(later) != 1:
            return False
        if int(later) <= int(self.active):
            return False
        statuses = [line for line in section(state, "## Spec Phases") if line.startswith(f"- phase {later}:")]
        assignments = [a for a in self.assumptions if a.startswith(f"Defer {ref} to phase ")]
        return (len(statuses) == 1 and statuses[0].startswith(f"- phase {later}: deferred — ")
                and len(assignments) == 1 and assignments[0].startswith(f"Defer {ref} to phase {later} — "))


def id_list(cell):
    keys = [part.strip() for part in cell.split(",")]
    if len(keys) == len(set(keys)) and all(re.fullmatch(ID, key) for key in keys):
        return keys
    return None


def table(body, columns=None):
    """Parse the first contiguous table. Preserve column names for legacy plans."""
    rows = []
    for line in body:
        if line.startswith("|"):
            rows.append([cell.strip() for cell in line[1:].removesuffix("|").split("|")])
        elif rows:
            break
    if len(rows) < 2:
        return None
    header, separator, *values = rows
    if columns is not None and header != columns:
        return None
    if len(set(header)) != len(header) or any(len(row) != len(header) for row in rows):
        return None
    if not all(re.fullmatch(r":?-+:?", cell) for cell in separator):
        return None
    return [dict(zip(header, row)) for row in values]


def progress(state):
    lines = section(state, "## Subtask Progress")
    for i, line in enumerate(lines):
        if match := re.match(rf"^(\[composite\] )?({ID}) \| ", line):
            end = i + 1
            while end < len(lines) and lines[end].startswith("  "):
                end += 1
            yield match[2], bool(match[1]), lines[i:end]


class Plan:
    """One read of each file, with independent checks sharing the same identities."""

    def __init__(self, task, state):
        self.task = task
        self.root = next((p.parent for p in task.parents if p.name == ".ai"), None)
        self.state = state
        self.lines = markdown(read(task / "plan.md", "plan"))
        self.issues = {}
        self.rows = self.subtasks()
        self.children = {}
        for key, composite, block in progress(state):
            if composite:
                self.children[key] = [part.strip() for line in block if line.startswith("  children:")
                                      for part in line.partition(":")[2].split(",")]
        self.deps = {key: set(id_list(row["Depends On"]) or [])
                     for key, row in (self.rows or {}).items()}
        self.docs = {}
        self.directories = defaultdict(list)
        self.expected = defaultdict(set)
        self.ignore_tags = set()

    def issue(self, code, subject, detail):
        self.issues[code, subject] = dict(code=code, subject=subject, detail=detail)

    def required(self, heading, lines=None):
        bodies = [body for _, body in sections(self.lines if lines is None else lines, re.escape(heading))]
        if len(bodies) != 1:
            self.issue("section-duplicate" if bodies else "section-missing", heading,
                       "Supply this section exactly once.")
            return None
        return bodies[0]

    def subtasks(self):
        body = self.required(SUBTASKS)
        if body is None:
            return None
        rows = table(body)
        if rows and {"ID", "Depends On"} <= rows[0].keys():
            indexed = {row["ID"]: row for row in rows}
            if len(indexed) == len(rows) and all(re.fullmatch(ID, key) for key in indexed):
                return indexed
        self.issue("table-malformed", SUBTASKS, "Supply unique subtask IDs and a Depends On column.")
        return None

    def criteria(self):
        path = field(self.state, "spec_path")
        source = Path(path) if path else self.task / "description.md"
        if not source.is_absolute():
            if self.root is None:
                raise InputError("spec_path")
            source = self.root / source
        criteria = Criteria(markdown(read(source, "specification")), self.state)
        if not criteria.ids:
            self.issue("criteria-absent", "criteria", "Supply active criteria or derived assumptions.")
        return criteria

    def ancestors(self, key):
        seen = set()
        pending = [key]
        while pending:
            current = pending.pop()
            if current not in seen:
                seen.add(current)
                pending.extend(self.deps.get(current, ()))
        return seen

    def ownership(self, ref, parties, owner, task_valid):
        if self.rows is None:
            return
        named = owner not in {None, "task", "—"}
        targets = set(parties)
        self.expected[ref].update(targets)
        if named:
            self.expected[ref].add(owner)
        missing = self.expected[ref] - self.rows.keys()
        for key in missing:
            self.issue("id-unresolved", key, "Reference a subtask in the plan.")
        if owner is None:
            return
        if owner == "task":
            valid = task_valid
        elif missing:
            return
        elif owner == "—":
            if len(targets) > 1 or targets.intersection(self.children):
                self.issue("owner-missing", ref, "Name an integration owner.")
            return
        else:
            valid = ((owner in self.children and targets <= {owner, *self.children[owner]})
                     or (owner in targets and targets <= self.ancestors(owner)))
        if not valid:
            self.issue("owner-invalid", ref, "The integration owner cannot verify all listed parties.")

    def coverage(self, criteria):
        body = self.required(COVERAGE)
        if body is None:
            return False
        rows = table(body, ["Criterion", "Subtasks", "Integration owner"])
        if [line for line in body if line] == ["None"]:
            self.issue("cell-invalid", f"{COVERAGE} body", "Provide the coverage table.")
            return False
        if rows is None:
            self.issue("table-malformed", COVERAGE, "Supply the three coverage columns.")
            return False
        counts = Counter(row["Criterion"] for row in rows)
        for ref in set(criteria.ids) - counts.keys():
            self.issue("criterion-uncovered", ref, "Add a coverage row for this criterion.")
        design = list(items(section(self.state, "## Solution Design", "### Acceptance Criteria")))
        amendments = section(self.state, "### Description Amendments")
        for row in rows:
            ref, cell, owner = row.values()
            subject = f"{COVERAGE} {ref or 'body'}"
            if not re.fullmatch(r"(?:AC|SPEC|DC)-[0-9]+", ref):
                self.issue("cell-invalid", subject, "Supply a criterion identifier.")
            if ref not in criteria.ids:
                self.issue("criterion-unknown", ref, "Use a criterion in the current scope.")
            if counts[ref] > 1:
                self.issue("criterion-duplicate-row", ref, "Keep one row per criterion.")
            deferred = re.fullmatch(r"deferred — phase ([0-9]+)", cell)
            if deferred or cell == "withdrawn — amendment":
                if owner != "—":
                    self.issue("cell-invalid", subject, "Use an em dash for an inactive owner.")
                if deferred:
                    if not criteria.deferred(ref, deferred[1], self.state):
                        self.issue("deferral-invalid", ref, "Document assignment to a later deferred phase.")
                elif f"- Amended: withdraw {ref}" not in amendments:
                    self.issue("withdrawal-unrecorded", ref, "Record the withdrawal in Description Amendments.")
                continue
            parties = id_list(cell)
            if not parties or (owner not in {"task", "—"} and not re.fullmatch(ID, owner)):
                self.issue("cell-invalid", subject, "Check the listed subtask IDs and integration owner.")
                self.ignore_tags.add(ref)
                if not parties:
                    continue
                owner = None
            token = rf"(?<![A-Za-z0-9-]){re.escape(ref)}(?![A-Za-z0-9-])"
            self.ownership(ref, parties, owner, any(re.search(token, a) for a in design))
        return True

    def descriptions(self):
        try:
            for path in self.task.iterdir():
                if path.is_dir():
                    matches = [key for key in self.rows if path.name == key or path.name.startswith(key + "-")]
                    if matches:
                        self.directories[max(matches, key=len)].append(path)
        except OSError:
            raise InputError("task") from None
        named = set().union(*self.expected.values())
        for key in self.rows:
            if "-fix-" in key and key not in named:
                continue
            paths = self.directories[key]
            if len(paths) == 1:
                try:
                    self.docs[key] = markdown(read(paths[0] / "description.md", "description"))
                    continue
                except InputError:
                    pass
            self.issue("description-unresolved", key, "Supply one readable subtask description.")

    def tags(self, coverage, interfaces=False):
        actual = defaultdict(set)
        for key, doc in self.docs.items():
            for item in items(section(doc, "## Acceptance Criteria")):
                for tag in re.findall(r"\(covers: ([^()]+)\)", item):
                    for value in tag.split(","):
                        ref = value.strip()
                        enabled = interfaces if ref.startswith("interface:") else coverage
                        if enabled:
                            actual[ref].add(key)
        for ref in actual.keys() | self.expected.keys():
            required = self.expected[ref] & self.docs.keys()
            for key in required - actual[ref]:
                self.issue("tag-missing", f"{key} {ref}", "Add a matching covers tag.")
            if ref not in self.ignore_tags:
                for key in actual[ref] - required:
                    self.issue("tag-unlisted", f"{key} {ref}", "Remove the tag or list the subtask.")

    def decisions(self):
        body = self.required(DECISIONS)
        if body is not None:
            self.required("### Boundary Alternatives", body)
            if "economics: structural-only" not in body:
                self.issue("economics-line-invalid", DECISIONS, "Declare structural economics.")

    def verify(self, allow_pending=False):
        criteria = self.criteria()
        coverage = self.coverage(criteria)
        self.required(INTERFACES)
        self.decisions()
        counts = None
        if self.rows is not None:
            self.descriptions()
            self.tags(coverage)
            composites = len(self.rows.keys() & self.children.keys())
            counts = dict(leaves=len(self.rows) - composites, composites=composites)
        return result("fail" if self.issues else "pass", criteria.report, counts,
                      [self.issues[key] for key in sorted(self.issues)])


def result(status, criteria, subtasks, violations):
    return dict(schema_version=1, kind="decomposition_verification", status=status,
                criteria=criteria, subtasks=subtasks, violations=violations)


def verify(task, allow_pending=False):
    state = markdown(read(task / "state.md", "state"))
    flow = field(state, "flow", "full")
    if flow == "quick":
        return result("not-applicable", None, None, [])
    if flow != "full":
        raise InputError("flow")
    return Plan(task, state).verify(allow_pending)
