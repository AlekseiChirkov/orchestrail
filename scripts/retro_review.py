"""Join the parts of a retrospective review into guarded operations over one journal.

Every operation of `Review` takes the shared path of `retro_review_records.Call`: policy,
journal, guards, a pure part, and the records of its own step. It returns `status`, `reasons`,
`result`, `escalations` and `head`:

- `done` and `unchanged` name a success. A writing operation is `done` only if it wrote.
- `refused` names a guard or a rule, and the refused step has no record.
- `conflict` closes the key of a record until the owner reconciles it.
- `inconclusive` names a policy, source, module or journal that did not answer, or an input
  that has changed since the same call was saved. `invalid` names malformed input.

Escalations are complete before the first write and are returned whatever happens afterwards.
`head` is `{value, reason}`: the digest of the last record, null with `journal_empty`, or null
with the reason why the head is not known. Only a head without a reason, or null with
`journal_empty`, may be passed on as an expected head.

An equal call returns the saved record only while policy, authority and foreign inputs are
unchanged. A call that was interrupted between two records continues when it is repeated.

Each finding has one decision for each input revision and hypothesis revision. A decided
finding stays open for a replication: a new revision of the same hypothesis keeps its digest,
so the earlier trials and their results count in the next decision. A trial counts only under the
cohort, nature, metric and inputs of its reservation, and only one original counts. All other
trials of the finding are named in `other_trials` beside the decision.

A stated loss of the candidate is warned at its settlement, at each conclusion and, until a
decision names the result, by `status`, `scan` and `summarize` in `undecided_results`. A
decision holds as long as every trial that it has seen is unchanged. Any other change than the
start of a reserved trial opens the finding again and is listed there as `trial_conflicted`,
`result_replaced`, `result_not_decided` or `trial_changed`. If a conflict ends with the row that
the decision has seen, the decision holds again. An open conflict, a replaced result and a stated
loss hold back a summary while the last decision of their finding is a success.

Whatever was decided before, these facts hold back every summary of their task:

- `input_not_decided`: the latest input of an event has a finding without any decision.
  `conclude` ends it, or a further input if the closure has changed since.
- `audit_miss_confirmed`: a confirmed audit answer is deeper than the judgment of the event.
  `status` and `scan` list it in `audit_misses` and its event among the open ones. It ends when
  the answer is withdrawn or when a later input revision of the event is decided after it. A
  later input that was decided before ends it only if its judgment is at least as deep. The
  audited judgment and a saved summary stay as they are.
- `review_missing`, beside the cases of a finish: a notice was taken without a task or with
  another one, no decision has named a task, and the registry now links it to this one. `scan`
  lists it until an input with the task is decided, so its known cost is never left out in
  silence.

An event keeps the first task that a decision has named. The event ID of a finish names its task,
so this matters for notices only. A later input takes this task and not a later link of the
registry, because two task names in the decisions of one event are a conflict that no review can
end. `intake`, `scan`, `decision` and `summarize` name such an event in `moved_tasks`, with its
task and with `registry_tasks`, the tasks that the registry links now. A summary does so for every
event of one of its tasks on either side. Its cost is counted for the task that it keeps. A
journal that already has decisions of one event for two tasks stays as it is: `scan` lists the
event while the registry does not link it to the first one, and no summary with either task is
issued. It is refused as `task_unlisted`, or as `conflict_open` if it has both tasks.

`unassigned` beside a summary names every event that was taken and belongs to no single task: no
decision has named one, and its latest input names none, or the registry now links it to none or
to several. This does not depend on a decision about it, so its cost and its findings are in no
summary, but they are never missing in silence. A notice that was never taken has no record, so
`summarize` does not mention it. `scan` lists it.

Only the latest input of an event is decided, with one exception. If a trial opens a finding
again that the latest input does not name, `seal`, `disclose`, `propose` and `conclude` accept the
last input that names it. The latest input still has to be current. A summary does not count such
a decision after a later input was decided. It names the finding as `finding_not_repeated`, and
also one that the latest input names and that waits there while another finding is decided.

If an opened finding is decided already with this input and hypothesis revision, it first needs a
further revision. Its last hypothesis is accepted once more without a look at the budget, also with
a later input if it names the seal there. Only the revision and the seal may differ. It is judged
by the nature that the finding had when this hypothesis was new. Any other hypothesis needs a test
within the budget, and it is refused as `hypothesis_not_repeated` if the latest input does not name
the finding. So the result of a hypothesis before the last one may stay without a judgment. The
decision is then `missing_data` with `other_hypothesis_tried` and `trial_missing`, and it names a
stated loss.

An input that was decided without a critic takes no seal any more, and `seal` refuses it with
`decision_exists`. The review of a critic needs a further input revision. Only a finding that the
latest input does not name can still get a seal, which its next hypothesis needs. `conclude`
without `without_critic` refuses it with the same reason. A repeated conclusion that differs only
in `duration_ms` returns the first record. So does one that differs in `without_critic` if the
decision has a seal, because the flag changes nothing there.

Two more limits hold for a new trial beside the shared budget. `cohort_budget_exhausted`: the cap
together with everything that the trials of the frozen cohort have spent or hold exceeds the budget
of the cohort. It ends when a hold becomes free, or with a smaller cap. `basis_mismatch` names a
budget of the cohort that cannot be compared. `hypothesis_trials_exhausted`: `remaining_trials` is
the number of trials that may still follow when the hypothesis is saved, and that many were
reserved since. Every statement about the same hypothesis stays in force, so a later revision can
lower the limit and never raise it. The way on is a changed hypothesis. A released trial is not
counted, and an accepted one is. `start_trial` compares what the trials of the cohort have spent
and hold with its budget again, because another trial can have cost more than its cap since. A
release ends this.

A repeated hypothesis gives no new reservation. An own one needs the budget, and each one needs
every check that the present nature of the finding asks for. A trial that is already reserved,
and whose start the decision had refused, can start again within its own hold and with a checked
grant. A trial that was reserved for an earlier input never starts here, whatever has changed
since.

`draw_audit` and `record_audit` refuse a worker with a role by the check of a seal, with
`critic_not_independent`. An earlier answer of a worker who has a role now is not counted.
`audit_report` names it in `not_counted`.

After another register has taken over, only that one reserves and starts trials. `reserve_trial`
then accepts its imported row while the row is still reserved here, with the same plan and cap.
Signal, safe case, seal, hypothesis, grant, roles, open decision and single original are checked
as for an own reservation. Another trial in conflict, an open debt and a spent budget do not
refuse it, because it admits nothing: the record holds nothing and leaves the row as it is. For
the same reason neither the budget of the cohort nor `remaining_trials` refuses it. Without it no
conclusion counts the trial.

An accepted trial never starts here. The other register alone watches its start: a present
signal, an open decision, a valid grant and the safe case. If it starts the trial after a later
input or a decision, nothing here prevents that, and the result can still count. The journal
proves that seal and hypothesis were saved before the row was accepted here. When the trial
really began is a statement of the other register.

The saved grant of an accepted trial cannot be renewed here. A result under a renewed grant with
the same operator counts. If the other register lets another operator run the trial, the
decision stays `missing_data` with `grant_mismatch`. While the row is still reserved, valid
other content, such as another grant, role or project, is a conflict and closes the event until
the owner rules. So the final grant has to be settled before the acceptance, and the acceptance
before the start.

Reading a decision. `decision` writes nothing and needs only the ID of an event. Its result has
exactly these fields:

- `event_id`, and `task_id`, the task that the event keeps or null.
- `decisions`: one row for each finding of the event that was ever decided, sorted by its ID. It is
  the last decision of the finding with the given `input_revision` and `hypothesis_revision`. The
  fields of a row are `finding_id`, `input_revision`, `hypothesis_revision`, `is_present`,
  `reasons`, `record_digest`, `recorded_at` and `record`. The last one is the complete saved
  record: `record["decision"]` is the decision, `record["decision_digest"]` its digest.
- `undecided`, the IDs of the findings of the latest input without a decision, and
  `undecided_results` and `audit_misses`, the rows of `status` for this event.
- `moved_tasks`: its row or no row, and null if the registry does not answer.

`is_present` is true only without any reason. The journal and the policy alone show
`input_replaced`, `hypothesis_replaced`, `finding_reopened`, `audit_miss_confirmed`,
`policy_changed` and `key_conflicted` (the event or its cohort waits for the owner). Each makes it
false, also without a readable registry. `subject_changed` and `subject_unknown` need the registry:
the finish, its task or its delivery is another one, or the event is gone. If the registry does
not answer, its reason is named, and `is_present` is null as long as nothing else makes it false.
Under a disabled policy `policy_changed` is always there, because that is not the policy of the
decision.
Every change of the policy, also a new budget revision, gives `policy_changed` to all earlier
decisions, while a new summary still counts them. If it is the only reason, nothing in the evidence
has changed, and the owner or the consumer decides whether the earlier policy is good enough.
A reopened finding that the latest input does not name keeps `input_replaced` after its decision;
nothing is open for it if neither `undecided` nor `undecided_results` names it. An event without
an input is refused with `input_missing`, and one without a decision for the
given parts with `decision_missing`. The answer is about the moment of the call.

A row of `decisions` of `status` has `decision_digest`, `event_id`, `input_revision`,
`finding_id`, `hypothesis_revision`, `status`, `verification`, `provisional`, `positive_allowed`,
`gaps`, `task_id` and `version`, the last two as they were judged. It does not say whether the
decision is still the present one.

`verified` means that an accepted seal of a critic exists. It does not mean that the finish was
verified, which `provisional` tells, or that the critic agrees: `critic_doubt` in `gaps` tells
that. It does not mean that a positive conclusion was allowed either.

Limits, because the records cannot show it:

- The names of workers, and who calls an operation, are statements.
- That nobody knew an outcome before its cohort, plan or forecast was recorded.
- If the policy later names the critic of a seal as author, coordinator or experimenter,
  `reserve_trial` and `propose` refuse with `critic_not_independent`. An opened finding stays
  listed until the roles are restored or a new input with another critic names it.
- A row that came from another register is never started here. Two registers that both reserved
  the same trial themselves can each start it, unless the first one is taken over in order.
- A confirmed older reserved copy can bring back a released trial.
- The budget of a cohort belongs to its record. A later input can name another cohort that was
  frozen before the first input of the event, also one with equal content under another ID, and
  then has the budget of that one. A cohort that was frozen later never replaces it, so an event
  whose cohort has a budget in the wrong unit gets no trial. `conclude` still works there.
- A row that was only imported names neither its cohort nor its hypothesis. So the limits of both
  count the trials that were reserved or accepted here, and only the shared budget counts all.
- An experiment is saved as a whole, so one that exceeds the size of a record is refused.
- The task inputs and the expenses of a trial are not compared with those of its economic request.
- Without a readable policy nothing is read, so then no loss is warned either. If the policy is
  disabled or its retention is not confirmed, only `status`, `decision`, `export_trials` and
  `audit_report` answer, and the first two still warn.
- `scan`, `status`, `decision`, `export_trials` and `audit_report` do not check the expected head.
  `route` and `import_trials` do not check it if they have nothing new to save.
- A withdrawal of an audit answer that is repeated without an expected head, after the same
  answer was given again, counts as a new one and withdraws it again.
- The registry is no part of the journal. A closure that changes after an operation has read it
  and before its record is saved is found by the next operation.
"""
from __future__ import annotations

