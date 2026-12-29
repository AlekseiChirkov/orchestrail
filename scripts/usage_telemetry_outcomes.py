#!/usr/bin/env python3
"""Pure calculations over explicitly selected, independently verified outcomes.

The caller supplies an independent acceptance verifier and is responsible for
verifying workload provenance, price applicability, and completeness before
calling this module. No files or historical records are discovered here.

The module also offers an optional source adapter for typed assignment and phase
signals. It is disabled without local consent, keeps its records in memory and has
no caller. Its projection shows known spend before closure and accepts nothing.
"""
from __future__ import annotations

from collections import Counter, defaultdict, deque
from collections.abc import Callable, Iterable
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation, MAX_EMAX, MIN_EMIN, localcontext
from fractions import Fraction
import itertools
import json
import re
import threading
from typing import Any

Record = dict[str, Any]
Check = Callable[[Any], Any]
Gaps = defaultdict[str, set[str]]
Kept = dict[tuple[Any, ...], Record]
Claims = dict[tuple[Any, ...], list[Record]]

_IDENTITY = ('task_revision', 'input_revision', 'acceptance_contract', 'strategy', 'repetition')
_DECIMAL = re.compile(r'(?:0|[1-9][0-9]*)(?:\.[0-9]+)?\Z')
DEFAULT_MAX_COST_LENGTH = 256


def _identity(value):
    if not isinstance(value, dict) or set(value) != set(_IDENTITY):
        raise ValueError('invalid opportunity identity')
    parts = tuple(value[key] for key in _IDENTITY)
    if any(not isinstance(item, str) or not item for item in parts[:-1]):
        raise ValueError('invalid opportunity identity')
    if not isinstance(parts[-1], int) or isinstance(parts[-1], bool) or parts[-1] < 1:
        raise ValueError('invalid repetition')
    return parts


def _amount(value, *, max_length=DEFAULT_MAX_COST_LENGTH):
    if not isinstance(value, str) or not _DECIMAL.fullmatch(value) or len(value) > max_length:
        raise ValueError('invalid decimal amount')
    try:
        return Decimal(value)
    except InvalidOperation as exc:
        raise ValueError('invalid decimal amount') from exc


def _text(value):
    if not value:
        return '0'
    return format(value, 'f').rstrip('0').rstrip('.') if '.' in format(value, 'f') else format(value, 'f')


def _ratio_text(numerator, denominator):
    """Use a reduced fraction when no finite decimal representation exists."""
    value = Fraction(numerator) / denominator
    rest = value.denominator
    powers = []
    for factor in (2, 5):
        count = 0
        while rest % factor == 0:
            rest //= factor
            count += 1
        powers.append(count)
    # Decimal renders exact integer coefficients without Python's int-to-string digit limit.
    if rest != 1:
        return f'{Decimal(value.numerator):f}/{Decimal(value.denominator):f}'
    scale = max(powers)
    coefficient = value.numerator * 2 ** (scale - powers[0]) * 5 ** (scale - powers[1])
    digits = format(Decimal(coefficient), 'f')
    if not scale:
        return digits
    digits = digits.zfill(scale + 1)
    return (digits[:-scale] + '.' + digits[-scale:]).rstrip('0').rstrip('.')


def _comparison_amount(value):
    if isinstance(value, str) and '/' in value:
        parts = value.split('/')
        if (len(parts) != 2 or not all(part.isascii() and part.isdigit() and
                                       len(part) <= 512 for part in parts)
                or int(parts[1]) == 0):
            raise ValueError('invalid rational amount')
        return Fraction(int(parts[0]), int(parts[1]))
    return Fraction(_amount(value, max_length=512))


def _time(value):
    if not isinstance(value, str) or not value.endswith('Z'):
        raise ValueError('expected UTC timestamp')
    try:
        result = datetime.fromisoformat(value[:-1] + '+00:00')
    except ValueError as exc:
        raise ValueError('invalid timestamp') from exc
    if result.tzinfo != timezone.utc:
        raise ValueError('expected UTC timestamp')
    return result


