"""Judge the trials of a finding: their stated losses, their verdicts and the decision.

`read_losses` is the only place that reads what a settled result says about a loss of the
candidate. Settlement, conclusion, status, scan and summary all use it, so a loss does not depend
on the hypothesis, the input revision, an earlier decision, the verdict or a complete experiment.
What cannot be read is a named gap, never the statement that nothing was lost.

`split` tells which trials belong to the question that is decided now. Every other trial of the
finding is named beside the decision, and its inputs, holdout, cost and losses still count.

This module imports `retro_review_records`, and `retro_review` imports both. Nothing goes back.
"""
from __future__ import annotations

from collections.abc import Iterable
import copy
from datetime import datetime, timedelta
from fractions import Fraction
import functools
import json
from pathlib import Path
import sys
from typing import Any, NamedTuple

if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import retro_assessment as assessment
import retro_audit as audit
import retro_review_records as records
from retro_review_records import Call, Json, Saved, Stop, Verifier, inconclusive, known, unknown
import retro_summary as summary
import retro_trials as trials
import usage_telemetry_contract as contract

# Reason codes that more than one rule can give
AUTHORIZATION_DIFFERS = "authorization_differs"
AUTHORIZATION_MISSING = "authorization_missing"
HOLDOUT_UNKNOWN = "holdout_unknown"
LOSS_STATED = assessment._LOSS_STATED
LOSSES_INCOMPLETE = "losses_incomplete"
LOSSES_UNREAD = "losses_unread"
NOT_SINGLE = "original_not_single"
OTHER_HYPOTHESIS = "other_hypothesis_tried"
PLAN_DIFFERS = "plan_differs"

# The reasons of these conclusions say what is missing, so a decision shows them as gaps.
_OPEN_ENDS = ("missing_data", "unresolved_investigation")


def _distinct(rows: Iterable[Json]) -> list[Json]:
    return list({contract.canonical_bytes(row): row for row in rows}.values())


# Stated losses

class Reading(NamedTuple):
    """What a result says about the losses of its candidate, and what could not be read."""

    losses: list[Json]
    gaps: list[str]
    candidate: str | None  # The digest of the candidate
    family: str | None  # The holdout family


def _stated_losses(report: Json, candidate: str) -> list[Json]:
    """Return every harm that a report shows for the candidate, also one below its margin."""
    facts, safeguards = report["facts"], report["safeguards"]
    rows = [row for name in ("hard_losses", "critical_failures") for row in facts[name]
            if row["role"] == "candidate"]
    named = [{"safeguard_id": row["safeguard_id"]} for row in safeguards["harm"]["safeguards"]
             if row["state"] == "worse"]
    named += [{"reason": reason} for reason in safeguards["comparison"]["gate"]["reasons"]
              if reason in _REJECTING]
    return _distinct([*rows, *({"arm_id": candidate, "role": "candidate", **row}
                               for row in named)])


def _at(value: Any, *path: str) -> Any:
    """Follow the names through dictionaries, or return None."""
    for name in path:
        value = value.get(name) if isinstance(value, dict) else None
    return value


def _rows(value: Any, *path: str) -> list[Json]:
    found = _at(value, *path)
    return [row for row in found if isinstance(row, dict)] if isinstance(found, list) else []


def _hash_or_none(value: Any) -> str | None:
    try:
        contract._hash(value)
    except ValueError:
        return None
    return value


def _candidate_arm(plan: Any) -> Json:
    """Return the readable name and release digest of the candidate."""
    name = records.name_or_none(_at(plan, "contrast", "candidate"))
    arm = next((row for row in _rows(plan, "arms")
                if row.get("role") == "candidate" and name in (None, row.get("arm_id"))), {})
    return {"arm_id": name or records.name_or_none(arm.get("arm_id")),
            "digest": _hash_or_none(arm.get("release_digest"))}


