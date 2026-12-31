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
so the earlier trials and their results count in the next decision.

Limits, because the records cannot show it:

- The names of workers, and who calls an operation, are statements.
- That nobody knew an outcome before its cohort, plan or forecast was recorded.
- A row that came from another register is never started here. Two registers that both reserved
  the same trial themselves can each start it, unless the first one is taken over in order.
- A confirmed older reserved copy can bring back a released trial.
- An experiment is saved as a whole, so one that exceeds the size of a record is refused.
"""
from __future__ import annotations

from collections.abc import Callable
import copy
from datetime import datetime, timedelta
from fractions import Fraction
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
    Call, Json, Operation, Saved, Stale, Step, Stop, Verifier, inconclusive, known,
    read_closures, read_corrections, read_coverage, read_interrupted, read_report, read_triage,
    recompute, refuse, unknown, validate_policy)
import retro_summary as summary
import retro_triage as triage
import retro_trials as trials
import usage_telemetry_contract as contract

# Reason codes that more than one rule can give
BUDGET_MISSING = "budget_missing"
COHORT_NOT_FROZEN = "cohort_not_frozen"
CONFLICT_UNKNOWN = "conflict_unknown"
CRITICAL_ANSWER = "critical_audit_answer"
RECORD_CONFLICT = "record_conflict"
SIGNAL_VANISHED = "signal_vanished"

# Codes of malformed input that tell the caller what to change
_INPUT_CODES = {"cohort_mismatch", "recursive_subject", "reserved_finding_id", "origin_reserved",
                "reference_outside_range", "range_outside_noise", "inventory_mismatch"}
_ATTEMPTS = 3  # A faster writer makes an operation read and decide again.

_OPERATIONS: dict[str, Operation] = {}


def _operation(*kinds: str, is_reading: bool = False, warns_first: bool = False
               ) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Enter a function in the table of operations, with the record kinds that it can append."""
    def enter(run: Callable[..., Any]) -> Callable[..., Any]:
        name = run.__name__.removeprefix("_")
        _OPERATIONS[name] = Operation(name, run, kinds, is_reading, warns_first)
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
    if call.replays(saved, fields["request"], fields.get("inputs")):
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


def _nature(body: Json, finding_id: str) -> str:
    """Return the nature of an observation. A loss and an unobserved event are problems."""
    return next((item["nature"] for item in body["input"]["observations"]
                 if item["finding_id"] == finding_id), "problem")


# Cohort, scan and intake

@_operation("review_cohort")
def _record_cohort(call: Call, cohort: Any) -> Json:
    """Freeze a cohort before the first input that is compared with it."""
    triage.validate_cohort(cohort)
    refuse(contract._instant(cohort["frozen_at"]) > contract._instant(call.now),
           COHORT_NOT_FROZEN)
    digest, key = contract.content_id(cohort), f"{cohort['cohort_id']}:{cohort['revision']}"
    return _save(call, "review_cohort", key, key, request=digest, cohort=cohort,
                 cohort_digest=digest)


@_operation()
def _scan(call: Call) -> Json:
    """List every closure version and notice that has no decision or an open finding."""
    registry = call.policy["registry"]
    closures, signals = (read(registry, call.project) for read in (read_closures, read_triage))
    if reason := closures["reason"] or signals["reason"]:
        raise Stop("inconclusive", reason)
    reviewed = {row.body["decision"]["event_id"]: row.body["decision"]["subject"]["version"]
                for row in call.records.decisions()}
    undecided = call.records.undecided()

    def listed(rows: list[Json]) -> list[Json]:
        return [{**row, "undecided": undecided.get(row["event_id"], [])} for row in rows
                if row["event_id"] in undecided
                or reviewed.get(row["event_id"], 0) < row.get("version", 1)]

    return {"clock": closures["value"]["clock"],
            "closures": listed([row for row in closures["value"]["closures"]
                                if row["state"] != "superseded"]),
            "signals": listed(signals["value"])}


def _warn_critical(call: Call, record: Json, cohort: Json | None) -> None:
    """Warn about every critical finding, also without a journal, a cohort or a source."""
    alone = {**record, "input_revision": 1, "predecessor": None}
    for item in triage.triage(alone, cohort)["findings"]:
        if item["depth"] == audit.CRITICAL_DEPTH:
            call.warn(item["reason"], {"gaps": item["gaps"]}, record["subject"]["event_id"],
                      item["finding_id"])