def summarize_outcomes(attempts, labels, *, as_of, verify_acceptance,
                       include_experimental=False, opportunities=None, max_cost_length=DEFAULT_MAX_COST_LENGTH):
    """Summarize observed work and independently validated acceptance revisions.

    A caller with validated cost evidence may explicitly override the decimal length bound.
    """
    if not isinstance(attempts, list) or not isinstance(labels, list):
        raise ValueError('attempts and labels must be lists')
    if not callable(verify_acceptance) or not isinstance(include_experimental, bool):
        raise ValueError('invalid verifier or combined option')
    if type(max_cost_length) is not int or max_cost_length < 1:
        raise ValueError('cost length bound must be a positive integer')
    cutoff = _time(as_of)
    unique = {}
    if opportunities is not None and not isinstance(opportunities, list):
        raise ValueError('invalid opportunities')
    identities = {_identity(item) for item in (opportunities or [])}
    attempted_identities = set()
    complete = True
    experimental_complete = True
    workload = Decimal(0)
    experimental = Decimal(0)
    # Ensure addition is exact even when differently scaled amounts are combined.
    with localcontext() as context:
        context.prec = max(1024, 2 * max_cost_length) + len(str(len(attempts)))
        if max_cost_length > DEFAULT_MAX_COST_LENGTH:
            context.Emax = MAX_EMAX
            context.Emin = MIN_EMIN
        for item in attempts:
            if not isinstance(item, dict):
                raise ValueError('invalid attempt')
            if _time(item.get('observed_at')) > cutoff:
                continue
            identifier = item.get('attempt_id')
            if not isinstance(identifier, str) or not identifier:
                raise ValueError('invalid attempt identifier')
            if identifier in unique:
                if item != unique[identifier]:
                    raise ValueError('conflicting attempt identifier')
                continue
            unique[identifier] = item
            identity = _identity(item.get('opportunity'))
            category = item.get('category')
            if category not in ('workload', 'production_verification', 'experimental_evaluation'):
                raise ValueError('invalid attempt category')
            if not isinstance(item.get('complete'), bool):
                raise ValueError('invalid completeness')
            if category != 'experimental_evaluation':
                identities.add(identity)
                attempted_identities.add(identity)
                complete = complete and item['complete'] and item.get('cost') is not None
            else:
                experimental_complete = experimental_complete and item['complete'] and item.get('cost') is not None
            cost = item.get('cost')
            if cost is not None:
                amount = _amount(cost, max_length=max_cost_length)
                if category == 'experimental_evaluation':
                    experimental += amount
                else:
                    workload += amount
        latest = {}
        seen_revisions = {}
        for label in labels:
            if not isinstance(label, dict):
                raise ValueError('invalid acceptance revision')
            identity = _identity(label.get('opportunity'))
            timestamp = _time(label.get('observed_at'))
            if timestamp > cutoff or identity not in identities:
                continue
            if label.get('acceptance_contract') != identity[2]:
                continue
            revision = label.get('revision')
            if not isinstance(revision, int) or isinstance(revision, bool) or revision < 1:
                raise ValueError('invalid acceptance revision')
            if label.get('status') not in ('accepted', 'rejected', 'defect'):
                raise ValueError('invalid acceptance status')
            # Verification must be supplied by the caller's independent boundary;
            # a field in an untrusted label does not establish independence.
            try:
                verified = verify_acceptance(dict(label)) is True
            except Exception:
                verified = False
            if not verified:
                continue
            revision_key = (identity, revision)
            prior_revision = seen_revisions.get(revision_key)
            if prior_revision is not None and label != prior_revision:
                raise ValueError('conflicting acceptance revisions')
            seen_revisions[revision_key] = label
            previous = latest.get(identity)
            if previous is None or revision > previous['revision']:
                latest[identity] = label
        complete = complete and not (identities - attempted_identities)
        accepted = sum(label['status'] == 'accepted' for label in latest.values())
        diagnostics = [] if accepted else ['accepted_denominator_zero']
        ratio = _ratio_text(workload, accepted) if accepted else None
        return {'opportunity_count': len(identities), 'accepted_count': accepted,
                'observed_workload_cost': _text(workload),
                'experimental_evaluation_cost': _text(experimental),
                'combined_cost': _text(workload + experimental) if include_experimental else None,
                'combined_coverage': ('complete' if complete and experimental_complete else 'incomplete') if include_experimental else None,
                'cost_per_accepted': ratio,
                'coverage': 'complete' if complete else 'incomplete',
                'ratio_quality': ('complete' if complete else 'descriptive_incomplete') if accepted else 'unavailable',
                'diagnostics': diagnostics}