from collections.abc import Callable
import copy
from fractions import Fraction
import inspect
from pathlib import Path
import sys
from typing import Any, NamedTuple

if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import retro_assessment as assessment
import retro_audit as audit
import retro_delivery as delivery
import retro_review_records as records
from retro_review_records import (  # noqa: F401  The readers belong to the interface.
    Call, Json, Operation, Saved, Stale, Step, Stop, Verifier, inconclusive,
    read_closures, read_corrections, read_coverage, read_interrupted, read_report, read_triage,
    refuse, unknown, validate_policy)
import retro_review_results as results
from retro_review_results import recompute  # noqa: F401
import retro_summary as summary
import retro_triage as triage
import retro_trials as trials
import usage_telemetry_contract as contract

# Reason codes that more than one rule can give
BUDGET_MISSING = "budget_missing"
COHORT_NOT_FROZEN = "cohort_not_frozen"
CONFLICT_UNKNOWN = "conflict_unknown"
CRITICAL_ANSWER = "critical_audit_answer"
DECISION_EXISTS = "decision_exists"
DECISION_MISSING = "decision_missing"
HYPOTHESIS_EXHAUSTED = "hypothesis_trials_exhausted"
RECORD_CONFLICT = "record_conflict"
SIGNAL_VANISHED = "signal_vanished"
HYPOTHESIS_NOT_REPEATED = "hypothesis_not_repeated"
INPUT_NOT_DECIDED = "input_not_decided"

# Why a saved decision is not the present one, beside `policy_changed`, `key_conflicted` and
# `audit_miss_confirmed`
FINDING_REOPENED = "finding_reopened"
HYPOTHESIS_REPLACED = "hypothesis_replaced"
INPUT_REPLACED = "input_replaced"
SUBJECT_CHANGED = "subject_changed"

# Codes of malformed input that tell the caller what to change
_INPUT_CODES = {"cohort_mismatch", "recursive_subject", "reserved_finding_id", "origin_reserved",
                "reference_outside_range", "range_outside_noise", "inventory_mismatch"}
_ATTEMPTS = 25  # A faster writer makes an operation read and decide again.

_OPERATIONS: dict[str, Operation] = {}


