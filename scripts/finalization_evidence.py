"""Read-only task, validation, Git and explicitly attributed PR evidence."""
from __future__ import annotations

import fnmatch
import hashlib
from http.client import HTTPException
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
from typing import Literal, overload
from urllib import request

from finalization_support import Refusal, dated, digest, field, manifest, normalized_state, now, pairs_unique, read_json, reject_constant, require, safe_path, section, text, visible_lines
from finalization_knowledge import index_observations, owns as owns_knowledge, validate_inventory
from finalization_attempts import receipt_is_newer

SHA = re.compile(r'^[0-9a-f]{40}(?:[0-9a-f]{24})?$')
BRANCH = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._/\-]*$')
CRITERION_ID = re.compile(r'^ac-[0-9]+(?=\s*(?:\\?\||$))')
FIX_ID = re.compile(r'(T-\d+[a-z]?)(?:-fix-[a-z0-9-]+)?')
PR_URL = re.compile(r'https://github\.com/([^/]+/[^/]+)/pull/([1-9][0-9]*)')
REVIEW_STOP_WORDS = frozenset(
    'and are for from has have its must not one only per the their then this through when with without'.split()
)
LEGACY_APPROVAL_REASON = re.compile(
    r'\s+[—–-]\s+(?:approve only\s+.+|'
    r'approved and resolved(?:\s+by\s+.+)?\.?)$', re.IGNORECASE
)


@overload
def process(arguments: list[str], cwd: Path, *, binary: Literal[False] = False) -> subprocess.CompletedProcess[str]: ...


@overload
def process(arguments: list[str], cwd: Path, *, binary: Literal[True]) -> subprocess.CompletedProcess[bytes]: ...