def _raw_losses(request: Any, candidate: str | None) -> list[Json]:
    """Read the events of a request that nobody can evaluate, one by one."""
    arms = {row["assignment_id"]: row.get("arm_id")
            for row in (*_rows(request, "ledger_input", "assignments"),
                        *_rows(request, "outcomes", "rows"))
            if isinstance(row.get("assignment_id"), str)}

    def is_own(row: Json) -> bool:
        name = row.get("assignment_id")
        return candidate is not None and isinstance(name, str) and arms.get(name) == candidate

    def is_harm(row: Json) -> bool:
        count = _at(row, "events", "value")
        return type(count) is int and count > 0

    events = [("safeguard_id", row) for row in _rows(request, "outcomes", "events")
              if is_harm(row)]
    failures = [("event_id", row) for row in _rows(request, "outcomes", "critical_failures")]
    return _distinct({"arm_id": candidate, "role": "candidate",
                      name: records.name_or_none(row.get(name))}
                     for name, row in (*events, *failures) if is_own(row))


@functools.lru_cache(maxsize=32)
def _read_request(text: bytes) -> tuple[list[Json], list[str]] | None:
    """Evaluate a request only for its losses, as if all its evidence were confirmed."""
    import economics_view  # noqa: F401
    import golden_report
    request = json.loads(text)
    report = golden_report.absolute_savings_view(request, lambda record: True)
    arm = request["plan"]["contrast"]["candidate"]
    is_unknown = any(row["arm_id"] == arm for row in report["diagnostics"]["unknown_harm"])
    return _stated_losses(report, arm), ["harm_unknown"] if is_unknown else []


def read_losses(experiment: Any) -> Reading:
    """Read the losses that an experiment states, whatever else is missing or malformed."""
    request = _at(experiment, "value", "request")
    if request is None:
        return Reading([], [LOSSES_UNREAD], None, None)
    arm = _candidate_arm(_at(request, "plan"))
    try:
        losses, gaps = copy.deepcopy(_read_request(contract.canonical_bytes(request)))
    except Exception:  # Whatever stops the evaluation, the single events are still read.
        losses, gaps = _raw_losses(request, arm["arm_id"]), [LOSSES_INCOMPLETE]
    return Reading(losses, gaps, arm["digest"],
                   records.name_or_none(_at(request, "plan", "holdout", "family")))


def warn_losses(call: Call, trial_id: Any, losses: list[Json], reserved: Saved | None) -> None:
    if losses:
        body = reserved.body if reserved else {}
        call.warn(LOSS_STATED, {"trial_id": _hash_or_none(trial_id), "losses": losses},
                  body.get("event_id"), body.get("finding_id"))


# Recomputation

_REJECTING = {"safeguard_worse", "autonomy_reduced", "delay_limit_exceeded"}
_NARROWING = {"stage_not_confirmatory", "recomputation_absent"}
_SUPPORTING = {"local_only", "eligible_for_owner_review"}


def _bounds(report: Json) -> tuple[Fraction, Fraction] | None:
    """Return the interval of the saving, or None while it is withheld."""
    interval = report["estimate"]["interval"]["value"]
    return interval and (Fraction(interval["lower"]), Fraction(interval["upper"]))


def _is_supported(report: Json, bounds: tuple[Fraction, Fraction] | None) -> bool:
    gates = report["facts"]["gates"]
    has_outcome = report["outcome"] in _SUPPORTING or (
        report["outcome"] == "inconclusive" and _NARROWING.issuperset(report["reasons"]))
    return (has_outcome and bounds is not None and bounds[0] > 0
            and not report["diagnostics"]["unknown_harm"]
            and gates["safeguards"]["passed"] and gates["obligations"]["passed"])


def _verdict(report: Json, losses: list[Json]) -> str:
    """Apply the table of verdicts to a report that was just built."""
    if not report["facts"]["evidence"]["complete"]:
        return "undecided"
    bounds = _bounds(report)
    is_dearer = not report["failed_arms"] and bounds is not None and bounds[1] <= 0
    if losses or is_dearer:
        return "rejected"
    return "confirmed" if _is_supported(report, bounds) else "undecided"


def recompute(request: Json, verify: Verifier | None = None) -> Json:
    """Build the economic report again from its request and judge it.

    Without a verifier every record is refused, so the evidence is never complete. The digest
    of a report is its `content_id`. Nothing is read from a report that somebody supplies.
    """
    import economics_view  # noqa: F401  A missing part is no malformed request.
    import golden_report

    def is_verified(record: Json) -> bool:
        try:
            return verify is not None and verify(record) is True
        except Exception:
            raise records.VerifierFailed from None

    report = golden_report.absolute_savings_view(request, is_verified)
    facts = report["facts"]
    losses = _stated_losses(report, request["plan"]["contrast"]["candidate"])
    return copy.deepcopy({
        "report_digest": contract.content_id(report), "frozen_digest": report["frozen_digest"],
        "verdict": _verdict(report, losses), "reasons": sorted(report["reasons"]),
        "subject": facts["subject"], "stated_losses": losses,
        "broad": not facts["losing_cells"] and not facts["sign_reversed"]})