def compare_outcome_groups(left, right):
    """Compare only compatible root-level groups with complete independent quality."""
    dimensions = ('task_revision', 'input_revision', 'acceptance_contract',
                  'repetitions', 'quality_policy', 'price_basis')
    eligible = isinstance(left, dict) and isinstance(right, dict)
    if eligible:
        eligible = all(left.get(key) is not None and left.get(key) == right.get(key)
                       for key in dimensions)
        eligible = eligible and all(group.get('scope') == 'root'
                                    and group.get('coverage') == 'complete'
                                    and group.get('independent_quality') is True
                                    and group.get('cost_per_accepted') is not None
                                    for group in (left, right))
    if eligible:
        try:
            first, second = _comparison_amount(left['cost_per_accepted']), _comparison_amount(right['cost_per_accepted'])
        except ValueError:
            eligible = False
    if not eligible:
        return {'winner': None, 'diagnostics': ['comparison_ineligible']}
    return {'winner': 'left' if first < second else 'right' if second < first else None,
            'diagnostics': []}


# Optional assignment and phase signals. Closed lists and limits come first.

PHASES = frozenset({
    'intake', 'research', 'requirements', 'drafting', 'architecture', 'planning', 'decomposition',
    'model_role_selection', 'context', 'coding', 'testing', 'independent_checks', 'repair',
    'approval', 'merge', 'finalization', 'operation', 'reopen'})
OUTCOME_CODES = frozenset({
    'started', 'completed', 'failed', 'cancelled', 'quota_stopped', 'owner_interrupted',
    'rejected', 'stopped', 'blocked'})
START_STATUSES = frozenset({'not_started', 'started'})
# The last two reasons lose a record after it was accepted into the queue.
DROP_REASONS = frozenset({'invalid_record', 'contention', 'capacity', 'capture_failed',
                          'sink_failed', 'consent_withdrawn'})
GAP_STATES = {
    'assignment_conflict': 'incomplete', 'assignment_missing': 'incomplete',
    'assignment_unattempted': 'incomplete', 'assignment_unlisted': 'incomplete',
    'attempt_conflict': 'incomplete', 'attempt_missing': 'incomplete',
    'attempt_unlisted': 'incomplete', 'capture_absent': 'unknown', 'capture_loss': 'incomplete',
    'epoch_missing': 'incomplete', 'expense_absent': 'unknown', 'expense_conflict': 'incomplete',
    'expense_unattributed': 'incomplete', 'expense_unpriced': 'incomplete',
    'inventory_absent': 'unknown', 'no_assignments': 'unknown', 'phase_missing': 'incomplete',
    'sequence_missing': 'incomplete', 'signal_conflict': 'incomplete',
    'watermark_conflict': 'incomplete', 'watermark_unproven': 'unknown'}
DEFAULT_CAPACITY = 256
MAX_CAPACITY = 4096
_MAX_INTEGER = 2 ** 53 - 1
_MAX_REFERENCES = 64
_NAME = re.compile(r'[A-Za-z0-9][A-Za-z0-9._:-]{0,127}\Z')
_OBSERVED_AT = re.compile(r'[0-9]{4}(?:-[0-9]{2}){2}T[0-9]{2}(?::[0-9]{2}){2}(?:\.[0-9]{1,9})?Z\Z')


# Every check returns the canonical value or raises ValueError. Exact types keep subclasses out.