def _find_cohort(call: Call, digest: Any) -> Saved | None:
    return next((row for row in call.records.of("review_cohort")
                 if row.body["cohort_digest"] == digest), None)


def _require_new_input(call: Call, event_id: str, cohort: Saved | None, cohort_digest: Any,
                       forecast_link: str | None) -> None:
    """Refuse a cohort that is not older than the first input, and an unknown forecast."""
    first = next(iter(call.records.of("review_input", event_id)), None)
    refuse(cohort_digest is not None and (
        cohort is None or first is not None and cohort.number > first.number), COHORT_NOT_FROZEN)
    refuse(forecast_link is not None and forecast_link not in {
        row.body["decision_digest"] for row in call.records.decisions()}, "forecast_unknown")


@_operation("review_input", warns_first=True)
def _intake(call: Call, event_id: Any, input_revision: Any, observations: Any, sources: Any,
            cohort_digest: Any = None, draft_digest: Any = None,
            forecast_link: Any = None) -> Json:
    """Derive an input from the registry and its sources, and select the depth of each finding."""
    records.event_key(event_id, input_revision)
    triage._optional_digest(forecast_link)
    subject, reason = call.subject(event_id)
    read = records.read_sources(sources, subject)
    earlier = call.records.input(event_id, input_revision - 1)
    record = {
        "schema_version": 1, "kind": "review_input", "project_id": call.project,
        "subject": subject, "input_revision": input_revision,
        "predecessor": earlier and earlier["input_digest"], "cohort_digest": cohort_digest,
        **read.facts, "observations": observations, "draft_digest": draft_digest,
        "policy_digest": call.policy_digest}
    saved_cohort = _find_cohort(call, cohort_digest)
    cohort = saved_cohort and saved_cohort.body["cohort"]
    _warn_critical(call, record, cohort)

    call.require_journal()
    refuse(reason == records.SUBJECT_UNKNOWN, records.SUBJECT_UNKNOWN)
    if failures := [*read.failures, *([reason] if reason else [])]:
        raise Stop("inconclusive", *failures)
    refuse(any(owner != (call.project, subject["task_id"]) for owner in read.owners),
           "source_differs")
    call.require_open(event_id, saved_cohort and saved_cohort.key)
    request = contract.content_id([event_id, input_revision, cohort_digest, draft_digest,
                                   forecast_link, sorted(map(contract.content_id, observations))])
    inputs = contract.content_id([subject, read.facts, read.digests])
    if saved := _saved_revision(call, "review_input", event_id, input_revision, event_id, request,
                                inputs):
        return saved
    _require_new_input(call, event_id, saved_cohort, cohort_digest, forecast_link)
    packet = assessment.facts_packet(record, cohort)
    return _append(
        call, "review_input", event_id, request=request, inputs=inputs, input=record,
        input_digest=contract.content_id(record), sources=read.digests,
        triage=triage.triage(record, cohort), packet=packet,
        packet_digest=contract.content_id(packet), forecast_link=forecast_link)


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
def _route(call: Call, notices: Any) -> Json:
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
    body = call.require_latest_input(event_id, input_revision)
    answer = assessment.check_seal(seal, packet_digest=body["packet_digest"],
                                   roles=call.policy["roles"])
    key = records.event_key(event_id, input_revision)
    if call.records.last("critic_seal", key) is None:
        refuse(not answer["accepted"], *answer["reasons"])
        exposed = [call.records.seal(row.key) for row in call.records.of("review_disclosure")
                   if row.body["event_id"] == event_id]
        refuse(any(assessment._is_same_worker(seal["critic"], old["critic"]) for old in exposed),
               "critic_exposed")
    return _save(call, "critic_seal", key, event_id, conflict="seal_exists",
                 request=answer["seal_digest"], seal=seal, seal_digest=answer["seal_digest"],
                 packet_digest=body["packet_digest"])


