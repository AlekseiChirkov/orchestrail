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
    fixes = {}
    for key in leaves:
        if '-fix-' in key and key not in parents and key in branches:
            owners[key] = fixes.setdefault(branches[key], key)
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
        order = _order(units, rank, started)
    except CycleError as error:
        if model is None:
            return legacy('unsupported-stack-order')
        cycle = error.args[1]
        edges = [witnesses[b, a] for a, b in zip(cycle, cycle[1:])]
        raise ValueError(f'unsupported-stack-order: {", ".join(edges)}') from error
    return Stack('per-composite', order, owners,
                 {unit: _order(members[unit], rank, started) for unit in order})
