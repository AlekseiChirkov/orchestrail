"""Offline projection of a decomposition plan, its source criteria and descriptions."""

from collections import Counter, defaultdict
from itertools import combinations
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
BOUNDARIES = "### Boundary Alternatives"
BOUNDARY_CODES = {
    ("merge", "chosen"): {
        "one-result", "compatible-files", "context-fits", "no-intermediate-gate", "compatible-risk",
    },
    ("merge", "rejected"): {
        "separate-results", "leaf-health", "incompatible-files", "context-too-wide",
        "intermediate-gate", "incompatible-risk", "architectural-boundary",
    },
    ("split", "chosen"): {
        "separate-acceptance", "architectural-boundary", "incompatible-conditions",
        "context-too-wide", "contended-interface", "uncertainty",
    },
    ("split", "rejected"): {
        "one-result", "no-independent-verification", "leaf-health", "below-minimum-steps",
    },
}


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


def reachable(graph, key):
    seen = set()
    pending = [key]
    while pending:
        current = pending.pop()
        if current not in seen:
            seen.add(current)
            pending.extend(graph.get(current, ()))
    return seen


def cycles(graph):
    """Mutual reachability partitions vertices into strongly connected components."""
    reverse = defaultdict(set)
    for key, edges in graph.items():
        for target in edges:
            reverse[target].add(key)
    visited = set()
    for key in graph:
        if key in visited or not graph[key] or not reverse[key]:
            continue
        component = reachable(graph, key) & reachable(reverse, key)
        visited.update(component)
        if len(component) > 1 or key in graph[key]:
            yield " ".join(sorted(component))


def targets(doc, repo):
    for line in section(doc, "## Scope"):
        match = re.match(r"^\s*-?\s*(?:\*\*)?Target files:(?:\*\*)?\s*(.*)$", line)
        if not match:
            continue
        for entry in match[1].split(","):
            for value in entry.split(" -> "):
                name = value.strip().strip("`").strip()
                path = Path(name)
                if (name in {"", "-", "—", "none"} or name.endswith("/") or path.is_absolute()
                        or ".." in path.parts or any(c in name for c in "*?[]{}\\\0")):
                    continue
                if not (repo / path).is_dir():
                    yield str(path)
        break