@_operation("review_disclosure")
def _disclose(call: Call, event_id: Any, input_revision: Any, draft: Any) -> Json:
    """Return the draft of the author after the seal. The journal keeps its digest only."""
    body = call.require_latest_input(event_id, input_revision)
    key, digest = records.event_key(event_id, input_revision), body["input"]["draft_digest"]
    answer = assessment.check_disclosure(
        draft, draft_digest=digest, packet_digest=body["packet_digest"],
        seal=call.require_seal(key), roles=call.policy["roles"])
    refuse(not answer["accepted"], *answer["reasons"])
    text = draft.decode("utf-8")
    shown = _save(call, "review_disclosure", key, event_id, request=digest, event_id=event_id,
                  draft_digest=digest, seal_digest=answer["seal_digest"])
    return {**shown, "draft": text}


def _require_disclosure(call: Call, event_id: Any, input_revision: Any) -> tuple[Json, Json]:
    """Return the input and the seal after the draft, if there is one, was disclosed."""
    body = call.require_latest_input(event_id, input_revision)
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


@_operation("review_hypothesis")
def _propose(call: Call, event_id: Any, input_revision: Any, finding_id: Any,
             hypothesis: Any) -> Json:
    """Save the next revision of the hypothesis of one finding."""
    body, seal = _require_disclosure(call, event_id, input_revision)
    _finding(body, finding_id)
    digest, request = assessment.hypothesis_digest(hypothesis), contract.content_id(hypothesis)
    name = audit.judgment_id(event_id, input_revision, finding_id)
    if saved := _saved_revision(call, "review_hypothesis", name, hypothesis["revision"], event_id,
                                request):
        return saved
    answer = assessment.check_hypothesis(
        hypothesis, nature=_nature(body, finding_id), seal=seal, roles=call.policy["roles"],
        packet_digest=body["packet_digest"], remaining=_remaining(call))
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
        call.require_unchanged(source)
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
           "decision_exists")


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
    """Hold the cap of a trial of the latest hypothesis revision, while its signal is present."""
    triage._choice(role, assessment.TRIAL_ROLES)
    trials._check_plan(plan)
    task = _task(call, plan, project_id, authorization_digest)
    body = call.require_input(event_id, input_revision)
    call.require_open(event_id)
    finding, latest = _finding(body, finding_id), call.records.of("review_input", event_id)[-1]
    refuse(all(item["finding_id"] != finding_id
               for item in latest.body["triage"]["findings"]), SIGNAL_VANISHED)
    hypothesis = _require_plan(call, body, finding_id, plan)
    _require_undecided(call, event_id, input_revision, finding_id, hypothesis["revision"])
    seal = call.require_seal(records.event_key(event_id, input_revision))
    is_current = call.is_current(body)
    budget = _budget_step(call)
    answer = trials.admit_trial(
        call.records.trials(), budget=call.policy["trial_budget"], plan=plan, grant=grant,
        signal={"trial": finding["trial"], "current": is_current,
                "evidence_digest": body["input_digest"]},
        roles=call.trial_roles(seal), now=call.now)
    if answer["status"] == "unchanged":
        _require_authority(call, grant, is_current)
    return _change(
        call, "trial_reservation", answer, budget, plan=plan, grant=grant, event_id=event_id,
        input_revision=input_revision, finding_id=finding_id, role=role, task=task,
        hypothesis_digest=plan["hypothesis_digest"], request=contract.content_id(
            [event_id, input_revision, finding_id, plan, grant, role, task]))


@_operation("trial_budget", "trial_start")
def _start_trial(call: Call, trial_id: Any, grant: Any) -> Json:
    """Mark a trial that was reserved here as started. Work begins only after `done`."""
    row, reserved = _require_trial(call, trial_id), call.records.last("trial_reservation", trial_id)
    refuse(reserved is None or row["origin"] != trials.LOCAL_ORIGIN, "trial_not_local")
    event_id, revision = reserved.body["event_id"], reserved.body["input_revision"]
    call.require_open(event_id)
    budget = _budget_step(call)
    answer = trials.start_trial(
        call.records.trials(), budget=call.policy["trial_budget"], trial_id=trial_id, grant=grant,
        roles=call.trial_roles(call.records.seal(records.event_key(event_id, revision))),
        now=call.now)
    is_current = call.is_current(call.records.input(event_id, revision))
    if answer["status"] == "unchanged":
        _require_authority(call, grant, is_current)
    refuse(answer["status"] == "done" and not is_current, SIGNAL_VANISHED)
    return _change(call, "trial_start", answer, budget, grant=grant,
                   request=contract.content_id([trial_id, grant]))