def _name(value: Any) -> str:
    if type(value) is not str or _NAME.match(value) is None:
        raise ValueError('invalid identifier')
    return value


def _optional_name(value: Any) -> str | None:
    return None if value is None else _name(value)


def _integer(minimum: int, maximum: int = _MAX_INTEGER) -> Check:
    def check(value: Any) -> int:
        if type(value) is not int or not minimum <= value <= maximum:
            raise ValueError('integer is out of range')
        return value
    return check


def _one_of(choices: Iterable[str]) -> Check:
    def check(value: Any) -> str:
        if type(value) is not str or value not in choices:
            raise ValueError('value is not in the closed list')
        return value
    return check


def _items(value: Any, check: Check) -> list[Any]:
    if type(value) is not list:
        raise ValueError('expected a list')
    return [check(item) for item in value]


def _distinct_names(value: Any) -> list[str]:
    if type(value) is not list or len(value) > _MAX_REFERENCES:
        raise ValueError('expected a bounded list')
    return _sorted_distinct(_items(value, _name))


def _sorted_distinct(names: list[str]) -> list[str]:
    if len(set(names)) != len(names):
        raise ValueError('repeated value')
    return sorted(names)


def _observed_at(value: Any) -> str:
    if type(value) is not str or _OBSERVED_AT.match(value) is None:
        raise ValueError('invalid timestamp')
    _time(value)
    return value


def _record(value: Any, fields: dict[str, Check]) -> Record:
    if type(value) is not dict or len(value) != len(fields) or value.keys() != fields.keys():
        raise ValueError('invalid record fields')
    return {field: check(value[field]) for field, check in fields.items()}


_VERSION = _integer(1, 1)
_COUNT, _POSITIVE = _integer(0), _integer(1)
_ASSIGNMENT_FIELDS = {
    'schema_version': _VERSION, 'kind': _one_of(('assignment',)), 'result_id': _name,
    'release': _name, 'root_result_id': _name, 'parent_result_id': _optional_name,
    'depth': _COUNT, 'assignment_revision': _POSITIVE, 'start_status': _one_of(START_STATUSES)}
_SIGNAL_FIELDS = {
    'schema_version': _VERSION, 'kind': _one_of(('signal',)), 'result_id': _name,
    'attempt_id': _name, 'writer_epoch': _POSITIVE, 'sequence': _POSITIVE,
    'phase': _one_of(PHASES), 'outcome_code': _one_of(OUTCOME_CODES),
    'resource_ids': _distinct_names, 'expense_ids': _distinct_names,
    'observed_at': _observed_at, 'policy_revision': _POSITIVE}
_WATERMARK_FIELDS = {'attempt_id': _name, 'writer_epoch': _POSITIVE, 'last_sequence': _POSITIVE}


def validate_assignment(value: Any) -> Record:
    """Return a canonical copy of one assignment/v1 record or raise ValueError."""
    record = _record(value, _ASSIGNMENT_FIELDS)
    result, root, parent = (record[field] for field in
                            ('result_id', 'root_result_id', 'parent_result_id'))
    if record['depth'] == 0:
        consistent = root == result and parent is None
    else:
        consistent = (result not in (root, parent) and parent is not None
                      and (parent == root) == (record['depth'] == 1))
    if not consistent:
        raise ValueError('inconsistent assignment lineage')
    return record


def validate_signal(value: Any) -> Record:
    """Return a canonical copy of one signal/v1 record or raise ValueError."""
    return _record(value, _SIGNAL_FIELDS)


def _captured(value: Any) -> Record:
    if type(value) is dict and value.get('kind') == 'assignment':
        return validate_assignment(value)
    return validate_signal(value)


class _Counter:
    """Count without making a counting thread wait. One next() call is atomic in CPython."""

    def __init__(self) -> None:
        self.ticks = itertools.count()
        self._reads = 0
        self._reading = threading.Lock()

    def value(self) -> int:
        # A read is a tick as well, so earlier reads are subtracted.
        with self._reading:
            value = next(self.ticks) - self._reads
            self._reads += 1
        return value