def process(arguments: list[str], cwd: Path, *, binary: bool = False) -> subprocess.CompletedProcess[str] | subprocess.CompletedProcess[bytes]:
    env = {key: value for key, value in os.environ.items() if not key.startswith('GIT_')}
    env.update({'GIT_OPTIONAL_LOCKS': '0', 'GIT_TERMINAL_PROMPT': '0', 'GIT_NO_REPLACE_OBJECTS': '1', 'GIT_NO_LAZY_FETCH': '1', 'LC_ALL': 'C'})
    # Fixture process isolation is explicit; production never inherits a GIT_* override.
    if os.environ.get('FINALIZATION_TEST_ROOT') and cwd.is_relative_to(Path(os.environ['FINALIZATION_TEST_ROOT'])):
        env.update({'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': '/dev/null'})
    try:
        return subprocess.run(arguments, cwd=cwd, text=not binary, capture_output=True, timeout=20,
                              env=env, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise Refusal('evidence-unavailable', f'{arguments[0]} read failed: {error}') from error


# One read of every setting that decides where origin transports go; Git prints names in lower case.
ORIGIN_CONFIG_READ = ('--null', '--get-regexp',
                      r'^(remote\.origin\.(url|pushurl|mirror|uploadpack|receivepack|vcs)|core\.sshcommand)$')
# Facts about full object IDs and branch-name syntax cannot change while this process runs, so each
# is read once. Refs, configuration, remotes and worktree state are never kept here.
IMMUTABLE_FACTS: dict[tuple[str, ...], str | bool] = {}


def git(repo: Path, *arguments: str, codes: tuple[int, ...] = (0,)) -> str:
    """This allowlist cannot perform Git mutations, including through aliases."""
    require(bool(arguments) and arguments[0] in {'rev-parse', 'show-ref', 'merge-base', 'status', 'worktree',
            'symbolic-ref', 'rev-list', 'config', 'ls-remote', 'remote', 'check-ref-format', 'ls-tree', 'ls-files'}, 'internal-read-policy', 'Git mutation rejected')
    if arguments[0] == 'worktree':
        require(arguments[1:] == ('list', '--porcelain'), 'internal-read-policy', 'Only worktree listing is permitted')
    if arguments[0] == 'config':
        require(arguments[1] in {'--get', '--get-all'} or arguments[1:] == ORIGIN_CONFIG_READ,
                'internal-read-policy', 'Only config reads are permitted')
    if arguments[0] == 'remote':
        require(len(arguments) == 1 or arguments[1:] in {('get-url', '--all', 'origin'), ('get-url', '--push', '--all', 'origin')},
                'internal-read-policy', 'Only remote listing and exact origin URL reads are permitted')
    result = process(['git', '--no-replace-objects', '-c', 'core.fsmonitor=false', '-c', 'core.hooksPath=/dev/null', *arguments], repo)
    require(result.returncode in codes, 'git-read-failed', f'{arguments[0]} failed: {result.stderr.strip()}')
    return result.stdout.strip()


def git_blob(repo: Path, object_id: str) -> bytes:
    """Read a full Git blob ID without text conversion or a caller-selected subcommand."""
    require(SHA.fullmatch(object_id), 'internal-read-policy', 'A full Git blob ID is required')
    result = process(['git', '--no-replace-objects', '-c', 'core.fsmonitor=false',
                      '-c', 'core.hooksPath=/dev/null', 'cat-file', 'blob', object_id], repo, binary=True)
    require(result.returncode == 0, 'git-read-failed', f'Cannot read Git blob {object_id}')
    return result.stdout


def commit(repo: Path, revision: str) -> str | None:
    known = ('commit', str(repo), revision)
    if known in IMMUTABLE_FACTS:
        return str(IMMUTABLE_FACTS[known])
    value = git(repo, 'rev-parse', '--verify', '--quiet', revision + '^{commit}', codes=(0, 1))
    if value and SHA.fullmatch(revision):
        IMMUTABLE_FACTS[known] = value
    return value or None


def ancestor(repo: Path, source: str, target: str) -> bool:
    known = ('ancestor', str(repo), source, target)
    if known in IMMUTABLE_FACTS:
        return bool(IMMUTABLE_FACTS[known])
    result = process(['git', '--no-replace-objects', '-c', 'core.fsmonitor=false', 'merge-base', '--is-ancestor', source, target], repo)
    require(result.returncode in (0, 1), 'git-read-failed', result.stderr.strip())
    if SHA.fullmatch(source) and SHA.fullmatch(target):
        IMMUTABLE_FACTS[known] = result.returncode == 0
    return result.returncode == 0


def repository_layout(repo: Path) -> list[str]:
    """Read the root, shallow state, common directory and Git directory of a repository at once."""
    reads = (('--show-toplevel',), ('--is-shallow-repository',),
             ('--path-format=absolute', '--git-common-dir'), ('--absolute-git-dir',))
    lines = git(repo, 'rev-parse', *(option for read in reads for option in read)).split('\n')
    # A path may hold a line break, which only separate reads can tell from the next value.
    return [line.strip() for line in lines] if len(lines) == len(reads) else [git(repo, 'rev-parse', *read) for read in reads]


def valid_branch(repo: Path, name: object) -> str:
    require(isinstance(name, str) and BRANCH.fullmatch(name) is not None and '..' not in name,
            'branch-invalid', f'Invalid branch: {name}')
    known = ('branch-name', name)
    if known not in IMMUTABLE_FACTS:
        git(repo, 'check-ref-format', 'refs/heads/' + name)
        IMMUTABLE_FACTS[known] = True
    return name


def blocks(value: str) -> list[dict]:
    result: list[dict] = []
    current: dict | None = None
    for line in section(value, '## Subtask Progress').splitlines():
        match = re.match(r'^(\[composite\] )?(T-\d+[a-z]?(?:-fix-[a-z0-9-]+)?) \|', line)
        if match:
            require(not any(item['id'] == match.group(2) for item in result), 'state-ambiguous', 'Duplicate progress block')
            current = {'id': match.group(2), 'composite': bool(match.group(1)), 'header': line, 'lines': []}
            result.append(current)
        elif current is not None:
            current['lines'].append(line)
    for item in result:
        item['body'] = '\n'.join(item.pop('lines'))
    return result


def plan_statuses(task: Path) -> dict[str, str]:
    require((task / 'plan.md').is_file(), 'validation-evidence-missing', 'Full flow requires plan.md')
    rows = [line for line in section(text(task / 'plan.md'), '## Subtasks').splitlines() if line.lstrip().startswith('|')]
    require(len(rows) >= 2, 'validation-evidence-missing', 'Missing plan table')
    cells = lambda line: [part.strip().strip('`') for part in line.strip().strip('|').split('|')]
    header = [item.lower() for item in cells(rows[0])]
    require('id' in header and 'status' in header, 'validation-evidence-missing', 'Plan table lacks status')
    result: dict[str, str] = {}
    for row in rows[2:]:
        values = cells(row)
        require(len(values) == len(header), 'validation-evidence-missing', 'Malformed plan row')
        identifier = values[header.index('id')].strip()
        require(identifier not in result, 'state-ambiguous', 'Duplicate plan leaf')
        result[identifier] = values[header.index('status')]
    return result


def normative(value: str) -> list[str]:
    return [re.sub(r'^(?:[-*]|\d+\.)\s+', '', line.strip()).strip('` ')
            for line in value.splitlines() if re.match(r'^\s*(?:[-*]|\d+\.)\s+', line)]


def norm(value: str) -> str:
    return re.sub(r'\s+', ' ', value.strip('` .')).casefold()


def contract_key(value: str, heading: str) -> str:
    label = norm(value)
    if heading == 'Acceptance Criteria':
        identifier = CRITERION_ID.match(label.replace('`', ''))
        if identifier:
            return identifier.group()
    return label


def review_terms(label: str) -> list[str]:
    return [word.removesuffix('s') if len(word) > 4 else word
            for word in re.findall(r'[^\W_]+(?:&[^\W_]+)*', label)
            if (len(word) >= 3 or word == 'ui') and word not in REVIEW_STOP_WORDS]


def same_review_subject(expected: str, reviewed: str) -> bool:
    """Identify a review subject by shared terms and a shared phrase."""
    left, right = review_terms(expected), review_terms(reviewed)
    return (len(set(left).intersection(right)) >= 3
            and not set(zip(left, left[1:])).isdisjoint(zip(right, right[1:])))


def contract_coverage(contract: str, check: str, heading: str, *, strict: bool = False) -> None:
    definition = section(contract, '### ' + heading)
    def key(value: str) -> str:
        return value.replace(r'\|', '|') if strict else contract_key(value, heading)

    if strict:
        entries = [re.fullmatch(r'- (\S.*)', line) for line in definition.splitlines() if line.strip()]
        require(entries and all(entries), 'validation-evidence-missing',
                f'{heading} must contain one plain bullet per requirement')
        expected = [key(entry.group(1).rstrip()) for entry in entries]
    else:
        expected = [key(item) for item in normative(definition)]
    actual = section(check, '### ' + heading)
    require(expected and actual, 'validation-evidence-missing', f'Missing normative or verified {heading}')
    require(len(set(expected)) == len(expected), 'state-ambiguous', f'Duplicate normative {heading} key')
    rows = []
    for line in actual.splitlines():
        if line.strip().startswith('|'):
            rows.append([cell.strip() for cell in re.split(r'(?<!\\)\|', line.strip().removeprefix('|').removesuffix('|'))])
    if strict:
        column = {'Invariants': 'Invariant', 'Acceptance Criteria': 'Criterion', 'Off-limits': 'Constraint'}[heading]
        require(len(rows) >= 2 and rows[0] == [column, 'Status'] and len(rows[1]) == 2
                and all(re.fullmatch(r':?-+:?', cell) for cell in rows[1]),
                'validation-evidence-missing', f'{heading} needs a {column} / Status check table')
    table: dict[str, tuple[str, str]] = {}
    for index, cells in enumerate(rows):
        if all(re.fullmatch(r':?-+:?', cell) for cell in cells):
            continue
        if (index == 0 and len(cells) in {2, 3} and not cells[1].startswith(('PASS', 'FAIL'))
                and len(rows) > 1 and len(rows[1]) == len(cells)
                and all(re.fullmatch(r':?-+:?', cell) for cell in rows[1])):
            continue
        require(len(cells) in ({2} if strict else {2, 3}), 'validation-evidence-missing', f'Malformed {heading} review row')
        label = key(cells[0])
        require(label and label not in table, 'state-ambiguous', f'Duplicate or empty {heading} review key: {label}')
        status = cells[1]
        evidence = cells[2] if len(cells) == 3 else re.sub(r'^PASS\s*[:—–-]?\s*', '', status)
        table[label] = (status, evidence)
    require(table, 'validation-evidence-missing', f'No verified {heading} table rows')
    require(not any(status.startswith('FAIL') for status, _ in table.values()),
            'contract-failed', f'Failed {heading} remain incomplete')
    if strict:
        missing, extra = set(expected) - table.keys(), table.keys() - set(expected)
        require(not missing and not extra, 'contract-coverage-incomplete',
                f'{heading} rows differ from the recorded requirements: missing {sorted(missing)}, unexpected {sorted(extra)}')
        for label, (status, evidence) in table.items():
            require(re.fullmatch(r'PASS(?:\s*:\s*\S.*)?', status) and evidence,
                    'contract-coverage-incomplete', f'{heading} needs PASS with evidence for {label}')
        return
    covered: set[str] = set()
    exact = set(expected).intersection(table)
    for key in expected:
        matches = [key] if key in exact else []
        if heading != 'Acceptance Criteria':
            matches.extend(label for label in table.keys() - exact if same_review_subject(key, label))
        require(len(matches) <= 1 and covered.isdisjoint(matches), 'state-ambiguous',
                f'Ambiguous {heading} review for {key}')
        require(matches, 'contract-coverage-incomplete', f'Unverified normative {heading}: {key}')
        label = matches[0]
        status, evidence = table[label]
        require(re.match(r'^PASS\b', status) and (key == label or evidence),
                'contract-coverage-incomplete', f'Unverified normative {heading}: {key}')
        covered.add(label)


def reviewed_fix_plan_ids(created: list[str], indexed: dict[str, dict], statuses: dict[str, str],
                          inactive: set[str] | None = None) -> dict[str, str]:
    """Resolve the fix directory, progress block and plan row without altering their IDs."""
    short_ids: set[str] = set()
    plan_ids: dict[str, str] = {}
    for identifier in created:
        match = FIX_ID.fullmatch(identifier)
        require(match, 'approved-fix-unresolved', f'Invalid approved fix ID: {identifier}')
        short = match.group(1)
        require(short not in short_ids, 'state-ambiguous', f'Duplicate created fix ID: {short}')
        short_ids.add(short)
        progress = [key for key in indexed if key.split('-fix-', 1)[0] == short]
        planned = [key for key in statuses if key.split('-fix-', 1)[0] == short]
        canonical = {identifier, *progress, *planned} - {short}
        require(len(progress) <= 1 and len(planned) <= 1 and len(canonical) <= 1,
                'state-ambiguous', f'Conflicting approved fix IDs for {short}')
        require(progress and planned, 'approved-fix-unresolved', f'Approved fix {identifier} is unresolved')
        item = indexed[progress[0]]
        fields = {part.strip() for part in item['header'].split('|')[2:]}
        require(not item['composite'] and ((inactive and progress[0] in inactive) or
                ('atomic-validation: complete' in fields and statuses[planned[0]] == 'reviewed')),
                'approved-fix-unresolved', f'Approved fix {identifier} is unresolved')
        plan_ids[progress[0]] = planned[0]
    return plan_ids


def withdrawal_allocation(state: str, body: str) -> tuple[str, str | None, str | None]:
    """Check recorded allocation shape without Git, network or execution inference."""
    repositories = recorded_repositories(state)
    names = {name for name, _ in repositories} if repositories else {'.'}
    repository = field(body, 'repo')
    if repository is None and not repositories:
        repository = '.'
    require(repository in names, 'repository-set-invalid',
            'Withdrawn fix routing must identify its recorded repository')
    branch, base_branch, base = (field(body, key) for key in ('branch', 'base_branch', 'base_commit'))
    if any(value is not None for value in (branch, base_branch, base)):
        require(all(isinstance(name, str) and BRANCH.fullmatch(name) and '..' not in name
                    and '\\' not in name and not name.endswith('.')
                    and all(part and not part.startswith('.') and not part.endswith('.lock')
                            for part in name.split('/'))
                    for name in (branch, base_branch))
                and base is not None and SHA.fullmatch(base), 'withdrawal-unresolved',
                'Allocation needs valid branch/base_branch names and a full base_commit')
    require(field(body, 'commits') in {None, ''} and field(body, 'pr') in {None, '', 'none'},
            'withdrawal-unresolved', 'Withdrawn allocation contains commit or PR evidence')
    return repository, branch, base


def classified_issue_title(value: str, *, legacy: bool) -> str:
    title = value.strip().replace(r'\|', '|')
    return norm(title.strip('`* ')) if legacy else title


def require_fix_description(task: Path, identifier: str) -> None:
    # A composite fix sibling keeps its short id while its directory adds -fix-<slug>.
    directories = [task / identifier] if (task / identifier).is_dir() else sorted(
        path for path in task.glob(identifier + '-fix-*') if path.is_dir())
    require(len(directories) == 1, 'approved-fix-unresolved', f'Current fix {identifier} description is missing')
    path = safe_path(directories[0] / 'description.md', task)
    require(path.is_file(), 'approved-fix-unresolved', f'Current fix {identifier} description is missing')
    description = text(path)
    require(all(section(description, f'## {heading}') for heading in
                ('Goal', 'Context', 'Scope', 'Steps', 'Acceptance Criteria', 'Test Plan')),
            'approved-fix-unresolved', f'Current fix {identifier} description is incomplete')


def reviewed_leaf(item: dict) -> bool:
    fields = {part.strip() for part in item['header'].split('|')[2:]}
    return (not item['composite'] and {'atomic-execution: complete', 'atomic-validation: complete'} <= fields
            and ('atomic-tests: green' in fields
                 or ('atomic-tests: n-a' in fields and 'tdd: none' in item['body'])))


def inactive_fixes(state: str, task: Path, items: list[dict], *, require_reviewed: bool = True) -> set[str]:
    """Validate current withdrawal notes without changing retained inventory or lifecycle."""
    fixes = section(state, '## Fix-Tasks')
    created = [value.strip() for value in (field(fixes, 'Created') or '').split(',')]
    indexed = {item['id']: item for item in items}
    candidates = [item for item in items if item['id'] in created
                  and 'verification: withdrawn' in item['body']]
    classification = section(fixes, '### Fix Classification')
    current = current_verification_state(state)
    issue_headings = ['## Issue List', *(line for line in visible_lines(state)
                                        if re.fullmatch(r'## Integration Issues \([^\n]+\)', line))]
    if not candidates and not classification:
        if require_reviewed and current:
            empty = {'', 'none', '(none)', '—', '-'}
            has_fixes = any(norm(identifier) not in empty for identifier in created)
            approved = any(norm(section(section(state, heading), '### Approved')) not in empty
                           for heading in issue_headings)
            if has_fixes and not approved and issue_headings == ['## Issue List']:
                issues = section(state, '## Issue List')
                # Exact contract coverage also existed in deliveries with plain, reviewed fix IDs.
                legacy_inventory = (
                    all(norm(section(issues, f'### {label}')) in empty - {''}
                        for label in ('Approved', 'Deferred'))
                    and not has_review_markers(state)
                    and not any(line.lstrip().startswith(('blocked: verification check ',
                                                           'stale: verification review pending'))
                                for line in visible_lines(state))
                    and field(fixes, 'fixes-created') == 'complete'
                    and field(fixes, 'fixes-count') == str(len(created))
                    and all(re.fullmatch(r'T-\d+[a-z]?', identifier) for identifier in created)
                )
                if legacy_inventory:
                    mapped = reviewed_fix_plan_ids(created, indexed, plan_statuses(task))
                    if all(mapped.get(identifier) == identifier and reviewed_leaf(indexed[identifier])
                           for identifier in created):
                        return set()
            require(not (has_fixes or approved), 'approved-fix-unresolved',
                    'Current approvals and created fixes require their classification')
        return set()
    statuses = plan_statuses(task)
    require(field(fixes, 'fixes-created') == 'complete'
            and field(fixes, 'fixes-count') == str(len(created))
            and len(created) == len(set(created)), 'withdrawal-unresolved',
            'Withdrawal requires the complete preserved fix inventory')
    for heading in ('## Contract Check', '## Code Review'):
        require(not re.search(r'^(?:blocked:|stale:)', section(state, heading), re.M),
                'withdrawal-unresolved', 'A blocked or stale review cannot authorize withdrawal')
    authority = {heading: section(state, heading) for heading in issue_headings}
    authority['## Fix-Tasks → ### Fix Classification'] = classification
    require(authority['## Issue List'] and classification, 'withdrawal-unresolved',
            'Withdrawal requires current issue decisions and historical classification')
    expected = 'sha256:' + digest((json.dumps(authority, ensure_ascii=False, sort_keys=True,
                                             separators=(',', ':')) + '\n').encode('utf-8'))
    decisions: dict[str, tuple[set[str], set[str]]] = {}
    decision_titles: dict[str, dict[str, str]] = {}
    legacy_titles: dict[tuple[str, str], str] = {}

    for heading, body in authority.items():
        if heading == '## Fix-Tasks → ### Fix Classification':
            continue
        require(not re.search(r'^(?:blocked:|stale:)', body, re.M), 'withdrawal-unresolved',
                'Withdrawal authority is blocked or stale')
        groups = []
        titles: dict[str, str] = {}
        for label in ('Approved', 'Deferred'):
            value = section(body, '### ' + label)
            require(value, 'withdrawal-unresolved', 'Withdrawal requires explicit issue decisions')
            numbers = re.findall(r'^\s*(\d+)\.', value, re.M)
            require(len(numbers) == len(set(numbers)) and
                    (numbers or norm(value) in {'none', '(none)', '—', '-'}),
                    'withdrawal-unresolved', 'Ambiguous withdrawal decisions')
            for number, title, reason in re.findall(
                    r'^[ \t]*(\d+)\.[ \t]+([^\n]+)(\n[ \t]+(?:Decision|Reason):[^\n]*)?', value, re.M):
                identity = classified_issue_title(title, legacy=not current)
                require(identity, 'withdrawal-unresolved', 'Issue decision has an empty title')
                titles[number] = identity
                if label == 'Approved' and not current and not reason:
                    suffix = LEGACY_APPROVAL_REASON.search(title)
                    if suffix:
                        legacy_titles[heading, number] = classified_issue_title(title[:suffix.start()], legacy=True)
            require(set(numbers) <= set(titles) and all(titles[number] for number in numbers),
                    'withdrawal-unresolved', 'Issue decisions lack stable classified identities')
            groups.append(set(numbers))
        require(groups[0].isdisjoint(groups[1]), 'withdrawal-unresolved', 'Contradictory issue decisions')
        decisions[heading] = (groups[0], groups[1])
        decision_titles[heading] = titles
    assignments: dict[str, set[str]] = {}
    classified_titles: dict[str, dict[str, str]] = {}
    rows = [line for line in classification.splitlines() if line.lstrip().startswith('|')]
    def cells(line: str) -> list[str]:
        parts = [cell.strip() for cell in re.split(r'(?<!\\)\|', line.strip().strip('|'))]
        return [cell[1:-1] if cell.startswith('`') and cell.endswith('`') else cell for cell in parts]
    require(len(rows) >= 3, 'withdrawal-unresolved', 'Missing historical classification rows')
    headings = cells(rows[0])
    require('Issue' in headings and 'Branch' in headings, 'withdrawal-unresolved', 'Missing classification identity')
    for row in rows[2:]:
        values = cells(row)
        require(len(values) == len(headings), 'withdrawal-unresolved', 'Malformed classification row')
        issue = re.match(r'^#(\d+)\b', values[headings.index('Issue')])
        identifier = values[headings.index('Branch')]
        require(issue and FIX_ID.fullmatch(identifier), 'withdrawal-unresolved', 'Unresolved classification identity')
        number = issue.group(1)
        title = classified_issue_title(values[headings.index('Issue')][issue.end():], legacy=not current)
        prior = classified_titles.setdefault(identifier, {}).get(number)
        require(title and (prior is None or prior == title), 'withdrawal-unresolved',
                'Historical classification has ambiguous issue identity')
        classified_titles[identifier][number] = title
        assignments.setdefault(identifier, set()).add(number)
    inactive: set[str] = set()
    for item in candidates:
        identifier, body = item['id'], item['body']
        require(not item['composite'] and identifier in assignments, 'withdrawal-unresolved',
                'Withdrawal must identify an assigned historical fix')
        fields = [part.strip() for part in item['header'].split('|')[2:]]
        require(all(fields.count(key + ': not-started') == 1 and
                    sum(part.startswith(key + ':') for part in fields) == 1
                    for key in ('atomic-tests', 'atomic-execution', 'atomic-validation'))
                and statuses.get(identifier) == 'not-started', 'withdrawal-unresolved',
                'Withdrawn fix lifecycle and plan must remain not-started')
        require(field(body, 'last_action') == 'not-started' and field(body, 'target_files') == ''
                and field(body, 'blocker') == 'none', 'withdrawal-unresolved',
                'Withdrawn fix has uncertain action, changed files or blocker')
        withdrawal_allocation(state, body)
        # Unknown fields or prose cannot be used to conceal execution evidence.
        notes: list[str] = []
        in_notes = False
        for line in body.splitlines():
            if not line.strip():
                continue
            match = re.match(r'^  (last_action|target_files|blocker|notes|repo|branch|base_branch|base_commit|commits|pr):\s*(.*)$', line)
            if match:
                in_notes = match.group(1) == 'notes'
                if in_notes:
                    notes.append(match.group(2))
            else:
                require(in_notes and line.startswith('    '), 'withdrawal-unresolved',
                        'Withdrawn fix contains unknown or execution evidence')
                notes.append(line.strip())
        entries = [entry.strip() for entry in re.split(r'[;\n]', '\n'.join(notes)) if entry.strip()]
        pattern = r'verification: withdrawn ' + re.escape(identifier) + r' sha256:[0-9a-f]{64}'
        require(entries and all(re.fullmatch(pattern, entry) for entry in entries)
                and entries[-1] == f'verification: withdrawn {identifier} {expected}',
                'withdrawal-unresolved', 'Latest withdrawal note is malformed, stale or contains execution evidence')
        inactive.add(identifier)
    # Membership locates relevant integration decisions; it does not change an issue's source.
    scopes = {identifier: {'## Issue List'} for identifier in assignments}
    memberships: set[str] = set()
    for item in items:
        if not item['composite']:
            continue
        heading = f"## Integration Issues ({item['id']})"
        for child in (field(item['body'], 'children') or '').split(','):
            identifier = child.strip()
            if identifier in assignments:
                require(identifier not in memberships, 'withdrawal-unresolved',
                        'Historical fix has ambiguous composite ownership')
                memberships.add(identifier)
                if heading in decisions:
                    scopes[identifier].add(heading)
    for heading in decisions:
        if heading != '## Issue List':
            composite_id = heading.removeprefix('## Integration Issues (').removesuffix(')')
            require(composite_id in indexed and indexed[composite_id]['composite'],
                    'withdrawal-unresolved', 'Integration decisions lack their composite ownership')

    for (heading, number), legacy in legacy_titles.items():
        full = decision_titles[heading][number]
        if not any(heading in scopes[identifier] and titles.get(number) == full
                   for identifier, titles in classified_titles.items()):
            decision_titles[heading][number] = legacy

    def matches(identifier: str, number: str, heading: str) -> bool:
        return (heading in scopes[identifier]
                and classified_titles[identifier][number] == decision_titles[heading].get(number))

    active_assignments = set(assignments) - inactive
    for identifier in inactive:
        # An authoritative replacement may remove old issues entirely. Matching current
        # approvals still prevent excluding an unchanged fully authorized assignment.
        still_approved = {number for number in assignments[identifier]
                          if any(number in approved and matches(identifier, number, heading)
                                 for heading, (approved, _) in decisions.items())}
        require(assignments[identifier] - still_approved, 'withdrawal-unresolved',
                'Current authority still approves the entire historical assignment')
    if not require_reviewed:
        return inactive
    approved_issues = {(heading, number) for heading, (approved, _) in decisions.items() for number in approved}
    matched: set[tuple[str, str]] = set()
    for identifier in sorted(active_assignments):
        assigned = {(heading, number) for heading, number in approved_issues
                    if number in assignments[identifier] and matches(identifier, number, heading)}
        require(len(assigned) == len(assignments[identifier])
                and {number for _, number in assigned} == assignments[identifier]
                and len({heading for heading, _ in assigned}) == 1 and matched.isdisjoint(assigned),
                'approved-fix-unresolved', f'Current approval does not uniquely cover all of {identifier}')
        require(identifier in created and identifier in indexed,
                'approved-fix-unresolved', f'Current fix {identifier} lacks its preserved assignment')
        require(reviewed_leaf(indexed[identifier]) and statuses.get(identifier) == 'reviewed',
                'approved-fix-unresolved', 'Current approval requires an active independently reviewed fix')
        require_fix_description(task, identifier)
        matched.update(assigned)
    require(matched == approved_issues, 'approved-fix-unresolved',
            'Current approval requires exactly one active assignment')
    return inactive


def composite_members(item: dict, indexed: dict[str, dict], inactive: set[str]) -> list[str]:
    children = [child.strip() for child in (field(item['body'], 'children') or '').split(',')]
    require(set(children) <= indexed.keys() and len(children) == len(set(children)),
            'composite-incomplete', 'Composite children are missing or ambiguous')
    active = sorted(set(children) - inactive)
    require(active, 'composite-incomplete', f'Composite {item["id"]} has no active children')
    return active


def composite_root(task: Path) -> Path:
    require(len(task.parents) > 3 and task.parents[2].name == '.ai', 'composite-incomplete',
            'Composite task root is unavailable')
    return task.parents[3]


def composite_leaves(item: dict, indexed: dict[str, dict], inactive: set[str],
                     parents: frozenset[str] = frozenset()) -> list[dict]:
    identifier = item['id']
    require(identifier not in parents, 'composite-incomplete', 'Composite membership contains a cycle')
    if not item['composite']:
        return [item]
    return [leaf for child in composite_members(item, indexed, inactive)
            for leaf in composite_leaves(indexed[child], indexed, inactive, parents | {identifier})]


def composite_checkout(repo: Path, branch: str | None, item: dict, integration: str | None,
                       journal: dict | None) -> tuple[Path, str | None]:
    require(git(repo, 'rev-parse', '--show-toplevel') == str(repo),
            'repository-set-invalid', f'Composite repository is unavailable at {repo}')
    if branch is None:
        return repo, None
    ref = 'refs/heads/' + valid_branch(repo, branch)
    tip = commit(repo, ref)
    if tip is None:
        revisions = delivery_commits(field(item['body'], 'commits'), branch)
        tip = revisions[-1]
        target = commit(repo, 'refs/heads/' + valid_branch(repo, integration)) if integration else None
        prior = [candidate for repository in (journal or {}).get('repositories', [])
                 if repository['path'] == str(repo) and repository['integration']['branch'] == integration
                 for candidate in repository['candidates']
                 if candidate['branch'] == branch and candidate.get('integration_method') in {'ancestry', 'pr'}
                 and tip in candidate['original_commits']]
        require(commit(repo, tip) == tip and ((target and ancestor(repo, tip, target)) or len(prior) == 1),
                'composite-incomplete', f'Composite branch {branch} has no proven integrated reviewed tip')
        return repo, tip
    locations = worktree_locations(repo).get(branch, [])
    require(len(locations) <= 1, 'composite-incomplete', 'Composite branch checkout is ambiguous')
    if not locations:
        return repo, tip
    checkout = safe_path(Path(locations[0]))
    require(checkout.is_dir() and git(checkout, 'rev-parse', '--show-toplevel') == str(checkout)
            and git(checkout, 'symbolic-ref', 'HEAD') == ref and commit(checkout, 'HEAD') == tip
            and git(checkout, 'rev-parse', '--path-format=absolute', '--git-common-dir')
            == git(repo, 'rev-parse', '--path-format=absolute', '--git-common-dir'),
            'composite-incomplete', 'Composite branch checkout no longer owns the combined source')
    return checkout, None


def composite_child_paths(task: Path, leaf: dict, repo: Path, checkout: Path) -> set[str]:
    identifier = leaf['id']
    directories = [path for path in task.iterdir() if path.name == identifier
                   or ('-fix-' not in identifier and path.name.startswith(identifier + '-')
                       and not path.name.startswith(identifier + '-fix-'))]
    require(len(directories) <= 1, 'composite-incomplete', f'Composite child {identifier} description is ambiguous')
    work = repo
    if directories:
        description = safe_path(directories[0] / 'description.md', task)
        if description.is_file():
            work_dir = field(section(text(description), '## Context'), 'working_dir')
            if work_dir:
                work = (description.parent / work_dir).resolve()
    require(work.is_relative_to(repo) or work.is_relative_to(checkout),
            'repository-set-invalid', f'Composite child {identifier} work directory belongs to another repository')
    prefix = work.relative_to(checkout if work.is_relative_to(checkout) else repo)
    targets = field(leaf['body'], 'target_files')
    require(targets is not None, 'composite-incomplete', f'Composite child {identifier} has no target file evidence')
    paths = set()
    for target in (part.strip().strip('`') for part in targets.split(',')):
        if not target:
            continue
        origin = Path(target)
        if origin.is_absolute():
            require(origin.is_relative_to(checkout) or origin.is_relative_to(repo),
                    'composite-incomplete', 'Composite target file escapes its work directory')
            path = origin.relative_to(checkout if origin.is_relative_to(checkout) else repo)
        else:
            path = prefix / origin
        require(path.parts and '..' not in path.parts, 'composite-incomplete',
                'Composite target file has an unsafe path')
        paths.add(path.as_posix())
    return paths


def native_composite_root(root: Path, state: str, items: list[dict]) -> bool:
    if (recorded_repositories(state) or field(state, 'base_branch', top=True) is not None
            or any(field(item['body'], key) is not None for item in items
                   for key in ('repo', 'branch', 'base_branch', 'base_commit', 'commits', 'pr'))):
        return False
    from scoped_verification_engine import native_filesystem

    try:
        return native_filesystem(root)
    except OSError as error:
        raise Refusal('composite-incomplete', 'Cannot establish native filesystem ownership') from error


def composite_subject(root: Path, task: Path, state: str, item: dict,
                      indexed: dict[str, dict], inactive: set[str], journal: dict | None = None, *,
                      pending_reviewed_child: str | None = None, native: bool = False,
                      revision: str | None = None) -> tuple[str, dict]:
    from scoped_verification_engine import Repository, VerificationError, canonical, native_selected_snapshot, selected_snapshot

    active = composite_members(item, indexed, inactive)
    leaves = composite_leaves(item, indexed, inactive)
    statuses = plan_statuses(task)
    if pending_reviewed_child is not None:
        require(pending_reviewed_child in active and not indexed[pending_reviewed_child]['composite']
                and statuses.get(pending_reviewed_child) == 'done', 'composite-incomplete',
                'Pending review must identify the assigned active leaf whose plan row is still done')
    require(all(reviewed_leaf(child) and statuses.get(child['id']) ==
                ('done' if child['id'] == pending_reviewed_child else 'reviewed') for child in leaves),
            'composite-incomplete', 'Every active composite child needs its current independent review')
    scope = leaves
    if field(state, 'branch_model', top=True) == 'per-composite':
        scope = [dict(block, permanent=True) for key, block in indexed.items()
                 if key not in inactive and field(block['body'], 'branch')]
    specs = ([{'name': '.', 'path': str(root), 'base_branch': None}] if native
             else repository_specs(root, state, scope, require_base=False))
    assigned: dict[str, list[dict]] = {}
    for leaf in leaves:
        repository = field(leaf['body'], 'repo') or ('.' if len(specs) == 1 and specs[0]['name'] == '.' else None)
        require(repository in {entry['name'] for entry in specs}, 'repository-set-invalid',
                f'Composite child {leaf["id"]} lacks its repository assignment')
        assigned.setdefault(repository, []).append(leaf)
    branch = field(item['body'], 'branch')
    combined_base = field(item['body'], 'base_commit')
    require(revision is None or (branch is None and not native), 'composite-incomplete',
            '--composite-revision is accepted only for a branchless composite')
    require(len(assigned) == 1 or (branch is None and combined_base is None), 'composite-incomplete',
            'A composite branch and base require one owning repository')
    repositories = []
    for entry in sorted(specs, key=lambda value: value['name']):
        name, repo = entry['name'], Path(entry['path'])
        if name not in assigned:
            continue
        checkout, tip = (repo, None) if native else composite_checkout(
            repo, branch, item, entry['base_branch'], journal)
        if revision is not None:
            require(commit(repo, revision) == revision, 'composite-incomplete',
                    f'--composite-revision {revision} is not a commit of repository {name}')
            tip = revision
        members = assigned[name]
        recorded = {combined_base} if combined_base is not None else {
            field(child['body'], 'base_commit') for child in members}
        bases = recorded - {None}
        require(all(SHA.fullmatch(base) and commit(repo, base) == base for base in bases),
                'composite-incomplete', 'Recorded composite base must be a full commit')
        oldest = [base for base in sorted(bases) if all(ancestor(repo, base, other) for other in bases)]
        require(not bases or len(oldest) == 1, 'composite-incomplete',
                'Composite base commits have no common recorded ancestor')
        base = oldest[0] if oldest else None
        selected = set().union(*(composite_child_paths(task, child, repo, checkout) for child in members))
        spec = field(state, 'spec_path', top=True)
        metadata = set()
        if spec and re.fullmatch(r'\.ai/specs/(?:completed/)?[^/]+\.md', spec):
            for path in (root / '.ai/specs' / Path(spec).name, root / '.ai/specs/completed' / Path(spec).name):
                if path.is_relative_to(repo):
                    metadata.add(path.relative_to(repo).as_posix())
        sibling = 'todo' if task.parent.name == 'completed' else 'completed'
        relocated_task = task.parent.parent / sibling / task.name
        relocated = relocated_task.relative_to(repo).as_posix() if relocated_task.is_relative_to(repo) else None
        try:
            if native:
                paths = native_selected_snapshot(checkout, task, selected, relocated_task=relocated)
            else:
                paths = selected_snapshot(Repository(checkout), task, base, selected, tip,
                                          metadata=frozenset(metadata), relocated_task=relocated)
        except (OSError, ValueError, RuntimeError, VerificationError) as error:
            raise Refusal('composite-incomplete', f'Composite selected inputs are unavailable: {error}') from error
        repositories.append({'base': base, 'name': name, 'paths': paths})
    snapshot = {'active_children': active, 'repositories': repositories}
    subject = 'sha256:' + digest(canonical(snapshot))
    binding = f'verification: integration {item["id"]} subject_digest={subject} active_children={",".join(active)}'
    return binding, snapshot


def has_review_markers(state: str) -> bool:
    return any(re.search(r'\bverification: (?:review|withdrawn|integration) ', line)
               for line in visible_lines(state))


def state_holds_review_marker(state: str) -> bool:
    """Whether any visible line holds a review or withdrawal marker; integration bindings are not markers."""
    return any(re.search(r'\bverification: (?:review|withdrawn) ', line) for line in visible_lines(state))


def current_verification_state(state: str, *, canonical: bool = False) -> bool:
    check = section(state, '## Contract Check').split('### ', 1)[0]
    return canonical or field(check, 'contract-format') == 'exact' or has_review_markers(state)


BINDING_PROVENANCE = re.compile(r' provenance=retroactive decision=[0-9a-f]{32}(?: revision=[0-9a-f]{40})?$')


def split_binding_provenance(note: str) -> tuple[str, str | None]:
    """Split a binding note into the computed binding and its optional retroactive provenance suffix."""
    match = BINDING_PROVENANCE.search(note)
    return (note[:match.start()], match.group(0)) if match else (note, None)


PROVENANCE_DECISION = re.compile(r'decision=([0-9a-f]{32})(?: revision=([0-9a-f]{40}))?$')


def retroactive_decision_used_elsewhere(root: Path, task: Path, decision: str, *, records: bool = False) -> bool:
    """Whether a journal (and, for record-backed checks, a record) of another task already holds the decision id."""
    from finalization_archive import all_journals

    if records and other_record_holds_decision(root, task, decision):
        return True

    try:
        journals = all_journals(root)
    except Refusal:
        return True
    for _, journal in journals:
        rows = journal.get('retroactive_bindings', [])
        if not isinstance(rows, list):
            return True
        if Path(str(journal.get('task_original', ''))).name != task.name and any(
                isinstance(row, dict) and row.get('decision') == decision for row in rows):
            return True
    return False


def other_record_holds_decision(root: Path, task: Path, decision: str) -> bool:
    """Whether the record of any other task holds the decision id; an unreadable record fails closed."""
    import finalization_record

    directory = Path(root) / finalization_record.RECORD_DIR
    try:
        names = sorted(directory.glob('*.json')) if directory.is_dir() else []
    except OSError:
        return True
    for path in names:
        if path.name.startswith('.') or path.stem == task.name:
            continue
        try:
            document = cached_record(path, path.stem)
        except Refusal:
            return True
        if any(isinstance(row, dict) and row.get('decision') == decision
               for row in document['retroactive_bindings']):
            return True
    return False


def revision_in_integration(root: Path, state: str, leaves: list[dict], snapshot: dict, revision: str) -> bool:
    """Whether the revision is a commit of the one owning repository, integrated and not older than the base."""
    if not SHA.fullmatch(revision) or len(snapshot['repositories']) != 1:
        return False
    entry = snapshot['repositories'][0]
    owners = [spec for spec in repository_specs(root, state, leaves, require_base=False)
              if spec['name'] == entry['name']]
    if len(owners) != 1 or entry['base'] is None or owners[0]['base_branch'] is None:
        return False
    repo = Path(owners[0]['path'])
    integration = commit(repo, 'refs/heads/' + valid_branch(repo, owners[0]['base_branch']))
    return (integration is not None and commit(repo, revision) == revision
            and ancestor(repo, revision, integration) and ancestor(repo, entry['base'], revision))


def retroactive_binding_authorized(root: Path, task: Path, state: str, item: dict, entries: list[str],
                                   binding: str, provenance: str, evidence: dict | None, *,
                                   snapshot: dict | None = None, leaves: list[dict] | None = None,
                                   persisted: bool = False, records: bool = False) -> bool:
    """Fail-closed authorization of a suffixed binding by one valid, unused owner decision.

    Persisted decisions come from a finalization journal, which recorded the observation time
    when it accepted them, so only that time check is skipped for them.
    """
    match = PROVENANCE_DECISION.search(provenance)
    if not match:
        return False
    revision = match.group(2)
    branchless = field(item['body'], 'branch') is None
    if branchless != (revision is not None):
        return False
    identifier = match.group(1)
    rows = (evidence or {}).get('attestations', [])
    if not isinstance(rows, list):
        return False
    named = [row for row in rows if isinstance(row, dict) and row.get('kind') == 'retroactive-binding'
             and row.get('id') == identifier]
    if len(named) != 1:
        return False
    row = named[0]
    computed = binding.split('subject_digest=', 1)[1].split(' ', 1)[0]
    composites = row.get('composites')
    own = [entry for entry in composites if isinstance(entry, dict) and entry.get('id') == item['id']] \
        if isinstance(composites, list) else []
    if not (row.get('project_root') == str(root) and row.get('task_name') == task.name
            and len(own) == 1 and own[0].get('subject_digest') == computed
            and own[0].get('revision') == revision
            and (persisted or dated(row.get('observed_at'))) and isinstance(row.get('provenance'), str)
            and row['provenance'].strip()):
        return False
    validation_notes = [entry for entry in entries if entry.startswith('integration validation')]
    if (not validation_notes or not validation_notes[-1].startswith('integration validation passed')
            or state_holds_review_marker(state)):
        return False
    if revision is not None:
        try:
            if snapshot is None or leaves is None or not revision_in_integration(root, state, leaves, snapshot, revision):
                return False
        except Refusal:
            return False
    return not retroactive_decision_used_elsewhere(root, task, identifier, records=records)


def persisted_decisions(root: Path, task: Path) -> dict:
    """Decision rows rebuilt from the journals of this task; any unreadable journal yields no decision."""
    from finalization_archive import all_journals

    try:
        journals = all_journals(root)
    except Refusal:
        return {'attestations': []}
    grouped: dict[str, dict] = {}
    for _, journal in journals:
        rows = journal.get('retroactive_bindings', [])
        if Path(str(journal.get('task_original', ''))).name != task.name or not isinstance(rows, list):
            continue
        for row in rows:
            if not isinstance(row, dict) or not isinstance(row.get('decision'), str):
                continue
            entry = grouped.setdefault(row['decision'], {
                'kind': 'retroactive-binding', 'id': row['decision'], 'project_root': row.get('project_root'),
                'task_name': row.get('task_name'), 'provenance': row.get('provenance'), 'composites': []})
            if (entry['project_root'], entry['task_name'], entry['provenance']) != (
                    row.get('project_root'), row.get('task_name'), row.get('provenance')):
                entry['id'] = None
            entry['composites'].append({'id': row.get('composite'), 'subject_digest': row.get('subject_digest'),
                                        'revision': row.get('revision')})
    return {'attestations': [entry for entry in grouped.values() if entry['id'] is not None]}


def accepted_binding_row(root: Path, task: Path, item: dict, binding: str, provenance: str,
                         evidence: dict | None) -> dict:
    """The persisted description of one authorized retroactive binding."""
    match = PROVENANCE_DECISION.search(provenance)
    identifier = match.group(1)
    decision = next(row for row in (evidence or {}).get('attestations', [])
                    if isinstance(row, dict) and row.get('kind') == 'retroactive-binding' and row.get('id') == identifier)
    return {'composite': item['id'], 'decision': identifier,
            'subject_digest': binding.split('subject_digest=', 1)[1].split(' ', 1)[0],
            'provenance': decision['provenance'], 'revision': match.group(2),
            'project_root': str(root), 'task_name': task.name}


def journal_rows(journal: dict | None, key: str) -> list[dict]:
    """The dictionary rows of one journal list; anything else yields no rows."""
    rows = journal.get(key) if isinstance(journal, dict) else None
    return [row for row in rows if isinstance(row, dict)] if isinstance(rows, list) else []


def persisted_retroactive_row(journal: dict | None, item: dict, binding: str, provenance: str) -> dict | None:
    """The journal row that authorized this retroactive binding at prepare time, when it still matches the notes."""
    match = PROVENANCE_DECISION.search(provenance)
    if (not match or 'subject_digest=' not in binding
            or (field(item['body'], 'branch') is None) != (match.group(2) is not None)):
        return None
    digest_value = binding.split('subject_digest=', 1)[1].split(' ', 1)[0]
    rows = [row for row in journal_rows(journal, 'retroactive_bindings')
            if row.get('composite') == item['id'] and row.get('decision') == match.group(1)
            and row.get('subject_digest') == digest_value and row.get('revision') == match.group(2)
            and isinstance(row.get('provenance'), str) and row['provenance'].strip()]
    return rows[0] if len(rows) == 1 else None


def note_entries(item: dict) -> list[str]:
    """The trimmed note entries of one progress block, in the order they were written."""
    notes = re.findall(r'^  notes:([^\n]*)((?:\n {4}[^\n]*)*)', item['body'], re.M)
    return [entry.strip() for header, body in notes for entry in re.split(r'[;\n]', header + body)]


RECORD_READS: dict[tuple[str, int, int, int, int], dict] = {}
RECORD_REFUSAL = 'composite-incomplete'


def cached_record(path: Path, task_name: str) -> dict:
    """One record, read once per file state.

    The file state is its identity and change time as well as its size and modification time, so a
    rewrite that restores the size and the modification time is still read again.
    """
    import finalization_record

    try:
        status = path.stat()
    except OSError as error:
        raise Refusal(RECORD_REFUSAL, f'record is unreadable: {path}: {error}') from error
    key = (str(path), status.st_ino, status.st_ctime_ns, status.st_mtime_ns, status.st_size)
    if key not in RECORD_READS:
        try:
            RECORD_READS[key] = finalization_record.read_record(path, task_name)[0]
        except Refusal as error:
            raise Refusal(RECORD_REFUSAL, error.reason) from error
    return RECORD_READS[key]


def completed_record(root: Path, task: Path) -> dict | None:
    """The record of a completed task, read once per file state; None when no record exists."""
    import finalization_record

    path = finalization_record.record_path(root, task.name)
    if not (path.exists() or path.is_symlink()):
        return None
    return cached_record(path, task.name)


def with_cause(reason: str, cause: str | None) -> str:
    """The reason with its probed cause appended when one was found."""
    return reason if cause is None else f'{reason}: {cause}'


def journal_record_conflict(root: Path, task: Path, document: dict) -> None:
    """Refuse when a local journal of the task holds retroactive rows that differ from the record's rows."""
    import finalization_record
    from finalization_archive import all_journals

    try:
        journals = all_journals(root)
    except Refusal:
        return

    def rows(values: list) -> set[str]:
        return {json.dumps({key: value for key, value in row.items() if key != 'project_root'}, sort_keys=True)
                for row in values if isinstance(row, dict)}

    for path, journal in journals:
        if Path(str(journal.get('task_original', ''))).name != task.name:
            continue
        held = journal.get('retroactive_bindings')
        if not isinstance(held, list) or not held:
            continue
        if rows(held) != rows(document['retroactive_bindings']):
            raise Refusal(RECORD_REFUSAL, 'Retroactive rows of the journal ' + str(path)
                          + ' differ from the record ' + str(finalization_record.record_path(root, task.name)))


def retroactive_cause(root: Path, task: Path, state: str, leaves: list[dict], revision: str | None,
                      decision: str | None) -> str | None:
    """The named cause of a refused record-backed retroactive row, probed apart from the unchanged predicate."""
    if revision is not None and SHA.fullmatch(revision):
        try:
            owners = {(spec['path'], spec['base_branch'])
                      for spec in repository_specs(root, state, leaves, require_base=False)}
            if len(owners) == 1:
                path, base = next(iter(owners))
                repo = Path(path)
                if commit(repo, revision) != revision:
                    return f'commit {revision} is not in the checkout'
                if base is None or commit(repo, 'refs/heads/' + valid_branch(repo, base)) is None:
                    return f'base branch {base} is missing from the checkout'
        except Refusal:
            pass
    if decision is not None and retroactive_decision_used_elsewhere(root, task, decision, records=True):
        return f'decision {decision} is already used by another task'
    return None


def record_composite_journal(items: list[dict], document: dict) -> dict:
    """A journal holding only the record's unsuffixed composite rows.

    A composite whose latest note names a retroactive decision is checked through that
    decision only: its composite row is left out and a missing decision row is refused.
    A composite without a decision never falls back to the current tree.
    """
    rows = [row for row in document['composite_bindings'] if isinstance(row, dict)]
    retroactive = [row for row in document['retroactive_bindings'] if isinstance(row, dict)]
    kept: list[dict] = []
    for item in items:
        if not item['composite']:
            continue
        bindings = [entry for entry in note_entries(item) if entry.startswith('verification: integration ')]
        if not bindings:
            continue
        _, provenance = split_binding_provenance(bindings[-1])
        own = [row for row in rows if row.get('composite') == item['id']]
        if provenance is not None:
            require(any(row.get('composite') == item['id'] for row in retroactive), 'composite-incomplete',
                    f'Composite {item["id"]} retroactive binding is not authorized')
            continue
        require(own and not any(row.get('retroactive') for row in own), 'composite-incomplete',
                f'Composite {item["id"]} has no unsuffixed binding in its record')
        kept.extend(own)
    return {'composite_bindings': kept}


def unused_record_rows(state: str, document: dict) -> list[str]:
    """Rows of a record that no composite's latest integration note uses; they are never accepted silently."""
    unsuffixed: set[str] = set()
    suffixed: set[str] = set()
    for item in blocks(state):
        if not item['composite']:
            continue
        bindings = [entry for entry in note_entries(item) if entry.startswith('verification: integration ')]
        if bindings:
            (unsuffixed if split_binding_provenance(bindings[-1])[1] is None else suffixed).add(item['id'])
    unused = [f'composite row {row.get("composite")}' for row in document['composite_bindings']
              if row.get('composite') not in unsuffixed | suffixed]
    unused += [f'retroactive row {row.get("composite")}' for row in document['retroactive_bindings']
               if row.get('composite') not in suffixed]
    return unused


def record_decisions(root: Path, document: dict) -> dict:
    """Decision rows of a record, in the shape that persisted_decisions returns."""
    grouped: dict[str, dict] = {}
    for row in document['retroactive_bindings']:
        if not isinstance(row, dict) or not isinstance(row.get('decision'), str):
            continue
        entry = grouped.setdefault(row['decision'], {
            'kind': 'retroactive-binding', 'id': row['decision'], 'project_root': str(root),
            'task_name': row.get('task_name'), 'provenance': row.get('provenance'), 'composites': []})
        if (entry['task_name'], entry['provenance']) != (row.get('task_name'), row.get('provenance')):
            entry['id'] = None
        entry['composites'].append({'id': row.get('composite'), 'subject_digest': row.get('subject_digest'),
                                    'revision': row.get('revision')})
    return {'attestations': [entry for entry in grouped.values() if entry['id'] is not None]}


def check_composite_bindings(root: Path, task: Path, state: str,
                             items: list[dict], inactive: set[str], journal: dict | None = None, *,
                             native: bool = False, evidence: dict | None = None,
                             persisted: bool = False, verified: list[dict] | None = None,
                             record_backed: bool = False) -> list[dict]:
    """Verify every composite binding; return the rows of the authorized retroactive ones.

    A binding that the journal recorded as verified at prepare is not re-derived from the
    current tree, which finalization itself changes; the notes must still carry that exact
    binding. Bindings verified here are appended to ``verified`` for the journal to persist.
    """
    indexed = {item['id']: item for item in items}
    accepted: list[dict] = []
    for item in items:
        if not item['composite']:
            continue
        fields = {part.strip() for part in item['header'].split('|')[2:]}
        require({'integration-validation: complete', 'rollup: done'} <= fields,
                'composite-incomplete', f'Composite {item["id"]} integration has not passed')
        require(field(item['body'], 'blocker') == 'none', 'composite-incomplete',
                f'Composite {item["id"]} has an unresolved integration blocker')
        entries = note_entries(item)
        review_prefix = f'verification: review {item["id"]} integration '
        latest_review = next((entry for entry in reversed(entries) if entry.startswith(review_prefix)), None)
        require(latest_review != review_prefix + 'none — blocked', 'composite-incomplete',
                f'Composite {item["id"]} latest integration review is blocked')
        bindings = [entry for entry in entries if entry.startswith('verification: integration ')]
        require(bindings, 'composite-incomplete', f'Composite {item["id"]} lacks current integration evidence')
        unauthorized = f'Composite {item["id"]} retroactive binding is not authorized'
        computed, provenance = split_binding_provenance(bindings[-1])
        require(provenance is None or not native, 'composite-incomplete', unauthorized)
        stored = [row for row in journal_rows(journal, 'composite_bindings') if row.get('composite') == item['id']]
        require(len(stored) <= 1, 'composite-incomplete', f'Composite {item["id"]} has ambiguous persisted bindings')
        if (field(state, 'branch_model', top=True) == 'per-composite'
                and field(item['body'], 'restack_delivery') not in (None, 'none')):
            if stored and journal:
                computed = stored[0].get('binding')
            else:
                receipt = (evidence or {}).get('replay_verification')
                reviews = replay_generation(task, state, receipt, publish=False)
                branch = field(item['body'], 'branch')
                require(branch in reviews, REPLAY, 'Missing replay review')
                computed = reviews[branch]['integration_binding']
            provenance = None
        if stored:
            require(stored[0].get('binding') == computed, 'composite-incomplete',
                    f'Composite {item["id"]} persisted binding differs from its recorded integration evidence')
        recorded = None if provenance is None else persisted_retroactive_row(journal, item, computed, provenance)
        if provenance is None and stored:
            require(not stored[0].get('retroactive') and not any(
                        row.get('composite') == item['id'] for row in journal_rows(journal, 'retroactive_bindings')),
                    'composite-incomplete', unauthorized)
            if verified is not None:
                verified.append(dict(stored[0]))
            continue
        if provenance is not None and recorded is not None:
            validation_notes = [entry for entry in entries if entry.startswith('integration validation')]
            require(validation_notes and validation_notes[-1].startswith('integration validation passed')
                    and not state_holds_review_marker(state), 'composite-incomplete', unauthorized)
            if verified is not None:
                verified.append({'composite': item['id'], 'binding': computed, 'retroactive': True})
            accepted.append(dict(recorded))
            continue
        require(provenance is None or not stored, 'composite-incomplete', unauthorized)
        pinned = PROVENANCE_DECISION.search(provenance) if provenance else None
        revision = pinned.group(2) if pinned else None
        if revision is not None:
            try:
                binding, snapshot = composite_subject(root, task, state, item, indexed, inactive, journal,
                                                      native=native, revision=revision)
            except Refusal as error:
                cause = retroactive_cause(root, task, state, composite_leaves(item, indexed, inactive), revision,
                                          pinned.group(1)) if record_backed else None
                raise Refusal('composite-incomplete', with_cause(unauthorized, cause)) from error
        else:
            binding, snapshot = composite_subject(root, task, state, item, indexed, inactive, journal, native=native)
        require(computed == binding,
                'composite-incomplete', f'Composite {item["id"]} integration evidence is stale')
        leaves = composite_leaves(item, indexed, inactive)
        if provenance is not None and not retroactive_binding_authorized(
                root, task, state, item, entries, binding, provenance, evidence, snapshot=snapshot,
                leaves=leaves, persisted=persisted, records=record_backed):
            cause = retroactive_cause(root, task, state, leaves, revision, pinned.group(1)) \
                if record_backed and pinned else None
            raise Refusal('composite-incomplete', with_cause(unauthorized, cause))
        if provenance is not None:
            accepted.append(accepted_binding_row(root, task, item, binding, provenance, evidence))
        if verified is not None:
            verified.append({'composite': item['id'], 'binding': computed})
    return accepted


def validation_details(state: str, task: Path, *, canonical: bool,
                       before_completion: bool, archive_audit: bool, journal: dict | None = None,
                       local_native: bool = False, evidence: dict | None = None,
                       record: dict | None = None) -> dict:
    phases = section(state, '## Phases')
    for phase in ('execution', 'validation'):
        expected = 'in-progress' if before_completion and phase == 'validation' else 'complete'
        require(re.search(r'^- ' + phase + r': ' + expected + r'\s*$', phases, re.M),
                'validation-incomplete', f'{phase} must be {expected}')
    flow = field(state, 'flow', top=True) or 'full'
    require(flow in {'full', 'quick'}, 'flow-invalid', f'Unknown flow {flow}')
    items = blocks(state)
    if flow == 'quick':
        contract = section(state, '## Contract (quick)')
        require(contract, 'quick-contract-missing', 'Quick flow requires an inline contract')
        tdd = section(state, '## TDD (quick)')
        require(tdd and field(tdd, 'level') and field(tdd, 'tests') and (field(tdd, 'green-observed') or '').startswith('yes'),
                'validation-evidence-missing', 'Quick TDD evidence is incomplete')
        red = field(tdd, 'red-observed') or ''
        require(red.startswith('yes') or (field(tdd, 'level') == 'none' and red.startswith('n-a') and len(red) > 12),
                'validation-evidence-missing', 'Quick RED evidence or justified exemption is missing')
    else:
        contract = section(state, '## Solution Design')
        require(contract, 'validation-evidence-missing', 'Full flow requires the recorded solution contract')
    check = section(state, '## Contract Check')
    review = section(state, '## Code Review')
    issues = section(state, '## Issue List')
    require(check and review and issues, 'validation-evidence-missing', 'Contract Check, Code Review and Issue List are required')
    for heading, body in (('Contract Check', check), ('Code Review', review), ('Issue List', issues)):
        first_line = body.partition('\n')[0]
        require(not first_line.startswith(('blocked: verification check ', 'stale: verification review pending')),
                'validation-evidence-missing', f'## {heading} requires refreshed verification evidence')
    contract_format = field(check.split('### ', 1)[0], 'contract-format')
    require(contract_format in {None, 'exact'} and (not canonical or contract_format == 'exact'),
            'validation-evidence-missing', '## Contract Check requires contract-format: exact')
    for heading in ('Invariants', 'Acceptance Criteria', 'Off-limits'):
        contract_coverage(contract, check, heading, strict=contract_format == 'exact')
    require(not re.search(r'Critical Failures Decision:\s*pause', check), 'contract-failed', 'Critical gate remains paused')
    findings = section(review, '### Findings')
    summary = section(review, '### Summary')
    approved = section(issues, '### Approved')
    deferred = section(issues, '### Deferred')
    require(findings and summary and approved and deferred, 'validation-evidence-missing', 'Review findings, summary and issue decisions are required')
    numbers = set(re.findall(r'^\s*(\d+)\.', findings, re.M))
    decided = set(re.findall(r'^\s*(\d+)\.', approved + '\n' + deferred, re.M))
    require(numbers <= decided, 'issue-decision-incomplete', 'Review findings lack an approve/defer decision')
    require(not section(state, '## Open Questions (batch)') or norm(section(state, '## Open Questions (batch)')) in {'none', '(none)'},
            'issue-decision-incomplete', 'Open decisions remain')
    empty = {'none', '(none)', '—', '-'}
    native = False
    retroactive: list[dict] = []
    verified: list[dict] = []
    sources = {'composite_bindings': 'tree', 'retroactive_decisions': 'journal'}
    if flow == 'full':
        fixes = section(state, '## Fix-Tasks')
        require(field(fixes, 'fixes-created') == 'complete', 'validation-evidence-missing', 'Fix creation is incomplete')
        count = field(fixes, 'fixes-count')
        created = field(fixes, 'Created')
        require(count is not None and count.isdigit() and created is not None, 'validation-evidence-missing', 'Fix inventory is missing')
        created_ids = [] if created.casefold() == 'none' else [item.strip() for item in created.split(',')]
        require(len(created_ids) == int(count), 'validation-evidence-missing', 'Fix inventory count differs')
        statuses = plan_statuses(task)
        indexed = {item['id']: item for item in items}
        if norm(approved) not in empty:
            require(created_ids, 'approved-fix-unresolved', 'Approved issues have no reviewed repair')
        # Historical archives preserve their original completed-fix evidence. Active
        # validation and delivery always require exact current approval assignments.
        finalization_markers = [line.rstrip() for line in phases.splitlines() if line.startswith('- finalization:')]
        historical_archive = (
            archive_audit and task.parent.parts[-3:] == ('.ai', 'tasks', 'completed')
            and finalization_markers == ['- finalization: complete']
            and not has_review_markers(state)
            and not re.search(r'verification: integration ', state)
        )
        inactive = set() if historical_archive else inactive_fixes(state, task, items)
        if not historical_archive and any(item['composite'] for item in items) and current_verification_state(
                state, canonical=canonical):
            root = composite_root(task)
            native = ((before_completion or local_native) and task.parent.parts[-3:] == ('.ai', 'tasks', 'todo')
                      and native_composite_root(root, state, items))
            persisted = archive_audit and evidence is None
            completed = (archive_audit and journal is None and evidence is None
                         and task.parent.parts[-3:] == ('.ai', 'tasks', 'completed'))
            document = (record if record is not None else completed_record(root, task)) if completed else None
            missing_record = completed and document is None
            decisions = None
            if document is not None:
                journal = record_composite_journal(items, document)
                decisions = record_decisions(root, document)
                journal_record_conflict(root, task, document)
                sources['composite_bindings'] = sources['retroactive_decisions'] = 'record'
            elif persisted:
                sources['retroactive_decisions'] = 'journal'
            try:
                retroactive = check_composite_bindings(root, task, state, items, inactive, journal,
                                                       native=native,
                                                       evidence=decisions if document is not None else (
                                                           persisted_decisions(root, task) if persisted else evidence),
                                                       persisted=persisted, verified=verified,
                                                       record_backed=document is not None)
            except Refusal as error:
                if (missing_record and error.check == 'composite-incomplete'
                        and error.reason.endswith('integration evidence is stale')):
                    raise Refusal(error.check, error.reason + '; no persisted record exists') from error
                raise
        fix_plan_ids = reviewed_fix_plan_ids(created_ids, indexed, statuses, inactive)
        progress_plan_ids = {identifier: fix_plan_ids.get(identifier, identifier) for identifier in indexed}
        require(items, 'validation-evidence-missing', 'Full flow has no progress evidence')
        for item in items:
            if item['id'] in inactive:
                continue
            if item['composite']:
                combined = item['header'] + '\n' + item['body']
                children = field(item['body'], 'children')
                require('integration-validation: complete' in combined and 'rollup: done' in combined and children,
                        'composite-incomplete', f'Composite {item["id"]} integration has not passed')
                require(all(child.strip() in indexed for child in children.split(',')), 'composite-incomplete', 'Composite child is absent')
            else:
                require('atomic-execution: complete' in item['header'] and 'atomic-validation: complete' in item['header'],
                        'validation-incomplete', f'Leaf {item["id"]} has not passed validation')
                require('atomic-tests: green' in item['header'] or ('atomic-tests: n-a' in item['header'] and 'tdd: none' in item['body']),
                        'validation-incomplete', f'Leaf {item["id"]} lacks preserved TDD evidence')
            require(statuses.get(progress_plan_ids[item['id']]) == 'reviewed',
                    'validation-incomplete', f'Plan does not record {item["id"]} reviewed')
        require(set(statuses) == set(progress_plan_ids.values()),
                'validation-incomplete', 'Unreviewed plan scope remains')
    elif norm(approved) not in empty:
        inline = section(state, '## Inline Fixes')
        require(inline and re.search(r'^Review:\s*complete', inline, re.M) and 'unresolved' not in inline.casefold(),
                'approved-fix-unresolved', 'Quick approved inline fixes require independent resolution evidence')
    report = section(state, '## Execution Report')
    legacy = bool(re.search(r'Final verification:\s*PASS\b', report))
    final_verification = section(state, '## Final Verification')
    require(legacy or final_verification, 'validation-evidence-missing', 'Final verification after the last change is not recorded')
    verification = recorded_verification(final_verification, required=canonical or contract_format == 'exact',
                                         native=native)
    return {'flow': flow, 'source': 'recorded task contract/review/TDD evidence; no tests rerun',
            'fresh_tests': False, 'requires_final_receipt': bool(verification) or not legacy,
            'recorded_verification': verification, 'retroactive_bindings': retroactive,
            'composite_bindings': verified, 'row_sources': sources}


def validation(state: str, task: Path, *, canonical: bool = False,
               before_completion: bool = False, archive_audit: bool = False, journal: dict | None = None,
               local_native: bool = False, evidence: dict | None = None,
               record: dict | None = None) -> dict:
    """Validate a task's recorded evidence; `record` stands in for the stored record of a completed task."""
    try:
        return validation_details(state, task, canonical=canonical, before_completion=before_completion,
                                  archive_audit=archive_audit, journal=journal, local_native=local_native,
                                  evidence=evidence, record=record)
    except Refusal as error:
        raise Refusal(error.check, f'{task / "state.md"}: {error.reason}') from error


def successful_commands(commands: object) -> bool:
    return isinstance(commands, list) and bool(commands) and all(
        isinstance(command, dict) and isinstance(command.get('argv'), list) and command['argv']
        and all(isinstance(word, str) for word in command['argv'])
        and type(command.get('exit_code')) is int and command['exit_code'] == 0
        and isinstance(command.get('stdout'), str) and isinstance(command.get('stderr'), str)
        for command in commands
    )


def recorded_verification(section_text: str, *, required: bool, native: bool = False) -> dict | None:
    record = field(section_text, 'verification-record')
    if record is None and not required:
        return None
    check = 'validation-evidence-missing'
    require(record, check, '## Final Verification is missing verification-record')
    try:
        row = json.loads(record, object_pairs_hook=pairs_unique, parse_constant=reject_constant)
    except ValueError as error:
        raise Refusal(check, f'Invalid verification-record JSON: {error}') from error
    require(isinstance(row, dict), check, 'verification-record must be a JSON object')
    tips = row.get('source_tips')
    if native:
        require(tips == {}, check, 'Native verification-record.source_tips must be empty')
    else:
        require(isinstance(tips, dict) and tips and all(isinstance(sha, str) and SHA.fullmatch(sha) for sha in tips.values()),
                check, 'verification-record.source_tips must map repository names to full SHAs')
    require(dated(row.get('observed_at')), check, 'verification-record.observed_at requires a timestamp with time zone')
    for name in ('provenance', 'coverage'):
        require(isinstance(row.get(name), str) and row[name].strip(), check, f'verification-record.{name} is missing')
    require(successful_commands(row.get('commands')), check,
            'verification-record.commands needs actual argv, exit_code (0), stdout and stderr')
    return row


def final_receipt(row: dict, root: Path, task: Path, repositories: list[dict], journal: dict | None) -> bool:
    """Accept canonical verification only with exact dated independent execution evidence."""
    expected = {repo['path']: repo['integration']['tip'] for repo in repositories}
    hashes = {digest((task / 'state.md').read_bytes())}
    if journal:
        hashes.add(digest((Path(journal['snapshot_path']) / 'task/state.md').read_bytes()))
    commands = row.get('commands')
    if not (row.get('kind') == 'verification' and row.get('result') == 'pass'
            and row.get('task_path') in {str(task), (journal or {}).get('task_original')}
            and row.get('state_sha256') in hashes and row.get('source_tips') == expected
            and receipt_is_newer(journal, 'verification', row)
            and isinstance(row.get('provenance'), str) and len(row['provenance'].strip()) >= 8
            and isinstance(row.get('coverage'), str) and row['coverage'].strip()
            and isinstance(commands, list) and commands):
        return False
    if not successful_commands(commands):
        return False
    reuse = row.get('reuse')
    if reuse is not None:
        original_hash = digest((Path(journal['snapshot_path']) / 'task/state.md').read_bytes()) if journal else digest((task / 'state.md').read_bytes())
        original_tips = {repo['path']: repo['candidates'][-1]['original_tip'] for repo in repositories}
        return (isinstance(reuse, dict) and reuse.get('permitted') is True
                and reuse.get('original_state_sha256') == original_hash and reuse.get('validated_tips') == original_tips
                and isinstance(reuse.get('limitations'), str) and len(reuse['limitations']) >= 12)
    return True


def evidence_file(path: Path | None) -> dict:
    if path is None:
        return {'pull_requests': [], 'attestations': [], 'provenance': {'kind': 'unavailable'}}
    result = read_json(path)
    require(result.get('schema_version') == 1 and isinstance(result.get('pull_requests', []), list)
            and isinstance(result.get('attestations', []), list), 'evidence-invalid', 'Unsupported evidence schema')
    return result


def fixture_authority(root: Path, repo: Path, evidence: dict) -> bool:
    provenance = evidence.get('provenance', {})
    return (isinstance(provenance, dict) and provenance.get('kind') == 'controlled-fixture'
            and provenance.get('root') == str(root) and dated(provenance.get('observed_at'))
            and os.environ.get('FINALIZATION_TEST_ROOT') == str(root)
            and root.is_relative_to(Path(tempfile.gettempdir()))
            and git(repo, 'config', '--get', 'orchestrail.fixture', codes=(0, 1)) == 'true')


def github_ssh_host(repo: Path, host: str, check: str) -> str:
    """Translate an SSH alias exactly as the GitHub CLI does (cli/go-gh pkg/ssh/ssh.go uses ssh -G)."""
    translated = process(['ssh', '-G', host], repo)
    hosts = re.findall(r'^hostname\s+(\S+)\s*$', translated.stdout, re.M)
    require(translated.returncode == 0 and len(hosts) == 1
            and hosts[0].casefold() in {'github.com', 'ssh.github.com'},
            check, 'SSH alias has no authoritative GitHub hostname translation')
    return hosts[0].casefold()


def github_repository(repo: Path) -> tuple[str, dict]:
    """Bind PR identity to origin, using the GitHub CLI's SSH translation mechanism."""
    from urllib.parse import urlsplit
    import json
    require(not os.environ.get('GH_REPO') and not os.environ.get('GH_HOST'),
            'pr-authority-unverified', 'Repository/host environment overrides cannot select PR authority')
    transport = remote_identity(repo)
    urls = transport['configured_fetch_urls']
    require(len(urls) == 1, 'pr-authority-unverified', 'A unique GitHub origin identity is required for PR evidence')
    remote = urls[0]
    scp = re.fullmatch(r'(?:[^@/:]+@)?([^/:]+):([^/]+)/([^/]+)', remote)
    if scp:
        host, owner, project = scp.groups()
        scheme = 'ssh'
    else:
        parsed = urlsplit(remote)
        require(parsed.scheme in {'https', 'ssh'} and parsed.hostname and not parsed.query and not parsed.fragment,
                'pr-authority-unverified', 'Configured origin is not a supported GitHub repository identity')
        parts = parsed.path.strip('/').split('/')
        require(len(parts) == 2, 'pr-authority-unverified', 'Configured GitHub origin has no exact owner/repository identity')
        owner, project = parts
        host, scheme = parsed.hostname, parsed.scheme
    if project.endswith('.git'):
        project = project[:-4]
    require(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9-]*', owner) and re.fullmatch(r'[A-Za-z0-9_.-]+', project)
            and project not in {'.', '..'}, 'pr-authority-unverified', 'Configured origin has an invalid GitHub identity')
    require(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9.-]{0,252}', host),
            'pr-authority-unverified', 'Configured SSH host is not a safe hostname')
    identity = owner + '/' + project
    resolution: dict = {'kind': 'literal-origin'}
    if host.casefold() != 'github.com':
        require(scheme == 'ssh', 'pr-authority-unverified', 'Configured origin is not hosted on GitHub')
        resolved = github_ssh_host(repo, host, 'pr-authority-unverified')
        # An explicit canonical URL avoids gh's upstream/default-remote selection.
        observed = process(['gh', 'repo', 'view', 'https://github.com/' + identity,
                            '--json', 'url,nameWithOwner'], repo)
        require(observed.returncode == 0, 'pr-authority-unverified', 'Repository authority read is unavailable')
        try:
            row = json.loads(observed.stdout)
        except ValueError as error:
            raise Refusal('pr-authority-unverified', 'Invalid GitHub repository identity response') from error
        require(isinstance(row, dict) and isinstance(row.get('url'), str)
                and row['url'].casefold() == ('https://github.com/' + identity).casefold()
                and isinstance(row.get('nameWithOwner'), str) and row['nameWithOwner'].casefold() == identity.casefold(),
                'pr-repository-mismatch', 'Repository authority response differs from the configured origin')
        resolution = {'kind': 'ssh-alias', 'ssh_argv': ['ssh', '-G', host], 'ssh_exit_code': 0,
                      'resolved_hostname': resolved, 'repository_argv': ['gh', 'repo', 'view',
                      'https://github.com/' + identity, '--json', 'url,nameWithOwner'],
                      'repository_exit_code': observed.returncode, 'repository_response': row,
                      'provenance': 'fresh exact-origin SSH translation and explicit canonical repository authority'}
    require(remote_identity(repo) == transport, 'remote-identity-changed', 'Origin changed during repository authority resolution')
    return identity, {'host': 'github.com', 'repository': identity, 'configured_origin': remote,
                      'remote_identity': transport, 'resolution': resolution}