@_operation("trial_release")
def _release_trial(call: Call, trial_id: Any, proof_digest: Any, reason: Any) -> Json:
    """Free a reserved trial that is proven not to have started."""
    _require_trial(call, trial_id)
    release = {"proof_digest": proof_digest, "reason": reason}
    return _change(call, "trial_release", trials.release_trial(
        call.records.trials(), trial_id=trial_id, **release), release=release)


@_operation("trial_unresolved", "trial_settlement")
def _settle_trial(call: Call, trial_id: Any, outcome: Any, reason: Any = None,
                  evidence_digest: Any = None, experiment: Any = None, expenses: Any = None,
                  shared_expenses: Any = None) -> Json:
    """Settle a trial, or mark one as unresolved whose beginning or end is unknown.

    The equal settlement of a row that another register settled leaves the row as it is, but it
    brings the experiment, which a conclusion needs.
    """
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
    return _change(call, "trial_settlement", answer, settlement=statement)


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

# The reasons of these conclusions say what is missing, so a decision shows them as gaps.
_OPEN_ENDS = ("missing_data", "unresolved_investigation")


class _Case(NamedTuple):
    """Everything that is saved about one finding of one input."""

    body: Json
    finding: Json
    seal: Json | None
    hypothesis: Json | None
    own: list[Saved]  # Reservations of the trials with the same hypothesis digest
    others: list[Saved]


def _case(call: Call, event_id: str, input_revision: int, finding_id: str) -> _Case:
    body = call.require_input(event_id, input_revision)
    is_ordinary = body["triage"]["status"] == summary.NO_SIGNAL
    finding = body["triage"] if is_ordinary and finding_id == triage.EVENT_FINDING \
        else _finding(body, finding_id)
    proposed = call.records.last("review_hypothesis",
                                 audit.judgment_id(event_id, input_revision, finding_id))
    digest = proposed and proposed.body["hypothesis_digest"]
    found = {row.key: row for row in call.records.of("trial_reservation")
             if (row.body["event_id"], row.body["finding_id"]) == (event_id, finding_id)}
    reserved = [found[name] for name in sorted(found)]
    return _Case(
        body, finding, call.records.seal(records.event_key(event_id, input_revision)),
        proposed and proposed.body["hypothesis"],
        [row for row in reserved if row.body["hypothesis_digest"] == digest],
        [row for row in reserved if row.body["hypothesis_digest"] != digest])


def _judged(call: Call, reserved: Saved, seal: Json | None, verify: Verifier | None
            ) -> Json | None:
    """Judge the saved experiment of a trial, or return None without one."""
    settlement = call.records.settlement(call.records.register[reserved.key])
    if settlement is None or settlement["experiment"]["value"] is None:
        return None
    started = call.records.last("trial_start", reserved.key) or reserved
    return trials.check_result(
        reserved.body["plan"], settlement["experiment"]["value"],
        lambda request: recompute(request, verify), grant=started.body["grant"],
        roles=call.trial_roles(seal))


def _results(call: Call, case: _Case) -> dict[str, Json | None]:
    """Judge every trial and warn about every stated loss, also when the verifier fails."""
    def judged(verify: Verifier | None) -> dict[str, Json | None]:
        return {row.key: _judged(call, row, case.seal, verify) for row in case.own}

    has_failed = False
    try:
        results = judged(call.verify)
    except records.VerifierFailed:
        has_failed, results = True, judged(None)
    except ImportError:
        raise Stop("inconclusive", records.MODULE_UNAVAILABLE) from None
    for row in case.own:
        result = results[row.key]
        if result and result["stated_losses"]:
            call.warn(assessment._LOSS_STATED,
                      {"trial_id": row.key, "losses": result["stated_losses"]},
                      row.body["event_id"], row.body["finding_id"])
    inconclusive(has_failed, "verifier_unavailable")
    return results