# Trials of one finding

class Tried(NamedTuple):
    """One reserved trial with its present row and everything that its results state."""

    reserved: Saved
    row: Json
    reading: Reading
    gaps: list[str]

    @property
    def is_open(self) -> bool:
        return self.row["state"] in assessment.OPEN_STATES

    @property
    def is_original(self) -> bool:
        return self.reserved.body["role"] == "original"


def _tried(call: Call, reserved: Saved) -> Tried:
    """Join every saved settlement of a trial, because a replaced one can state a loss as well."""
    trial_id = reserved.key
    row, saved = call.records.register[trial_id], call.records.of("trial_settlement", trial_id)
    settlement = call.records.settlement(row)
    found = [(item.body["settlement"], read_losses(item.body["settlement"]["experiment"]))
             for item in saved]
    now = next((reading for given, reading in found if given is settlement), read_losses(None))
    gaps = set(now.gaps) if settlement else set()
    if any(call.records.settlement(item) is None for item in call.records.settled_rows(trial_id)):
        gaps.add(LOSSES_UNREAD)
        now = now._replace(family=None)
    if contract.content_id(reserved.body["plan"]) != row["plan_digest"]:
        gaps.add(PLAN_DIFFERS)
    losses = _distinct(loss for _, reading in found for loss in reading.losses)
    return Tried(reserved, row, now._replace(losses=losses), sorted(gaps))


def settled_gaps(call: Call, trial_id: str, reading: Reading, row: Json) -> list[str]:
    """Name what a settlement leaves open, without refusing it."""
    reserved = call.records.last("trial_reservation", trial_id)
    differs = reserved is not None and contract.content_id(
        reserved.body["plan"]) != row["plan_digest"]
    return sorted({*reading.gaps, *([PLAN_DIFFERS] if differs else [])})


def undecided_results(call: Call) -> list[Json]:
    """List every trial that opens its finding again, and warn about every loss it states."""
    rows = []
    for reserved, gap in call.records.undecided_trials():
        item, body = _tried(call, reserved), reserved.body
        warn_losses(call, reserved.key, item.reading.losses, reserved)
        rows.append({"event_id": body["event_id"], "finding_id": body["finding_id"],
                     "trial_id": reserved.key, "gap": gap, "state": item.row["state"],
                     "losses": item.reading.losses, "gaps": item.gaps})
    return rows


def _basis(body: Json, finding_id: str) -> Json:
    """Name the question of a finding. A new value of the same question changes nothing."""
    source = body["input"]
    seen = next((item for item in source["observations"] if item["finding_id"] == finding_id),
                None)
    return {"cohort_digest": source["cohort_digest"], "observation": seen and {
        "nature": seen["nature"], "metric": seen["metric"], "inputs": sorted(seen["inputs"])}}


def nature(body: Json, finding_id: str) -> str:
    """Return the nature of an observation. A loss and an unobserved event are problems."""
    seen = _basis(body, finding_id)["observation"]
    return seen["nature"] if seen else "problem"


def split(call: Call, body: Json, finding_id: str, hypothesis_digest: str | None
          ) -> tuple[list[Tried], list[tuple[str, Tried]]]:
    """Return the trials of this question, and all others with the reason why they do not count."""
    event_id, own, others = body["input"]["subject"]["event_id"], [], []
    basis = _basis(body, finding_id)
    found = {row.key: row for row in call.records.of("trial_reservation")
             if (row.body["event_id"], row.body["finding_id"]) == (event_id, finding_id)}
    for name in sorted(found):
        saved, item = found[name].body, _tried(call, found[name])
        if saved["hypothesis_digest"] != hypothesis_digest:
            others.append((OTHER_HYPOTHESIS, item))
        elif _basis(call.records.input(event_id, saved["input_revision"]), finding_id) != basis:
            others.append(("trial_basis_changed", item))
        else:
            own.append(item)
    return own, others