class NoPullRequestRedirects(request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def public_pull_request(identity: str, number: str) -> dict:
    """Read a public PR from the exact GitHub origin without session credentials."""
    query = request.Request(f'https://api.github.com/repos/{identity}/pulls/{number}', headers={
        'Accept': 'application/vnd.github+json', 'User-Agent': 'Orchestrail-Finalization',
    })
    limit = 1024 * 1024
    try:
        with request.build_opener(NoPullRequestRedirects()).open(query, timeout=15) as response:
            data = response.read(limit + 1)
        require(len(data) <= limit, 'pr-authority-unverified', 'GitHub PR response exceeds the size limit')
        row = json.loads(data.decode('utf-8'), object_pairs_hook=pairs_unique, parse_constant=reject_constant)
    except (OSError, HTTPException, ValueError) as error:
        raise Refusal('pr-authority-unverified', 'Public GitHub PR read is unavailable') from error
    require(isinstance(row, dict) and isinstance(row.get('head'), dict) and isinstance(row.get('base'), dict)
            and isinstance(row['base'].get('repo'), dict), 'pr-authority-unverified', 'Invalid GitHub PR response')
    repository = row['base']['repo']
    require(type(row.get('number')) is int and row['number'] == int(number)
            and isinstance(repository.get('full_name'), str) and repository['full_name'].casefold() == identity.casefold(),
            'pr-repository-mismatch', 'Authoritative PR response belongs to another repository or number')
    require(repository.get('private') is False and isinstance(row.get('merged'), bool)
            and row.get('state') in ('open', 'closed') and (not row['merged'] or row['state'] == 'closed'),
            'pr-authority-unverified', 'Public GitHub PR outcome is invalid')
    return {'url': row.get('html_url'), 'headRefName': row['head'].get('ref'), 'headRefOid': row['head'].get('sha'),
            'baseRefName': row['base'].get('ref'), 'state': 'MERGED' if row['merged'] else row['state'].upper(),
            'mergeCommit': {'oid': row.get('merge_commit_sha')} if row['merged'] else None,
            'mergedAt': row.get('merged_at')}


def live_pull_request(repo: Path, identity: str, number: str, hosting: dict) -> tuple[dict, str]:
    try:
        observed = process(['gh', 'pr', 'view', number, '--repo', identity, '--json',
                            'url,state,baseRefName,headRefName,headRefOid,mergeCommit,mergedAt'], repo)
    except Refusal as error:
        if not isinstance(error.__cause__, FileNotFoundError) or hosting['resolution']['kind'] != 'literal-origin':
            raise
        return public_pull_request(identity, number), 'fresh repository-bound public GitHub REST read'
    require(observed.returncode == 0, 'pr-authority-unverified', 'Authoritative PR read unavailable: ' + observed.stderr.strip())
    try:
        row = json.loads(observed.stdout)
    except ValueError as error:
        raise Refusal('pr-authority-unverified', 'Invalid GitHub PR response') from error
    require(isinstance(row, dict) and (row.get('mergeCommit') is None or isinstance(row['mergeCommit'], dict)),
            'pr-authority-unverified', 'Invalid GitHub PR response')
    return row, 'fresh repository-bound gh pr view against GitHub'


def pr_evidence(root: Path, repo: Path, candidate: dict, target: dict, evidence: dict, *, proof_required: bool = True,
                renamed: frozenset[str] = frozenset()) -> dict | None:
    """renamed holds casefolded names that a verified hosting rename proved to be this repository."""
    original = candidate.get('pr')
    if not original or original.strip().casefold() == 'none':
        return None
    if fixture_authority(root, repo, evidence):
        rows = [item for item in evidence.get('pull_requests', []) if isinstance(item, dict) and item.get('url') == original]
        require(len(rows) == 1, 'pr-authority-unverified', 'A unique controlled fixture PR receipt is required')
        receipt = dict(rows[0])
        receipt['provenance'] = 'controlled-fixture; isolated repository only'
        expected_url = original
    else:
        identity, hosting = github_repository(repo)
        numbered = re.fullmatch(r'#([1-9][0-9]*) (?:draft|ready)', original)
        explicit = PR_URL.fullmatch(original)
        paired = re.fullmatch(r'#([1-9][0-9]*) (?:ready \||ready for review —) (\S+)', original)
        if paired:
            explicit = PR_URL.fullmatch(paired.group(2))
            require(explicit, 'pr-authority-unverified', 'Recorded PR URL is invalid')
            require(paired.group(1) == explicit.group(2), 'pr-authority-unverified', 'Recorded PR number differs from its URL')
        require(numbered or explicit, 'pr-authority-unverified',
                'PR reference must be #N draft, #N ready, a GitHub PR URL, or a matching number and URL')
        if explicit:
            recorded = explicit.group(1).casefold()
            require(recorded == identity.casefold() or (identity.casefold() in renamed and recorded in renamed),
                    'pr-repository-mismatch', 'Recorded PR URL belongs to another repository')
        number = numbered.group(1) if numbered else explicit.group(2)
        expected_url = 'https://github.com/' + identity + '/pull/' + number
        row, provenance = live_pull_request(repo, identity, number, hosting)
        require(isinstance(row.get('url'), str) and row['url'].casefold() == expected_url.casefold(),
                'pr-repository-mismatch', 'Authoritative PR response belongs to another repository or number')
        receipt = {'url': row.get('url'), 'repository': str(repo), 'repository_identity': identity,
                   'hosting_identity': hosting,
                   'head_ref': row.get('headRefName'), 'head_sha': row.get('headRefOid'),
                   'base_ref': row.get('baseRefName'), 'state': row.get('state'),
                   'merge_commit': (row.get('mergeCommit') or {}).get('oid'), 'merged_at': row.get('mergedAt'),
                   'provenance': provenance + '; original audit field preserved'}
    require(str(receipt.get('url')).casefold() == expected_url.casefold() and receipt.get('repository') == str(repo)
            and receipt.get('state') in {'OPEN', 'CLOSED', 'MERGED'}, 'pr-authority-unverified', 'PR outcome identity is invalid')
    if proof_required:
        verify_merged_pull(repo, candidate, target, receipt)
    return receipt


def verify_merged_pull(repo: Path, candidate: dict, target: dict, receipt: dict) -> None:
    require(receipt.get('head_ref') == candidate['branch'] and receipt.get('head_sha') == candidate['original_tip']
            and receipt.get('base_ref') == target['branch'] and receipt.get('state') == 'MERGED' and dated(receipt.get('merged_at')),
            'integration-unverified', 'PR is not a matching merged delivery to the intended integration branch')
    merge = receipt.get('merge_commit')
    require(isinstance(merge, str) and SHA.fullmatch(merge) and commit(repo, merge) == merge
            and ancestor(repo, merge, target['tip']), 'integration-unverified', 'PR merge evidence is not reachable from integration')


def remote_identity(repo: Path) -> dict:
    """Bind configured and expanded transport destinations without contacting a remote."""
    settings: dict[str, list[str]] = {}
    for entry in git(repo, 'config', *ORIGIN_CONFIG_READ, codes=(0, 1)).split('\0'):
        name, _, value = entry.partition('\n')
        settings.setdefault(name, []).append(value)

    def every(name: str) -> list[str]:
        return '\n'.join(settings.get(name, [])).strip().splitlines()

    def last(name: str) -> str:
        return settings.get(name, [''])[-1].strip()

    urls = every('remote.origin.url')
    require(len(urls) <= 1, 'remote-unsafe', 'Multiple origin URLs cannot establish an exact delete destination')
    pushurls = every('remote.origin.pushurl')
    require(len(pushurls) <= 1 and (not pushurls or urls), 'remote-unsafe', 'Multiple or orphan push URLs are not task scoped')
    fetched = git(repo, 'remote', 'get-url', '--all', 'origin').splitlines() if urls else []
    pushed = git(repo, 'remote', 'get-url', '--push', '--all', 'origin').splitlines() if urls else []
    require(not urls or len(fetched) == len(pushed) == 1 and fetched == pushed,
            'remote-unsafe', 'Expanded fetch and push destinations must be the same unique resource')
    for remote in [*urls, *pushurls, *fetched, *pushed]:
        require(remote and not remote.startswith('-') and re.match(r'^[A-Za-z][A-Za-z0-9+.-]*::', remote) is None,
                'remote-unsafe', 'External Git transports are not permitted')
    require(last('remote.origin.mirror').casefold() not in {'true', 'yes', '1', 'on'}, 'remote-unsafe', 'Mirror remotes are not task scoped')
    for key in ('remote.origin.uploadpack', 'remote.origin.receivepack', 'remote.origin.vcs', 'core.sshCommand'):
        require(not last(key.lower()), 'remote-unsafe', f'Executable transport configuration: {key}')
    return {'name': 'origin', 'configured_fetch_urls': urls, 'configured_push_urls': pushurls,
            'effective_fetch_urls': fetched, 'effective_push_urls': pushed}


REBINDING_FIELDS = frozenset({'repository', 'from', 'to', 'from_identity', 'to_identity', 'repository_id',
                              'host_resolution', 'checks', 'verified_at', 'provenance'})


def origin_parts(remote: str) -> dict | None:
    """Split a GitHub-style origin into the transport prefix, owner/name identity and suffix."""
    from urllib.parse import urlsplit
    scp = re.fullmatch(r'((?:[^@/:]+@)?([^/:]+):)([^/]+)/([^/]+)', remote)
    if scp:
        prefix, host, owner, project = scp.groups()
        ssh = True
    else:
        parsed = urlsplit(remote)
        if parsed.scheme not in {'https', 'ssh'} or not parsed.hostname or parsed.query or parsed.fragment:
            return None
        prefix = parsed.scheme + '://' + parsed.netloc + '/'
        path = re.fullmatch(re.escape(prefix) + r'([^/]+)/([^/]+)', remote)
        if path is None:
            return None
        (owner, project), host, ssh = path.groups(), parsed.hostname, parsed.scheme == 'ssh'
    suffix = '.git' if project.endswith('.git') else ''
    project = project[:len(project) - len(suffix)]
    if not (re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9-]*', owner) and re.fullmatch(r'[A-Za-z0-9_.-]+', project)
            and project not in {'.', '..'} and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9.-]{0,252}', host)):
        return None
    return {'prefix': prefix, 'host': host, 'ssh': ssh, 'identity': owner + '/' + project, 'suffix': suffix}


