"""Read-only branch model selection and dependency ordering for sequential tasks."""
from __future__ import annotations

from dataclasses import dataclass
from graphlib import CycleError, TopologicalSorter
import heapq
import re

from decomposition_engine import ID, InputError, id_list, markdown, progress, section, table


@dataclass(frozen=True)
class Stack:
    model: str
    order: tuple[str, ...]
    owners: dict[str, str]
    members: dict[str, tuple[str, ...]]
    diagnostic: str = ''


def branch_model(state: str) -> str | None:
    """Return the stored model or legacy default, leaving fresh tasks unselected."""
    lines = markdown(state)
    values = [line.partition(':')[2].strip() for line in lines if line.startswith('branch_model:')]
    if values:
        if len(values) != 1 or values[0] not in ('per-composite', 'per-leaf'):
            raise ValueError(f'Invalid branch_model: {values}')
        return values[0]
    if any(line.startswith('  branch:') for _, _, block in progress(lines) for line in block):
        return 'per-leaf'
    return None


def _order(graph: dict[str, set[str]], rank: dict[str, int],
           started: frozenset[str] = frozenset()) -> tuple[str, ...]:
    """Choose the highest priority ready node again after each completion."""
    sorter = TopologicalSorter({key: sorted(edges) for key, edges in graph.items()})
    sorter.prepare()
    ready = []
    ordered = []
    prefix_size = len(started.intersection(graph))
    while sorter.is_active():
        for key in sorter.get_ready():
            heapq.heappush(ready, (key not in started, rank[key], key))
        key = heapq.heappop(ready)[2]
        if key in started and ready and ready[0][0] is False:
            raise ValueError(f'Ambiguous started order: {key}, {ready[0][2]}')
        if key not in started and len(ordered) < prefix_size:
            raise ValueError(f'Unstarted prerequisite would move a started position: {key}')
        ordered.append(key)
        sorter.done(key)
    return tuple(ordered)


def _membership(rows: dict[str, dict], lines: list[str]) -> tuple[dict, dict, dict]:
    children, parents, branches = {}, {}, {}
    seen = set()
    for key, composite, block in progress(lines):
        if key in seen:
            raise ValueError(f'Duplicate progress block {key}')
        seen.add(key)
        fields = [line.split(':', 1)[1].strip() for line in block if line.startswith('  children:')]
        refs = [line.split(':', 1)[1].strip() for line in block if line.startswith('  branch:')]
        if len(refs) > 1 or refs == ['']:
            raise ValueError(f'Invalid branch: {key}')
        if refs:
            branches[key] = refs[0]
        if composite:
            ids = id_list(fields[0]) if len(fields) == 1 else None
            if not ids:
                raise ValueError(f'Invalid children: {key} {fields}')
            children[key] = ids
        elif fields:
            raise ValueError(f'Unexpected children: {key}')
    for parent, ids in children.items():
        for key in ids:
            if key in parents or key in children or key not in rows or key not in seen:
                raise ValueError(f'Invalid membership: {parent} child {key}')
            parents[key] = parent
    if seen != rows.keys():
        raise ValueError(f'Plan and progress differ: {sorted(seen ^ rows.keys())}')
    for key, row in rows.items():
        kind = 'composite' if key in children else 'leaf'
        if row.get('Type', kind) != kind:
            raise ValueError(f'Inconsistent Type: {key}')
        # A child-shaped row cannot silently become a permanent branch.
        if re.fullmatch(r'T-\d+[a-z]', key) and key[:-1] in children and key not in parents:
            raise ValueError(f'Missing membership: {key[:-1]} child {key}')
    return children, parents, branches


def _recorded_order(graph: dict[str, set[str]], links: dict[str, set[str]],
                    rank: dict[str, int], started: frozenset[str]) -> tuple[str, ...]:
    """Constrain prior positions separately from plan edges so conflicts cannot trigger fallback."""
    constrained = {key: deps | links.get(key, set()) for key, deps in graph.items()}
    try:
        return _order(constrained, rank, started)
    except CycleError as error:
        raise ValueError(f'Incompatible started order: {error.args[1]}') from error


def _fields(records: list[str]) -> dict[str, dict[str, str]]:
    result = {}
    for key, _, block in progress(records):
        fields = {}
        for line in block:
            name, separator, value = line[2:].partition(':')
            if separator and name in {'base_branch', 'base_commit', 'commits', 'merge_commit',
                                      'merge_base', 'restack_delivery'}:
                if name in fields:
                    raise ValueError(f'Duplicate {key} {name}')
                fields[name] = value.strip()
        result[key] = fields
    return result


def _revisions(value: str) -> list[str]:
    """Read the revision of each entry; a summary after it can hold commas."""
    revisions, titled = [], False
    for piece in filter(None, map(str.strip, value.split(','))):
        revision, _, summary = piece.partition(' ')
        # After a summary, only a full revision or a typed abbreviation starts an entry.
        if (not titled or re.fullmatch(r'[0-9a-f]{40}|[0-9a-f]{64}', revision)
                or re.match(r'[0-9a-f]{7,64} [a-z]+(?:\([^)]*\))?!?: ', piece)):
            revisions.append(revision)
            titled = bool(summary)
    return revisions