class SignalAdapter:
    """Queue assignment and signal records in memory without ever delaying the caller.

    Capture needs a consent function that returns exactly 'on'. It is asked at every
    submission and before every delivery, so it must return at once. Exceptions are
    contained and counted. Only those outside Exception, such as KeyboardInterrupt, pass.
    """

    def __init__(self, *, consent: Any = None, capacity: Any = DEFAULT_CAPACITY,
                 lock: Any = None) -> None:
        valid = type(capacity) is int and 1 <= capacity <= MAX_CAPACITY
        self._capacity = capacity if valid else 0
        self._consent = consent
        self._lock = threading.Lock() if lock is None else lock
        self._queue: deque[Record] = deque()
        self._counts = {name: _Counter() for name in ('accepted', 'delivered', 'disabled')}
        self._dropped = {reason: _Counter() for reason in sorted(DROP_REASONS)}

    def submit(self, record: Any) -> str:
        """Return 'accepted', 'dropped' or 'disabled'. Never wait, retry or raise an Exception."""
        try:
            return self._capture(record)
        except Exception:
            # Count without another Python frame, because the stack may be exhausted.
            next(self._dropped['capture_failed'].ticks)
            return 'dropped'

    def drain(self, sink: Any) -> int:
        """Offer every record queued now to the sink once and return the delivered number."""
        delivered = 0
        for _ in range(len(self._queue)):
            enabled = self._enabled()
            try:
                record = self._queue.popleft()
            except IndexError:  # Another drain took the remaining records.
                break
            if not enabled:
                self._drop('consent_withdrawn')
                continue
            try:
                sink(record)
            except BaseException as error:
                self._drop('sink_failed')
                if not isinstance(error, Exception):
                    raise
            else:
                next(self._counts['delivered'].ticks)
                delivered += 1
        return delivered

    def status(self) -> Record:
        """Return the counts. They add up while no submission or drain is running."""
        return {'schema_version': 1, 'kind': 'capture_status',
                'state': 'enabled' if self._enabled() else 'disabled',
                'capacity': self._capacity, 'queued': len(self._queue),
                **{name: counter.value() for name, counter in self._counts.items()},
                'dropped': {reason: counter.value() for reason, counter in self._dropped.items()}}

    def _enabled(self) -> bool:
        try:
            answer = self._consent()
        except Exception:
            return False
        return self._capacity > 0 and type(answer) is str and answer == 'on'

    def _drop(self, reason: str) -> str:
        next(self._dropped[reason].ticks)
        return 'dropped'

    def _capture(self, record: Any) -> str:
        if not self._enabled():
            next(self._counts['disabled'].ticks)
            return 'disabled'
        try:
            copied = _captured(record)
        except Exception:
            return self._drop('invalid_record')
        if not self._lock.acquire(blocking=False):
            return self._drop('contention')
        try:
            if len(self._queue) >= self._capacity:
                return self._drop('capacity')
            self._queue.append(copied)
            next(self._counts['accepted'].ticks)
        finally:
            self._lock.release()
        return 'accepted'


def _expected_phases(value: Any) -> list[str]:
    return _sorted_distinct(_items(value, _one_of(PHASES)))


def _planned_attempt(value: Any) -> Record:
    return _record(value, {'attempt_id': _name, 'expected_phases': _expected_phases})


def _planned_assignment(value: Any) -> Record:
    return _record(value, {'result_id': _name,
                           'attempts': lambda items: _items(items, _planned_attempt)})


def _inventory(value: Any) -> list[Record]:
    planned = _record(value, {
        'schema_version': _VERSION, 'kind': _one_of(('assignment_inventory',)),
        'assignments': lambda items: _items(items, _planned_assignment)})['assignments']
    _sorted_distinct([item['result_id'] for item in planned])
    _sorted_distinct([attempt['attempt_id'] for item in planned for attempt in item['attempts']])
    return planned