TRANSPORT_FIELDS = frozenset({'name', 'configured_fetch_urls', 'configured_push_urls', 'effective_fetch_urls', 'effective_push_urls'})
HOSTING_RESPONSE_FIELDS = ('id', 'full_name', 'node_id')
# Without --hostname, gh api uses its configured default host instead of GitHub.
GITHUB_API = ('gh', 'api', '--hostname', 'github.com')


def rename_shape(before: object, after: object, check: str) -> tuple[dict, dict]:
    """Structural rename rules shared by fresh verification and offline revalidation."""
    def well_formed(transport: object) -> bool:
        return (isinstance(transport, dict) and set(transport) == TRANSPORT_FIELDS and transport['name'] == 'origin'
                and all(isinstance(transport[key], list) and all(isinstance(url, str) for url in transport[key])
                        for key in TRANSPORT_FIELDS - {'name'}))
    require(well_formed(before) and well_formed(after), check, 'Origin transport bindings are malformed')
    require(all(len(transport['configured_fetch_urls']) == 1 and not transport['configured_push_urls']
                and len(transport['effective_fetch_urls']) == 1 and transport['effective_fetch_urls'] == transport['effective_push_urls']
                for transport in (before, after)),
            check, 'A rename needs exactly one configured origin URL and no push URL on both sides')
    rewritten = [transport['effective_fetch_urls'] != transport['configured_fetch_urls'] for transport in (before, after)]
    require(rewritten == [False, False] or (rewritten == [True, True] and before['effective_fetch_urls'] == after['effective_fetch_urls']),
            check, 'Expanded destinations must follow the configured name on both sides or stay identical')
    old, new = origin_parts(before['configured_fetch_urls'][0]), origin_parts(after['configured_fetch_urls'][0])
    require(old is not None and new is not None, check, 'Both origins must be GitHub owner/repository identities')
    require(old['prefix'] == new['prefix'] and old['suffix'] == new['suffix'] and old['identity'] != new['identity'],
            check, 'Only the owner/repository path may differ; host, alias, user and form must stay the same')
    require(new['host'].casefold() == 'github.com' or new['ssh'], check, 'Origin is not hosted on GitHub')
    return old, new