def resources_valid(context):
    lines = [line for line in context if line.startswith("- Exclusive resources:")]
    if len(lines) != 1 or not lines[0].startswith("- Exclusive resources: "):
        return False
    names = [name.strip() for name in lines[0].partition(":")[2].split(",")]
    return names == ["none"] or (len(names) == len(set(names)) and all(names) and "none" not in names)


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
                self.children.setdefault(key, []).extend(
                    part.strip() for line in block if line.startswith("  children:")
                    for part in line.partition(":")[2].split(","))
        self.deps = {}
        self.parents = defaultdict(list)
        self.paths = {}
        self.docs = {}
        self.fixes = set()
        self.directories = defaultdict(list)
        self.expected = defaultdict(set)
        self.ignore_tags = set()
        self.paths_valid = self.rows is not None
        if self.rows is not None:
            self.membership()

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

    def membership(self):
        for parent, children in self.children.items():
            if parent not in self.rows:
                self.issue("id-unresolved", parent, "List the composite in the plan.")
            if not children or "" in children:
                self.issue("composite-membership-invalid", parent, "List the composite's children.")
            for child in children:
                if not child:
                    continue
                self.parents[child].append(parent)
                if child not in self.rows:
                    self.issue("id-unresolved", child, "List the child in the plan.")
                if child in self.children or len(self.parents[child]) > 1:
                    self.issue("composite-membership-invalid", child, "List a leaf under only one composite.")
        for key, row in self.rows.items():
            kind = "composite" if key in self.children else "leaf"
            if row.get("Type", kind) != kind:
                self.issue("composite-membership-invalid", key, "Align Type with the progress block.")

    def dependencies(self):
        effective = {}
        for key, row in self.rows.items():
            cell = row["Depends On"]
            edges = [] if cell in {"", "-", "—"} else id_list(cell)
            if edges is None:
                self.issue("depends-on-malformed", key, "Supply distinct prerequisite IDs.")
                self.paths_valid = False
            self.deps[key] = set(edges or [])
            for missing in self.deps[key] - self.rows.keys():
                self.issue("id-unresolved", missing, "List the prerequisite in the plan.")
                self.paths_valid = False
            # Completion edges participate only in cycle detection.
            effective[key] = self.deps[key].union(self.children.get(key, ()))
        for component in cycles(effective):
            self.issue("graph-cycle", component, "Remove cyclic prerequisites.")
            self.paths_valid = False

    def ancestors(self, key):
        if key not in self.paths:
            self.paths[key] = reachable(self.deps, key)
        return self.paths[key]

    def ownership(self, ref, parties, owner, task_valid, partial=False):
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
        if owner is None or partial or (owner == "task" and task_valid is None):
            return
        if owner == "task":
            valid = task_valid
        elif missing:
            return
        elif owner == "—":
            if len(targets) > 1 or targets.intersection(self.children):
                self.issue("owner-missing", ref, "Name an integration owner.")
            return
        elif owner in targets and not self.paths_valid:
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

    def interfaces(self, allow_pending):
        body = self.required(INTERFACES)
        if body is None:
            return False
        content = [line for line in body if line]
        if content == ["None"]:
            return True
        rows = table(body, ["Interface", "Producer", "Consumers", "Contract", "Integration owner"])
        if rows is None:
            self.issue("table-malformed", INTERFACES, "Supply the five interface columns or None.")
            return False
        if len(content) != len(rows) + 2:
            self.issue("cell-invalid", f"{INTERFACES} body", "Supply only one interface table or None.")
            return False
        names = Counter(row["Interface"] for row in rows)
        invariants = section(self.state, "## Solution Design", "### Invariants")
        resolved = {f"INV-{i}" for i, _ in enumerate(items(invariants), 1)}
        questions = defaultdict(list)
        for line in section(self.state, "## Open Questions (batch)"):
            if match := re.fullmatch(r"- (Q[0-9]+):(.*)", line):
                questions[match[1]].append(match[2].strip())
        unique_questions = {key for key, texts in questions.items() if len(texts) == 1 and texts[0]}
        claims = defaultdict(set)
        for row in rows:
            name, producer, consumers, contract, owner = row.values()
            ref = "interface:" + name
            subject = f"{INTERFACES} {name or 'body'}"
            if names[name] > 1 or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name):
                self.issue("cell-invalid", subject, "Use a unique lowercase hyphenated interface name.")
            valid = False
            if contract in resolved:
                claims[contract].add(ref)
                valid = True
            elif re.fullmatch(r"INV-[0-9]+", contract):
                self.issue("interface-contract-unknown", ref, "Reference an existing invariant.")
            elif contract == "pending-design" or re.fullmatch(r"pending:Q[0-9]+", contract):
                if not allow_pending or contract == "pending-design":
                    self.issue("interface-contract-pending", ref, "Resolve the contract before execution.")
                elif contract.removeprefix("pending:") not in unique_questions:
                    self.issue("interface-question-unknown", ref, "Supply one matching batch question.")
                else:
                    valid = True
            else:
                self.issue("cell-invalid", subject, "Use an invariant or pending contract reference.")
                valid = None
            if owner not in {"task", "—"} and not re.fullmatch(ID, owner):
                self.issue("cell-invalid", subject, "Supply an integration owner.")
                self.ignore_tags.add(ref)
                owner = None
            readers = id_list(consumers)
            writer = re.fullmatch(ID, producer)
            if not writer or not readers or producer in readers:
                self.issue("interface-party-invalid", ref, "Supply one producer and distinct other consumers.")
                self.ignore_tags.add(ref)
                parties = ([producer] if writer else []) + (readers or [])
                self.ownership(ref, parties, owner if owner != "—" else None, valid, partial=True)
                continue
            self.ownership(ref, [producer, *readers], owner, valid)
            if self.paths_valid and producer in self.rows:
                for reader in readers:
                    if reader in self.rows and producer not in self.ancestors(reader):
                        self.issue("interface-order-missing", f"{ref} {reader}",
                                   "Add a dependency path to the producer.")
        for refs in claims.values():
            if len(refs) > 1:
                for ref in refs:
                    self.issue("interface-contract-shared", ref, "Reserve one invariant per interface.")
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
        named = set().union(*self.expected.values())
        for key, doc in self.docs.items():
            if key in self.fixes and key not in named:
                continue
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

    def repository(self, key, context, declared):
        routes = [match[1].strip("` ") for line in context
                  if (match := re.match(r"^\s*-?\s*working_dir:\s*(.*)$", line))]
        if not routes and declared is None:
            return self.root
        if len(routes) != 1 or not routes[0]:
            return None
        try:
            repo = (self.directories[key][0] / routes[0]).resolve(strict=True)
            if declared is not None:
                name = self.rows[key].get("Repo")
                if self.root is None or declared[name] != 1 or repo != (self.root / name).resolve(strict=True):
                    return None
            return repo if repo.is_dir() else None
        except (OSError, ValueError, RuntimeError):
            return None

    def files(self):
        declared = None
        if "## Repositories" in self.state:
            declaration = re.compile(r"- repo: ([A-Za-z0-9][A-Za-z0-9._-]*) \| base_branch: \S+")
            declared = Counter(match[1] for line in section(self.state, "## Repositories")
                               if (match := declaration.fullmatch(line)))
        claims = defaultdict(set)
        for key, doc in self.docs.items():
            if key in self.children or "-fix-" in key:
                continue
            context = section(doc, "## Context")
            origins = [line for line in context if re.match(r"^\s*-?\s*Integration fix for\b", line)]
            if origins:
                parents = self.parents[key]
                if (len(parents) == 1 and parents[0] in self.rows
                        and origins == [f"- Integration fix for: {parents[0]}"]):
                    self.fixes.add(key)
                    continue
                self.issue("fix-origin-invalid", key, "Declare the recorded parent exactly once.")
            if not resources_valid(context):
                self.issue("resources-line-invalid", key, "Declare exclusive resources exactly once.")
            repo = self.repository(key, context, declared)
            if repo is None:
                self.issue("repository-unresolved", key, "Resolve one matching working directory.")
            elif self.paths_valid:
                for path in targets(doc, repo):
                    claims[repo, path].add(key)
        for (_, path), keys in claims.items():
            for left, right in combinations(sorted(keys), 2):
                if left not in self.ancestors(right) and right not in self.ancestors(left):
                    self.issue("shared-file-unordered", f"{path} {left} {right}",
                               "Order these leaves through explicit dependencies.")

    def decisions(self):
        body = self.required(DECISIONS)
        if body is None:
            return
        first = next((line for line in body if line), None)
        if first != "economics: structural-only" or sum(line.startswith("economics:") for line in body) != 1:
            self.issue("economics-line-invalid", DECISIONS, "Declare structural economics once at the start.")
        alternatives = self.required(BOUNDARIES, body)
        if alternatives is None:
            return
        content = [line for line in alternatives if line]
        if len(content) == 1 and re.fullmatch(r"None — .+", content[0]):
            return
        if not content or not all(line.startswith("|") for line in content):
            self.issue("boundary-row-invalid", BOUNDARIES, "Supply one table or None with a reason.")
            return
        rows = table(content, ["Alternative", "Kind", "Candidates", "Outcome", "Codes", "Evidence"])
        if rows is None:
            self.issue("table-malformed", BOUNDARIES, "Supply the six boundary columns.")
        elif not rows:
            self.issue("boundary-row-invalid", BOUNDARIES, "List alternatives or explain their absence.")
        else:
            self.boundaries(rows)

    def boundaries(self, rows):
        counts = Counter(row["Alternative"] for row in rows)
        for row in rows:
            key, kind, candidates, outcome, codes, evidence = row.values()
            unique = counts[key] == 1 and re.fullmatch(r"B-[0-9]+", key)
            allowed = BOUNDARY_CODES.get((kind, outcome))
            if not unique or not allowed or not candidates or not evidence:
                self.issue("cell-invalid", f"{BOUNDARIES} {key or 'body'}",
                           "Check the alternative ID, kind, candidates, outcome and evidence.")
            if not unique or not allowed:
                continue
            supplied = {code.strip() for code in codes.split(",")}
            if not supplied <= allowed or ((kind, outcome) == ("merge", "chosen") and supplied != allowed):
                self.issue("boundary-row-invalid", key, "Supply the required structural codes for this outcome.")

    def verify(self, allow_pending=False):
        criteria = self.criteria()
        if self.rows is not None:
            self.dependencies()
        coverage = self.coverage(criteria)
        interfaces = self.interfaces(allow_pending)
        self.decisions()
        counts = None
        if self.rows is not None:
            self.descriptions()
            self.files()
            self.tags(coverage, interfaces)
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