# Verdict of one trial

_NO_RESULT = {"complete": False, "reasons": [], "recomputation_digest": None,
              "verdict": "undecided", "subject": None, "broad": False, "stated_losses": []}


def _project_gaps(call: Call, task: Json, subject: Json) -> set[str]:
    """Compare the stated project and authorization with the evidence of the result.

    An authorization that differs from the authority of the evidence is the same as none.
    """
    stated = task["authorization_digest"]
    return {reason for reason, applies in {
        "project_differs": task["project_id"] != subject["project_id"],
        AUTHORIZATION_MISSING: stated is None,
        AUTHORIZATION_DIFFERS: stated not in (None, subject["authority_digest"])}.items()
        if applies}


class Judged(NamedTuple):
    item: Tried
    result: Json | None
    gaps: set[str]

    @property
    def is_usable(self) -> bool:
        """Tell whether the result was evaluated, whatever it says and whoever confirms it."""
        return (self.item.row["state"] == "settled" and self.result is not None
                and self.result["recomputation_digest"] is not None)


def _judged(call: Call, item: Tried, seal: Json | None, verify: Verifier | None) -> Judged:
    """Judge the saved experiment of a trial again from its own evidence."""
    losses, gaps = item.reading.losses, set(item.gaps)
    settlement = call.records.settlement(item.row)
    if settlement is None or settlement["experiment"]["value"] is None:
        return Judged(item, {**_NO_RESULT, "stated_losses": losses} if losses else None, gaps)
    started = call.records.last("trial_start", item.reserved.key) or item.reserved
    result = trials.check_result(
        item.reserved.body["plan"], settlement["experiment"]["value"],
        lambda request: recompute(request, verify), grant=started.body["grant"],
        roles=call.trial_roles(seal))
    result["stated_losses"] = losses = _distinct([*result["stated_losses"], *losses])
    if PLAN_DIFFERS in gaps:
        result["reasons"] = sorted({*result["reasons"], PLAN_DIFFERS})
        if result["verdict"] == "confirmed":
            result["verdict"] = "undecided"
    if result["subject"] is not None:
        found = _project_gaps(call, item.reserved.body["task"], result["subject"])
        gaps |= found
        unproven = found & {AUTHORIZATION_DIFFERS, AUTHORIZATION_MISSING}
        if unproven and result["subject"]["project_id"] != call.project:
            result = {**_NO_RESULT, "reasons": sorted(unproven), "stated_losses": losses}
        elif found:
            result["broad"] = False
    return Judged(item, result, gaps)


def require_single_original(call: Call, body: Json, finding_id: str, plan: Json,
                            seal: Json | None) -> None:
    """Refuse a second original while the first one can still count, or already does."""
    own, _ = split(call, body, finding_id, plan["hypothesis_digest"])
    try:
        found = [_judged(call, item, seal, None) for item in own if item.is_original]
    except ImportError:
        raise Stop("inconclusive", records.MODULE_UNAVAILABLE) from None
    records.refuse(any(row.item.is_open or row.is_usable for row in found), "original_exists")


# Conclusion

class Case(NamedTuple):
    """Everything that is saved about one finding of one input."""

    body: Json
    finding: Json
    finding_id: str
    seal: Json | None
    hypothesis: Json | None
    own: list[Tried]
    others: list[tuple[str, Tried]]


class Results(NamedTuple):
    """The trials of a case as its conclusion sees them."""

    judged: list[Judged]  # Every trial of this question
    original: Judged | None  # The one that counts
    counted: list[Judged]  # The original and all replications
    beside: list[Tried]  # Every other trial that was not released
    gaps: set[str]


def read_case(call: Call, body: Json, finding: Json, finding_id: str) -> Case:
    source = body["input"]
    event_id, revision = source["subject"]["event_id"], source["input_revision"]
    proposed = call.records.last("review_hypothesis",
                                 audit.judgment_id(event_id, revision, finding_id))
    return Case(body, finding, finding_id,
                call.records.seal(records.event_key(event_id, revision)),
                proposed and proposed.body["hypothesis"],
                *split(call, body, finding_id, proposed and proposed.body["hypothesis_digest"]))