def rename_proof(checks: object, old: str, new: str, repository_id: int | None, check: str) -> int:
    """Exactly two successful github.com-pinned reads naming one repository id and the new name."""
    require(isinstance(checks, list) and len(checks) == 2
            and all(isinstance(row, dict) and set(row) == {'argv', 'exit_code', 'response'} for row in checks)
            and [row['argv'] for row in checks] == [[*GITHUB_API, 'repos/' + name] for name in (old, new)]
            and all(type(row['exit_code']) is int and row['exit_code'] == 0 for row in checks),
            check, 'Hosting reads must be the two successful github.com-pinned repository reads')
    responses = [row['response'] for row in checks]
    require(all(isinstance(row, dict) and tuple(sorted(row)) == tuple(sorted(HOSTING_RESPONSE_FIELDS))
                and (row['node_id'] is None or isinstance(row['node_id'], str)) for row in responses),
            check, 'Hosting responses must keep only id, full_name and node_id')
    ids = [row['id'] for row in responses]
    require(all(type(value) is int and value > 0 for value in ids) and ids[0] == ids[1]
            and (repository_id is None or ids[0] == repository_id),
            check, 'Old and new names are not the same hosting repository')
    require(all(isinstance(row['full_name'], str) and row['full_name'].casefold() == new.casefold() for row in responses),
            check, 'Hosting does not report the new name for both reads')
    return ids[0]


def host_resolution(resolution: object, host: str) -> bool:
    if host.casefold() == 'github.com':
        return resolution == {'kind': 'literal-github'}
    return (isinstance(resolution, dict) and set(resolution) == {'kind', 'ssh_argv', 'ssh_exit_code', 'resolved_hostname'}
            and resolution['kind'] == 'ssh-alias' and resolution['ssh_argv'] == ['ssh', '-G', host]
            and type(resolution['ssh_exit_code']) is int and resolution['ssh_exit_code'] == 0
            and resolution['resolved_hostname'] in {'github.com', 'ssh.github.com'})


def rebinding_chain(journal: dict, repository: str, original: dict) -> list[dict]:
    """Recorded rebindings for one repository, revalidated offline under every verification rule."""
    rows = journal.get('remote_rebindings', [])
    paths = {item['path'] for item in journal['repositories']}
    require(isinstance(rows, list) and all(isinstance(row, dict) and row.get('repository') in paths for row in rows),
            'journal-invalid', 'Remote rebindings must be objects bound to journal repositories')
    chain = [row for row in rows if row['repository'] == repository]
    previous = original
    for row in chain:
        require(set(row) == REBINDING_FIELDS and row['from'] == previous and dated(row['verified_at'])
                and isinstance(row['provenance'], str) and row['provenance'].strip(),
                'journal-invalid', 'Recorded remote rebinding is malformed or does not continue its chain')
        old, new = rename_shape(row['from'], row['to'], 'journal-invalid')
        require(row['from_identity'] == old['identity'] and row['to_identity'] == new['identity']
                and host_resolution(row['host_resolution'], new['host']),
                'journal-invalid', 'Recorded rebinding identities or host resolution differ from its URLs')
        # The first entry's id was read for the original name; every later rename keeps it.
        expected = chain[0]['repository_id']
        require(type(expected) is int and row['repository_id'] == expected, 'journal-invalid', 'Recorded rebinding changes the repository id')
        rename_proof(row['checks'], old['identity'], new['identity'], expected, 'journal-invalid')
        previous = row['to']
    return chain


def verify_rebinding(repo: Path, before: dict, after: dict, repository_id: int | None) -> dict:
    """Prove that a changed origin names the same GitHub repository after a hosting rename."""
    import json
    check = 'remote-identity-changed'
    require(not os.environ.get('GH_REPO') and not os.environ.get('GH_HOST'), check,
            'Repository/host environment overrides cannot select hosting authority')
    old, new = rename_shape(before, after, check)
    if new['host'].casefold() == 'github.com':
        resolution: dict = {'kind': 'literal-github'}
    else:
        resolution = {'kind': 'ssh-alias', 'ssh_argv': ['ssh', '-G', new['host']], 'ssh_exit_code': 0,
                      'resolved_hostname': github_ssh_host(repo, new['host'], check)}
    checks: list[dict] = []
    for name in (old['identity'], new['identity']):
        argv = [*GITHUB_API, 'repos/' + name]
        observed = process(argv, repo)
        try:
            response = json.loads(observed.stdout)
        except ValueError:
            response = None
        require(observed.returncode == 0 and isinstance(response, dict), check, 'Hosting repository read failed or returned an invalid response')
        # Only identity fields are kept; full responses can carry tokens such as temp_clone_token.
        checks.append({'argv': argv, 'exit_code': observed.returncode,
                       'response': {key: response.get(key) for key in HOSTING_RESPONSE_FIELDS}})
    identifier = rename_proof(checks, old['identity'], new['identity'], repository_id, check)
    require(remote_identity(repo) == after, check, 'Origin changed during rename verification')
    return {'repository': str(repo), 'from': before, 'to': after, 'from_identity': old['identity'],
            'to_identity': new['identity'], 'repository_id': identifier, 'host_resolution': resolution, 'checks': checks,
            'verified_at': now(), 'provenance': 'fresh github.com-pinned GitHub API reads: the old name redirects to the new name with the same repository id'}


def remote_refs(repo: Path) -> tuple[dict[str, str], str | None]:
    identity = remote_identity(repo)
    if not identity['configured_fetch_urls']:
        return {}, None
    output = git(repo, 'ls-remote', '--symref', 'origin', 'HEAD', 'refs/heads/*')
    refs: dict[str, str] = {}
    default: str | None = None
    for line in output.splitlines():
        value, separator, name = line.partition('\t')
        require(bool(separator), 'remote-unavailable', 'Malformed remote advertisement')
        if value.startswith('ref: ') and name == 'HEAD':
            require(value[5:].startswith('refs/heads/'), 'default-branch-unknown', 'Remote HEAD is not a branch')
            default = value[5:][len('refs/heads/'):]
        elif SHA.fullmatch(value):
            require(name not in refs, 'remote-unavailable', 'Duplicate remote ref')
            refs[name] = value
    require(default is not None and 'refs/heads/' + default in refs, 'default-branch-unknown', 'Current remote default branch is unknown')
    return refs, default


def recorded_repositories(state: str) -> list[tuple[str, str]]:
    """Read the canonical repository declaration without consulting Git."""
    recorded = section(state, '## Repositories')
    if not recorded:
        return []
    pairs: list[tuple[str, str]] = []
    for line in recorded.splitlines():
        if not line.strip() or line.startswith('cross_repo_dependencies:'):
            continue
        match = re.fullmatch(r'- repo: ([A-Za-z0-9][A-Za-z0-9._-]*) \| base_branch: (\S+)', line)
        require(match is not None, 'repository-set-invalid', 'Malformed recorded repository set')
        pairs.append(match.groups())
    require(pairs and len({name for name, _ in pairs}) == len(pairs), 'repository-set-invalid',
            'Repository set is empty or duplicated')
    return pairs


def repository_specs(root: Path, state: str, items: list[dict], *, require_base: bool = True) -> list[dict]:
    pairs = recorded_repositories(state)
    if pairs:
        return [{'name': name, 'path': str(safe_path(root / name, root)), 'base_branch': base} for name, base in pairs]
    root_git = process(['git', 'rev-parse', '--show-toplevel'], root)
    require(root_git.returncode == 0 and Path(root_git.stdout.strip()) == root, 'repository-set-missing', 'Non-Git umbrella requires its recorded repository set')
    bases = {field(item['body'], 'base_branch') for item in items if not item['composite'] or item.get('permanent')}
    branches = {field(item['body'], 'branch') for item in items if not item['composite'] or item.get('permanent')}
    base = field(state, 'base_branch', top=True)
    if base is None:
        targets = bases - branches - {None}
        require((not require_base and not targets) or len(targets) == 1,
                'integration-target-ambiguous', 'Record the intended integration branch explicitly')
        base = next(iter(targets), None)
    return [{'name': '.', 'path': str(root), 'base_branch': base}]


def delivery_commits(value: object, label: str) -> list[str]:
    """Read SHA arrays, comma-separated SHA lists and legacy SHA-with-summary entries."""
    if isinstance(value, list):
        commits = value
    elif isinstance(value, str):
        entries = re.split(r',\s*(?=[0-9a-f]{40}(?:[0-9a-f]{24})?(?:[\s,]|$))', value)
        commits = [entry.split(maxsplit=1)[0] for entry in entries if entry.strip()]
    else:
        commits = []
    require(commits and all(isinstance(sha, str) and SHA.fullmatch(sha) for sha in commits)
            and len(set(commits)) == len(commits), 'original-sha-invalid',
            f'{label}.commits must list unique full SHAs in delivery order')
    return list(commits)


def grouped_items(repo: Path, items: list[dict]) -> list[dict]:
    groups: dict[str, list[dict]] = {}
    for item in items:
        branch = valid_branch(repo, field(item['body'], 'branch'))
        groups.setdefault(branch, []).append(item)
    result: list[dict] = []
    for branch, members in groups.items():
        records: list[dict] = []
        for member in members:
            body = member['body']
            label = f'{repo}:{branch}:{member["id"]}'
            base = field(body, 'base_commit')
            commits = delivery_commits(member.get('commits', field(body, 'commits')), label)
            require(base and SHA.fullmatch(base), 'original-sha-invalid', f'{label}.base_commit must be a full SHA')
            require(commit(repo, base) == base and all(commit(repo, sha) == sha for sha in commits),
                    'original-sha-unavailable', f'{label}.base_commit or commits object is unavailable')
            require(all(base != sha and ancestor(repo, base, sha) for sha in commits)
                    and all(ancestor(repo, a, b) for a, b in zip(commits, commits[1:])),
                    'original-ancestry-invalid', f'{label}.commits history is inconsistent')
            records.append({'leaf': member['id'], 'base_commit': base, 'base_branch': field(body, 'base_branch'),
                            'original_commits': commits, 'original_tip': commits[-1], 'pr': field(body, 'pr')})
        bases = list(dict.fromkeys(record['base_commit'] for record in records))
        oldest = [base for base in bases if all(ancestor(repo, base, other) for other in bases)]
        require(len(oldest) == 1, 'original-ancestry-invalid', 'Shared branch bases do not form one history')
        if len(records) == 1:
            ordered = records[0]['original_commits'].copy()
        else:
            tips = {record['original_tip'] for record in records}
            maximal = [tip for tip in tips if all(ancestor(repo, other, tip) for other in tips)]
            require(len(maximal) == 1, 'original-ancestry-invalid', 'Shared branch has no unique maximal recorded tip')
            included = {sha for record in records for sha in record['original_commits']}
            history = git(repo, 'rev-list', '--reverse', '--topo-order', '--ancestry-path',
                          oldest[0] + '..' + maximal[0]).splitlines()
            ordered = [sha for sha in history if sha in included]
            require(len(included) == len(ordered)
                    and all(ancestor(repo, a, b) for a, b in zip(ordered, ordered[1:])),
                    'original-ancestry-invalid', 'Shared member histories diverge')
        result.append({'leaf': members[0]['id'], 'branch': branch, 'base_commit': oldest[0],
                       'original_commits': ordered, 'original_tip': ordered[-1], 'members': records})
    return result


def dirty_paths(repo: Path) -> list[str]:
    output = process(['git', '--no-replace-objects', '-c', 'core.fsmonitor=false', '-c', 'core.hooksPath=/dev/null', 'status', '--porcelain', '-z', '--untracked-files=no'], repo)
    require(output.returncode == 0, 'git-read-failed', output.stderr)
    entries = output.stdout.split('\0')
    paths: list[str] = []
    index = 0
    while index < len(entries):
        row = entries[index]
        index += 1
        if not row:
            continue
        require(len(row) >= 4, 'worktree-dirty', 'Malformed status record')
        paths.append(row[3:])
        if 'R' in row[:2] or 'C' in row[:2]:
            require(index < len(entries) and entries[index], 'worktree-dirty', 'Malformed renamed status record')
            paths.append(entries[index])
            index += 1
    return paths


def checkout_collisions(repo: Path, target: str) -> list[str]:
    """Include ignored files: Git switch otherwise overwrites them by default."""
    prefix = ['git', '--no-replace-objects', '-c', 'core.fsmonitor=false', '-c', 'core.hooksPath=/dev/null']
    target_result = process([*prefix, 'ls-tree', '-r', '--name-only', '-z', target], repo)
    require(target_result.returncode == 0, 'git-read-failed', target_result.stderr)
    targets = [name for name in target_result.stdout.split('\0') if name]
    untracked: list[str] = []
    for options in (['--others', '--exclude-standard'], ['--others', '--ignored', '--exclude-standard']):
        listed = process([*prefix, 'ls-files', '-z', *options], repo)
        require(listed.returncode == 0, 'git-read-failed', listed.stderr)
        untracked.extend(name for name in listed.stdout.split('\0') if name)
    return sorted({name for name in untracked for target_name in targets
                   if name == target_name or name.startswith(target_name + '/') or target_name.startswith(name + '/')})


def owned_metadata_change(root: Path, repo: Path, relative: str, journal: dict | None) -> bool:
    if not journal:
        return False
    path = safe_path(repo / relative, root)
    original_task = Path(journal['task_original'])
    current_task = Path(journal['task_current'])
    planned_task = root / '.ai/tasks/completed' / original_task.name
    for source in {original_task, current_task, planned_task}:
        if path.is_relative_to(source):
            name = path.relative_to(source).as_posix()
            original_sha = journal['manifest']['task_files'].get(name)
            if original_sha is None:
                return False
            if not path.exists():
                return bool(journal.get('archive_intent') and source == original_task and (planned_task / name).is_file())
            if name == 'state.md':
                return digest(normalized_state(text(path))) == journal['original_state_sha256']
            return digest(path.read_bytes()) == original_sha
    original_spec = Path(journal['spec_original'])
    current_spec = Path(journal['spec_current'])
    if path in {original_spec, current_spec}:
        if not path.exists():
            return bool(journal.get('archive_intent', {}).get('move_spec') and (root / '.ai/specs/completed' / original_spec.name).is_file())
        return digest(path.read_bytes()) == journal['manifest']['spec_sha256']
    for plan in journal.get('archive_intent', {}).get('current_links', []):
        if path == root / plan['path'] and path.is_file():
            return digest(path.read_bytes()) in {plan['before_sha256'], plan['after_sha256']}
    return owns_knowledge(root, path, journal)


def specification_checkout(repo: Path, common: Path, spec: str) -> dict | None:
    """The home branch of a linked worktree that a workspace record names, or None for any other one."""
    from delivery_workspace import WORKSPACE_DIRECTORY, Blocked, read_workspace, same_path, workspace_name
    for path in sorted((common / WORKSPACE_DIRECTORY).glob('*.json')):
        try:
            record = read_workspace(path)
        except Blocked as error:
            # The damaged record of another specification must not stop this one.
            require(path.name != workspace_name(spec), 'checkout-invalid', str(error))
            continue
        if record and record['state'] != 'removed' and same_path(record['path'], repo):
            require(record['state'] == 'ready', 'checkout-invalid', f'The creation of the worktree {repo} did not finish')
            branch = valid_branch(repo, record['home_branch'])
            return {'branch': branch, 'ref': 'refs/heads/' + branch}
    return None


def recorded_checkout(root: Path, repositories: list[dict], spec: Path, journal: dict | None) -> dict | None:
    """The branch that Finalization works on: from the journal, or at the start from a workspace record."""
    if journal:
        return next((repo['checkout'] for repo in journal['repositories'] if 'checkout' in repo), None)
    # A linked worktree and a submodule have a file here.
    if [repo['path'] for repo in repositories] != [str(root)] or not (root / '.git').is_file():
        return None
    common = safe_path(Path(git(root, 'rev-parse', '--path-format=absolute', '--git-common-dir')))
    if safe_path(Path(git(root, 'rev-parse', '--absolute-git-dir'))) == common:
        return None  # a submodule
    return specification_checkout(root, common, spec.relative_to(root).as_posix())