def _conclusion_facts(call: Call, case: _Case, results: dict[str, Json | None],
                      statement: Json) -> Json:
    """Join the saved facts of a case with what the coordinator states about it."""
    result, source, register = case.body["triage"], case.body["input"], call.records.register
    tried = {name for row in case.others if register[row.key]["state"] != "released"
             for name in row.body["task"]["inputs"]}
    return {
        "schema_version": 1, "kind": "conclusion_facts", "depth": case.finding["depth"],
        "nature": _nature(case.body, statement["finding_id"]), "cause": statement["cause"],
        "closure": source["subject"]["closure"],
        "evidence": case.finding["facts"]["evidence"] if "facts" in case.finding
        else source["evidence"]["state"],
        "remedy": statement["remedy"], "provisional": result["provisional"],
        "positive_allowed": result["positive_allowed"],
        "across_projects": statement["across_projects"], "safeguards": source["safeguards"],
        "seal": case.seal and assessment.check_seal(
            case.seal, packet_digest=case.body["packet_digest"], roles=call.policy["roles"]),
        "used_inputs": sorted(tried.union(statement["used_inputs"])),
        "trials": [{"trial_id": row.key, "role": row.body["role"], **row.body["task"],
                    "state": register[row.key]["state"], "result": results[row.key]}
                   for row in case.own]}


def _follow_up(now: str, days: int) -> str:
    try:
        moment = datetime.fromisoformat(now[:19]) + timedelta(days=days)
    except OverflowError:
        raise ValueError("invalid follow-up") from None
    return moment.isoformat() + now[19:]


def _decision_gaps(case: _Case, conclusion: Json) -> list[str]:
    """Collect everything that is missing or speaks against a decision."""
    gaps = {*case.finding["gaps"], *conclusion["gaps"], *case.body["input"]["evidence"]["gaps"]}
    if conclusion["status"] in _OPEN_ENDS:
        gaps.update(conclusion["reasons"])
    if case.seal and any(case.seal["judgment"][name] != "confirmed"
                         for name in ("cost", "quality")):
        gaps.add("critic_doubt")
    if case.others:
        gaps.add("other_hypothesis_tried")
    return sorted(gaps)


def _trial_fields(call: Call, case: _Case, results: dict[str, Json | None]) -> Json:
    """Return what a decision repeats of its hypothesis, its trials and their expenses."""
    rows = [call.records.register[row.key] for row in case.own]
    originals = [results[row.key] for row in case.own if row.body["role"] == "original"]
    expenses = {*(item["expense_id"] for item in case.body["input"]["expenses"]),
                *(name for row in rows for name in row["expense_ids"])}
    return {
        "hypothesis_revision": case.hypothesis and case.hypothesis["revision"],
        "alternatives": [case.hypothesis["rival"]] if case.hypothesis else [],
        **{name: case.hypothesis and case.hypothesis[name]
           for name in ("cap", "remaining_trials", "stop_rule")},
        "trial_ids": [row["trial_id"] for row in rows],
        "outcome_digests": [row["outcome_digest"] for row in rows if row["outcome_digest"]],
        "recomputation_digest": next(
            (result["recomputation_digest"] for result in originals if result), None),
        "expense_ids": sorted(expenses)}