def _capture_status(value: Any) -> Record:
    return _record(value, {
        'schema_version': _VERSION, 'kind': _one_of(('capture_status',)),
        'state': _one_of(('enabled', 'disabled')), 'capacity': _integer(0, MAX_CAPACITY),
        'queued': _COUNT, 'accepted': _COUNT, 'delivered': _COUNT, 'disabled': _COUNT,
        'dropped': lambda counts: _record(counts, dict.fromkeys(DROP_REASONS, _COUNT))})


def _optional_amount(value: Any) -> str | None:
    if value is not None:
        if type(value) is not str:
            raise ValueError('invalid decimal amount')
        _amount(value)
    return value


def _cost(value: Any) -> Record:
    cost = _record(value, {'basis': _name, 'unit': _name, 'value': _optional_amount,
                           'reason': _optional_name})
    if (cost['value'] is None) == (cost['reason'] is None):
        raise ValueError('a null amount requires a reason and a known amount forbids it')
    return cost


def _basis(cost: Record) -> tuple[str, str]:
    return cost['basis'], cost['unit']


def _expense(value: Any) -> Record:
    expense = _record(value, {'expense_id': _name, 'costs': lambda costs: _items(costs, _cost)})
    costs = {_basis(cost): cost for cost in expense['costs']}
    if len(costs) != len(expense['costs']):
        raise ValueError('repeated price basis')
    return {**expense, 'costs': [costs[basis] for basis in sorted(costs)]}


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True)


def _grouped(records: list[Record], field: str) -> defaultdict[str, list[Record]]:
    groups: defaultdict[str, list[Record]] = defaultdict(list)
    for record in records:
        groups[record[field]].append(record)
    return groups


def _reconcile(records: list[Record], identity: tuple[str, ...]) -> tuple[Kept, Claims]:
    """Merge identical repeats and set every identity with different contents aside."""
    claims: defaultdict[tuple[Any, ...], dict[str, Record]] = defaultdict(dict)
    for record in records:
        claims[tuple(record[field] for field in identity)][_canonical(record)] = record
    return ({key: next(iter(found.values())) for key, found in claims.items() if len(found) == 1},
            {key: [found[text] for text in sorted(found)]
             for key, found in claims.items() if len(found) > 1})


def _reconcile_assignments(assignments: list[Record], gaps: Gaps) -> tuple[set[str], Claims]:
    """Return the results with an undisputed record, and every disputed group of records.

    Root, parent and depth are bound at intake. They must agree in all records of a result
    and follow from every record of its parent, including records that are disputed.
    """
    kept, repeated = _reconcile(assignments, ('result_id', 'assignment_revision'))
    disputes = [(key[0], claims) for key, claims in repeated.items()]
    distinct = {_canonical(item): item for item in assignments}
    by_result = _grouped(list(distinct.values()), 'result_id')
    for result, records in by_result.items():
        if len({(item['root_result_id'], item['parent_result_id'], item['depth'])
                for item in records}) > 1:
            disputes.append((result, records))
        broken = [pair for item in records for parent in by_result.get(item['parent_result_id'], [])
                  if (item['root_result_id'], item['depth'])
                  != (parent['root_result_id'], parent['depth'] + 1) for pair in (item, parent)]
        if broken:
            disputes.append((result, broken))
    gaps['assignment_conflict'].update(result for result, _ in disputes)
    groups = [{_canonical(item): item for item in claims} for _, claims in disputes]
    # Equal groups are shown once, for example when two results name each other as parent.
    return {key[0] for key in kept}, {
        tuple(sorted(group)): [group[text] for text in sorted(group)] for group in groups}


def _loses_records(status: Record) -> bool:
    # A waiting or dropped record is a loss, so otherwise every accepted one must be delivered.
    return (status['state'] == 'disabled' or status['accepted'] != status['delivered']
            or any((status['queued'], status['disabled'], *status['dropped'].values())))


def _unfinished_phases(signals: list[Record], usable: list[Record],
                       expected: list[str]) -> list[str]:
    """List expected phases without a usable end after every start that anyone claimed."""
    def latest(items: list[Record], phase: str, started: bool) -> tuple[int, int]:
        return max(((item['writer_epoch'], item['sequence']) for item in items
                    if item['phase'] == phase and (item['outcome_code'] == 'started') is started),
                   default=(0, 0))

    return [phase for phase in expected
            if latest(usable, phase, False) <= latest(signals, phase, True)]