def pinned_tip(repo: Path, base: str, live: str | None, pinned: str | None) -> str:
    """The base tip of a Finalization in a worktree: the live one at its start, and the same one after that."""
    require(live and commit(repo, live) == live, 'integration-object-unavailable',
            f'Fetch the exact advertised integration commit explicitly: {base} at {live}')
    tip = pinned or live
    require(ancestor(repo, tip, live), 'integration-diverged',
            f'The live base {base} at {live} does not descend from the pinned tip {tip}')
    tracking = 'refs/remotes/origin/' + base
    require(commit(repo, tracking) and ancestor(repo, tip, tracking), 'integration-unverified',
            f'{tracking} does not contain {tip}; fetch the base branch')
    return tip


def home_actions(root: Path, repo: Path, name: str, checkout: dict, target: dict, current: str, dirty: list[str],
                 protected: list[str], candidates: list[dict], journal: dict | None) -> list[dict]:
    """Plan how a worktree reaches its home branch at the pinned tip. The plan of a started run stays."""
    home, tip = checkout['branch'], target['tip']
    delivered = {item['branch'] for item in candidates}
    require(home not in delivered, 'checkout-invalid', f'The home branch {home} is a delivered branch')
    require(not any(fnmatch.fnmatchcase(home, pattern) for pattern in protected),
            'branch-protected', f'The home branch {home} is protected')
    before = commit(repo, checkout['ref'])
    require(before, 'checkout-invalid', f'The home branch {home} is missing')
    require(ancestor(repo, before, tip), 'checkout-diverged',
            f'The home branch {home} at {before} cannot be fast-forwarded to {tip}')
    require(current == home or current in delivered, 'checkout-unowned',
            f'Current checkout is detached or unrelated; select {home} explicitly')
    require(not dirty or current == home and before == tip
            and all(owned_metadata_change(root, repo, path, journal) for path in dirty),
            'worktree-dirty', f'Unrelated tracked edits or unsafe checkout edits in {repo}')
    planned = {action['kind']: action for action in (journal or {}).get('actions', [])
               if action['kind'] in {'checkout', 'refresh'}}
    shared = {'repository': str(repo), 'branch': home, 'expected_tip': tip}
    if current != home:
        planned.setdefault('checkout', {'id': name + ':checkout', 'kind': 'checkout', **shared,
                                        'command': ['git', '-C', str(repo), 'switch', '--no-overwrite-ignore', home]})
    if before != tip:
        planned.setdefault('refresh', {'id': name + ':refresh', 'kind': 'refresh', **shared, 'before_tip': before,
                                       'command': ['git', '-C', str(repo), 'merge', '--ff-only', tip]})
    if current != home or before != tip:
        collisions = checkout_collisions(repo, tip)
        require(not collisions, 'checkout-path-collision', 'Checkout would overwrite ignored/untracked files: ' + ', '.join(collisions))
    return [planned[kind] for kind in ('checkout', 'refresh') if kind in planned]


def worktree_locations(repo: Path) -> dict[str, list[str]]:
    """Read the existing branch-to-checkout inventory without changing worktrees."""
    locations: dict[str, list[str]] = {}
    location = ''
    for line in git(repo, 'worktree', 'list', '--porcelain').splitlines():
        if line.startswith('worktree '):
            location = line[9:]
        elif line.startswith('branch refs/heads/'):
            require(location, 'worktree-unverified', 'Worktree branch has no recorded location')
            locations.setdefault(line[len('branch refs/heads/'):], []).append(location)
    return locations


def pristine_allocation_checkouts(repo: Path, branch: str, base: str) -> None:
    """A base ref cannot establish non-execution while its checkout contains work."""
    for location in worktree_locations(repo).get(branch, []):
        checkout = Path(location)
        require(checkout.is_absolute() and checkout.is_dir(), 'withdrawal-unresolved',
                'Allocated branch checkout is missing or invalid')
        require(git(checkout, 'rev-parse', '--show-toplevel') == str(checkout)
                and git(checkout, 'rev-parse', '--path-format=absolute', '--git-common-dir')
                == git(repo, 'rev-parse', '--path-format=absolute', '--git-common-dir')
                and git(checkout, 'symbolic-ref', '--quiet', 'HEAD', codes=(0, 1)) == 'refs/heads/' + branch
                and commit(checkout, 'HEAD') == base,
                'withdrawal-unresolved', 'Allocated branch checkout identity or HEAD changed')
        require(not git(checkout, 'status', '--porcelain', '-z', '--untracked-files=all'),
                'withdrawal-unresolved', 'Allocated branch checkout contains tracked or untracked work')


def permanent_units(task: Path, state: str, items: list[dict], inactive: set[str]) -> list[dict] | None:
    """Use the same plan order and ownership for readiness, cleanup and testing."""
    model = field(state, 'branch_model', top=True)
    if model in (None, 'per-leaf'):
        return None
    from composite_stack import resolve_stack
    try:
        stack = resolve_stack(text(task / 'plan.md'), state)
    except ValueError as error:
        raise Refusal('branch-evidence-missing', str(error)) from error
    require(model == stack.model == 'per-composite', 'branch-evidence-missing', 'Invalid branch model')
    indexed = {item['id']: item for item in items}
    units = []
    temporary = set()
    for owner in stack.order:
        members = [indexed[key] for key in stack.members[owner] if key not in inactive]
        if not members:
            continue
        unit = indexed[owner] if indexed[owner]['composite'] else members[0]
        branch = field(unit['body'], 'branch')
        for member in members:
            body = member['body']
            name = field(body, 'branch')
            if unit['composite']:
                require(name and name not in temporary and field(body, 'base_branch') == branch
                        and field(body, 'pr') == 'none', 'composite-incomplete',
                        f'{member["id"]}: invalid temporary branch or PR')
                temporary.add(name)
            else:
                require(name == branch, 'branch-evidence-missing', 'Shared branch membership changed')
        units.append(dict(unit, active=members))
    require(not temporary.intersection(field(unit['body'], 'branch') for unit in units),
            'composite-incomplete', 'Temporary branch also owns a delivery unit')
    return units


def first_parent_suffix(repo: Path, base: str, tip: str) -> list[str]:
    require(base and SHA.fullmatch(base) and commit(repo, base) == base,
            'original-sha-invalid', 'Missing or invalid first-parent base')
    commits = git(repo, 'rev-list', '--first-parent', '--reverse', base + '..' + tip).splitlines()
    require((not commits and base == commit(repo, tip)) or (commits and commit(repo, commits[0] + '^1') == base),
            'original-ancestry-invalid', f'{base} is not on the first-parent history of {tip}')
    return commits


def metadata_suffix(repo: Path, base: str, tip: str, paths: set[str]) -> None:
    for sha in first_parent_suffix(repo, base, tip):
        require(not commit(repo, sha + '^2') and metadata_only(repo, base, sha, paths),
                'original-ancestry-invalid', f'Unexpected change after reviewed tip: {sha}')
        base = sha


def original_members(repo: Path, unit: dict, candidate: dict, paths: set[str]) -> list[dict]:
    """Check historical child evidence using Git objects exclusively."""
    body = unit['body']
    tip = field(body, 'validated_tip')
    require('integration-validation: complete' in unit['header'].split(' | ') and tip in candidate['original_commits'],
            'composite-incomplete', 'Missing integrated review tip')
    metadata_suffix(repo, tip, candidate['original_tip'], paths)
    merges = []
    records = []
    for child in unit['active']:
        label = child['id']
        source = child['body']
        merge = field(source, 'merge_commit')
        parent = field(source, 'merge_base')
        base = field(source, 'base_commit')
        commits = delivery_commits(field(source, 'commits'), label)
        require(merge in candidate['original_commits'] and parent and SHA.fullmatch(parent)
                and git(repo, 'rev-list', '--parents', '-1', merge).split() == [merge, parent, commits[-1]]
                and first_parent_suffix(repo, base, commits[-1]) == commits
                and ancestor(repo, base, parent), 'original-ancestry-invalid',
                f'{label}: child does not match its merge parents')
        merges.append(merge)
        records.append(dict(leaf=label, base_commit=base, original_commits=commits, original_tip=commits[-1],
                            pr=field(body, 'pr'), base_branch=field(body, 'base_branch')))
    history = candidate['original_commits']
    require(merges == [sha for sha in history if sha in merges] and history.index(merges[-1]) <= history.index(tip),
            'composite-incomplete', 'Merged children do not match reviewed order')
    return records


def delivery_scope(root: Path, task: Path, state: str, evidence: dict, flow: str, *,
                   journal: dict | None = None) -> tuple[list[dict], dict]:
    items = blocks(state)
    inactive = inactive_fixes(state, task, items) if flow == 'full' else set()
    if flow == 'full' and any(item['composite'] for item in items) and current_verification_state(state):
        check_composite_bindings(root, task, state, items, inactive, journal, evidence=evidence)
    if flow == 'quick':
        delivery = section(state, '## Delivery')
        if delivery:
            items = [{'id': 'delivery', 'composite': False, 'body': delivery, 'header': ''}]
        else:
            # Optional additive evidence for manual quick work, never inferred branch ownership.
            rows = evidence.get('delivery_records', [])
            require(isinstance(rows, list) and rows, 'branch-evidence-missing', 'Quick delivery needs original-ref records in optional Delivery or explicit evidence')
            items = []
            for row in rows:
                require(isinstance(row, dict) and row.get('task_path') == str(task), 'branch-evidence-missing', 'Delivery receipt belongs to another task')
                require(dated(row.get('observed_at')) and row.get('provenance'), 'branch-evidence-missing', 'Delivery ownership receipt needs dated provenance')
                body = '\n'.join(f'  {key}: {value}' for key, value in row.items()
                                 if key in {'repo', 'branch', 'base_branch', 'base_commit', 'pr'})
                items.append({'id': row.get('id', 'delivery'), 'composite': False, 'header': '',
                              'body': body, 'commits': row.get('commits')})
    units = permanent_units(task, state, items, inactive) if flow == 'full' else None
    if units is not None:
        for unit in units:
            unit['marker'] = replay_marker(unit)
        if any(unit['marker'] for unit in units):
            receipt = evidence.get('replay_verification')
            if receipt is not None or not journal:
                replay_generation(task, state, receipt, publish=False)
                start = len(units) - len(receipt['stack'])
            else:
                start = next(i for i, unit in enumerate(units) if unit['marker'])
            for i, unit in enumerate(units):
                for member in ([unit] if unit['composite'] else unit['active']):
                    member['replay_start'] = i == start
                    member['integrated_prefix'] = i < start
        items = [dict(member, permanent=True) for unit in units
                 for member in ([unit] if unit['composite'] else unit['active'])] + [
                     item for item in items if item['id'] in inactive]
    specs = repository_specs(root, state, [item for item in items if item['id'] not in inactive])
    assigned: dict[str, list[dict]] = {item['name']: [] for item in specs}
    for item in items:
        if item['composite'] and not item.get('permanent'):
            continue
        if item['id'] in inactive:
            name, branch, base = withdrawal_allocation(state, item['body'])
            require(name in assigned, 'repository-set-invalid', 'Withdrawn fix routing is unresolved')
            if branch is not None:
                repo = Path(next(spec['path'] for spec in specs if spec['name'] == name))
                branch = valid_branch(repo, branch)
                allocated = git(repo, 'rev-parse', '--verify', '--quiet', 'refs/heads/' + branch, codes=(0, 1))
                require(allocated == base and commit(repo, base) == base, 'withdrawal-unresolved',
                        'Withdrawn allocated branch is missing or no longer at its recorded base')
                pristine_allocation_checkouts(repo, branch, base)
            continue
        name = field(item['body'], 'repo') or ('.' if len(specs) == 1 and specs[0]['name'] == '.' else None)
        require(name in assigned, 'repository-set-invalid', f'Leaf {item["id"]} is not assigned to the recorded repository set')
        assigned[name].append(item)
    return specs, assigned


def delivery_heads(evidence: dict, specs: list[dict]) -> dict[tuple[str, str], str]:
    rows = evidence.get('delivery_heads', [])
    require(isinstance(rows, list) and len(rows) <= 128, 'delivery-head-invalid',
            'delivery_heads must be a bounded array')
    result = {}
    for row in rows:
        require(isinstance(row, dict) and set(row) == {'repository', 'branch', 'head_sha'}
                and all(isinstance(value, str) for value in row.values())
                and row['repository'] in {spec['name'] for spec in specs} and SHA.fullmatch(row['head_sha']),
                'delivery-head-invalid', f'Invalid delivery_heads entry: {row!r}')
        key = (row['repository'], row['branch'])
        require(key not in result, 'delivery-head-invalid', f'Duplicate delivery_heads entry: {key}')
        result[key] = row['head_sha']
    return result


def metadata_only(repo: Path, before: str, after: str, paths: set[str]) -> bool:
    if before == after:
        return True
    if not commit(repo, before) or not ancestor(repo, before, after):
        return False
    trees = [git(repo, 'ls-tree', '-rz', '--full-tree', sha).split('\0') for sha in (before, after)]
    def product_entries(entries: list[str]) -> list[str]:
        return [entry for entry in entries if not (
            entry.startswith('100644 blob ') and entry.partition('\t')[2] in paths)]
    return product_entries(trees[0]) == product_entries(trees[1])


def metadata_scope(root: Path, task: Path, spec: Path, repo: Path, inventory: list[dict]) -> set[str]:
    paths = [task / name for name in ('state.md', 'state-archive.md', 'plan.md', 'description.md')]
    paths += [spec, *(root / row['path'] for row in inventory)]
    return {path.relative_to(repo).as_posix() for path in paths if path.is_relative_to(repo)}


SUPERSEDED = re.compile(r'restack \d{4}-\d\d-\d\d: merge history linearized; child commit and merge hashes superseded')
REPLAY = 'replay-verification-required'


def replay_marker(unit: dict) -> str | None:
    if not unit['composite']:
        return None
    value = field(unit['body'], 'restack_delivery')
    marker = None if value in (None, 'none') else value
    for child in unit['active']:
        notes = '\n'.join(re.findall(r'^  notes:([^\n]*(?:\n {4}[^\n]*)*)', child['body'], re.M))
        require(bool(SUPERSEDED.search(notes)) == bool(marker), REPLAY, 'Mixed child supersession evidence')
        if marker:
            require(field(child['body'], 'base_commit') == field(child['body'], 'merge_base')
                    and field(child['body'], 'merge_commit') not in
                    delivery_commits(field(unit['body'], 'commits'), unit['id']), REPLAY, 'Mixed generation')
            require(reviewed_leaf(child) and all(SHA.fullmatch(field(child['body'], key) or '')
                    for key in ('merge_base', 'merge_commit', 'base_commit')), REPLAY, 'Incomplete historical child')
            delivery_commits(field(child['body'], 'commits'), child['id'])
    if marker:
        require(SHA.fullmatch(field(unit['body'], 'validated_tip') or ''), REPLAY, 'Missing historical verdict')
        parts = marker.split(' ')
        require(len(parts) == 3 and all(SHA.fullmatch(part) for part in parts)
                and parts[1] == field(unit['body'], 'base_commit') and len(set(parts)) == 3,
                REPLAY, 'Invalid restack_delivery generation')
    return marker


def replay_units(task: Path, state: str) -> list[dict]:
    items = blocks(state)
    units = permanent_units(task, state, items, inactive_fixes(state, task, items))
    require(units and '- execution: complete' in section(state, '## Phases').splitlines(),
            REPLAY, 'Execution must be complete')
    for unit in units:
        require(all(reviewed_leaf(child) and field(child['body'], 'blocker') in (None, 'none')
                    for child in unit['active'])
                and (not unit['composite'] or ('integration-validation: complete' in unit['header']
                and 'rollup: done' in unit['header'] and field(unit['body'], 'blocker') == 'none')),
                REPLAY, 'Incomplete validation or active child work')
    return units


def replay_preflight(repo: Path, task: Path, evidence: dict | None = None) -> list[str]:
    """Check the original ranges before journal creation or patch comparison."""
    state = text(task / 'state.md')
    units = replay_units(task, state)
    require(git(repo, 'rev-parse', '--is-shallow-repository') == 'false', REPLAY, 'Shallow repository')
    for key in ('rebase.rebaseMerges', 'rebase.forkPoint', 'rebase.updateRefs'):
        setting = process(['git', 'config', '--type=bool', '--get', key], repo)
        require((setting.returncode == 1 and not setting.stderr and not setting.stdout) or
                (setting.returncode == 0 and setting.stdout.strip() == 'false'), REPLAY, key)
    paths = metadata_scope(repo, task, repo / (field(state, 'spec_path', top=True) or ''), repo, [])
    heads = delivery_heads(evidence or {}, [{'name': '.'}])
    order = []
    for unit in units:
        branch = valid_branch(repo, field(unit['body'], 'branch'))
        order.append(branch)
        candidate, = grouped_items(repo, [unit] if unit['composite'] else unit['active'])
        base, tip = candidate['base_commit'], candidate['original_tip']
        head = heads.pop(('.', branch), None)
        if head is not None:
            require(commit(repo, head) == head and commit(repo, head + '^') == tip,
                    REPLAY, 'Expected one metadata successor')
            metadata_suffix(repo, tip, head, paths)
            candidate['original_commits'].append(head)
            candidate['original_tip'] = tip = head
        require(first_parent_suffix(repo, base, tip) == candidate['original_commits']
                and commit(repo, 'refs/heads/' + branch) in (None, tip), REPLAY, branch)
        accepted = set()
        if unit['composite'] and not replay_marker(unit):
            for child in unit['active']:
                source = child['body']
                merge = field(source, 'merge_commit')
                second = delivery_commits(field(source, 'commits'), child['id'])[-1]
                require(merge and SHA.fullmatch(merge)
                        and field(source, 'merge_base') == field(source, 'base_commit')
                        and metadata_only(repo, second, merge, paths), REPLAY, f'Unsafe merge {merge}')
                accepted.add(merge)
            original_members(repo, unit, candidate, paths)
        for merge in git(repo, 'rev-list', '--merges', base + '..' + tip).splitlines():
            require(merge in accepted, REPLAY, f'Unsupported merge {merge}')
    require(not heads, REPLAY, 'Unknown metadata branch')
    return order


def replay_binding(repo: Path, task: Path, branch: str, marker: str) -> str:
    """Compute local evidence without consulting old refs, journals or hosting."""
    return replay_subject(repo, task, branch, marker, text(task / 'state.md'))


def pending_replay_binding(repo: Path, task: Path, branch: str, marker: str, pending: str,
                           evidence: dict | None = None) -> str:
    """Verify the projected delivery delta without writing tracked state."""
    original = text(task / 'state.md')
    before = replay_units(task, original)
    after = replay_units(task, pending)
    require([unit['id'] for unit in before] == [unit['id'] for unit in after],
            REPLAY, 'Changed delivery order')
    heads = delivery_heads(evidence or {}, [{'name': '.'}])
    paths = metadata_scope(repo, task, repo / (field(original, 'spec_path', top=True) or ''), repo, [])
    changed = set()
    children = set()
    previous = None
    for prior, unit in zip(before, after):
        if prior == unit:
            require(previous is None, REPLAY, 'Incomplete pending suffix')
            continue
        name = field(prior['body'], 'branch')
        changed.add(unit['id'])
        base = field(unit['body'], 'base_commit')
        target = valid_branch(repo, field(unit['body'], 'base_branch'))
        tip = commit(repo, 'refs/heads/' + valid_branch(repo, name))
        require(tip and first_parent_suffix(repo, base, tip)
                == delivery_commits(field(unit['body'], 'commits'), name)
                and not git(repo, 'rev-list', '--merges', base + '..' + tip), REPLAY, 'Incorrect pending range')
        if previous:
            require((target, base) == previous, REPLAY, 'Incorrect pending predecessor')
        else:
            target_tip = commit(repo, 'refs/heads/' + target)
            require(target_tip, REPLAY, 'Missing target')
            first_parent_suffix(repo, base, target_tip)
        previous = name, tip
        if unit['composite']:
            children.update(child['id'] for child in unit['active'])
            old = delivery_commits(field(prior['body'], 'commits'), name)[-1]
            head = heads.get(('.', name), old)
            if head != old:
                require(commit(repo, head + '^') == old, REPLAY, 'Wrong original delivery head')
                metadata_suffix(repo, old, head, paths)
            require((replay_marker(unit) or '').split(' ')[0] == head, REPLAY, 'Wrong original tip')

    def protected(value: str) -> str:
        result = []
        key = None
        for line in value.splitlines():
            match = re.match(r'^(?:\[composite\] )?(T-\d+[a-z]?(?:-fix-[a-z0-9-]+)?) \|', line)
            if match or line.startswith('#'):
                key = match[1] if match else None
            if key in changed and re.match(r'^  (base_branch|base_commit|commits|restack_delivery):', line):
                continue
            if key in children and SUPERSEDED.search(line):
                line = SUPERSEDED.sub('', line).rstrip('; ')
                if line in ('', '  notes:'):
                    continue
            if key in changed and re.search(r'restack \d{4}-\d\d-\d\d: prior hashes superseded$', line):
                line = line.rsplit('restack ', 1)[0].rstrip('; ')
                if line in ('', '  notes:'):
                    continue
            result.append(line)
        return '\n'.join(result)

    require(changed and protected(original) == protected(pending), REPLAY, 'Pending delta changed protected state')
    return replay_subject(repo, task, branch, marker, pending)