def _member_links(unit: str, keys: list[str], fields: dict[str, dict[str, str]],
                  composite: bool) -> dict[str, set[str]]:
    """Use parent merge positions or historical base links after replay."""
    links = {key: set() for key in keys}
    if len(keys) < 2:
        return links
    tips = {}
    pending = []
    for key in keys:
        if composite:
            tip = fields[key].get('merge_commit')
        else:
            tip = next(reversed(_revisions(fields[key].get('commits', ''))), None)
        if not tip or tip == 'none':
            pending.append(key)
        elif tip in tips:
            raise ValueError(f'Duplicate recorded tip for {unit}: {tip}')
        else:
            tips[tip] = key
    if composite:
        if len(pending) > 1:
            raise ValueError(f'Ambiguous pending children: {pending}')
        if pending:
            links[pending[0]].update(tips.values())
        ordered = [tips[sha] for sha in _revisions(fields[unit].get('commits', '')) if sha in tips]
        for previous, current in zip(ordered, ordered[1:]):
            links[current].add(previous)
    for key in keys:
        for name in ('base_commit', 'merge_base'):
            base = fields[key].get(name)
            if base in tips:
                links[key].add(tips[base])
    return links


def resolve_stack(plan: str, state: str, *, multi_repo: bool = False) -> Stack:
    """Validate plan and state together before any branch or journal mutation."""
    lines, records = markdown(plan), markdown(state)
    try:
        model = branch_model(state)
        multi_repo = multi_repo or '## Repositories' in records
        if multi_repo and model == 'per-composite':
            raise ValueError('Unsupported per-composite repository mode')
        data = table(section(lines, '## Subtasks'))
        strategy = ' '.join(section(lines, '## Execution Strategy'))
        fixes = section(records, '## Fix-Tasks')
        if not data or not {'ID', 'Depends On'} <= data[0].keys():
            raise ValueError('Malformed Subtasks table')
        rows = {row['ID']: row for row in data}
        if len(rows) != len(data) or any(not re.fullmatch(ID, key) for key in rows):
            raise ValueError('Invalid or duplicate plan ID')
        children, parents, branches = _membership(rows, records)
    except InputError as error:
        raise ValueError(str(error)) from error

    priority = [key for key in re.findall(rf'\b{ID}\b', strategy) if key in rows]
    rank = {key: i for i, key in enumerate(dict.fromkeys([*priority, *rows]))}
    dependencies = {}
    for key, row in rows.items():
        cell = row['Depends On']
        ids = [] if cell in ('', '-', '—') else id_list(cell)
        if ids is None or not set(ids) <= rows.keys():
            raise ValueError(f'Invalid Depends On for {key}: {cell}')
        dependencies[key] = set(ids)

    graph = {}
    for key in rows:
        if key in children:
            continue
        prerequisites = dependencies[key] | dependencies.get(parents.get(key), set())
        graph[key] = {leaf for dep in prerequisites for leaf in children.get(dep, [dep])}
    try:
        leaves = _order(graph, rank)
    except CycleError as error:
        raise ValueError(f'Dependency cycle: {error.args[1]}') from error

    def legacy(reason: str = '') -> Stack:
        return Stack('per-leaf', leaves, {key: key for key in leaves},
                     {key: (key,) for key in leaves}, reason)

    if model == 'per-leaf' or multi_repo:
        return legacy()
    for child, parent in parents.items():
        if child in branches and parent not in branches:
            raise ValueError(f'Child {child} has a branch without composite branch: {parent}')
    owners = {key: parents.get(key, key) for key in graph}
    # A task-level fix group retains its one permanent branch and PR.
    fields = _fields(records)
    created = {key for line in fixes if line.startswith('Created:')
               for key in re.findall(ID, line)}
    by_branch = {}
    for key in rows:
        if key in parents or key not in branches:
            continue
        branch = branches[key]
        previous = by_branch.setdefault(branch, key)
        if previous != key:
            if key in children or previous in children or (key not in created and '-fix-' not in key):
                raise ValueError(f'Duplicate permanent branch: {branch}')
            owners[key] = previous
    units = {owner: set() for owner in owners.values()}
    members = {owner: {} for owner in units}
    witnesses = {}
    for key, deps in graph.items():
        owner = owners[key]
        members[owner][key] = set()
        for dep in sorted(deps):
            source = owners[dep]
            if source == owner:
                members[owner][key].add(dep)
            else:
                units[owner].add(source)
                witnesses[owner, source] = f'{dep} -> {key}'
    started = frozenset(branches)
    try:
        _order(units, rank)
    except CycleError as error:
        if model is None:
            return legacy('unsupported-stack-order')
        cycle = error.args[1]
        edges = [witnesses[b, a] for a, b in zip(cycle, cycle[1:])]
        raise ValueError(f'unsupported-stack-order: {", ".join(edges)}') from error
    links = {}
    for unit in units.keys() & started:
        base = fields[unit].get('base_branch')
        if base in by_branch:
            links[unit] = {by_branch[base]}
    # The pending chain may now start at the integration branch. Preserve
    # the integrated prefix when the first replayed composite no longer names it.
    roots = (units.keys() & started) - links.keys()
    replayed = [unit for unit in roots if fields[unit].get('restack_delivery', 'none') != 'none']
    if len(replayed) == 1:
        head = replayed[0]
        suffix = {head}
        while following := {key for key, deps in links.items() if deps & suffix} - suffix:
            suffix.update(following)
        links[head] = (units.keys() & started) - suffix
    order = _recorded_order(units, links, rank, started)
    ordered_members = {}
    for unit in order:
        group = members[unit]
        recorded = [key for key in group if key in started]
        positions = _member_links(unit, recorded, fields, unit in children)
        ordered_members[unit] = _recorded_order(group, positions, rank, started)
    return Stack('per-composite', order, owners, ordered_members)