def _signal_owners(signals: list[Record], listed: dict[str, str], gaps: Gaps) -> dict[str, str]:
    """Assign every attempt to one result. The inventory decides, else a single claim."""
    claimed: defaultdict[str, set[str]] = defaultdict(set)
    for item in signals:
        claimed[item['attempt_id']].add(item['result_id'])
    single = {attempt: min(results) for attempt, results in claimed.items() if len(results) == 1}
    owners = single | listed
    gaps['attempt_conflict'].update(attempt for attempt, results in claimed.items()
                                    if results != {owners.get(attempt)})
    return owners


def _project_streams(signals: list[Record], usable: list[Record], watermarks: list[Record],
                     gaps: Gaps) -> tuple[list[Record], Claims]:
    """Compare the usable signals of every writer epoch with its highest known sequence."""
    def stream(item: Record) -> tuple[str, int]:
        return item['attempt_id'], item['writer_epoch']

    declared: defaultdict[tuple[str, int], set[int]] = defaultdict(set)
    for item in watermarks:
        declared[stream(item)].add(item['last_sequence'])
    highest: dict[tuple[str, int], int] = {}
    for item in signals:
        highest[stream(item)] = max(item['sequence'], highest.get(stream(item), 0))
    present = Counter(map(stream, usable))
    epochs = Counter(attempt for attempt, _ in present)
    rows, conflicts = [], {}
    for key in sorted({*declared, *highest}):
        attempt, epoch = key
        marks = declared.get(key, set())
        last = max({*marks, highest.get(key, 0)})
        rows.append({'attempt_id': attempt, 'writer_epoch': epoch, 'last_sequence': last,
                     'missing_count': last - present[key]})
        if marks and marks != {last}:
            gaps['watermark_conflict'].add(attempt)
            conflicts[key] = [{'attempt_id': attempt, 'writer_epoch': epoch,
                               'last_sequence': mark} for mark in sorted(marks)]
        if marks != {last}:
            gaps['watermark_unproven'].add(attempt)
        if last > present[key]:
            gaps['sequence_missing'].add(attempt)
        # Epochs start at one, so the epoch number counts the epochs that must have a signal.
        if epoch > epochs[attempt]:
            gaps['epoch_missing'].add(attempt)
    return rows, conflicts


def _project_expenses(expenses: list[Record], signals: list[Record], usable: list[Record],
                      gaps: Gaps) -> tuple[list[Record], Claims]:
    """Add every distinct expense once per basis and name amounts that are not known."""
    kept, conflicts = _reconcile(expenses, ('expense_id',))
    supplied = {item['expense_id'] for item in expenses}
    referenced = {name for item in signals for name in item['expense_ids']}
    attributed = {name for item in usable for name in item['expense_ids']}
    in_use = {_basis(cost) for item in expenses for cost in item['costs']}
    totals: defaultdict[tuple[str, str], Fraction] = defaultdict(Fraction)
    for name in supplied | referenced:
        costs = kept[name,]['costs'] if (name,) in kept else []
        known = {_basis(cost): cost['value'] for cost in costs if cost['value'] is not None}
        for basis, amount in known.items():
            totals[basis] += Fraction(_amount(amount))
        if not known or known.keys() != in_use:
            gaps['expense_unpriced'].add(name)
    gaps['expense_conflict'].update(name for name, in conflicts)
    gaps['expense_unattributed'].update(supplied - attributed)
    gaps['expense_absent'].update({item['attempt_id'] for item in signals}
                                  - {item['attempt_id'] for item in usable if item['expense_ids']})
    return [{'basis': basis, 'unit': unit, 'amount': _ratio_text(totals[basis, unit], 1)}
            for basis, unit in sorted(totals)], conflicts