def replay_subject(repo: Path, task: Path, branch: str, marker: str, state: str) -> str:
    matches = [unit for unit in replay_units(task, state) if field(unit['body'], 'branch') == branch]
    require(len(matches) == 1 and marker and replay_marker(matches[0]) == marker, REPLAY, 'Marker mismatch')
    old, base, tip = marker.split()
    reviewed = field(matches[0]['body'], 'validated_tip')
    if old != reviewed:
        # A completed local replay retains its marker even when Git prunes the
        # historical review and metadata successor. Never ignore available proof.
        require(len(old) == len(tip) and old != '0' * len(tip), REPLAY, 'Invalid previous tip')
        for child in matches[0]['active']:
            body = child['body']
            require(old not in (field(body, 'base_commit'), field(body, 'merge_commit'))
                    and old not in delivery_commits(field(body, 'commits'), child['id']),
                    REPLAY, 'Previous tip contradicts child history')
        # A retained reviewed merge alone cannot prove ancestry of a pruned successor.
        if git(repo, 'rev-parse', '--verify', '--quiet', old + '^{object}', codes=(0, 1)):
            paths = metadata_scope(repo, task, repo / (field(state, 'spec_path', top=True) or ''), repo, [])
            require(commit(repo, old) == old, REPLAY, 'Unverified previous tip')
            metadata_suffix(repo, reviewed, old, paths)
    require(not git(repo, 'rev-list', '--merges', base + '..' + tip)
            and commit(repo, 'refs/heads/' + valid_branch(repo, branch)) == tip
            and first_parent_suffix(repo, base, tip) == delivery_commits(field(matches[0]['body'], 'commits'), branch)
            and not dirty_paths(repo), REPLAY, 'Replay checkout changed')
    items = blocks(state)
    return composite_subject(repo, task, state, matches[0], {item['id']: item for item in items},
                             inactive_fixes(state, task, items))[0]


def replay_checks(record: object, tip: str) -> None:
    parsed = recorded_verification('verification-record: ' + json.dumps(record), required=True)
    require(parsed['source_tips'] == {'.': tip}, REPLAY, 'Wrong replay verification tip')


def replay_generation(task: Path, state: str, receipt: dict, *, publish: bool) -> dict:
    """Match one contiguous pending suffix, preserving historical integrated units."""
    require(isinstance(receipt, dict) and receipt.get('task_path') == str(task)
            and isinstance(receipt.get('stack'), list) and receipt['stack']
            and isinstance(receipt.get('composites'), list), REPLAY, 'Missing replay generation')
    if publish:
        require(receipt.get('publication_authorized') is True, 'replay-publication-not-authorized',
                'replay-publication-not-authorized')
    units = replay_units(task, state)
    start = len(units) - len(receipt['stack'])
    require(start >= 0, REPLAY, 'Invalid pending stack')
    rows = iter(receipt['composites'])
    result = {}
    for index, unit in enumerate(units):
        marker = replay_marker(unit)
        if index < start:
            require(not marker, REPLAY, 'Skipped replayed unit')
            continue
        body = unit['body']
        branch = field(body, 'branch')
        base = field(body, 'base_commit')
        tip = marker.split()[2] if marker else delivery_commits(field(body, 'commits'), branch)[-1]
        entry = receipt['stack'][index - start]
        require(entry == dict(branch=branch, base_commit=base, tip=tip)
                and (index == start or base == receipt['stack'][index - start - 1]['tip']),
                REPLAY, 'Replay stack mismatch')
        if unit['composite']:
            row = next(rows, None)
            require(marker and isinstance(row, dict) and row.get('branch') == branch
                    and row.get('restack_delivery') == marker and row.get('verdict') == 'passed'
                    and isinstance(row.get('integration_binding'), str), REPLAY, 'Missing current composite review')
            replay_checks(row.get('verification'), tip)
            result[branch] = row
    require(len(receipt['composites']) == len(result), REPLAY, 'Extra review')
    replay_checks(receipt.get('task'), receipt['stack'][-1]['tip'])
    return result


def replay_publication(repo: Path, task: Path, journal: dict, receipt: dict,
                       refs: dict, pulls: list[dict]) -> dict:
    """Return one next action per branch only after checking the whole batch."""
    require(isinstance(journal, dict) and journal.get('publication_authorized') is True,
            'replay-publication-not-authorized', 'replay-publication-not-authorized')
    try:
        state = text(task / 'state.md')
        reviews = replay_generation(task, state, receipt, publish=True)
        require(journal['task_path'] == str(task) and journal['schema_version'] == 1
                and journal['repository_common_dir'] == git(repo, 'rev-parse', '--path-format=absolute', '--git-common-dir')
                and journal['order'] == [entry['branch'] for entry in receipt['stack']], REPLAY, 'Journal mismatch')
        planned, base = journal['target']['branch'], journal['target']['sha']
        first_parent_suffix(repo, base, commit(repo, 'refs/heads/' + valid_branch(repo, planned)) or '')
        stack = replay_units(task, state)
        units = stack[-len(receipt['stack']):]
        prior_branch = (field(stack[-len(units)-1]['body'], 'branch')
                        if len(stack) > len(units) else planned)
        actions = {}
        for unit, entry in zip(units, receipt['stack']):
            branch, tip = entry['branch'], entry['tip']
            row = journal['branches'][branch]
            old, stage = row['expected_remote_tip'], row['publication_stage']
            require(SHA.fullmatch(row['original_base_commit']) and SHA.fullmatch(row['original_tip'])
                    and commit(repo, row['original_tip']) == row['original_tip']
                    and first_parent_suffix(repo, row['original_base_commit'], row['original_tip'])
                    and old in ('absent', row['original_tip'])
                    and first_parent_suffix(repo, base, tip)
                    == delivery_commits(field(unit['body'], 'commits'), branch)
                    and not git(repo, 'rev-list', '--merges', base + '..' + tip),
                    REPLAY, 'Invalid replay history or lease')
            url = row['pr_url']
            require(entry['base_commit'] == base and row['planned_base'] == planned
                    and field(unit['body'], 'base_branch') == planned
                    and field(unit['body'], 'pr') == (url or 'none')
                    and row['replayed_tip'] == tip and commit(repo, 'refs/heads/' + valid_branch(repo, branch)) == tip
                    and (old == 'absent' or SHA.fullmatch(old))
                    and stage in ('pending', 'push-intent', 'pushed', 'complete'), REPLAY, 'Branch mismatch')
            if branch in reviews:
                marker = reviews[branch]['restack_delivery']
                original = first_parent_suffix(repo, row['original_base_commit'], row['original_tip'])
                merges = [field(child['body'], 'merge_commit') for child in unit['active']]
                require([sha for sha in original if sha in merges] == merges, REPLAY, 'Incorrect original merge range')
                first_base = field(unit['active'][0]['body'], 'base_commit')
                paths = metadata_scope(repo, task, repo / (field(state, 'spec_path', top=True) or ''), repo, [])
                metadata_suffix(repo, row['original_base_commit'], first_base, paths)
                require(marker.split()[0] == row['original_tip'] and
                        row['integration_binding'] == reviews[branch]['integration_binding']
                        == replay_binding(repo, task, branch, marker), REPLAY, 'Subject mismatch')
            current = refs[branch]
            changing = False
            observed = [pull for pull in pulls if pull['head_ref'] == branch and pull['state'] == 'OPEN']
            if url is None:
                require(not observed, REPLAY, 'Unrecorded open PR for ' + branch)
            else:
                matches = [pull for pull in pulls if pull['url'] == url]
                require(observed == matches, REPLAY, 'Unrecorded or ambiguous PR')
                require(PR_URL.fullmatch(url) and len(matches) == 1, REPLAY, 'Ambiguous PR')
                pull = matches[0]
                require(pull['state'] == 'OPEN' and pull['head_ref'] == branch and pull['repository'] == str(repo)
                        and type(pull['draft']) is bool and pull['base_ref'], REPLAY, 'PR changed')
                changing = pull['base_ref'] != planned
                require(not changing or pull['draft'], 'ready-pr-base-change',
                        f"ready-pr-base-change {url} {pull['base_ref']} -> {planned}")
                require(not changing or pull['base_ref'] == row.get('prior_base', prior_branch),
                        REPLAY, 'Draft base changed since capture')
                require(pull['head_sha'] == current or (stage == 'push-intent' and current == tip
                        and pull['head_sha'] == old), REPLAY, 'PR head changed')
            if stage == 'push-intent' and current == tip:
                action = 'pushed'
            elif stage in ('pending', 'push-intent'):
                require(current == old, REPLAY, 'Lease changed')
                action = 'push-intent' if stage == 'pending' else 'push'
            else:
                require(current == tip and (not changing or stage == 'pushed'), REPLAY, 'Published ref changed')
                action = 'retarget' if changing else 'complete'
            actions[branch] = action
            prior_branch = planned = branch
            base = tip
        return actions
    except (KeyError, TypeError, ValueError, Refusal) as error:
        if isinstance(error, Refusal) and error.check in ('ready-pr-base-change', 'replay-publication-not-authorized'):
            raise
        raise Refusal(REPLAY, f'{REPLAY}: {error}') from error


def branch_candidates(root: Path, task: Path, spec: Path, entry: dict, items: list[dict],
                      protected: list[str], heads: dict, inventory: list[dict], integration_tip: str | None) -> list[dict]:
    repo = Path(entry['path'])
    require(items, 'branch-evidence-missing', f'{repo}: no original branch evidence')
    candidates = grouped_items(repo, items)
    units = {item['id']: item for item in items if item.get('permanent')}
    predecessor = None
    for candidate in candidates:
        branch = candidate['branch']
        require(not any(fnmatch.fnmatchcase(branch, pattern) for pattern in protected),
                'branch-protected', f'{repo}:{branch} is protected')
        label = f'{entry["name"]}:{branch}'
        recorded = candidate['original_tip']
        head = heads.pop((entry['name'], branch), None)
        if head is not None:
            require(commit(repo, head) == head and commit(repo, head + '^') == recorded
                    and not commit(repo, head + '^2')
                    and metadata_only(repo, recorded, head, metadata_scope(root, task, spec, repo, inventory)),
                    'delivery-head-invalid', f'delivery_heads[{label}].head_sha must be one task metadata commit following commits ({recorded})')
            candidate['original_commits'].append(head)
            candidate['original_tip'] = head
        if units:
            unit = units[candidate['leaf']]
            paths = metadata_scope(root, task, spec, repo, inventory)
            base = candidate['base_commit']
            if unit.get('replay_start'):
                predecessor = None
            expected_branch = predecessor['branch'] if predecessor else entry['base_branch']
            require(field(unit['body'], 'base_branch') == expected_branch,
                    'original-ancestry-invalid', f'{branch}: incorrect stack predecessor')
            if predecessor:
                metadata_suffix(repo, base, predecessor['original_tip'], paths)
            else:
                require(integration_tip and commit(repo, integration_tip) == integration_tip,
                        'integration-unverified', 'Missing verified integration tip')
                first_parent_suffix(repo, base, integration_tip)
            require(first_parent_suffix(repo, base, candidate['original_tip']) == candidate['original_commits'],
                    'original-ancestry-invalid', f'{branch}: incomplete first-parent history')
            if unit.get('marker'):
                tip = unit['marker'].split()[2]
                require(tip in candidate['original_commits'] and not git(repo, 'rev-list', '--merges',
                        base + '..' + tip), REPLAY, 'Invalid linearized range')
                metadata_suffix(repo, tip, candidate['original_tip'], paths)
                candidate['members'] = [dict(candidate['members'][0], leaf=child['id']) for child in unit['active']]
            elif unit['composite']:
                candidate['members'] = original_members(repo, unit, candidate, paths)
            candidate['base_branch'] = expected_branch
            predecessor = candidate
        candidate['local_ref'] = ref = 'refs/heads/' + branch
        local_tip = commit(repo, ref)
        require(local_tip is None or local_tip == candidate['original_tip'], 'branch-tip-changed',
                f'{repo}:{ref} tip {local_tip} differs from recorded commits/delivery_heads {candidate["original_tip"]}')
    return candidates


def check_verification_sources(record: dict, root: Path, task: Path, spec: Path,
                               repositories: list[dict], inventory: list[dict]) -> None:
    tips = record['source_tips']
    require(set(tips) == {repo['name'] for repo in repositories}, 'validation-evidence-missing',
            f'{task / "state.md"}: verification-record.source_tips must cover exactly the recorded repositories')
    for entry in repositories:
        repo = Path(entry['path'])
        verified = tips[entry['name']]
        expected = entry['candidates'][-1]['original_tip']
        if 'base_branch' in entry['candidates'][-1]:
            metadata_suffix(repo, verified, expected, metadata_scope(root, task, spec, repo, inventory))
        require(commit(repo, verified) == verified
                and metadata_only(repo, verified, expected, metadata_scope(root, task, spec, repo, inventory)),
                'validation-evidence-missing',
                f'{task / "state.md"}: verification-record.source_tips[{entry["name"]}] {verified} does not verify delivery head {expected}')


def verify_stack_retarget(repo: Path, common: Path, task: Path, spec: Path, target: dict,
                          candidate: dict, previous: dict | None, actual: dict) -> None:
    """Verify the original PR base, authorized retarget and actual two-parent merge."""
    def check(condition: object) -> None:
        require(condition, 'pr-state-mismatch', 'Permanent PR base changed without verified retarget')

    check(previous is not None and previous['branch'] == candidate['base_branch'])
    verify_merged_pull(repo, candidate, target, actual)
    predecessor = previous['pr_receipt']
    check(predecessor and predecessor['state'] == 'MERGED')
    verify_merged_pull(repo, previous, target, predecessor)
    match = PR_URL.fullmatch(actual['url'])
    check(match and spec.is_relative_to(repo))
    origin, number = match[1].casefold(), int(match[2])
    branch, head = candidate['branch'], candidate['original_tip']
    destination, original = target['branch'], candidate['base_branch']
    merge = actual['merge_commit']
    parents = git(repo, 'rev-list', '--parents', '-n', '1', merge).split()
    check(len(parents) == 3 and parents[2] == head and ancestor(repo, predecessor['merge_commit'], parents[1]))
    tree = git(repo, 'rev-parse', merge + '^{tree}')
    expected = dict(repository=origin, number=number, branch=branch, head=head, draft=False)
    transfer = dict(expected, base=destination, state='open')
    records = []
    for path in safe_path(common / 'orchestrail-delivery').glob('*.json'):
        if not re.fullmatch(r'[0-9a-f]{64}', path.stem):
            continue
        record = read_json(path)
        identity = record.get('identity')
        if not isinstance(identity, dict) or any(identity.get(k) != v for k, v in
                dict(origin=origin, spec=spec.relative_to(repo).as_posix(), base=destination).items()):
            continue
        key = json.dumps(identity, sort_keys=True, separators=(',', ':')).encode()
        check(path.stem == hashlib.sha256(key).hexdigest())
        if record.get('stage') in ('finalization', 'closure', 'complete'):
            records.append(record)
    check(len(records) == 1)
    record = records[0]
    check(record.get('schema_version') == 1 and record.get('root') == str(repo)
          and not record.get('pending_provider_effects'))
    try:
        rows = record['receipts']
        dev, = [row['evidence'] for row in rows if row['stage'] == 'development']
        check(dev['task'] == str(task) and dev['readiness']['status'] == 'ready')
        ready, = dev['readiness']['repositories']
        check(ready['path'] == str(repo) and ready['base_branch'] == destination)
        index, = [i for i, unit in enumerate(dev['stack']) if unit['pull']['number'] == number]
        unit = dev['stack'][index]
        check(index > 0 and unit['target'] == destination and unit['pull'] == dict(
            expected, base=original, state='open', merge_commit=None, merged_at=None))
        frozen = ready['candidates'][index]
        check(frozen['branch'] == branch and frozen['original_tip'] == head and frozen['pr'] == candidate['pr']
              and frozen['base_commit'] == candidate['base_commit'] and frozen['pr_receipt']['state'] == 'OPEN'
              and frozen['pr_receipt']['head_sha'] == head and frozen['pr_receipt']['base_ref'] == original)
        merges = [row for row in rows if row['stage'] == 'integration']
        check(len(merges) == len(dev['stack']) == len(ready['candidates']))
        prior = PR_URL.fullmatch(predecessor['url'])
        check(prior and prior[1].casefold() == origin)
        prior_id = dict(repository=origin, number=int(prior[2]), branch=previous['branch'],
                        head=previous['original_tip'], draft=False)
        prior_pull = dev['stack'][index-1]['pull']
        prior_result = merges[index-1]['evidence']
        check(prior_pull == dict(prior_id, base=previous['base_branch'], state='open',
                                 merge_commit=None, merged_at=None))
        check(all(prior_result[k] == v for k, v in dict(prior_id, base=destination, state='merged',
                  merge_commit=predecessor['merge_commit'], accepted_target=predecessor['merge_commit'],
                  merged_at=predecessor['merged_at']).items()))
        intent, result = merges[index]['intent'], merges[index]['evidence']
        check(intent['retarget'] == transfer == result['retarget'] and intent['original_base'] == original
              and intent['destination'] == destination and intent['head'] == head and intent['number'] == number
              and intent['target_tip'] == parents[1] and intent['expected_tree'] == tree)
        check(all(result[k] == v for k, v in dict(expected, base=destination, state='merged',
                  merge_commit=merge, accepted_target=merge, merged_at=actual['merged_at']).items()))
    except (KeyError, TypeError, ValueError, IndexError):
        check(False)


def check_pr_head(candidate: dict, receipt: dict) -> None:
    require(receipt['head_ref'] == candidate['branch'], 'pr-head-mismatch',
            f'{candidate["pr"]}: headRefName {receipt["head_ref"]} differs from branch {candidate["branch"]}')
    require(receipt['head_sha'] == candidate['original_tip'], 'pr-head-mismatch',
            f'{candidate["pr"]}: headRefOid {receipt["head_sha"]} differs from recorded commits/delivery_heads {candidate["original_tip"]}')


def stack_merge_head(repo: Path, head: object, original_tip: str, other_tips: dict[str, str],
                     integration_tip: str, state: str | None = None) -> dict | str:
    """Decide whether an advanced head only merges recorded stack branches onto the original tip.

    other_tips maps the branch of every other candidate in the same repository to its
    original tip. Returns the accepted chain merges and brought-in branches, or the
    failure phrase of the first unmet condition. state is given for pull request heads only.
    """
    if state is not None and state != 'MERGED':
        return 'pull request is not merged'
    if not isinstance(head, str) or not SHA.fullmatch(head) or commit(repo, head) != head:
        return 'head object is unavailable'
    path = [line.split() for line in git(repo, 'rev-list', '--first-parent', '--parents',
                                         original_tip + '..' + head).splitlines()]
    chained = all(len(row) == 3 and row[1] == below[0] for row, below in zip(path, path[1:]))
    if not path or not chained or len(path[-1]) != 3 or path[-1][1] != original_tip:
        return 'head is not a merge-only first-parent descendant of the recorded tip'
    brought_in: set[str] = set()
    for merge, first, second in path:
        branches = {branch for branch, tip in other_tips.items()
                    if ancestor(repo, tip, second) and not ancestor(repo, tip, first)}
        if not branches:
            return f'merge {merge} brings in no other recorded branch'
        brought_in |= branches
    unrecorded = git(repo, 'rev-list', '--topo-order', '--parents', head, '--not', original_tip,
                     *other_tips.values()).splitlines()
    offending = next((row.split()[0] for row in unrecorded if len(row.split()) != 3), None)
    if offending is not None:
        return f'unrecorded commit {offending}'
    if not ancestor(repo, head, integration_tip):
        return 'head is not reachable from integration'
    return {'head_sha': head, 'chain_merges': [row[0] for row in path], 'brought_in': sorted(brought_in)}


def merged_pr_head(repo: Path, candidate: dict, receipt: dict, other_tips: dict[str, str],
                   integration_tip: str) -> dict | None:
    """Check a post-merge receipt head; return its stack-merge entry when the head advanced."""
    try:
        check_pr_head(candidate, receipt)
        return None
    except Refusal as error:
        if receipt['head_ref'] != candidate['branch']:
            raise
        accepted = stack_merge_head(repo, receipt['head_sha'], candidate['original_tip'], other_tips,
                                    integration_tip, receipt['state'])
        if isinstance(accepted, str):
            raise Refusal(error.check, error.reason + '; ' + accepted) from None
    return {'source': 'pull-request', 'reference': receipt['url'], **accepted}