def _is_released(item: Tried) -> bool:
    return item.row["state"] == "released"


def _choose_original(judged: list[Judged]) -> tuple[Judged | None, set[str]]:
    """Choose the original that counts. Two usable ones support nothing together."""
    found = sorted((row for row in judged if row.item.is_original and not _is_released(row.item)),
                   key=lambda row: row.item.reserved.number)
    usable = [row for row in found if row.is_usable]
    waiting = [row for row in found if row.item.is_open]
    rejected = [row for row in usable if row.result["verdict"] == "rejected"]
    chosen = next(iter([*waiting, *rejected, *usable, *reversed(found)]), None)
    gaps = {"original_repeated"} if len(found) > 1 else set()
    if len(usable) > 1:
        gaps.add(NOT_SINGLE)
        if chosen.result and chosen.result["verdict"] == "confirmed":
            chosen = chosen._replace(result={
                **chosen.result, "verdict": "undecided",
                "reasons": sorted({*chosen.result["reasons"], NOT_SINGLE})})
    return chosen, gaps


def _with_history(judged: Judged, beside: list[Tried]) -> Judged:
    """Add what the trials beside a counted one have used and lost to its result."""
    result = judged.result
    if result is None:
        return judged
    if result["subject"]:
        families = {item.reading.family for item in beside} - {None}
        subject = result["subject"]
        result = {**result, "subject": {**subject, "earlier_families": sorted(
            families.union(subject["earlier_families"]))}}
    if judged.item.is_original:
        candidate = judged.item.reading.candidate
        result = {**result, "stated_losses": [*result["stated_losses"], *(
            {**loss, "trial_id": item.reserved.key} for item in beside
            if None in (candidate, item.reading.candidate) or candidate == item.reading.candidate
            for loss in item.reading.losses)]}
    return judged._replace(result=result)


def _narrowed(judged: Judged, is_narrow: bool) -> Judged:
    """Keep a result from a wider claim while another trial could have used any holdout."""
    if not is_narrow or judged.result is None:
        return judged
    return judged._replace(result={**judged.result, "broad": False})


def _join(case: Case, judged: list[Judged]) -> Results:
    original, gaps = _choose_original(judged)
    name = original and original.item.reserved.key
    counted = [row if row.item.reserved.key != name else original for row in judged
               if not row.item.is_original or row.item.reserved.key == name]
    left = [row.item for row in judged if row.item.is_original and row.item.reserved.key != name]
    beside = [item for item in (*left, *(item for _, item in case.others))
              if not _is_released(item)]
    gaps.update(reason for reason, _ in case.others)
    for item in beside:
        gaps.update(item.gaps)
        if item.reading.losses:
            gaps.add(LOSS_STATED)
        if item.is_open:
            gaps.add("other_trial_open")
    for row in judged:
        gaps |= row.gaps
    if any(item.reading.family is None for item in (*beside, *(
            row.item for row in counted if row is not original and not _is_released(row.item)))):
        gaps.add(HOLDOUT_UNKNOWN)
    return Results(judged, original, [
        _narrowed(_with_history(row, beside), HOLDOUT_UNKNOWN in gaps) for row in counted],
        beside, gaps)


def judge(call: Call, case: Case) -> Results:
    """Judge every trial, and warn about every stated loss whether or not it can be judged."""
    def judged(verify: Verifier | None) -> list[Judged]:
        return [_judged(call, item, case.seal, verify) for item in case.own]

    failure, found = None, []
    try:
        found = judged(call.verify)
    except records.VerifierFailed:
        failure = "verifier_unavailable"
    except ImportError:
        failure = records.MODULE_UNAVAILABLE
    for item in (*case.own, *(item for _, item in case.others)):
        warn_losses(call, item.reserved.key, item.reading.losses, item.reserved)
    inconclusive(failure is not None, failure)
    return _join(case, found)


def _trial_facts(row: Judged) -> Json:
    """Return a trial as evidence. Its project is the one that its result shows."""
    task, subject = row.item.reserved.body["task"], row.result and row.result["subject"]
    return {"trial_id": row.item.reserved.key, "role": row.item.reserved.body["role"], **task,
            "project_id": subject["project_id"] if subject else task["project_id"],
            "state": row.item.row["state"], "result": row.result}