def _decision(call: Call, case: _Case, conclusion: Json, results: dict[str, Json | None],
              finding_id: str, duration_ms: int | None) -> Json:
    source, result = case.body["input"], case.body["triage"]
    trial_fields = _trial_fields(call, case, results)
    event_id = source["subject"]["event_id"]
    own = (event_id, source["input_revision"], finding_id, trial_fields["hypothesis_revision"])
    earlier = [row for row in call.records.decisions() if records.decided_key(row) != own
               and records.decided_key(row)[::2] == own[::2]]
    return {
        "schema_version": 1, "kind": "review_decision", "event_id": event_id,
        "input_revision": source["input_revision"], "finding_id": finding_id,
        "subject": result["subject"],
        **{name: case.finding[name] for name in ("depth", "trial", "reason", "action")},
        "gaps": _decision_gaps(case, conclusion),
        **{name: conclusion[name] for name in ("status", "verification")},
        **{name: result[name] for name in ("positive_allowed", "provisional")},
        "cohort_digest": source["cohort_digest"],
        "seal_digest": case.seal and contract.content_id(case.seal),
        "objection": case.seal and case.seal["objection"], **trial_fields,
        "forecast_link": case.body["forecast_link"],
        "follow_up_by": _follow_up(call.now, call.policy["follow_up_days"]),
        "coverage": {**source["evidence"], "sources": case.body["sources"]},
        "duration_ms": unknown("not_recorded") if duration_ms is None else known(duration_ms),
        "predecessor": earlier[-1].body["decision_digest"] if earlier else None}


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
    """Judge every trial again and decide one finding of one input and hypothesis revision."""
    statement = {"finding_id": finding_id, "cause": cause, "remedy": remedy,
                 "across_projects": across_projects,
                 "used_inputs": [] if used_inputs == () else used_inputs}
    _check_statement(statement, duration_ms, without_critic)
    case = _case(call, event_id, input_revision, finding_id)
    results = _results(call, case)
    call.require_open(event_id)
    revision = case.hypothesis and case.hypothesis["revision"]
    name = contract.content_id([event_id, input_revision, finding_id, revision])
    if call.records.last("review_decision", name) is None:
        call.require_latest_input(event_id, input_revision)
        refuse(case.seal is None and not without_critic, records.SEAL_MISSING)
    inconclusive(not call.is_current(case.body), records.INPUTS_CHANGED)
    facts = _conclusion_facts(call, case, results, statement)
    conclusion = assessment.conclude(facts)
    decision = _decision(call, case, conclusion, results, finding_id, duration_ms)
    judged = [Step("trial_recomputation", trial_id, {
        "trial_id": trial_id, "outcome_digest": call.records.register[trial_id]["outcome_digest"],
        "result": result}) for trial_id, result in results.items() if result]
    return _save(
        call, "review_decision", name, event_id, *judged,
        request=contract.content_id([
            event_id, input_revision, {**statement, "used_inputs": sorted(
                statement["used_inputs"])}, duration_ms, without_critic]),
        inputs=contract.content_id(facts), decision=decision,
        decision_digest=contract.content_id(decision), conclusion=conclusion,
        reviewer=case.seal["critic"] if case.seal else call.policy["roles"]["coordinator"],
        facts_digest=case.body["packet_digest"])


# Summary

def _scope_closures(call: Call, inventory: list[str]) -> list[Json]:
    """Return every closure version of the tasks, each with the corrections of its closure."""
    registry = call.policy["registry"]
    reading = read_closures(registry, call.project)
    inconclusive(reading["reason"] is not None, reading["reason"])
    rows = [row for row in reading["value"]["closures"] if row["task_id"] in inventory]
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


@_operation("review_summary")
def _summarize(call: Call, scope_id: Any, inventory: Any, acceptance: Any, managed: Any,
               receipts: Any) -> Json:
    """Issue the next summary of a scope, and name beside it what it cannot show.

    `unassigned` are decided events without a known task. `undecided` are the open findings of
    the scope, also of a finding whose earlier decision a new hypothesis revision has reopened.
    """
    contract._identifier(scope_id)
    triage._identifiers(inventory)
    scope = {"schema_version": 1, "kind": "review_scope", "scope_id": scope_id,
             "inventory": sorted(inventory),
             "inventory_digest": contract.content_id(sorted(inventory)),
             "closures": _scope_closures(call, inventory), "acceptance": acceptance,
             "managed": managed, "receipts": receipts}
    decisions = [row.body["decision"] for row in call.records.decisions()]
    events = {row["event_id"] for row in scope["closures"]} | {
        row["event_id"] for row in decisions if row["subject"]["task_id"] in inventory}
    beside = {"unassigned": sorted({row["event_id"] for row in decisions
                                    if row["subject"]["task_id"] is None} - events),
              "undecided": [row for row in _undecided(call) if row["event_id"] in events]}
    saved = call.records.last("review_summary", scope_id)
    previous = saved and saved.body["summary"]
    answer = summary.summarize(scope, [row for row in decisions if row["event_id"] in events],
                               call.records.expenses(events), previous)
    if answer["status"] == "withheld":
        raise Stop("refused", *(row["reason"] for row in answer["reasons"]),
                   result={"withheld": answer["reasons"], **beside})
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


@_operation("audit_draw")
def _draw_audit(call: Call, audit_id: Any, reviewer: Any = None) -> Json:
    """Draw once. With a reviewer the answer has the packets that this reviewer may see."""
    plan, judgments = _require_plan_of(call, audit_id), call.records.judgments()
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