def pre_review(root: Path, task: Path, spec: Path, evidence: dict) -> dict:
    state = text(task / 'state.md')
    manifest(task)
    validation_info = validation(state, task, canonical=True, evidence=evidence)
    validation_info.pop('retroactive_bindings', None)
    validation_info.pop('composite_bindings', None)
    specs, assigned = delivery_scope(root, task, state, evidence, validation_info['flow'])
    inventory = validate_inventory(root, evidence.get('knowledge_inventory', []), specs)
    heads = delivery_heads(evidence, specs)
    index_observations({'knowledge_files': inventory, 'repositories': specs}, git)
    repositories = []
    for entry in specs:
        repo = Path(entry['path'])
        require(repo.is_dir() and git(repo, 'rev-parse', '--show-toplevel') == str(repo),
                'repository-set-invalid', f'Recorded repository is unavailable at {repo}')
        base = valid_branch(repo, entry['base_branch'])
        refs, remote_default = remote_refs(repo)
        configured = git(repo, 'config', '--get-all', 'orchestrail.protectedBranch', codes=(0, 1)).splitlines()
        protected = ['main', 'master', 'release/*', base, *configured, *([remote_default] if remote_default else [])]
        candidates = branch_candidates(root, task, spec, entry, assigned[entry['name']], protected, heads,
                                       inventory, refs.get('refs/heads/' + base))
        prefix = {field(item['body'], 'branch') for item in assigned[entry['name']] if item.get('integrated_prefix')}
        for candidate in candidates:
            branch = candidate['branch']
            label = f'{task / "state.md"}:{branch}'
            members = candidate['members']
            references = {member['pr'] for member in members if member['pr'] and member['pr'] != 'none'}
            require(len(references) == 1 and PR_URL.fullmatch(next(iter(references))),
                    'pr-authority-unverified', f'{label} pr: use one canonical GitHub pull request URL per branch')
            candidate['pr'] = next(iter(references))
            expected_base = candidate.get('base_branch') or next(member['base_branch'] for member in members if member['base_commit'] == candidate['base_commit'])
            valid_branch(repo, expected_base)
            try:
                receipt = pr_evidence(root, repo, candidate, {'branch': expected_base}, evidence, proof_required=False)
            except Refusal as error:
                raise Refusal(error.check, f'{label} pr: {error.reason}') from error
            check_pr_head(candidate, receipt)
            if branch in prefix:
                target = {'branch': expected_base, 'tip': refs['refs/heads/' + base]}
                verify_merged_pull(repo, candidate, target, receipt)
                continue
            require(receipt['state'] == 'OPEN' and receipt['base_ref'] == expected_base, 'pr-state-mismatch',
                    f'{candidate["pr"]}: state/baseRefName must be OPEN/{expected_base}')
            ref = candidate['local_ref']
            require(refs.get(ref) == candidate['original_tip'], 'remote-tip-changed',
                    f'{repo}:{ref} remote tip differs from recorded commits/delivery_heads {candidate["original_tip"]}')
            expected_commits = git(repo, 'rev-list', '--reverse', '--first-parent',
                                   candidate['base_commit'] + '..' + candidate['original_tip']).splitlines()
            require(candidate['original_commits'] == expected_commits, 'original-ancestry-invalid',
                    f'{label} commits: recorded SHAs do not cover the branch range from base_commit to headRefOid')
            candidate['pr_receipt'] = receipt
        repositories.append({**entry, 'candidates': [c for c in candidates if c['branch'] not in prefix]})
    require(not heads, 'delivery-head-invalid', f'delivery_heads contains unrecorded branches: {sorted(heads)}')
    record = validation_info['recorded_verification']
    if any(unit.get('marker') for units in assigned.values() for unit in units):
        receipt = evidence.get('replay_verification')
        replay_generation(task, state, receipt, publish=True)
        record = receipt['task']
    check_verification_sources(record, root, task, spec, repositories, inventory)
    return {'schema_version': 1, 'command': 'pre-review', 'status': 'ready', 'complete': False,
            'resolution': {'task_path': str(task), 'spec_path': str(spec)}, 'repositories': repositories,
            'knowledge_inventory': inventory, 'checked_source_tips': record['source_tips']}


def assess(root: Path, task: Path, spec: Path, evidence: dict, journal: dict | None = None) -> dict:
    state = text(task / 'state.md')
    manifest(task)
    validation_info = validation(state, task, journal=journal, evidence=evidence)
    retroactive_bindings = validation_info.pop('retroactive_bindings', [])
    composite_bindings = validation_info.pop('composite_bindings', [])
    specs, assigned = delivery_scope(root, task, state, evidence, validation_info['flow'], journal=journal)
    checkout = recorded_checkout(root, specs, Path(journal['spec_original']) if journal else spec, journal)
    # In the worktree of a specification the pinned base has the files, which the start of the run checks.
    inventory = validate_inventory(root, evidence.get('knowledge_inventory', []), specs,
                                   (lambda name: b'') if checkout else None)
    if journal:
        bound = journal.get('delivery_heads', [])
        require(evidence.get('delivery_heads', bound) == bound, 'delivery-head-invalid',
                'delivery_heads differs from the original journal binding')
        evidence = {**evidence, 'delivery_heads': bound}
    heads = delivery_heads(evidence, specs)
    original_task, original_spec = (Path(journal['task_original']), Path(journal['spec_original'])) if journal else (task, spec)
    metadata_inventory = journal.get('knowledge_files', []) if journal else inventory
    repositories: list[dict] = []
    actions: list[dict] = []
    rebindings: list[dict] = []
    for entry in specs:
        repo = safe_path(Path(entry['path']), root)
        require(repo.is_dir(), 'repository-unavailable', f'Missing repository {repo}')
        toplevel, shallow, common_name, gitdir_name = repository_layout(repo)
        require(toplevel == str(repo), 'repository-set-invalid', 'Recorded repository path is not its root')
        require(shallow == 'false', 'integration-unverified', 'Shallow ancestry is not sufficient evidence')
        common = safe_path(Path(common_name))
        gitdir = safe_path(Path(gitdir_name))
        for marker in ('MERGE_HEAD', 'CHERRY_PICK_HEAD', 'REVERT_HEAD', 'BISECT_LOG', 'rebase-merge', 'rebase-apply'):
            require(not (gitdir / marker).exists(), 'operation-in-progress', f'Unfinished Git operation: {marker}')
        require(not (common / 'info/grafts').exists(), 'integration-unverified', 'Grafted ancestry is not authoritative')
        dirty = dirty_paths(repo)
        base = valid_branch(repo, entry['base_branch'])
        integration_ref = 'refs/heads/' + base
        previous_repository = next((item for item in (journal or {}).get('repositories', []) if item['path'] == str(repo)), {})
        # The worktree of a specification does not use the local base branch, which may be behind.
        integration_tip = None if checkout else commit(repo, integration_ref)
        local_integration_tip = integration_tip
        require(checkout or integration_tip, 'integration-unverified', f'Intended integration branch {base} is missing')
        transport = remote_identity(repo)
        bound = transport
        renamed: frozenset[str] = frozenset()
        if journal:
            original = [item for item in journal['repositories'] if item['path'] == str(repo)]
            require(len(original) == 1 and isinstance(original[0].get('remote_identity'), dict),
                    'remote-identity-changed', 'Original configured and effective remote destinations are not bound')
            # The original binding is never rewritten; a verified hosting rename is recorded beside it.
            bound = original[0]['remote_identity']
            chain = rebinding_chain(journal, str(repo), bound)
            accepted = [bound, *(row['to'] for row in chain)]
            if transport not in accepted:
                rebinding = verify_rebinding(repo, accepted[-1], transport, chain[0]['repository_id'] if chain else None)
                rebindings.append(rebinding)
                chain.append(rebinding)
            renamed = frozenset(name.casefold() for row in chain for name in (row['from_identity'], row['to_identity']))
        refs, remote_default = remote_refs(repo)
        require(remote_identity(repo) == transport, 'remote-identity-changed', 'Remote destinations changed while observing integration')
        remote_configured = remote_default is not None
        refresh = False
        if checkout:
            integration_tip = pinned_tip(repo, base, refs.get(integration_ref),
                                         previous_repository['integration']['tip'] if previous_repository else None)
        elif remote_configured:
            advertised_tip = refs.get(integration_ref)
            require(advertised_tip and commit(repo, advertised_tip) == advertised_tip, 'integration-object-unavailable', 'Fetch the exact advertised integration commit explicitly before preparing')
            if advertised_tip != integration_tip:
                require(ancestor(repo, integration_tip, advertised_tip), 'integration-diverged', 'Local intended integration branch has diverged from live remote')
                require(git(repo, 'config', '--get', 'branch.' + base + '.remote', codes=(0, 1)) == 'origin'
                        and git(repo, 'config', '--get', 'branch.' + base + '.merge', codes=(0, 1)) == integration_ref,
                        'integration-upstream-unknown', 'FF refresh requires the exact existing origin/integration upstream')
                integration_tip = advertised_tip
                refresh = True
        configured = git(repo, 'config', '--get-all', 'orchestrail.protectedBranch', codes=(0, 1)).splitlines()
        protected = list(dict.fromkeys(['main', 'master', 'release/*', base, *configured, *([remote_default] if remote_default else [])]))
        current = git(repo, 'symbolic-ref', '--quiet', '--short', 'HEAD', codes=(0, 1))
        locations = worktree_locations(repo)
        target = {'branch': base, 'ref': integration_ref, 'tip': integration_tip}
        candidates = branch_candidates(root, original_task, original_spec, entry,
                                       assigned[entry['name']], protected, heads, metadata_inventory, integration_tip)
        for candidate in candidates:
            branch = candidate['branch']
            ref = candidate['local_ref']
            original_tip = candidate['original_tip']
            require(not any(Path(path) != repo for path in locations.get(branch, [])), 'branch-in-worktree', f'{branch} is checked out in another worktree')
            remote_tip = refs.get(ref)
            previous: dict | None = None
            if journal:
                matches = [candidate for repository in journal['repositories'] if repository['path'] == str(repo)
                           for candidate in repository['candidates'] if candidate['branch'] == branch]
                require(len(matches) == 1, 'protected-content-changed', 'Original branch set changed')
                previous = matches[0]
                require(previous['original_tip'] == original_tip, 'protected-content-changed',
                        f'{ref} original tip differs from the journal binding')
            expected_remote = previous['expected_remote_tip'] if previous else remote_tip
            require(remote_tip is None or remote_tip == expected_remote, 'remote-tip-changed', f'Current remote {ref} differs from recorded expected tip')
            other_tips = {other['branch']: other['original_tip'] for other in candidates if other is not candidate}
            stack_merge_heads = []
            if expected_remote is not None and expected_remote != original_tip:
                # A first observation or a kept journal binding is re-verified on every assessment.
                accepted = stack_merge_head(repo, expected_remote, original_tip, other_tips, integration_tip)
                if isinstance(accepted, str):
                    raise Refusal('remote-tip-changed', f'Remote {ref} has unrelated work; {accepted}')
                stack_merge_heads.append({'source': 'remote', 'reference': ref, **accepted})
            recorded_prs = [member['pr'] for member in candidate['members'] if member['pr']]
            if 'base_branch' in candidate:
                require(len(set(recorded_prs) - {'none'}) <= 1 and
                        all(pr == 'none' or PR_URL.fullmatch(pr) for pr in recorded_prs),
                        'pr-authority-unverified', 'A permanent branch can have only one canonical PR')
            selected_pr = next((pr for pr in reversed(recorded_prs) if pr.casefold() != 'none'),
                               recorded_prs[-1] if recorded_prs else None)
            candidate.update(expected_tip=original_tip, remote='origin' if remote_configured else None,
                             remote_ref=ref, expected_remote_tip=expected_remote,
                             pr=selected_pr,
                             pr_receipt=None, recovery_command=['git', '-C', str(repo), 'branch', branch, original_tip])
            by_reference = {}
            for reference in dict.fromkeys(recorded_prs):
                actual = pr_evidence(root, repo, {**candidate, 'pr': reference}, target, evidence,
                                     proof_required=False, renamed=renamed)
                if actual is not None:
                    if 'base_branch' in candidate:
                        check_pr_head(candidate, actual)
                        if actual.get('base_ref') != candidate['base_branch']:
                            position = candidates.index(candidate)
                            verify_stack_retarget(repo, common, original_task, original_spec, target,
                                                  candidate, candidates[position - 1] if position else None, actual)
                    by_reference[reference] = actual
            actual_receipts = list(by_reference.values())
            candidate['pr_receipts'] = actual_receipts
            candidate['pr_receipt'] = by_reference.get(selected_pr)
            candidate['stack_merge_heads'] = stack_merge_heads
            if actual_receipts and validation_info['recorded_verification']:
                for actual in actual_receipts:
                    stack_merge = merged_pr_head(repo, {**candidate, 'pr': actual['url']}, actual, other_tips, integration_tip)
                    if stack_merge is not None:
                        candidate['stack_merge_heads'].append(stack_merge)
            integrated = all(ancestor(repo, sha, integration_tip) for sha in candidate['original_commits'])
            if integrated:
                candidate['integration_method'] = 'ancestry'
            else:
                receipt = candidate['pr_receipt']
                require(receipt is not None, 'integration-unverified', f'Original commits from {branch} are not integrated')
                verify_merged_pull(repo, candidate, target, receipt)
                candidate['integration_method'] = 'pr'
        if checkout:
            actions.extend(home_actions(root, repo, entry['name'], checkout, target, current, dirty, protected, candidates, journal))
        else:
            require(not dirty or (current == base and not refresh and all(owned_metadata_change(root, repo, name, journal) for name in dirty)), 'worktree-dirty', f'Unrelated tracked edits or unsafe checkout edits in {repo}')
            if current != base or refresh:
                collisions = checkout_collisions(repo, integration_tip)
                require(not collisions, 'checkout-path-collision', 'Checkout would overwrite ignored/untracked files: ' + ', '.join(collisions))
            if current != base:
                require(current in {item['branch'] for item in candidates}, 'checkout-unowned', 'Current checkout is detached or unrelated; select the integration branch explicitly')
                actions.append({'id': entry['name'] + ':checkout', 'kind': 'checkout', 'repository': str(repo), 'branch': base,
                                'expected_tip': integration_tip, 'command': ['git', '-C', str(repo), 'switch', '--no-overwrite-ignore', base]})
            elif journal:
                actions.extend({**action, 'expected_tip': integration_tip} for action in journal['actions'] if action['repository'] == str(repo) and action['kind'] == 'checkout')
            if refresh:
                require(not dirty, 'worktree-dirty', 'Cannot refresh an integration checkout over tracked edits')
                actions.append({'id': entry['name'] + ':refresh', 'kind': 'refresh', 'repository': str(repo), 'branch': base, 'expected_tip': integration_tip, 'before_tip': local_integration_tip, 'command': ['git', '-C', str(repo), 'pull', '--ff-only']})
            elif journal:
                actions.extend({**action, 'expected_tip': integration_tip} for action in journal['actions'] if action['repository'] == str(repo) and action['kind'] == 'refresh')
        for candidate in candidates:
            branch = candidate['branch']
            # Retain original planned actions across retries even after a ref disappears.
            old_actions = journal.get('actions', []) if journal else []
            if commit(repo, candidate['local_ref']) or any(a['repository'] == str(repo) and a.get('branch') == branch and a['kind'] == 'local-delete' for a in old_actions):
                actions.append({'id': entry['name'] + ':local:' + branch, 'kind': 'local-delete', 'repository': str(repo), 'branch': branch,
                                'expected_tip': candidate['original_tip'], 'command': ['git', '-C', str(repo), 'branch', '-d', branch]})
            if candidate['expected_remote_tip'] is not None:
                actions.append({'id': entry['name'] + ':remote:' + branch, 'kind': 'remote-delete', 'repository': str(repo), 'branch': branch,
                                'remote_ref': candidate['remote_ref'], 'expected_tip': candidate['expected_remote_tip'],
                                'command': ['git', '-C', str(repo), 'push', '--force-with-lease=' + candidate['remote_ref'] + ':' + candidate['expected_remote_tip'], 'origin', ':' + candidate['remote_ref']]})
        repositories.append({'name': entry['name'], 'path': str(repo), 'common_dir': str(common), 'integration': target,
                             'remote_identity': bound,
                             'hosting_identity': next((receipt['hosting_identity'] for candidate in candidates
                                  for receipt in candidate['pr_receipts'] if 'hosting_identity' in receipt), None),
                             'protected': protected, 'current_branch': current,
                             **({'checkout': checkout} if checkout else {}), 'remote_evidence': 'live ls-remote' if remote_configured else 'origin not configured',
                             'candidates': candidates})
    require(not heads, 'delivery-head-invalid', f'delivery_heads contains unrecorded branches: {sorted(heads)}')
    record = validation_info.pop('recorded_verification')
    if record:
        # A restack can supersede pre-review SHAs; post-merge commands bind the
        # verified integration generation independently of those historic observations.
        require(set(record['source_tips']) == {repo['name'] for repo in repositories},
                'validation-evidence-missing',
                f'{task / "state.md"}: verification-record.source_tips must cover exactly the recorded repositories')
    # Reach every integration checkout first, then retain local recovery refs until
    # their matching remote cleanup has been attempted. Stable order preserves each
    # repository's checkout-before-refresh dependency and its candidate order.
    priority = {'checkout': 0, 'refresh': 0, 'remote-delete': 1, 'local-delete': 2}
    actions.sort(key=lambda action: priority[action['kind']])
    if validation_info.pop('requires_final_receipt', False):
        rows = evidence.get('attestations', []) + list((journal or {}).get('attestations', {}).values())
        require(any(isinstance(row, dict) and final_receipt(row, root, task, repositories, journal) for row in rows),
                'validation-evidence-missing', 'Canonical Final Verification requires dated task/state/source-bound successful command receipts and coverage')
        validation_info['source'] = 'recorded contract/review/TDD and independent source-bound final verification receipt; no tests rerun'
    result = {'repositories': repositories, 'actions': actions, 'validation_evidence': validation_info,
              'retroactive_bindings': retroactive_bindings, 'composite_bindings': composite_bindings,
              'delivery_heads': evidence.get('delivery_heads', []),
            'outcomes': {'validation': 'complete', 'integration': 'complete', 'checkout': 'complete' if not any(a['kind'] in {'checkout', 'refresh'} for a in actions) else 'incomplete',
                         'cleanup': 'incomplete' if any(a['kind'].endswith('delete') for a in actions) else 'complete', 'knowledge': 'unverified', 'archival': 'incomplete',
                         'audit': 'unverified', 'deployment': 'unverified'}}
    if rebindings:
        result['remote_rebindings'] = rebindings
    return result


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description='Check recorded task Validation evidence without executing checks or accessing the network.')
    parser.add_argument('state', type=Path)
    parser.add_argument('--before-completion', action='store_true')
    parser.add_argument('--canonical', action='store_true')
    parser.add_argument('--composite-subject')
    parser.add_argument('--composite-surface', action='store_true')
    parser.add_argument('--composite-revision')
    parser.add_argument('--pending-reviewed-child')
    args = parser.parse_args()
    if args.composite_revision is not None:
        if not args.composite_subject:
            parser.error('--composite-revision requires --composite-subject')
        if not re.fullmatch(r'[0-9a-f]{40}', args.composite_revision):
            parser.error('--composite-revision must be a full 40-character lowercase hexadecimal commit')
    try:
        state_path = safe_path(args.state)
        task, state = state_path.parent, text(state_path)
        if args.composite_subject:
            require(not (args.before_completion or args.canonical), 'composite-incomplete',
                    'Composite subject capture is separate from Validation completion')
            items = blocks(state)
            indexed = {item['id']: item for item in items}
            item = indexed.get(args.composite_subject)
            require(item and item['composite'], 'composite-incomplete', 'Composite is required')
            inactive = inactive_fixes(state, task, items, require_reviewed=False)
            root = composite_root(task)
            binding, snapshot = composite_subject(root, task, state, item, indexed, inactive,
                                                  pending_reviewed_child=args.pending_reviewed_child,
                                                  native=native_composite_root(root, state, items),
                                                  revision=args.composite_revision)
            if args.composite_surface:
                print(json.dumps({'binding': binding, **snapshot}, ensure_ascii=False, sort_keys=True))
            else:
                print(binding)
        else:
            require(not args.composite_surface, 'composite-incomplete', '--composite-surface requires --composite-subject')
            require(args.pending_reviewed_child is None, 'composite-incomplete',
                    '--pending-reviewed-child requires --composite-subject')
            validation(state, task, canonical=args.canonical or args.before_completion,
                       before_completion=args.before_completion, archive_audit=not args.before_completion,
                       local_native=args.canonical)
    except Refusal as error:
        parser.exit(1, f'{error.check}: {error.reason}\n')