def _compare_inventory(planned: list[Record], signals: list[Record], usable: list[Record],
                       assignments: list[Record], assigned: set[str],
                       gaps: Gaps) -> tuple[list[str], list[Record]]:
    """Name everything that the independent inventory lists and the records do not, or reverse."""
    results = {item['result_id'] for item in planned}
    attempts = {attempt['attempt_id']: attempt['expected_phases']
                for item in planned for attempt in item['attempts']}
    claimed, covered = _grouped(signals, 'attempt_id'), _grouped(usable, 'attempt_id')
    missing = sorted(attempts.keys() - covered.keys())
    phases = [{'attempt_id': attempt, 'phases': unfinished} for attempt in sorted(attempts)
              if (unfinished := _unfinished_phases(claimed[attempt], covered[attempt],
                                                   attempts[attempt]))]
    gaps['assignment_missing'].update(results - assigned)
    named = {item[field] for item in assignments
             for field in ('result_id', 'root_result_id', 'parent_result_id')} - {None}
    gaps['assignment_unlisted'].update((named | {item['result_id'] for item in signals}) - results)
    gaps['assignment_unattempted'].update(
        item['result_id'] for item in planned if not item['attempts'])
    gaps['attempt_missing'].update(missing)
    gaps['attempt_unlisted'].update({item['attempt_id'] for item in signals} - attempts.keys())
    gaps['phase_missing'].update(item['attempt_id'] for item in phases)
    return missing, phases


def project_signals(signals: Any, *, assignments: Any, inventory: Any, watermarks: Any,
                    captures: Any, expenses: Any) -> Record:
    """Project the known spend of unfinished work. Signals never accept a result.

    The inventory must come from a source independent of the capture. None means that it
    is absent, which leaves coverage unknown. Coverage is complete only without any gap.
    """
    signals = _items(signals, validate_signal)
    assignments = _items(assignments, validate_assignment)
    watermarks = _items(watermarks, lambda item: _record(item, _WATERMARK_FIELDS))
    captures = _items(captures, _capture_status)
    expenses = _items(expenses, _expense)
    planned = None if inventory is None else _inventory(inventory)
    gaps: Gaps = defaultdict(set)
    flags = {'capture_absent': not captures, 'capture_loss': any(map(_loses_records, captures)),
             'inventory_absent': planned is None, 'no_assignments': planned == []}

    kept, signal_claims = _reconcile(signals, ('attempt_id', 'writer_epoch', 'sequence'))
    owners = _signal_owners(signals, {
        attempt['attempt_id']: item['result_id']
        for item in planned or [] for attempt in item['attempts']}, gaps)
    usable = [item for item in kept.values()
              if owners.get(item['attempt_id']) == item['result_id']]
    gaps['signal_conflict'].update(key[0] for key in signal_claims)
    assigned, assignment_claims = _reconcile_assignments(assignments, gaps)
    streams, watermark_claims = _project_streams(signals, usable, watermarks, gaps)
    spend, expense_claims = _project_expenses(expenses, signals, usable, gaps)
    missing_attempts, missing_phases = (None, None) if planned is None else _compare_inventory(
        planned, signals, usable, assignments, assigned, gaps)

    named = [{'kind': kind, 'state': state, 'ids': sorted(gaps[kind])}
             for kind, state in sorted(GAP_STATES.items()) if gaps[kind] or flags.get(kind)]
    states = {item['state'] for item in named}
    coverage = 'incomplete' if 'incomplete' in states else 'unknown' if states else 'complete'
    conflicts = [{'kind': kind, 'claims': claims[key]} for kind, claims in (
        ('assignment_conflict', assignment_claims), ('expense_conflict', expense_claims),
        ('signal_conflict', signal_claims), ('watermark_conflict', watermark_claims))
        for key in sorted(claims)]
    return {'schema_version': 1, 'kind': 'signal_projection', 'coverage': coverage,
            'savings_claims_allowed': coverage == 'complete', 'accepted_count': 0,
            'spend': spend, 'gaps': named, 'missing_attempt_ids': missing_attempts,
            'missing_phases': missing_phases, 'streams': streams, 'conflicts': conflicts}