def _operation(*kinds: str, is_reading: bool = False, warns_first: bool = False
               ) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Enter a function in the table of operations, with the record kinds that it can append."""
    def enter(run: Callable[..., Any]) -> Callable[..., Any]:
        name = run.__name__.removeprefix("_")
        parts = list(inspect.signature(run).parameters.values())[1:]
        _OPERATIONS[name] = Operation(
            name, run, kinds, is_reading, warns_first, frozenset(part.name for part in parts),
            frozenset(part.name for part in parts if part.default is part.empty))
        return run
    return enter


# Shared steps

def _shown(body: Json) -> Json:
    return {name: value for name, value in body.items() if name not in ("policy", "request")}


def _append(call: Call, kind: str, key: str, *before: Step, **fields: Any) -> Json:
    call.commit(*before, Step(kind, key, fields))
    return _shown(fields)


def _save(call: Call, kind: str, key: str, scope: str, *before: Step,
          conflict: str = RECORD_CONFLICT, **fields: Any) -> Json:
    """Save the only record of a key. Other content under the key is a conflict."""
    saved = call.records.last(kind, key)
    if call.replays(saved, fields["request"], fields.get("inputs"), *before):
        call.require_open(scope)
        return _shown(saved.body)
    if saved is not None:
        call.conflict(saved, fields["request"], scope, conflict)
    return _append(call, kind, key, *before, **fields)


def _saved_revision(call: Call, kind: str, key: str, revision: int, scope: str, request: str,
                    inputs: str | None = None) -> Json | None:
    """Return the equal saved revision, or None if this one is the next. Others are refused."""
    found = call.records.of(kind, key)
    if revision > len(found):
        refuse(revision != len(found) + 1, records.STALE_REVISION)
        return None
    saved = found[revision - 1]
    if not call.replays(saved, request, inputs):
        call.conflict(saved, request, scope, RECORD_CONFLICT)
    return _shown(saved.body)


def _equal_entry(call: Call, kind: str, key: str, request: str) -> Json | None:
    """Return the equal saved entry of a key that can have many."""
    for saved in call.records.of(kind, key):
        if call.replays(saved, request):
            return _shown(saved.body)
    return None


def _finding(body: Json, finding_id: Any) -> Json:
    contract._identifier(finding_id)
    found = next((item for item in body["triage"]["findings"]
                  if item["finding_id"] == finding_id), None)
    refuse(found is None, "finding_unknown")
    return found


# Cohort, scan and intake

@_operation("review_cohort")
def _record_cohort(call: Call, cohort: Any) -> Json:
    """Freeze a cohort before the first input that is compared with it."""
    triage.validate_cohort(cohort)
    refuse(contract._instant(cohort["frozen_at"]) > contract._instant(call.now),
           COHORT_NOT_FROZEN)
    digest, key = contract.content_id(cohort), records.cohort_key(cohort)
    return _save(call, "review_cohort", key, key, request=digest, cohort=cohort,
                 cohort_digest=digest)


@_operation()
def _scan(call: Call) -> Json:
    """List every closure version and notice that has no decision or an open finding.

    A finding is also open if a trial of its decision has changed since, if an audit has confirmed
    a miss, if the decision was provisional and the closure is settled now, or if a notice was
    taken without the task that it is linked to now.
    """
    events = records.read_events(call.policy["registry"], call.project)
    if events["reason"] is not None:
        raise Stop("inconclusive", events["reason"])
    clock, closures, signals = (events["value"][name] for name in (
        "clock", "closures", "notices"))
    reviewed: dict[str, int] = {}
    for row in call.records.decisions():
        decision = row.body["decision"]
        reviewed[decision["event_id"]] = max(reviewed.get(decision["event_id"], 0),
                                             decision["subject"]["version"])
    undecided = call.records.undecided()
    latest = {row["event_id"]: row for row in closures}
    for event_id, names in call.records.provisional().items():
        if event_id in latest and triage._is_settled(
                records.closure_facts(latest[event_id], clock)):
            undecided[event_id] = sorted({*undecided.get(event_id, []), *names})
    inputs = call.records.latest_inputs()
    for event_id in _late_notices(call, events["value"]):
        undecided[event_id] = sorted({*undecided.get(event_id, []),
                                      *records.finding_names(inputs[event_id])})

    def listed(rows: list[Json]) -> list[Json]:
        return [{**row, "undecided": undecided.get(row["event_id"], [])} for row in rows
                if row["event_id"] in undecided
                or reviewed.get(row["event_id"], 0) < row.get("version", 1)]

    return {"clock": clock, "undecided_results": results.undecided_results(call),
            "audit_misses": call.records.audit_misses(),
            "moved_tasks": call.moved_tasks(events["value"]),
            "closures": listed([row for row in closures if row["state"] != "superseded"]),
            "signals": listed(signals)}


def _late_notices(call: Call, events: Json) -> dict[str, str]:
    """Return each notice whose present task is unknown to the journal, with this task.

    A notice that was decided for a task is left out, because it keeps this one.
    """
    inputs, kept = call.records.latest_inputs(), call.records.kept_tasks()
    tasks = {row["event_id"]: records.notice_task(row, events["links"])
             for row in events["notices"] if row["event_id"] in inputs.keys() - kept.keys()}
    return {event: task for event, task in tasks.items() if task is not None
            and task != inputs[event]["input"]["subject"]["task_id"]}


def _warn_critical(call: Call, record: Json, cohort: Json | None) -> None:
    """Warn about every critical finding, also without a journal, a cohort or a source."""
    alone = {**record, "input_revision": 1, "predecessor": None}
    for item in triage.triage(alone, cohort)["findings"]:
        if item["depth"] == audit.CRITICAL_DEPTH:
            call.warn(item["reason"], {"gaps": item["gaps"]}, record["subject"]["event_id"],
                      item["finding_id"])


def _require_new_input(call: Call, event_id: str, cohort: Saved | None, cohort_digest: Any,
                       forecast_link: str | None) -> None:
    """Refuse a cohort that is not older than the first input, and an unknown forecast."""
    first = next(iter(call.records.of("review_input", event_id)), None)
    refuse(cohort_digest is not None and (
        cohort is None or first is not None and cohort.number > first.number), COHORT_NOT_FROZEN)
    refuse(forecast_link is not None and forecast_link not in {
        row.body["decision_digest"] for row in call.records.decisions()}, "forecast_unknown")


def _lost_safeguards(sources: Any) -> list[str]:
    """Return the losses of a coverage record, whatever the other sources look like."""
    record = sources.get("coverage") if isinstance(sources, dict) else None
    found = None if record is None else read_coverage(record)["value"]
    return [row["safeguard_id"] for row in (found["safeguards"] if found else [])
            if row["state"] == "lost"]


def _warn_readable(call: Call, event_id: Any, observations: Any, sources: Any) -> None:
    """Warn about every critical statement of an input that is malformed elsewhere."""
    name = records.name_or_none(event_id)
    is_closed = name is not None and call.subject(name).facts["closure"] == "verified"
    reason = triage.ROWS["D3" if is_closed else "D1"][1]
    lost = _lost_safeguards(sources)

    def is_critical(item: Any) -> bool:
        if not isinstance(item, dict):
            return False
        named = item.get("depends_on")
        return item.get("critical") == "yes" or isinstance(named, list) and any(
            safeguard in named for safeguard in lost)

    seen = observations if isinstance(observations, (list, tuple)) else ()
    found = [*(records.name_or_none(item.get("finding_id")) for item in seen
               if is_critical(item)), *(triage.SAFEGUARD_PREFIX + item for item in lost)]
    for finding_id in dict.fromkeys(found):
        call.warn(reason, {"gaps": ["input_malformed"]}, name, finding_id)


class _Draft(NamedTuple):
    """An input that is not saved yet."""

    record: Json
    read: records.Sources
    cohort: Saved | None
    reason: str | None  # Why the subject is not known completely
    moved: list[Json]  # Where the registry links the event, if it keeps another task


def _draft_input(call: Call, event_id: Any, input_revision: Any, observations: Any, sources: Any,
                 cohort_digest: Any, draft_digest: Any) -> _Draft:
    """Derive an input and warn about its critical findings."""
    records.event_key(event_id, input_revision)
    subject = call.subject(event_id)
    read = records.read_sources(sources, subject.facts, subject.results)
    earlier = call.records.input(event_id, input_revision - 1)
    record = {
        "schema_version": 1, "kind": "review_input", "project_id": call.project,
        "subject": subject.facts, "input_revision": input_revision,
        "predecessor": earlier and earlier["input_digest"], "cohort_digest": cohort_digest,
        **read.facts, "observations": observations, "draft_digest": draft_digest,
        "policy_digest": call.policy_digest}
    cohort = call.records.cohort(cohort_digest)
    _warn_critical(call, record, cohort and cohort.body["cohort"])
    return _Draft(record, read, cohort, subject.reason, subject.moved)


@_operation("review_input", warns_first=True)
def _intake(call: Call, event_id: Any = None, input_revision: Any = None,
            observations: Any = None, sources: Any = None, cohort_digest: Any = None,
            draft_digest: Any = None, forecast_link: Any = None) -> Json:
    """Derive an input from the registry and its sources, and select the depth of each finding.

    `moved_tasks` beside the record tells whether the registry names another task now.
    """
    try:
        record, read, saved_cohort, reason, moved = _draft_input(
            call, event_id, input_revision, observations, sources, cohort_digest, draft_digest)
    except (ValueError, RecursionError):
        _warn_readable(call, event_id, observations, sources)
        raise
    triage._optional_digest(forecast_link)
    call.require_journal()
    refuse(reason == records.SUBJECT_UNKNOWN, records.SUBJECT_UNKNOWN)
    if failures := [*read.failures, *([reason] if reason else [])]:
        raise Stop("inconclusive", *failures)
    refuse(read.is_foreign or any(owner != (call.project, record["subject"]["task_id"])
                                  for owner in read.owners), "source_differs")
    call.require_open(event_id, saved_cohort and saved_cohort.key)
    request = contract.content_id([event_id, input_revision, cohort_digest, draft_digest,
                                   forecast_link, sorted(map(contract.content_id, observations))])
    inputs = contract.content_id([record["subject"], read.facts, read.digests])
    if saved := _saved_revision(call, "review_input", event_id, input_revision, event_id, request,
                                inputs):
        return {**saved, "moved_tasks": moved}
    _require_new_input(call, event_id, saved_cohort, cohort_digest, forecast_link)
    cohort = saved_cohort and saved_cohort.body["cohort"]
    packet = assessment.facts_packet(record, cohort)
    return {**_append(
        call, "review_input", event_id, request=request, inputs=inputs, input=record,
        input_digest=contract.content_id(record), sources=read.digests,
        triage=triage.triage(record, cohort), packet=packet,
        packet_digest=contract.content_id(packet), forecast_link=forecast_link),
        "moved_tasks": moved}


# Notices

class _Notices:
    """Notices that are taken one by one, so a malformed one never holds back another one."""

    def __init__(self, notices: Any) -> None:
        self.accepted: list[tuple[int, Json]] = []
        self.refused: list[Json] = []
        for index, notice in enumerate(delivery._records(notices)):
            try:
                triage.validate_notice(notice)
            except (ValueError, RecursionError):
                self.refuse(index, "notice_invalid")
            else:
                self.accepted.append((index, notice))

    def refuse(self, index: int, reason: str) -> None:
        self.refused.append({"index": index, "reason": reason})

    def keep(self, is_kept: Callable[[Json], bool], reason: str) -> None:
        """Refuse every accepted notice that a rule does not keep."""
        rows, self.accepted = self.accepted, []
        for index, notice in rows:
            if is_kept(notice):
                self.accepted.append((index, notice))
            else:
                self.refuse(index, reason)

    def rows(self) -> list[Json]:
        return [notice for _, notice in self.accepted]


def _warn_notices(call: Call, notices: list[Json]) -> None:
    critical = {contract.content_id(notice): notice for notice in notices
                if notice["critical"] == "yes"}
    for notice in critical.values():
        call.warn("critical_notice", triage.route_notices([notice], [])["routes"][0],
                  finding_id=notice["finding_id"])


@_operation("notice_route", warns_first=True)
def _route(call: Call, notices: Any = None) -> Json:
    """Route notices: critical ones first, then required duties, then one job for equal work."""
    given = _Notices(notices)
    given.keep(lambda notice: notice["project_id"] == call.project, "project_differs")
    _warn_notices(call, given.rows())
    call.require_journal()
    saved = call.records.of("notice_route")
    names = {notice["notice_id"]: notice for row in saved for notice in row.body["notices"]}
    old = set(names)

    def is_first_content(notice: Json) -> bool:
        plain = {**notice, "references": sorted(notice["references"])}
        return names.setdefault(notice["notice_id"], plain) == plain

    given.keep(is_first_content, "notice_conflict")
    accepted = {notice["notice_id"] for notice in given.rows()}
    answer = triage.route_notices(
        [*(names[name] for name in sorted(old)), *given.rows()],
        [job for row in saved for job in row.body["jobs"]])
    jobs = [row for row in answer["routes"] if row["route"] == "provisional_job"]
    if accepted - old:
        call.commit(Step("notice_route", call.project, {
            "jobs": [{name: row[name] for name in (*triage._KEY, "evidence_digest")}
                     for row in jobs],
            "notices": [names[name] for name in sorted(accepted - old)]}))
    return {"routes": [row for row in answer["routes"]
                       if row in jobs or not accepted.isdisjoint(row["notice_ids"])],
            **{name: answer[name] for name in ("references", "coalesced", "conflicts")},
            "refused": sorted(given.refused, key=lambda row: row["index"])}


# Critic, draft and hypothesis

@_operation("critic_seal")
def _seal(call: Call, event_id: Any, input_revision: Any, seal: Any) -> Json:
    """Save the first judgment of a critic who has not seen the draft."""
    body = call.require_decidable_input(event_id, input_revision)
    answer = assessment.check_seal(seal, packet_digest=body["packet_digest"],
                                   roles=call.policy["roles"])
    key = records.event_key(event_id, input_revision)
    if call.records.last("critic_seal", key) is None:
        # A finding that the latest input does not name still needs a seal for its next hypothesis.
        refuse(input_revision == len(call.records.of("review_input", event_id)) and any(
            records.decided_key(row)[:2] == (event_id, input_revision)
            for row in call.records.decisions()), DECISION_EXISTS)
        refuse(not answer["accepted"], *answer["reasons"])
        draft = body["input"]["draft_digest"]
        exposed = [call.records.seal(row.key) for row in call.records.of("review_disclosure")
                   if event_id == row.body["event_id"] or draft == row.body["draft_digest"]]
        refuse(any(assessment._is_same_worker(seal["critic"], old["critic"]) for old in exposed),
               "critic_exposed")
    return _save(call, "critic_seal", key, event_id, conflict="seal_exists",
                 request=answer["seal_digest"], seal=seal, seal_digest=answer["seal_digest"],
                 packet_digest=body["packet_digest"])


@_operation("review_disclosure")
def _disclose(call: Call, event_id: Any, input_revision: Any, draft: Any) -> Json:
    """Return the draft of the author after the seal. The journal keeps its digest only."""
    body = call.require_decidable_input(event_id, input_revision)
    key, digest = records.event_key(event_id, input_revision), body["input"]["draft_digest"]
    answer = assessment.check_disclosure(
        draft, draft_digest=digest, packet_digest=body["packet_digest"],
        seal=call.require_seal(key), roles=call.policy["roles"])
    refuse(not answer["accepted"], *answer["reasons"])
    text = draft.decode("utf-8")
    shown = _save(call, "review_disclosure", key, event_id, request=digest, event_id=event_id,
                  draft_digest=digest, seal_digest=answer["seal_digest"])
    return {**shown, "draft": text}


def _require_disclosure(call: Call, event_id: Any, input_revision: Any,
                        finding_id: str | None = None) -> tuple[Json, Json]:
    """Return the input and the seal after the draft, if there is one, was disclosed."""
    body = call.require_decidable_input(event_id, input_revision, finding_id)
    key = records.event_key(event_id, input_revision)
    seal = call.require_seal(key)
    refuse(body["input"]["draft_digest"] is not None
           and call.records.last("review_disclosure", key) is None, "disclosure_missing")
    return body, seal


def _remaining(call: Call) -> Json:
    """Return what no trial has spent or holds of the shared budget."""
    budget = _budget(call)
    used = sum((trials._number(row[name]) for row in call.records.trials()
                for name in ("spent", "held")), Fraction(0))
    return trials._money(max(Fraction(0), delivery._amount(budget["limit"]) - used),
                         (budget["basis"], budget["unit"]))


def _repeated(call: Call, event_id: str, finding_id: str, hypothesis: Json) -> Saved | None:
    """Return where the last hypothesis of an opened finding was new, if this one is equal to it.

    The seal may differ, because a hypothesis has to name the seal of its own input.
    """
    def content(item: Json) -> Json:
        return {name: value for name, value in item.items()
                if name not in ("revision", "seal_digest")}

    first = None
    for row in reversed(call.records.of("review_hypothesis")):
        if (row.body["event_id"], row.body["finding_id"]) == (event_id, finding_id):
            if content(row.body["hypothesis"]) != content(hypothesis):
                break
            first = row
    return first if finding_id in call.records.opened(event_id) else None


@_operation("review_hypothesis")
def _propose(call: Call, event_id: Any, input_revision: Any, finding_id: Any,
             hypothesis: Any) -> Json:
    """Save the next revision of the hypothesis of one finding.

    If a trial has opened the finding again, its last hypothesis is accepted once more without a
    look at the budget, and with the nature that the finding had when this hypothesis was new.
    This only gives the next decision about the earlier trials its own key.
    No trial can follow for a finding that the latest input does not name, so no other
    hypothesis is accepted there.
    """
    contract._identifier(finding_id)
    body, seal = _require_disclosure(call, event_id, input_revision, finding_id)
    _finding(body, finding_id)
    digest, request = assessment.hypothesis_digest(hypothesis), contract.content_id(hypothesis)
    name = audit.judgment_id(event_id, input_revision, finding_id)
    if saved := _saved_revision(call, "review_hypothesis", name, hypothesis["revision"], event_id,
                                request):
        return saved
    call.require_decidable_input(event_id, input_revision, finding_id, is_new=True)
    first = _repeated(call, event_id, finding_id, hypothesis)
    refuse(first is None and call.records.can_follow(event_id, input_revision, finding_id),
           HYPOTHESIS_NOT_REPEATED)
    source = first and call.records.input(event_id, first.body["input_revision"])
    answer = assessment.check_hypothesis(
        hypothesis, nature=results.nature(source or body, finding_id), seal=seal,
        roles=call.policy["roles"], packet_digest=body["packet_digest"],
        remaining=hypothesis["cap"] if first else _remaining(call))
    refuse(not answer["accepted"], *answer["reasons"])
    return _append(call, "review_hypothesis", name, request=request, event_id=event_id,
                   input_revision=input_revision, finding_id=finding_id, hypothesis=hypothesis,
                   hypothesis_digest=digest, test=answer["test"],
                   open_checks=answer["open_checks"])


@_operation("review_rebuttal")
def _rebut(call: Call, event_id: Any, input_revision: Any, rebuttal: Any) -> Json:
    """Save an answer of the author beside the seal, which stays as it is."""
    _, seal = _require_disclosure(call, event_id, input_revision)
    answer = assessment.check_rebuttal(rebuttal, seal)
    refuse(not answer["accepted"], *answer["reasons"])
    key, digest = records.event_key(event_id, input_revision), answer["rebuttal_digest"]
    return _equal_entry(call, "review_rebuttal", key, digest) or _append(
        call, "review_rebuttal", key, request=digest, rebuttal=rebuttal, rebuttal_digest=digest,
        seal_digest=answer["seal_digest"])


# Trials

def _budget(call: Call) -> Json:
    budget = call.policy["trial_budget"]
    refuse(budget is None, BUDGET_MISSING)
    return budget


def _budget_step(call: Call) -> Step:
    """Compare the budget of the policy with the last saved one, and name it as the first step."""
    budget = _budget(call)
    if saved := call.records.last("trial_budget", call.project):
        last = saved.body["budget"]
        refuse(budget["revision"] < last["revision"], records.STALE_REVISION)
        refuse(budget["revision"] == last["revision"]
               and contract.content_id(budget) != contract.content_id(last),
               "budget_revision_conflict")
    return Step("trial_budget", call.project, {"budget": budget})


def _change(call: Call, kind: str, answer: Json, *before: Step, request: str | None = None,
            **fields: Any) -> Json:
    """Save the changed row of a trial with the exact statement that changed it."""
    refuse(answer["status"] == "withheld", *answer["reasons"])
    row = answer["row"]
    if answer["status"] == "unchanged":
        source = call.records.sources[row["trial_id"]]
        call.require_unchanged(source, None, *before)
        inconclusive(request is not None and source.body.get("request") != request,
                     records.INPUTS_CHANGED)
    else:
        call.commit(*before, Step(kind, row["trial_id"],
                                  {"request": request, "rows": [row], **fields}))
    return {"row": row, "debt": answer["debt"]}


def _require_trial(call: Call, trial_id: Any) -> Json:
    contract._hash(trial_id)
    refuse(trial_id not in call.records.register, "reservation_missing")
    return call.records.register[trial_id]


def _require_authority(call: Call, grant: Json | None, is_current: bool) -> None:
    """Check authority and subject again for an answer that needs no new record."""
    inconclusive(grant is not None and contract._instant(call.now) >= contract._instant(
        grant["expires_at"]), "grant_expired")
    inconclusive(not is_current, records.INPUTS_CHANGED)


def _require_plan(call: Call, body: Json, finding_id: str, plan: Json) -> Json:
    """Return the hypothesis record of a plan that keeps to it."""
    source = body["input"]
    saved = call.records.last("review_hypothesis", audit.judgment_id(
        source["subject"]["event_id"], source["input_revision"], finding_id))
    refuse(saved is None or saved.body["hypothesis_digest"] != plan["hypothesis_digest"],
           "hypothesis_missing")
    refuse(plan["cohort_digest"] != source["cohort_digest"], COHORT_NOT_FROZEN)
    hypothesis = saved.body["hypothesis"]
    refuse(plan["factor"] != hypothesis["factor"] or plan["stop_rule"] != hypothesis["stop_rule"]
           or plan["criterion"]["rejection_condition"] != hypothesis["rejection_condition"]
           or not assessment._fits(plan["cap"], hypothesis["cap"]), trials.PLAN_MISMATCH)
    return hypothesis


def _require_undecided(call: Call, *decision: Any) -> None:
    refuse(any(records.decided_key(row) == decision for row in call.records.decisions()),
           DECISION_EXISTS)


def _cohort_reasons(call: Call, cohort: str, cap: Json | None = None) -> list[str]:
    return trials.cohort_reasons(
        call.records.cohort_trials(cohort), cap=cap,
        budget=call.records.cohort(cohort).body["cohort"]["budget"])


def _require_limits(call: Call, event_id: str, finding_id: str, plan: Json) -> None:
    """Refuse a new trial that its cohort cannot pay or that its hypothesis does not permit."""
    reasons = _cohort_reasons(call, plan["cohort_digest"], plan["cap"])
    if call.records.trials_left(event_id, finding_id, plan["hypothesis_digest"]) <= 0:
        reasons.append(HYPOTHESIS_EXHAUSTED)
    refuse(bool(reasons), *reasons)


def _task(call: Call, plan: Json, project_id: Any, authorization_digest: Any) -> Json:
    """Name the task that a trial uses, and the project and authorization that it states."""
    triage._optional_digest(authorization_digest)
    task = {"project_id": call.project if project_id is None else project_id,
            "authorization_digest": authorization_digest,
            "inputs": [plan["variants"]["control"]["input_digest"]]}
    assessment._check_task(task)
    return task


@_operation("trial_budget", "trial_reservation")
def _reserve_trial(call: Call, event_id: Any, input_revision: Any, finding_id: Any, plan: Any,
                   grant: Any, role: Any = "original", authorization_digest: Any = None,
                   project_id: Any = None) -> Json:
    """Hold the cap of a trial of the latest hypothesis revision, while its signal is present.

    A trial that another register has reserved is accepted without a hold of its own.
    """
    triage._choice(role, assessment.TRIAL_ROLES)
    trials._check_plan(plan)
    task = _task(call, plan, project_id, authorization_digest)
    body = call.require_input(event_id, input_revision)
    call.require_open(*call.records.scopes(body))
    finding, latest = _finding(body, finding_id), call.records.of("review_input", event_id)[-1]
    refuse(all(item["finding_id"] != finding_id
               for item in latest.body["triage"]["findings"]), SIGNAL_VANISHED)
    hypothesis = _require_plan(call, body, finding_id, plan)
    _require_undecided(call, event_id, input_revision, finding_id, hypothesis["revision"])
    seal = call.require_seal(records.event_key(event_id, input_revision))
    # A repeated hypothesis can lack the checks that the present nature of its finding needs.
    asked = assessment.check_hypothesis(
        hypothesis, nature=results.nature(body, finding_id), seal=seal, roles=call.policy["roles"],
        packet_digest=body["packet_digest"], remaining=hypothesis["cap"])
    refuse(not asked["accepted"], *asked["reasons"])
    is_current = call.is_current(body)
    budget = _budget_step(call)
    claim = {"plan": plan, "grant": grant, "roles": call.trial_roles(seal), "now": call.now,
             "signal": {"trial": finding["trial"], "current": is_current,
                        "evidence_digest": body["input_digest"]}}
    fields = {"plan": plan, "grant": grant, "event_id": event_id,
              "input_revision": input_revision, "finding_id": finding_id, "role": role,
              "task": task, "hypothesis_digest": plan["hypothesis_digest"],
              "request": contract.content_id(
                  [event_id, input_revision, finding_id, plan, grant, role, task])}
    known = call.records.register.get(trials._plan_id(plan))
    if known is not None and known["origin"] != trials.LOCAL_ORIGIN:
        return _accept_reservation(call, body, seal, claim, fields)
    answer = trials.admit_trial(
        call.records.trials(), budget=call.policy["trial_budget"], **claim)
    if answer["status"] == "unchanged":
        _require_authority(call, grant, is_current)
    elif answer["status"] == "done":
        _require_limits(call, event_id, finding_id, plan)
        if role == "original":
            results.require_single_original(call, body, finding_id, plan, seal)
    return _change(call, "trial_reservation", answer, budget, **fields)


def _accept_reservation(call: Call, body: Json, seal: Json, claim: Json, fields: Json) -> Json:
    """Save the reservation of an imported trial. Without `rows` it leaves the register alone.

    While the row still fits, an equal repeat can only fail by what has changed since, so it is
    answered like the repeat of an own reservation.
    """
    answer = trials.accept_reservation(call.records.trials(), **claim)
    row, reasons = answer["row"], answer["reasons"]
    saved = call.records.last("trial_reservation", row["trial_id"])
    if (saved is not None and saved.body["request"] == fields["request"]
            and row["state"] == "reserved" and trials.PLAN_MISMATCH not in reasons):
        _require_authority(call, fields["grant"], claim["signal"]["current"])
    else:
        refuse(answer["status"] == "withheld", *reasons)
        if saved is None and fields["role"] == "original":
            results.require_single_original(call, body, fields["finding_id"], fields["plan"], seal)
    _save(call, "trial_reservation", row["trial_id"], fields["event_id"], **fields)
    return {"row": row, "debt": None}  # A reserved row has spent nothing.


def _require_start(call: Call, body: Json, reserved: Saved, grant: Json) -> None:
    """Ask again at the start for what the reservation needed: safe case and open question."""
    event_id, finding_id = reserved.body["event_id"], reserved.body["finding_id"]
    refuse(_finding(body, finding_id)["trial"] == "safe_only" and grant["safe_case"] is None,
           "safe_case_missing")
    revision = body["input"]["input_revision"]
    asked = [row.body["hypothesis"]["revision"] for row in call.records.of(
        "review_hypothesis", audit.judgment_id(event_id, revision, finding_id))
        if row.body["hypothesis_digest"] == reserved.body["hypothesis_digest"]]
    decided = [row.body["decision"]["hypothesis_revision"] or 0 for row in call.records.decisions()
               if records.decided_key(row)[:3] == (event_id, revision, finding_id)]
    refuse(max(decided, default=0) >= asked[-1], DECISION_EXISTS)


@_operation("trial_budget", "trial_start")
def _start_trial(call: Call, trial_id: Any, grant: Any) -> Json:
    """Mark a trial that was reserved here as started. Work begins only after `done`."""
    row, reserved = _require_trial(call, trial_id), call.records.last("trial_reservation", trial_id)
    refuse(reserved is None or row["origin"] != trials.LOCAL_ORIGIN, "trial_not_local")
    event_id, revision = reserved.body["event_id"], reserved.body["input_revision"]
    body = call.records.input(event_id, revision)
    call.require_open(*call.records.scopes(body))
    budget = _budget_step(call)
    answer = trials.start_trial(
        call.records.trials(), budget=call.policy["trial_budget"], trial_id=trial_id, grant=grant,
        roles=call.trial_roles(call.records.seal(records.event_key(event_id, revision))),
        now=call.now)
    is_current = call.is_current(body)
    if answer["status"] == "unchanged":
        _require_authority(call, grant, is_current)
    elif answer["status"] == "done":
        refuse(not is_current, SIGNAL_VANISHED)
        _require_start(call, body, reserved, grant)
        reasons = _cohort_reasons(call, reserved.body["plan"]["cohort_digest"])
        refuse(bool(reasons), *reasons)
    return _change(call, "trial_start", answer, budget, grant=grant,
                   request=contract.content_id([trial_id, grant]))


@_operation("trial_release")
def _release_trial(call: Call, trial_id: Any, proof_digest: Any, reason: Any) -> Json:
    """Free a reserved trial that is proven not to have started."""
    _require_trial(call, trial_id)
    release = {"proof_digest": proof_digest, "reason": reason}
    return _change(call, "trial_release", trials.release_trial(
        call.records.trials(), trial_id=trial_id, **release), release=release)


@_operation("trial_unresolved", "trial_settlement", warns_first=True)
def _settle_trial(call: Call, trial_id: Any = None, outcome: Any = None, reason: Any = None,
                  evidence_digest: Any = None, experiment: Any = None, expenses: Any = None,
                  shared_expenses: Any = None) -> Json:
    """Settle a trial, or mark one as unresolved whose beginning or end is unknown.

    The equal settlement of a row that another register settled leaves the row as it is, but it
    brings the experiment, which a conclusion needs. A stated loss is warned before every check.
    """
    reading = results.read_losses(experiment)
    results.warn_losses(call, trial_id, reading.losses, next(
        (row for row in call.records.of("trial_reservation") if row.key == trial_id), None))
    call.require_journal()
    triage._choice(outcome, ("settled", "unresolved"))
    _require_trial(call, trial_id)
    rows, statement = call.records.trials(), {"reason": reason, "evidence_digest": evidence_digest}
    expenses, shared_expenses = ([] if value is None else value
                                 for value in (expenses, shared_expenses))
    if outcome == "unresolved":
        triage._refuse(experiment is not None or shared_expenses != [],
                       "an unresolved trial has no result")
        return _change(call, "trial_unresolved", trials.mark_unresolved(
            rows, trial_id=trial_id, expenses=expenses, **statement), note=statement)
    statement |= {"experiment": experiment, "expenses": expenses,
                  "shared_expenses": shared_expenses}
    answer = trials.settle_trial(rows, trial_id=trial_id, **statement)
    if answer["status"] == "unchanged" and call.records.settlement(answer["row"]) is None:
        answer = {**answer, "status": "done"}
    changed = _change(call, "trial_settlement", answer, settlement=statement)
    return {**changed, "losses": reading.losses,
            "gaps": results.settled_gaps(call, trial_id, reading, answer["row"])}


@_operation("trial_reconciliation")
def _reconcile_trial(call: Call, trial_id: Any, row_digest: Any, evidence_digest: Any) -> Json:
    """End the conflict of a trial with one of its known copies."""
    _require_trial(call, trial_id)
    ruling = {"row_digest": row_digest, "evidence_digest": evidence_digest}
    return _change(call, "trial_reconciliation", trials.reconcile_trial(
        call.records.trials(), copies=call.records.copies, trial_id=trial_id, **ruling),
        ruling=ruling)


@_operation("trial_import")
def _import_trials(call: Call, rows: Any, origin: Any) -> Json:
    """Take over the rows of another register once. All differing copies stay known."""
    contract._identifier(origin)
    triage._refuse(origin == trials.LOCAL_ORIGIN, "origin_reserved")
    register, copies = call.records.register, call.records.copies
    answer = trials.import_rows(call.records.trials(), rows, copies=copies, origin=origin)
    refuse(answer["status"] == "withheld", *answer["reasons"])
    if answer["status"] == "done":
        kept = {(item["trial_id"], item["row_digest"]) for item in copies}
        call.commit(Step("trial_import", origin, {
            "origin": origin,
            "rows": [row for row in answer["rows"] if row != register.get(row["trial_id"])],
            "copies": [item for item in answer["copies"]
                       if (item["trial_id"], item["row_digest"]) not in kept]}))
    return {"rows": answer["rows"], "copies": answer["copies"], "conflicted": [
        row["trial_id"] for row in answer["rows"] if row["state"] == "conflicted"]}


@_operation(is_reading=True)
def _export_trials(call: Call) -> Json:
    """Return the rows. Only an export without room for a new trial can be the last one."""
    budget = call.policy["trial_budget"]
    return {"rows": trials.export_rows(call.records.trials()),
            "is_final": budget is not None and budget["max_trials"] == 0}


# Conclusion

def _check_statement(statement: Json, duration_ms: Any, without_critic: Any) -> None:
    contract._identifier(statement["finding_id"])
    triage._choice(statement["cause"], assessment._FACT_CHOICES["cause"])
    for flag in (statement["remedy"], statement["across_projects"], without_critic):
        triage._flag(flag)
    assessment._distinct(statement["used_inputs"], contract._hash)
    if duration_ms is not None:
        contract.validate_counter(duration_ms)


@_operation("trial_recomputation", "review_decision")
def _conclude(call: Call, event_id: Any, input_revision: Any, finding_id: Any,
              cause: Any = "unknown", remedy: Any = False, across_projects: Any = False,
              used_inputs: Any = (), duration_ms: Any = None,
              without_critic: Any = False) -> Json:
    """Judge every trial again and decide one finding of one input and hypothesis revision.

    This is the latest input. Only a finding that it does not name, and that a trial has opened
    again, is decided with the last input that names it.
    A repeat returns the saved decision, whatever time it has measured itself, and with a seal
    also whatever it says about a missing critic.
    """
    statement = {"finding_id": finding_id, "cause": cause, "remedy": remedy,
                 "across_projects": across_projects,
                 "used_inputs": [] if used_inputs == () else used_inputs}
    _check_statement(statement, duration_ms, without_critic)
    body = call.require_input(event_id, input_revision)
    is_ordinary = body["triage"]["status"] == summary.NO_SIGNAL
    finding = body["triage"] if is_ordinary and finding_id == triage.EVENT_FINDING \
        else _finding(body, finding_id)
    case = results.read_case(call, body, finding, finding_id)
    found = results.judge(call, case)
    call.require_open(event_id)
    revision = case.hypothesis and case.hypothesis["revision"]
    name = contract.content_id([event_id, input_revision, finding_id, revision])

    def request(is_without_critic: bool) -> str:
        return contract.content_id([
            event_id, input_revision,
            {**statement, "used_inputs": sorted(statement["used_inputs"])}, duration_ms,
            is_without_critic])

    if saved := call.records.last("review_decision", name):
        decision = saved.body["decision"]
        # A decision without a critic is no answer to a call that has or expects a seal.
        refuse(decision["seal_digest"] is None and (
            case.seal is not None or not without_critic), DECISION_EXISTS)
        duration_ms = decision["duration_ms"]["value"]
        if decision["seal_digest"] is not None:
            without_critic = saved.body["request"] == request(True)
    else:
        call.require_decidable_input(event_id, input_revision, finding_id, is_new=True)
        refuse(case.seal is None and not without_critic, records.SEAL_MISSING)
    current = call.records.of("review_input", event_id)[-1].body if call.records.can_follow(
        event_id, input_revision, finding_id) else body
    inconclusive(not call.is_current(current), records.INPUTS_CHANGED)
    facts = results.conclusion_facts(call, case, found, statement)
    conclusion, others = assessment.conclude(facts), results.other_trials(found)
    if results.is_positive(conclusion):
        call.require_open(*call.records.scopes(body))
    decision = results.make_decision(call, case, found, conclusion, duration_ms)
    judged = [Step("trial_recomputation", row.item.reserved.key, {
        "trial_id": row.item.reserved.key, "outcome_digest": row.item.row["outcome_digest"],
        "result": row.result}) for row in found.judged if row.result]
    return _save(
        call, "review_decision", name, event_id, *judged,
        request=request(without_critic),
        inputs=contract.content_id([facts, others]), decision=decision,
        decision_digest=contract.content_id(decision), conclusion=conclusion,
        other_trials=others,
        reviewer=case.seal["critic"] if case.seal else call.policy["roles"]["coordinator"],
        facts_digest=body["packet_digest"])


# Summary

def _scope_closures(call: Call, inventory: list[str], closures: list[Json]) -> list[Json]:
    """Return every closure version of the tasks, each with the corrections of its closure."""
    registry = call.policy["registry"]
    rows = [row for row in closures if row["task_id"] in inventory]
    finishes = {(row["event_id"], row["finish_revision"]) for row in rows}

    def corrections(row: Json) -> list[Json]:
        found = read_corrections(registry, call.project, row["proof_digest"])
        inconclusive(found["reason"] is not None, found["reason"])
        return [{name: item[name] for name in ("correction_id", "decision", "evidence_digest")}
                for item in found["value"]
                if (row["event_id"], item["finish_revision"]) in finishes]

    return [{**{name: row[name] for name in ("task_id", "event_id", "generation", "version",
                                             "closure")},
             "evidence_digest": row["proof_digest"], "corrections": corrections(row)}
            for row in rows]


def _disputed(call: Call, tasks: dict[str, str], late: list[Json],
              linked: dict[str, str]) -> list[Json]:
    """Name every event of the scope that is open, and every success that does not hold for now.

    `tasks` names the task of each event. An event is open with a conflict, with an undecided
    finding of its latest input, with a confirmed miss of an audit, or as a notice that was
    `linked` to its task later. A success does not hold with a later stated loss or while its
    trial is in conflict or was replaced.
    """
    last, events = call.records.last_decisions(), tasks.keys()
    closed = {row.body["scope"] for row in call.records.open_conflicts()}
    inputs = call.records.latest_inputs()
    found = {(records.KEY_CONFLICTED, event) for event in events if not closed.isdisjoint(
        call.records.scopes(inputs[event]) if event in inputs else (event,))}
    missed = {row["event_id"] for row in call.records.audit_misses()}
    found |= {(reason, event) for reason, names in (
        (INPUT_NOT_DECIDED, call.records.unjudged() - linked.keys()),
        (records.AUDIT_MISS, missed),
        (summary.REVIEW_MISSING, linked.keys())) for event in names & events}
    for row in late:
        decision = last.get((row["event_id"], row["finding_id"]))
        is_disputed = row["gap"] in (records.TRIAL_CONFLICTED, records.RESULT_REPLACED)
        if decision and results.is_positive(decision.body["decision"]) and (
                row["losses"] or is_disputed):
            found.add((row["gap"] if is_disputed else results.LOSS_STATED, row["event_id"]))
    return [{"reason": reason, "task_id": tasks[event], "references": [event]}
            for reason, event in sorted(found)]


@_operation("review_summary")
def _summarize(call: Call, scope_id: Any, inventory: Any, acceptance: Any, managed: Any,
               receipts: Any) -> Json:
    """Issue the next summary of a scope, and name beside it what it cannot show.

    `unassigned` are events that belong to no single task. `moved_tasks` are events of the scope
    that keep one task while the registry links them otherwise. `undecided` are the open findings
    of the scope, also of a finding whose earlier decision a new hypothesis revision has reopened.
    `undecided_results` are the trials of the scope that no decision settles, each with its gap.
    A loss in one of them, an open conflict and a replaced result each hold back a summary while
    the last decision of their finding is a success. An undecided finding of a latest input, a
    confirmed miss of an audit and a notice that was linked to its task after its review do so
    whatever was decided.
    """
    contract._identifier(scope_id)
    triage._identifiers(inventory)
    reading = records.read_events(call.policy["registry"], call.project)
    inconclusive(reading["reason"] is not None, reading["reason"])
    scope = {"schema_version": 1, "kind": "review_scope", "scope_id": scope_id,
             "inventory": sorted(inventory),
             "inventory_digest": contract.content_id(sorted(inventory)),
             "closures": _scope_closures(call, inventory, reading["value"]["closures"]),
             "acceptance": acceptance,
             "managed": managed, "receipts": receipts}
    decisions = [row.body["decision"] for row in call.records.decisions()]
    events = {row["event_id"] for row in scope["closures"]} | {
        row["event_id"] for row in decisions if row["subject"]["task_id"] in inventory}
    linked, kept = _late_notices(call, reading["value"]), call.records.kept_tasks()
    # An event also belongs to the scope if only its latest input or the registry names the task.
    stated = {event: body["input"]["subject"]["task_id"]
              for event, body in call.records.latest_inputs().items()}
    tasks = {event: task for event, task in {**stated, **linked, **kept}.items()
             if task in inventory}
    present = {**stated, **{row["event_id"]: records.notice_task(row, reading["value"]["links"])
                            for row in reading["value"]["notices"]}}
    beside = {"unassigned": sorted(event for event, task in stated.items() if event not in kept
                                   and None in (task, present[event])),
              "moved_tasks": [row for row in call.moved_tasks(reading["value"])
                              if not {row["task_id"], *row["registry_tasks"]}.isdisjoint(
                                  inventory)],
              "undecided": [row for row in _undecided(call) if row["event_id"] in tasks],
              "undecided_results": [row for row in results.undecided_results(call)
                                    if row["event_id"] in events]}
    saved = call.records.last("review_summary", scope_id)
    previous = saved and saved.body["summary"]
    answer = summary.summarize(scope, [row for row in decisions if row["event_id"] in events],
                               call.records.expenses(events), previous)
    withheld = [*answer["reasons"],
                *_disputed(call, tasks, beside["undecided_results"], linked)]
    if withheld:
        raise Stop("refused", *(row["reason"] for row in withheld),
                   result={"withheld": withheld, **beside})
    if saved is not None and answer["summary"] == previous:
        call.require_expected(saved)
    else:
        call.commit(Step("review_summary", scope_id, {"scope": scope,
                                                      "summary": answer["summary"]}))
    return {"summary": answer["summary"], **beside}


def _undecided(call: Call) -> list[Json]:
    return [{"event_id": event, "finding_ids": found}
            for event, found in call.records.undecided().items()]


# Audit

@_operation("audit_plan")
def _freeze_audit(call: Call, plan: Any) -> Json:
    """Save the plan of an audit before its period and before every judgment in it."""
    digest = contract.content_id(audit.validate_plan(plan))
    if call.records.last("audit_plan", plan["audit_id"]) is None:
        start, now = contract._instant(plan["start"]), contract._instant(call.now)
        refuse(contract._instant(plan["frozen_at"]) > now or now > start or any(
            contract._instant(row.time) >= start for row in call.records.decisions()),
            audit.PLAN_TOO_LATE)
    return _save(call, "audit_plan", plan["audit_id"], plan["audit_id"], request=digest,
                 plan=plan, plan_digest=digest)


def _require_plan_of(call: Call, audit_id: Any) -> Json:
    contract._identifier(audit_id)
    saved = call.records.last("audit_plan", audit_id)
    refuse(saved is None, "plan_missing")
    call.require_open(audit_id)
    return saved.body["plan"]


def _saved_draw(call: Call, audit_id: str) -> Json | None:
    saved = call.records.last("audit_draw", audit_id)
    return saved and saved.body["draw"]


def _require_independent(call: Call, reviewer: Any) -> None:
    reasons = call.role_reasons(reviewer)
    refuse(bool(reasons), *reasons)


@_operation("audit_draw")
def _draw_audit(call: Call, audit_id: Any, reviewer: Any = None) -> Json:
    """Draw once. With a reviewer the answer has the packets that this reviewer may see."""
    plan, judgments = _require_plan_of(call, audit_id), call.records.judgments()
    if reviewer is not None:
        _require_independent(call, reviewer)
    answer = audit.draw(plan, judgments, call.now)
    refuse(answer["status"] == "withheld", *answer["reasons"])
    drawn, digest = answer["draw"], contract.content_id(answer["draw"])
    facts = {row.body["packet_digest"]: row.body["packet"]
             for row in call.records.of("review_input")}

    def packet(case: int) -> Json:
        found = audit.packet(plan, judgments, drawn, case, reviewer)
        return {"case": case, "packet": found["packet"], "reasons": found["reasons"],
                "facts": found["packet"] and facts[found["packet"]["facts_digest"]]}

    packets = [] if reviewer is None else [packet(row["draw"]) for row in drawn["cases"]]
    return {**_save(call, "audit_draw", audit_id, audit_id, request=digest, draw=drawn,
                    draw_digest=digest), "packets": packets}


def _repeated_answer(call: Call, audit_id: str, digest: str, request: str) -> Json | None:
    """Return the equal entry only if it is the last one about its answer."""
    found = [row for row in call.records.of("audit_answer", audit_id)
             if digest in (row.body["answer_digest"], row.body["withdrawn"])]
    return _shown(found[-1].body) if found and call.replays(found[-1], request) else None


def _judges(call: Call, plan: Json, drawn: Json, case: int) -> list[str]:
    """Return everyone who has judged the finding of a drawn case."""
    cases = audit._drawn_cases(plan, audit._population(plan, call.records.judgments()), drawn)
    return [row["worker_id"] for row in cases[case].reviewers] if case in cases else []


class _AnyCase:
    """Stand for the cases of a draw that is not read yet."""

    def __contains__(self, case: object) -> bool:
        return True


def _warn_answer(call: Call, audit_id: str, answer: Json) -> None:
    audit._check_reassessment(answer, _AnyCase())
    if answer["depth"]["value"] == audit.CRITICAL_DEPTH:
        call.warn(CRITICAL_ANSWER, {"audit_id": audit_id, "case": answer["case"]})


def _next_answers(answers: list[Json], answer: Json | None, withdrawn: str | None) -> list[Json]:
    """Return the answers after this entry. The withdrawn one is still among them."""
    refuse(withdrawn is not None and withdrawn not in map(contract.content_id, answers),
           "answer_unknown")
    refuse(answer is not None and answer in answers, "answer_exists")
    return answers if answer is None else [*answers, answer]


@_operation("audit_answer", warns_first=True)
def _record_audit(call: Call, audit_id: Any = None, answer: Any = None, expenses: Any = (),
                  withdrawn: Any = None, confirmed_by: Any = None) -> Json:
    """Save one answer with its expenses, or the withdrawal of an earlier answer."""
    contract._identifier(audit_id)
    triage._optional_digest(withdrawn)
    triage._refuse((answer is None) == (withdrawn is None), "one answer or one withdrawal")
    if answer is not None:
        _warn_answer(call, audit_id, answer)
    call.require_journal()
    plan, drawn = _require_plan_of(call, audit_id), _saved_draw(call, audit_id)
    refuse(drawn is None, "draw_missing")
    expenses = [] if expenses == () else expenses
    digest = withdrawn if answer is None else contract.content_id(answer)
    named = answer or next((row.body["answer"] for row in call.records.of("audit_answer", audit_id)
                            if row.body["answer_digest"] == withdrawn), None)
    if answer is None or answer["confirmation_digest"] is not None:
        refuse(confirmed_by is None, records.AUTHORITY_MISSING)
        call.require_owner(confirmed_by, allows_coordinator=True, without=[
            *(_judges(call, plan, drawn, named["case"]) if named else []),
            *([answer["reviewer"]["worker_id"]] if answer else [])])
    request = contract.content_id([answer, expenses, withdrawn, confirmed_by])
    if saved := _repeated_answer(call, audit_id, digest, request):
        return saved
    if answer is not None:
        _require_independent(call, answer["reviewer"])
    known = call.records.answers(audit_id)
    kept = _next_answers(known.active, answer, withdrawn)
    audit.audit_report(plan, call.records.judgments(), drawn, kept,
                       [*known.expenses, *delivery._records(expenses)])
    return _append(call, "audit_answer", audit_id, request=request, answer=answer,
                   answer_digest=answer and contract.content_id(answer), expenses=expenses,
                   withdrawn=withdrawn, confirmed_by=confirmed_by)


@_operation(is_reading=True)
def _audit_report(call: Call, audit_id: Any) -> Json:
    """Return the report over all saved judgments and answers, and every withdrawal.

    `not_counted` are the answers of workers who have a role in the present policy.
    """
    plan, known = _require_plan_of(call, audit_id), call.records.answers(audit_id)
    not_counted = [
        {"case": answer["case"], "depth": answer["depth"]["value"],
         "answer_digest": contract.content_id(answer), "reason": reason}
        for answer in known.active for reason in call.role_reasons(answer["reviewer"])]
    found = audit.audit_report(plan, call.records.judgments(), _saved_draw(call, audit_id),
                               known.active, known.expenses,
                               uncounted=[row["answer_digest"] for row in not_counted])
    for row in found["escalations"]:
        call.warn(CRITICAL_ANSWER, {"audit_id": audit_id, **row})
    return {"report": found["report"], "withdrawn": known.withdrawn, "not_counted": not_counted}


# Owner records and status

@_operation("reconciliation")
def _reconcile(call: Call, record_kind: Any, key: Any, offered_digest: Any, evidence_digest: Any,
               reconciled_by: Any) -> Json:
    """Confirm the saved record of a key that was offered with other content.

    A ruling belongs to one conflict. The same offer beside a later record needs its own ruling.
    """
    for digest in (offered_digest, evidence_digest):
        contract._hash(digest)
    contract._identifier(record_kind)
    triage._text(key)
    call.require_owner(reconciled_by, allows_coordinator=False)
    named = (record_kind, key, offered_digest)
    found = [row.key for row in call.records.of("conflict") if named == tuple(
        row.body[name] for name in ("record_kind", "scope", "offered_digest"))]
    refuse(not found, CONFLICT_UNKNOWN)
    waiting = [row.key for row in call.records.open_conflicts()
               if row.key in found and row.body["offered_digest"] == offered_digest]

    def request(target: str) -> str:
        return contract.content_id([target, offered_digest, evidence_digest, reconciled_by])

    if not waiting:
        saved = next(filter(None, (_equal_entry(call, "reconciliation", target, request(target))
                                   for target in found)), None)
        refuse(saved is None, CONFLICT_UNKNOWN)
        return saved
    return _append(call, "reconciliation", waiting[0], request=request(waiting[0]),
                   offered_digest=offered_digest, evidence_digest=evidence_digest,
                   reconciled_by=reconciled_by)


def _debts(call: Call) -> list[Json]:
    """Return every overrun, and whether the budget of the policy accepts exactly this amount."""
    budget = call.policy["trial_budget"]
    accepted = {item["trial_id"]: item["debt"] for item in budget["accepted_debts"]
                if item["evidence_digest"] is not None} if budget else {}
    debts = {row["trial_id"]: trials._debt(row) for row in call.records.trials()}
    return [{"trial_id": name, "debt": debt, "accepted": accepted.get(name) == debt}
            for name, debt in debts.items() if debt]


@_operation(is_reading=True)
def _status(call: Call) -> Json:
    """Show the folded journal: trials, debts, conflicts, decisions and open findings."""
    return {
        "enabled": call.policy["enabled"], "records": len(call.records.rows),
        "budget": call.policy["trial_budget"], "trials": call.records.trials(),
        "debts": _debts(call),
        "conflicts": [{"record_kind": row.body["record_kind"], "key": row.body["scope"],
                       "offered_digest": row.body["offered_digest"]}
                      for row in call.records.open_conflicts()],
        "decisions": [{"decision_digest": row.body["decision_digest"],
                       **{name: row.body["decision"][name] for name in (
                           "event_id", "input_revision", "finding_id", "hypothesis_revision",
                           "status", "verification", "provisional", "positive_allowed", "gaps")},
                       **{name: row.body["decision"]["subject"][name] for name in (
                           "task_id", "version")}} for row in call.records.decisions()],
        "undecided": _undecided(call), "undecided_results": results.undecided_results(call),
        "audit_misses": call.records.audit_misses()}


def _replaced(call: Call, saved: Saved, is_missed: bool) -> list[str]:
    """Name everything in the journal and the policy that replaces or weakens a decision."""
    event_id, revision, finding_id, hypothesis = records.decided_key(saved)
    proposed = call.records.of("review_hypothesis",
                               audit.judgment_id(event_id, revision, finding_id))
    scopes = call.records.scopes(call.records.input(event_id, revision))
    causes = {
        INPUT_REPLACED: revision < len(call.records.of("review_input", event_id)),
        HYPOTHESIS_REPLACED: (hypothesis or 0) < len(proposed),
        FINDING_REOPENED: finding_id in call.records.opened(event_id),
        records.AUDIT_MISS: is_missed,
        records.POLICY_CHANGED: saved.body["policy"]["digest"] != call.policy_digest,
        records.KEY_CONFLICTED: any(
            row.body["scope"] in scopes for row in call.records.open_conflicts())}
    return [reason for reason, holds in causes.items() if holds]


@_operation(is_reading=True)
def _decision(call: Call, event_id: Any, finding_id: Any = None, input_revision: Any = None,
              hypothesis_revision: Any = None) -> Json:
    """Return the saved decisions of an event, and whether each one is still the present one.

    Each finding has one row in `decisions`: its last decision with the given revisions. All other
    fields are about the whole event. `is_present` is true without any reason, false with a
    reason that replaces or weakens the decision, and null if only the registry does not answer.
    """
    contract._identifier(event_id)
    if finding_id is not None:
        contract._identifier(finding_id)
    for revision in (input_revision, hypothesis_revision):
        if revision is not None:
            triage._positive(revision)
    refuse(call.records.input(event_id, 1 if input_revision is None else input_revision) is None,
           records.INPUT_MISSING)
    wanted = (event_id, input_revision, finding_id, hypothesis_revision)
    found = {key[2]: row for row in call.records.decisions() for key in [records.decided_key(row)]
             if all(part in (None, own) for part, own in zip(wanted, key))}
    refuse(not found, DECISION_MISSING)
    subject = call.subject(event_id)
    is_read = subject.reason in (None, records.SUBJECT_UNKNOWN)
    misses = [row for row in call.records.audit_misses() if row["event_id"] == event_id]
    rows = []
    for name, saved in sorted(found.items()):
        decision = saved.body["decision"]
        reasons = _replaced(call, saved, bool(misses))
        if is_read and subject.facts != decision["subject"]:
            reasons.append(SUBJECT_CHANGED)
        rows.append({
            "finding_id": name, "input_revision": decision["input_revision"],
            "hypothesis_revision": decision["hypothesis_revision"],
            "is_present": False if reasons else True if subject.reason is None else None,
            "reasons": sorted({*reasons, *filter(None, [subject.reason])}),
            "record_digest": saved.digest, "recorded_at": saved.time, "record": saved.body})
    return {"event_id": event_id, "task_id": call.records.kept_tasks().get(event_id),
            "decisions": rows, "undecided": call.records.undecided().get(event_id, []),
            "undecided_results": [row for row in results.undecided_results(call)
                                  if row["event_id"] == event_id],
            "audit_misses": misses, "moved_tasks": subject.moved if is_read else None}


# Interface

OPERATIONS: dict[str, tuple[str, ...]] = {name: item.kinds for name, item in _OPERATIONS.items()}


def _answer(call: Call | None, status: str, reasons: tuple[str, ...], result: Any) -> Json:
    return copy.deepcopy({
        "status": status, "reasons": sorted(set(reasons)), "result": result,
        "escalations": call.escalations if call else [],
        "head": call.head if call else unknown("not_read")})


class Review:
    """The operations of one review policy.

    `read_policy` returns the present policy or None, and it is asked again before each record.
    `verify` judges economic evidence for the caller. Without it no trial is ever confirmed.
    Every operation is a method that takes its parts by name, the time `now` and optionally
    `expected_head`, the head that the caller saw last.
    """

    def __init__(self, read_policy: Callable[[], Any], *, verify: Verifier | None = None) -> None:
        self.read_policy, self.verify = read_policy, verify

    def _run(self, operation: Operation, now: Any, expected_head: Any, parts: Json) -> Json:
        call = None
        accepted = {name: value for name, value in parts.items() if name in operation.parts}
        for _ in range(_ATTEMPTS):
            try:
                call = Call(operation, self.read_policy, self.verify, now, expected_head)
                if len(accepted) < len(parts) or not accepted.keys() >= operation.required:
                    call.stop_later(Stop("invalid", records.INPUT_INVALID))
                if not operation.warns_first:
                    call.require_journal()
                result = operation.run(call, **accepted)
                is_done = call.has_written or not operation.kinds
                return _answer(call, "done" if is_done else "unchanged", (), result)
            except Stale:
                continue
            except Stop as stop:
                return _answer(call, stop.status, stop.reasons, stop.result)
            except (ValueError, RecursionError) as error:
                code = str(error)
                return _answer(call, "invalid", (
                    records.INPUT_INVALID, *([code] if code in _INPUT_CODES else [])), None)
        return _answer(call, "refused", ("repeat_call",), None)


def _method(operation: Operation) -> Callable[..., Json]:
    def method(self: Review, /, *, now: Any = None, expected_head: Any = records.UNSTATED,
               **parts: Any) -> Json:
        return self._run(operation, now, expected_head, parts)
    method.__name__, method.__doc__ = operation.name, operation.run.__doc__
    return method


for _item in _OPERATIONS.values():
    setattr(Review, _item.name, _method(_item))