def _answers(call: Call, audit_id: str) -> tuple[list[Json], list[Json]]:
    """Return the answers that were not withdrawn, and all expenses, which stay spent."""
    saved = [row.body for row in call.records.of("audit_answer", audit_id)]
    withdrawn = {body["withdrawn"] for body in saved}
    return ([body["answer"] for body in saved
             if body["answer"] is not None and body["answer_digest"] not in withdrawn],
            [item for body in saved for item in body["expenses"]])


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
def _record_audit(call: Call, audit_id: Any, answer: Any = None, expenses: Any = (),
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
    if answer is None or answer["confirmation_digest"] is not None:
        refuse(confirmed_by is None, records.AUTHORITY_MISSING)
        call.require_owner(confirmed_by, allows_coordinator=True,
                           without=[answer["reviewer"]["worker_id"]] if answer else [])
    expenses = [] if expenses == () else expenses
    request = contract.content_id([answer, expenses, withdrawn, confirmed_by])
    if saved := _equal_entry(call, "audit_answer", audit_id, request):
        return saved
    answers, paid = _answers(call, audit_id)
    kept = _next_answers(answers, answer, withdrawn)
    audit.audit_report(plan, call.records.judgments(), drawn, kept,
                       [*paid, *delivery._records(expenses)])
    return _append(call, "audit_answer", audit_id, request=request, answer=answer,
                   answer_digest=answer and contract.content_id(answer), expenses=expenses,
                   withdrawn=withdrawn, confirmed_by=confirmed_by)


@_operation(is_reading=True)
def _audit_report(call: Call, audit_id: Any) -> Json:
    """Return the report over all saved judgments and answers."""
    plan = _require_plan_of(call, audit_id)
    found = audit.audit_report(plan, call.records.judgments(), _saved_draw(call, audit_id),
                               *_answers(call, audit_id))
    for row in found["escalations"]:
        call.warn(CRITICAL_ANSWER, {"audit_id": audit_id, **row})
    return {"report": found["report"]}


# Owner records and status

@_operation("reconciliation")
def _reconcile(call: Call, record_kind: Any, key: Any, offered_digest: Any, evidence_digest: Any,
               reconciled_by: Any) -> Json:
    """Confirm the saved record of a key that was offered with other content."""
    for digest in (offered_digest, evidence_digest):
        contract._hash(digest)
    contract._identifier(record_kind)
    triage._text(key)
    call.require_owner(reconciled_by, allows_coordinator=False)
    named = (record_kind, key, offered_digest)
    found = next((row.key for row in call.records.of("conflict") if named == tuple(
        row.body[name] for name in ("record_kind", "scope", "offered_digest"))), None)
    refuse(found is None, CONFLICT_UNKNOWN)
    request = contract.content_id([found, offered_digest, evidence_digest, reconciled_by])
    if saved := _equal_entry(call, "reconciliation", found, request):
        return saved
    refuse(any(row.body["offered_digest"] == offered_digest
               for row in call.records.of("reconciliation", found)), CONFLICT_UNKNOWN)
    return _append(call, "reconciliation", found, request=request, offered_digest=offered_digest,
                   evidence_digest=evidence_digest, reconciled_by=reconciled_by)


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
                           "status", "verification")}} for row in call.records.decisions()],
        "undecided": _undecided(call)}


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
        for _ in range(_ATTEMPTS):
            try:
                call = Call(operation, self.read_policy, self.verify, now, expected_head)
                if not operation.warns_first:
                    call.require_journal()
                result = operation.run(call, **parts)
                is_done = call.has_written or not operation.kinds
                return _answer(call, "done" if is_done else "unchanged", (), result)
            except Stale:
                continue
            except Stop as stop:
                return _answer(call, stop.status, stop.reasons, stop.result)
            except (ValueError, RecursionError) as error:
                code = str(error)
                return _answer(call, "invalid", (
                    "input_invalid", *([code] if code in _INPUT_CODES else [])), None)
        return _answer(call, "refused", (records.STALE_HEAD,), None)


def _method(operation: Operation) -> Callable[..., Json]:
    def method(self: Review, *, now: Any, expected_head: Any = records.UNSTATED,
               **parts: Any) -> Json:
        return self._run(operation, now, expected_head, parts)
    method.__name__, method.__doc__ = operation.name, operation.run.__doc__
    return method


for _item in _OPERATIONS.values():
    setattr(Review, _item.name, _method(_item))