def conclusion_facts(call: Call, case: Case, results: Results, statement: Json) -> Json:
    """Join the saved facts of a case with what the coordinator states about it."""
    result, source = case.body["triage"], case.body["input"]
    tried = {name for item in results.beside for name in item.reserved.body["task"]["inputs"]}
    return {
        "schema_version": 1, "kind": "conclusion_facts", "depth": case.finding["depth"],
        "nature": nature(case.body, case.finding_id), "cause": statement["cause"],
        "closure": source["subject"]["closure"],
        "evidence": case.finding["facts"]["evidence"] if "facts" in case.finding
        else source["evidence"]["state"],
        "remedy": statement["remedy"], "provisional": result["provisional"],
        "positive_allowed": result["positive_allowed"],
        "across_projects": statement["across_projects"], "safeguards": source["safeguards"],
        "seal": case.seal and assessment.check_seal(
            case.seal, packet_digest=case.body["packet_digest"], roles=call.policy["roles"]),
        "used_inputs": sorted(tried.union(statement["used_inputs"])),
        "trials": [_trial_facts(row) for row in results.counted]}


def other_trials(results: Results) -> list[Json]:
    """Name every trial that a decision does not count, with the losses that it states."""
    return [{"trial_id": item.reserved.key, "state": item.row["state"],
             "hypothesis_digest": item.reserved.body["hypothesis_digest"],
             "outcome_digest": item.row["outcome_digest"], "stated_losses": item.reading.losses,
             "gaps": item.gaps} for item in results.beside]


def is_positive(conclusion: Json) -> bool:
    return conclusion["status"] in summary.POSITIVE


def _follow_up(now: str, days: int) -> str:
    try:
        moment = datetime.fromisoformat(now[:19]) + timedelta(days=days)
    except OverflowError:
        raise ValueError("invalid follow-up") from None
    return moment.isoformat() + now[19:]


def _decision_gaps(case: Case, results: Results, conclusion: Json) -> list[str]:
    """Collect everything that is missing or speaks against a decision."""
    gaps = {*case.finding["gaps"], *conclusion["gaps"], *case.body["input"]["evidence"]["gaps"],
            *results.gaps}
    if conclusion["status"] in _OPEN_ENDS:
        gaps.update(conclusion["reasons"])
    if case.seal and any(case.seal["judgment"][name] != "confirmed"
                         for name in ("cost", "quality")):
        gaps.add("critic_doubt")
    return sorted(gaps)


def _trial_fields(case: Case, results: Results) -> Json:
    """Return what a decision repeats of its hypothesis, its trials and their expenses."""
    rows = [item.row for item in case.own]
    paid = [*rows, *(item.row for _, item in case.others)]
    original = results.original and results.original.result
    expenses = {*(item["expense_id"] for item in case.body["input"]["expenses"]),
                *(name for row in paid for name in row["expense_ids"])}
    return {
        "hypothesis_revision": case.hypothesis and case.hypothesis["revision"],
        "alternatives": [case.hypothesis["rival"]] if case.hypothesis else [],
        **{name: case.hypothesis and case.hypothesis[name]
           for name in ("cap", "remaining_trials", "stop_rule")},
        "trial_ids": [row["trial_id"] for row in rows],
        "outcome_digests": [row["outcome_digest"] for row in rows if row["outcome_digest"]],
        "recomputation_digest": original and original["recomputation_digest"],
        "expense_ids": sorted(expenses)}


def make_decision(call: Call, case: Case, results: Results, conclusion: Json,
                  duration_ms: int | None) -> Json:
    source, result = case.body["input"], case.body["triage"]
    trial_fields = _trial_fields(case, results)
    event_id = source["subject"]["event_id"]
    own = (event_id, source["input_revision"], case.finding_id,
           trial_fields["hypothesis_revision"])
    earlier = [row for row in call.records.decisions() if records.decided_key(row) != own
               and records.decided_key(row)[::2] == own[::2]]
    return {
        "schema_version": 1, "kind": "review_decision", "event_id": event_id,
        "input_revision": source["input_revision"], "finding_id": case.finding_id,
        "subject": result["subject"],
        **{name: case.finding[name] for name in ("depth", "trial", "reason", "action")},
        "gaps": _decision_gaps(case, results, conclusion),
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
