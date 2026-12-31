"""Turn the finished facts of one economic series into one ordered verdict.

The transform is pure. It opens no file and uses no clock or network. It compares the
safeguards of two arms, says whether attempts may continue, judges replications and the
transfer channel, orders all reasons into one outcome and reports the value of feedback.
A malformed or contradictory input raises `ValueError`. A missing, unknown or adverse fact
gives a reason and never a better result, except in the cases that the limits below name. A
verdict is evidence and grants nothing.

Limits, because the facts cannot show it or the recorded rules decide so:

- A row that claims a failure of this candidate closes the export and keeps the outcome
  local, also when it is not verified or its evidence is incomplete. A report that becomes
  null claims nothing any more, and a trial that the caller leaves out is not discovered,
  so the caller must keep every report. The claim also ends when a later report of the same
  trial has an unknown value in place of the adverse one, such as `safeguard_unknown` for
  `safeguard_worse`. Beside a success the verdict can then rise, so the caller must keep
  every finished report and not only the last one.
- Replications are judged in the order of their IDs. Two are in conflict when they share a
  project, an authority, a holdout family or an ID in `evidence_ids`, or when the history of
  either one names the family of the other. A row in conflict with a counted one is excluded,
  so the counted rows are always independent of each other. When one row is in conflict with
  several, fewer successes can count than in the best selection, never more. Another naming
  or another state of one row can then change how many count.
- Zero accepted results fail a series only with complete evidence. Otherwise it is
  inconclusive, which permits just as little for that series. As a replication of another
  series such a report claims no failure any more, because it does not show the lack.
- A low saving or a failed sensitivity is no claim against the candidate while the control
  or the shadow arm failed, because the comparison is void.
- A replication report does not name its stage or its missing IDs. The stage of its row must
  agree with `stage_not_confirmatory`. Otherwise a report that another stage or other facts
  could give is accepted, and a row without a plan has no stage to compare.
- A replication counts only with the `comparison_digest` of the subject. The digest names what
  the caller put into it. The release of the control can differ and is only shown.
- Cells are compared by their IDs. Two plans can use one ID for different work, so the
  caller must name a cell by its content.
- The evidence of trials is compared by the IDs that the caller lists. Equal IDs must mean
  the same in every project, because an equal local name would exclude an honest trial. In the
  view these are accepted proofs, coverage records, delivery reports and provider responses. A
  bill that two deliveries share has another ID in each project and is not compared.
- The expiry of a channel is compared with the given cutoff and not with the present time.
"""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable, Iterable
from fractions import Fraction
from pathlib import Path
import sys
from typing import Any, NamedTuple

if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import retro_delivery as delivery
import usage_telemetry_contract as contract
import usage_telemetry_outcomes as outcomes

Json = dict[str, Any]
Weights = dict[str, Fraction]
# An exact rate, or the reason why there is none
Rate = Fraction | str

# Copies of names that the frozen plan owns
STAGES = ("calibration", "single_factor", "interaction", "joint", "confirmatory", "replication")
ARM_ROLES = ("control", "ordinary_repeat", "shadow", "candidate")
_COMPONENT_STAGES = ("single_factor", "interaction", "joint")
_RELEASE_STAGES = ("confirmatory", "replication")

COMPONENTS = (_SUPPORTED, _DOUBTFUL, _NOT_APPLICABLE) = ("supported", "doubtful", "not_applicable")
PORTABILITY_STATES = (_MISSING, _INCOMPLETE, _FAILED, _SUCCESSFUL) = (
    "missing", "incomplete", "failed", "successful")
_EXCLUDED = "excluded"

# The order of the verdict. The first outcome with a reason applies.
OUTCOMES = (_FAILURE, _INCONCLUSIVE, _LOCAL_ONLY, _ELIGIBLE) = (
    "failure", "inconclusive", "local_only", "eligible_for_owner_review")
_POSITIVE = (_LOCAL_ONLY, _ELIGIBLE)

FAILURE_REASONS = (_HARD_LOSS, _CRITICAL_FAILURE, _NO_RESULTS) = (
    "hard_safeguard_loss", "critical_failure", "no_accepted_results")
_STAGE_ONLY = "stage_not_confirmatory"
_EVIDENCE_INCOMPLETE = "evidence_incomplete"
_SAVINGS_TOO_LOW = "savings_not_above_threshold"
_SENSITIVITY_FAILED = "sensitivity_failed"
_UNKNOWN_SAFEGUARD, _WORSE_SAFEGUARD, _LESS_AUTONOMY, _DELAY_EXCEEDED, _DELAY_MISSING = (
    "safeguard_unknown", "safeguard_worse", "autonomy_reduced", "delay_limit_exceeded",
    "delay_limit_missing")

# The first code applies without the gate. A gate with one code always gives this code, and a
# gate with several codes reports them itself.
_GATE_CODES = {
    "controls": ("controls_failed",),
    "order": ("order_unbalanced",),
    "reading_modes": ("reading_modes_invalid",),
    "exposure": ("exposure_mismatch",),
    "admission": ("contrast_not_admitted",),
    "release": ("release_not_exact",),
    "holdout": ("holdout_used",),
    "interval": ("interval_withheld",),
    "threshold": ("threshold_missing", _SAVINGS_TOO_LOW),
    "sizing": ("sizing_exploratory",),
    "sensitivity": ("sensitivity_missing", _SENSITIVITY_FAILED),
    "precision": ("precision_unproven",),
    "safeguards": (_UNKNOWN_SAFEGUARD, _WORSE_SAFEGUARD, _LESS_AUTONOMY, _DELAY_EXCEEDED,
                   _DELAY_MISSING),
    "cost_basis": ("cost_basis_unverified",),
    "obligations": ("obligations_unequal",),
    "recomputation": ("recomputation_absent", "recomputation_conflict"),
}
GATES = tuple(_GATE_CODES)
INCONCLUSIVE_REASONS = (_STAGE_ONLY, _EVIDENCE_INCOMPLETE,
                        *(code for codes in _GATE_CODES.values() for code in codes))
_LOCAL_REASONS = {state: f"replication_{state}" for state in (_MISSING, _INCOMPLETE, _FAILED)}
VERDICT_REASONS = (*FAILURE_REASONS, *INCONCLUSIVE_REASONS, *_LOCAL_REASONS.values())

# Reasons that speak against the candidate of a replication. A saving against a failed arm
# says nothing, so the second group counts only without any failed arm.
_CANDIDATE_WORSE = {_WORSE_SAFEGUARD, _LESS_AUTONOMY, _DELAY_EXCEEDED}
_NO_SAVING = {_SAVINGS_TOO_LOW, _SENSITIVITY_FAILED}

_UNFINISHED = ("not_started", "running", "stopped", "unavailable")
_NO_CHANNEL = ("not_attempted", "incomplete", "failed")
_STOPS = ("stale_rule", "unauthorized_transfer", "missed_approval", _CRITICAL_FAILURE, _HARD_LOSS)

_ROW_IDS = ("assignment_id", "arm_id", "cell_id", "block_id")
_FLAGS = ("started", "first_accepted", "accepted")
_COUNTS = ("unscheduled_help", "required_approvals", "elapsed_ms", "rework",
           "confirmed_regressions", "seeded_defects", "detected_defects")
# Values that an assignment without a start cannot have
_WORK = ("first_accepted", "accepted", "elapsed_ms", "rework", "confirmed_regressions",
         "detected_defects")
_ROW_FIELDS = {*_ROW_IDS, *_FLAGS, *_COUNTS, "follow_up_end"}
_FACT_FIELDS = {"stage", "evidence", "accepted", "gates", "hard_losses", "critical_failures",
                "losing_cells", "sign_reversed", "subject", "replications", "channel_qualified"}
_REPLICATION_FIELDS = {"replication_id", "verified", "project_id", "authority_digest", "managed",
                       "candidate_digest", "stage", "prior_uses", "cells", "report",
                       "holdout_family", "earlier_families", "comparison_digest",
                       "control_digest", "evidence_ids"}
_FEEDBACK_RATES = {"audit_miss_rate": ("missed", "audited"),
                   "duplicate_rate": ("duplicates", "findings"),
                   "tested_hypothesis_share": ("tested", "hypotheses")}


# Values

def _refuse(condition: bool, reason: str) -> None:
    if condition:
        raise ValueError(reason)


def _boolean(value: Any) -> None:
    _refuse(type(value) is not bool, "invalid flag")


def _choice(value: Any, choices: Iterable[str]) -> None:
    contract._choice(value, frozenset(choices))


def _identifiers(value: Any) -> None:
    for item in delivery._records(value):
        contract._identifier(item)
    delivery._unique(value, "repeated ID")


def _amount(value: Any) -> Fraction:
    """Read a canonical nonnegative decimal or a reduced fraction."""
    if isinstance(value, str) and "/" in value:
        amount = outcomes._comparison_amount(value)
        _refuse(amount.denominator == 1 or value != f"{amount.numerator}/{amount.denominator}",
                "a fraction is not reduced")
        return amount
    return outcomes._comparison_amount(contract.validate_decimal(value))


def _known(observation: Any, check: Callable[[Any], Any]) -> Any:
    """Return the checked value of an observation, or None when it is unknown."""
    if delivery._is_known_observation(observation):
        check(observation["value"])
    return observation["value"]


def _value(value: Any) -> Json:
    return {"value": value, "reason": None}


def _withheld(reason: str) -> Json:
    return {"value": None, "reason": reason}


def _text(value: Fraction) -> str:
    return outcomes._ratio_text(value, 1)


# Outcome rates

def _read_weights(weights: Any) -> Weights:
    _refuse(not isinstance(weights, dict) or not weights, "invalid weights")
    for cell in weights:
        contract._identifier(cell)
    result = {cell: _amount(weights[cell]) for cell in sorted(weights)}
    _refuse(not all(result.values()) or sum(result.values()) != 1,
            "weights must be positive and sum to one")
    return result


def _read_row(row: Any, weights: Weights) -> Json:
    """Check one outcome row and return its plain values, with None for an unknown one."""
    contract._fields(row, _ROW_FIELDS)
    for name in _ROW_IDS:
        contract._identifier(row[name])
    _refuse(row["cell_id"] not in weights, "unknown cell")
    values = {name: row[name] for name in _ROW_IDS}
    values |= {name: _known(row[name], _boolean) for name in _FLAGS}
    values |= {name: _known(row[name], contract.validate_counter) for name in _COUNTS}
    values["follow_up_end"] = _known(row["follow_up_end"], contract._timestamp)
    seeded, detected = values["seeded_defects"], values["detected_defects"]
    _refuse(None not in (seeded, detected) and detected > seeded, "more defects than seeded")
    _refuse(values["started"] is False and any(values[name] for name in _WORK),
            "work without a start")
    return values


def _read_rows(rows: Any, weights: Weights) -> list[Json]:
    values = [_read_row(row, weights) for row in delivery._records(rows)]
    delivery._unique((row["assignment_id"] for row in values), "repeated assignment")
    return values


def _unassisted(row: Json) -> int | None:
    """Count an accepted result without unscheduled help. A required approval is no help."""
    if row["accepted"] is False or row["unscheduled_help"]:
        return 0
    return None if None in (row["accepted"], row["unscheduled_help"]) else 1


def _elapsed(row: Json) -> int | None:
    """Count the time of a started assignment. An unknown start makes its base unknown."""
    return row["elapsed_ms"] if row["started"] else 0


class _Rate(NamedTuple):
    """The counted value of one assignment and its share of the denominator."""
    count: Callable[[Json], int | None]
    base: Callable[[Json], int | None] = lambda row: 1
    empty: str = ""


_AUTONOMY = "unassisted_completion"
_DELAY = "mean_elapsed_ms"
_RATES = {
    "first_acceptance": _Rate(lambda row: row["first_accepted"]),
    "acceptance": _Rate(lambda row: row["accepted"]),
    _AUTONOMY: _Rate(_unassisted),
    "required_approvals": _Rate(lambda row: row["required_approvals"]),
    "rework": _Rate(lambda row: row["rework"]),
    "confirmed_regressions": _Rate(lambda row: row["confirmed_regressions"]),
    "defect_detection": _Rate(lambda row: row["detected_defects"],
                              lambda row: row["seeded_defects"], "no_seeded_defects"),
    _DELAY: _Rate(_elapsed, lambda row: row["started"], "no_started_assignments"),
}
# Required approvals are reported apart and are no safeguard.
_COMPARED = ("first_acceptance", "acceptance", _AUTONOMY, "rework", "confirmed_regressions",
             "defect_detection")
_LOWER_IS_BETTER = ("rework", "confirmed_regressions")
# The first reason of an undefined rate: a cell has no task
_UNASSIGNED = "cell_unassigned"


def _rate(rows: list[Json], weights: Weights, rate: _Rate) -> Rate:
    """Divide two weighted means for each assignment, as in the formula of a price."""
    cells = {cell: [row for row in rows if row["cell_id"] == cell] for cell in weights}
    if not all(cells.values()):
        return _UNASSIGNED
    total = base = Fraction(0)
    for cell, members in cells.items():
        counts, bases = [rate.count(row) for row in members], [rate.base(row) for row in members]
        if None in counts or None in bases:
            return "measure_unknown"
        total += weights[cell] * Fraction(sum(counts), len(members))
        base += weights[cell] * Fraction(sum(bases), len(members))
    return total / base if base else rate.empty


def _shown(rate: Rate) -> Json:
    return _withheld(rate) if isinstance(rate, str) else _value(_text(rate))


def _shown_arm(arm: Json) -> Json:
    """Write the exact rates of an arm and of its cells as observations."""
    result = {**arm, "rates": {name: _shown(rate) for name, rate in arm["rates"].items()}}
    if "cells" in arm:
        result["cells"] = [_shown_arm(cell) for cell in arm["cells"]]
    return result


def _rates(rows: list[Json], weights: Weights) -> dict[str, Rate]:
    return {name: _rate(rows, weights, rate) for name, rate in _RATES.items()}


def _arm_outcomes(rows: list[Json], weights: Weights, arm_id: str) -> Json:
    own = [row for row in rows if row["arm_id"] == arm_id]
    cells = []
    for cell in weights:
        members = [row for row in own if row["cell_id"] == cell]
        cells.append({"cell_id": cell, "assigned": len(members),
                      "rates": _rates(members, {cell: Fraction(1)})})
    return {"arm_id": arm_id, "assigned": len(own), "rates": _rates(own, weights), "cells": cells}


def _follow_up(rows: list[Json]) -> Json:
    """Return the one end of the follow-up that all arms share."""
    ends = [row["follow_up_end"] for row in rows]
    if not ends:
        return _withheld("no_assignments")
    if None in ends:
        return _withheld("follow_up_unknown")
    if len(set(map(contract._instant, ends))) > 1:
        return _withheld("follow_up_differs")
    return _value(min(ends, key=lambda end: (len(end), end)))


def measure_outcomes(rows: Any, weights: Any) -> Json:
    """Return the weighted rates of every arm and the rates of each of its cells."""
    checked = _read_weights(weights)
    values = _read_rows(rows, checked)
    return {"arms": [_shown_arm(_arm_outcomes(values, checked, arm_id))
                     for arm_id in sorted({row["arm_id"] for row in values})],
            "follow_up_end": _follow_up(values)}


# Safeguards

_KEPT, _WORSE, _UNKNOWN = "kept", "worse", "unknown"


def _state(name: str, before: Rate, after: Rate, limit: int | None = None) -> str:
    """Compare one rate of two arms. Only the elapsed time may grow, up to its limit."""
    if isinstance(before, str) or isinstance(after, str):
        return _UNKNOWN
    if name == _DELAY:
        if limit is None:
            return _UNKNOWN
        return _WORSE if after - before > limit else _KEPT
    is_worse = after > before if name in _LOWER_IS_BETTER else after < before
    return _WORSE if is_worse else _KEPT


def _safeguard_reasons(comparisons: list[Json], limit: int | None, follow_up: Json) -> list[str]:
    worse = {row["measure"] for row in comparisons if row["state"] == _WORSE}
    undefined = any(row[arm]["value"] is None for row in comparisons
                    for arm in ("control", "candidate"))
    checks = {_UNKNOWN_SAFEGUARD: undefined or follow_up["value"] is None,
              _WORSE_SAFEGUARD: bool(worse - {_AUTONOMY, _DELAY}),
              _LESS_AUTONOMY: _AUTONOMY in worse,
              _DELAY_EXCEEDED: _DELAY in worse,
              _DELAY_MISSING: limit is None}
    return sorted(reason for reason, applies in checks.items() if applies)


def compare_safeguards(rows: Any, weights: Any, *, control: Any, candidate: Any,
                       max_mean_delay_ms: Any) -> Json:
    """Compare the candidate with ordinary work and return the gate of the safeguards."""
    checked = _read_weights(weights)
    values = _read_rows(rows, checked)
    contract._identifier(control)
    contract._identifier(candidate)
    _refuse(control == candidate, "an arm cannot be compared with itself")
    limit = _known(max_mean_delay_ms, contract.validate_counter)
    before, after = (_arm_outcomes(values, checked, arm_id) for arm_id in (control, candidate))
    comparisons = [{"measure": name, "control": _shown(before["rates"][name]),
                    "candidate": _shown(after["rates"][name]),
                    "state": _state(name, before["rates"][name], after["rates"][name], limit)}
                   for name in (*_COMPARED, _DELAY)]
    losing = [first["cell_id"] for first, second in zip(before["cells"], after["cells"])
              if any(_state(name, first["rates"][name], second["rates"][name]) == _WORSE
                     for name in _COMPARED)]
    follow_up = _follow_up(values)
    reasons = _safeguard_reasons(comparisons, limit, follow_up)
    return {"gate": {"passed": not reasons, "reasons": reasons}, "comparisons": comparisons,
            "max_mean_delay_ms": dict(max_mean_delay_ms), "follow_up_end": follow_up,
            "losing_cells": losing}


# Continuation

def check_continuation(facts: Any) -> Json:
    """Tell whether attempts may continue. A stop needs no grant and keeps every expense."""
    contract._fields(facts, {*_STOPS, "budget", "spent", "expense_ids"})
    values = {name: _known(facts[name], _boolean) for name in _STOPS}
    budget, spent = (_known(facts[name], _amount) for name in ("budget", "spent"))
    _identifiers(facts["expense_ids"])
    reasons = {name for name, happened in values.items() if happened}
    if None in (*values.values(), budget, spent):
        reasons.add("continuation_unknown")
    if None not in (budget, spent) and _amount(spent) >= _amount(budget):
        reasons.add("budget_spent")
    return {"continue": not reasons, "reasons": sorted(reasons),
            "expense_ids": sorted(facts["expense_ids"])}


# Replications

def _check_subject(subject: Any) -> None:
    digests = ("authority_digest", "candidate_digest", "comparison_digest", "control_digest")
    contract._fields(subject, {"project_id", "holdout_family", "earlier_families", "cells",
                               "evidence_ids", *digests})
    contract._identifier(subject["project_id"])
    contract._identifier(subject["holdout_family"])
    _identifiers(subject["earlier_families"])
    _identifiers(subject["evidence_ids"])
    for name in digests:
        contract._hash(subject[name])
    _identifiers(subject["cells"])
    _refuse(not subject["cells"], "no claimed cell")


def _check_failed_arms(arms: Any) -> set[str]:
    for arm in delivery._records(arms):
        contract._fields(arm, {"arm_id", "role", "reasons"})
        contract._identifier(arm["arm_id"])
        _choice(arm["role"], ARM_ROLES)
        _identifiers(arm["reasons"])
        _refuse(not arm["reasons"], "a failed arm has no reason")
        for reason in arm["reasons"]:
            _choice(reason, FAILURE_REASONS)
    delivery._unique((arm["arm_id"] for arm in arms), "repeated arm")
    return {reason for arm in arms for reason in arm["reasons"]}


def _fits_a_stage(roles: list[str], reasons: set[str]) -> bool:
    """Tell whether one stage can have these failed arms. A component stage repeats roles."""
    if roles.count("control") > 1:
        return False
    is_release = _STAGE_ONLY not in reasons
    return not is_release or (len(set(roles)) == len(roles)
                              and set(roles) <= set(_required_roles(_RELEASE_STAGES[0])))


def _check_report(report: Any) -> None:
    """Refuse a report that no verdict of this module can give.

    The conditions are all that a verdict fulfils in these fields. The order of its reasons
    has no meaning here.
    """
    contract._fields(report, {"outcome", "reasons", "evidence_complete", "failed_arms"})
    _choice(report["outcome"], OUTCOMES)
    _boolean(report["evidence_complete"])
    _identifiers(report["reasons"])
    for reason in report["reasons"]:
        _choice(reason, VERDICT_REASONS)
    blamed = _check_failed_arms(report["failed_arms"])
    reasons, is_complete = set(report["reasons"]), report["evidence_complete"]
    local = reasons & set(_LOCAL_REASONS.values())
    fits_outcome = {
        _FAILURE: bool(blamed) and not local,
        _INCONCLUSIVE: bool(reasons) and reasons <= set(INCONCLUSIVE_REASONS),
        _LOCAL_ONLY: len(reasons) == 1 and bool(local),
        _ELIGIBLE: not reasons}
    conditions = (
        fits_outcome[report["outcome"]],
        blamed == reasons & set(FAILURE_REASONS),
        is_complete or _EVIDENCE_INCOMPLETE in reasons,
        not {_NO_RESULTS, _EVIDENCE_INCOMPLETE} <= reasons,
        _fits_a_stage([arm["role"] for arm in report["failed_arms"]], reasons))
    _refuse(not all(conditions), "no verdict gives this report")


def _check_replication(row: Any) -> None:
    contract._fields(row, _REPLICATION_FIELDS)
    for name in ("replication_id", "project_id"):
        contract._identifier(row[name])
    for name in ("authority_digest", "candidate_digest"):
        contract._hash(row[name])
    for name in ("verified", "managed"):
        _boolean(row[name])
    is_planned = any(row[name] is not None
                     for name in ("stage", "prior_uses", "cells", "holdout_family"))
    is_finished = delivery._is_known_observation(row["report"])
    # A plan or a report names the control, and only a report proves what was compared.
    for name, is_needed in (("control_digest", is_planned or is_finished),
                            ("comparison_digest", is_finished)):
        if is_needed or row[name] is not None:
            contract._hash(row[name])
    for name in ("earlier_families", "evidence_ids"):
        if is_finished or row[name] is not None:
            _identifiers(row[name])
    if is_planned:
        _choice(row["stage"], STAGES)
        contract._identifier(row["holdout_family"])
        _identifiers(row["prior_uses"])
        _identifiers(row["cells"])
    if is_finished:
        _check_report(row["report"]["value"])
        is_named = _STAGE_ONLY in row["report"]["value"]["reasons"]
        _refuse(row["stage"] is not None and is_named == (row["stage"] in _RELEASE_STAGES),
                "the stage of the row contradicts its report")
    else:
        _choice(row["report"]["reason"], _UNFINISHED)


def _arm_failures(report: Json) -> set[str]:
    return {reason for arm in report["failed_arms"] if arm["role"] == "candidate"
            for reason in arm["reasons"]}


def _adverse_reasons(report: Json) -> set[str]:
    adverse = _CANDIDATE_WORSE if report["failed_arms"] else _CANDIDATE_WORSE | _NO_SAVING
    return adverse & set(report["reasons"])


def _reasons_against_candidate(report: Json) -> set[str]:
    """Return the reasons of a definite failure. An adverse one needs complete evidence."""
    is_complete = _EVIDENCE_INCOMPLETE not in report["reasons"]
    return _arm_failures(report) | (_adverse_reasons(report) if is_complete else set())


def _claims_failure(row: Json, candidate_digest: str) -> bool:
    """Tell whether a row reports a failure of this candidate, however it is proven."""
    report = row["report"]["value"]
    return (report is not None and row["candidate_digest"] == candidate_digest
            and bool(_arm_failures(report) | _adverse_reasons(report)))


def _is_dependent(row: Json, others: list[Json]) -> bool:
    """Tell whether a row lacks an own project and authority under central management."""
    return not row["managed"] or any(row[name] == other[name] for other in others
                                     for name in ("project_id", "authority_digest"))


def _is_used_reserve(row: Json, subject: Json, counted: list[Json]) -> bool:
    """Tell whether the holdout of a row was used, or the row used that of a counted trial.

    A replication can follow the subject, so its history may name the family of the subject.
    """
    family, earlier = row["holdout_family"], row["earlier_families"] or ()
    return (bool(row["prior_uses"]) or family in earlier
            or any(family == other["holdout_family"] or family in other["earlier_families"]
                   for other in (subject, *counted))
            or any(other["holdout_family"] in earlier for other in counted))


def _shares_evidence(row: Json, others: list[Json]) -> bool:
    """Tell whether a finished row uses a piece of evidence that another trial used."""
    own = set(row["evidence_ids"])
    return any(not own.isdisjoint(other["evidence_ids"]) for other in others)


def _applying(checks: dict[str, bool]) -> set[str]:
    return {reason for reason, applies in checks.items() if applies}


def _judge_row(row: Json, subject: Json, counted: list[Json]) -> tuple[str, set[str]]:
    """Return the first state that applies, with its reasons."""
    foreign = _applying({"replication_unverified": not row["verified"],
                         "candidate_differs":
                             row["candidate_digest"] != subject["candidate_digest"]})
    if foreign:
        return _EXCLUDED, foreign
    report = row["report"]["value"]
    if report is None:
        return _INCOMPLETE, {row["report"]["reason"]}
    adverse = _reasons_against_candidate(report)
    if adverse:
        return _FAILED, adverse
    if report["outcome"] not in _POSITIVE:
        return _INCOMPLETE, {"report_not_definite"}
    used = [subject, *counted]
    unusable = _applying({
        "project_not_independent": _is_dependent(row, used),
        "comparison_differs": row["comparison_digest"] != subject["comparison_digest"],
        "holdout_used": _is_used_reserve(row, subject, counted),
        "evidence_shared": _shares_evidence(row, used),
        "stage_not_replication": row["stage"] != "replication",
        "cells_unsupported": not set(subject["cells"]) <= set(row["cells"] or ())})
    return (_EXCLUDED, unusable) if unusable else (_SUCCESSFUL, set())


def _portability_state(states: set[str], is_blocked: bool) -> str:
    """A claimed failure without its proof is open and outweighs every success."""
    if _FAILED not in states and is_blocked:
        return _INCOMPLETE
    return next((state for state in (_FAILED, _SUCCESSFUL, _INCOMPLETE) if state in states),
                _MISSING)


def _judge(rows: Any, subject: Any) -> tuple[Json, list[str]]:
    """Return the portability and the IDs of the rows that claim a failure."""
    _check_subject(subject)
    for row in delivery._records(rows):
        _check_replication(row)
    delivery._unique((row["replication_id"] for row in rows), "repeated replication")
    counted: list[Json] = []
    judged = []
    for row in sorted(rows, key=lambda item: item["replication_id"]):
        state, reasons = _judge_row(row, subject, counted)
        if state == _SUCCESSFUL:
            counted.append(row)
        judged.append({"replication_id": row["replication_id"], "project_id": row["project_id"],
                       "managed": row["managed"], "control_digest": row["control_digest"],
                       "state": state, "reasons": sorted(reasons)})
    digest = subject["candidate_digest"]
    blockers = sorted(row["replication_id"] for row in rows if _claims_failure(row, digest))
    state = _portability_state({row["state"] for row in judged}, bool(blockers))
    return {"state": state, "rows": judged, "candidate_digest": digest}, blockers


def judge_replication(rows: Any, subject: Any) -> Json:
    """Judge every replication of the exact candidate and return its portability."""
    return _judge(rows, subject)[0]


# Verdict

def _required_roles(stage: str) -> tuple[str, ...]:
    if stage == "calibration":
        return "control", "ordinary_repeat"
    return ("control", "shadow", "candidate") if stage in _RELEASE_STAGES else (
        "control", "candidate")


def _check_arm_rows(facts: Json) -> None:
    """Check all rows that name an arm. One arm has one role that its stage allows."""
    roles: dict[str, str] = {}
    for part, field, check in (("accepted", "count", contract.validate_counter),
                               ("hard_losses", "safeguard_id", contract._identifier),
                               ("critical_failures", "event_id", contract._identifier)):
        for row in delivery._records(facts[part]):
            contract._fields(row, {"arm_id", "role", field})
            contract._identifier(row["arm_id"])
            _choice(row["role"], ARM_ROLES)
            check(row[field])
            _refuse(roles.setdefault(row["arm_id"], row["role"]) != row["role"],
                    "an arm has two roles")
    delivery._unique((row["arm_id"] for row in facts["accepted"]), "repeated arm")
    delivery._unique(((row["arm_id"], row["safeguard_id"]) for row in facts["hard_losses"]),
                     "repeated loss")
    delivery._unique((row["event_id"] for row in facts["critical_failures"]), "repeated event")
    named = list(roles.values())
    _refuse(named.count("control") > 1, "more than one control")
    if facts["stage"] not in _COMPONENT_STAGES:
        delivery._unique(named, "a role is used twice")
        _refuse(not set(named) <= set(_required_roles(facts["stage"])),
                "the stage does not have this role")


def _check_gates(gates: Any) -> None:
    _refuse(not isinstance(gates, dict) or not gates.keys() <= _GATE_CODES.keys(),
            "unknown gate")
    for name, gate in gates.items():
        contract._fields(gate, {"passed", "reasons"})
        _boolean(gate["passed"])
        _identifiers(gate["reasons"])
        _refuse(gate["passed"] is bool(gate["reasons"]), "a gate contradicts its reasons")
        if len(_GATE_CODES[name]) > 1:
            for reason in gate["reasons"]:
                _choice(reason, _GATE_CODES[name])


def _check_facts(facts: Any) -> None:
    contract._fields(facts, _FACT_FIELDS)
    _choice(facts["stage"], STAGES)
    evidence = facts["evidence"]
    contract._fields(evidence, {"complete", "missing_ids", "extra_ids"})
    _boolean(evidence["complete"])
    _identifiers(evidence["missing_ids"])
    _identifiers(evidence["extra_ids"])
    _check_arm_rows(facts)
    _check_gates(facts["gates"])
    _identifiers(facts["losing_cells"])
    _boolean(facts["sign_reversed"])
    _boolean(facts["channel_qualified"])


def _is_complete(facts: Json) -> bool:
    evidence = facts["evidence"]
    counted = {row["role"] for row in facts["accepted"]}
    return (evidence["complete"] and not evidence["missing_ids"] and not evidence["extra_ids"]
            and counted >= set(_required_roles(facts["stage"])))


def _failed_arms(facts: Json) -> list[Json]:
    """Blame each arm for its own loss, critical failure or lack of accepted results."""
    found: dict[tuple[str, str], set[str]] = defaultdict(set)
    without_result = [row for row in facts["accepted"] if not row["count"]]
    for reason, rows in ((_HARD_LOSS, facts["hard_losses"]),
                         (_CRITICAL_FAILURE, facts["critical_failures"]),
                         (_NO_RESULTS, without_result if _is_complete(facts) else [])):
        for row in rows:
            found[row["arm_id"], row["role"]].add(reason)
    return [{"arm_id": arm_id, "role": role, "reasons": sorted(reasons)}
            for (arm_id, role), reasons in sorted(found.items())]


def _open_reasons(facts: Json) -> set[str]:
    """Collect every incomplete, unknown or adverse fact."""
    reasons = _applying({_STAGE_ONLY: facts["stage"] not in _RELEASE_STAGES,
                         _EVIDENCE_INCOMPLETE: not _is_complete(facts)})
    for name, codes in _GATE_CODES.items():
        gate = facts["gates"].get(name)
        if gate is None:
            reasons.add(codes[0])
        elif not gate["passed"]:
            reasons.update(gate["reasons"] if len(codes) > 1 else codes)
    return reasons


def _order(failures: set[str], open_reasons: set[str], portability: str) -> tuple[str, list[str]]:
    """Apply the steps of the verdict in their order and return the outcome with its reasons."""
    if failures:
        return _FAILURE, sorted(failures) + sorted(open_reasons)
    if open_reasons:
        return _INCONCLUSIVE, sorted(open_reasons)
    if portability != _SUCCESSFUL:
        return _LOCAL_ONLY, [_LOCAL_REASONS[portability]]
    return _ELIGIBLE, []


def _component(stage: str, reasons: list[str]) -> str:
    if stage not in _COMPONENT_STAGES:
        return _NOT_APPLICABLE
    return _SUPPORTED if reasons == [_STAGE_ONLY] else _DOUBTFUL


def _adoption_scope(outcome: str, portability: Json) -> str:
    if outcome != _ELIGIBLE:
        return "none"
    successes = [row for row in portability["rows"] if row["state"] == _SUCCESSFUL]
    return "central" if len(successes) >= 2 else "project"


def decide(facts: Any) -> Json:
    """Return the ordered verdict over closed facts. It permits nothing by itself."""
    _check_facts(facts)
    portability, blockers = _judge(facts["replications"], facts["subject"])
    failed_arms = _failed_arms(facts)
    outcome, reasons = _order({reason for arm in failed_arms for reason in arm["reasons"]},
                              _open_reasons(facts), portability["state"])
    is_positive = outcome in _POSITIVE
    is_broad = is_positive and not facts["losing_cells"] and not facts["sign_reversed"]
    return {"outcome": outcome, "reasons": reasons, "failed_arms": failed_arms,
            "adoption_scope": _adoption_scope(outcome, portability),
            "component": _component(facts["stage"], reasons), "portability": portability,
            "export_allowed": is_positive and facts["channel_qualified"] and not blockers,
            "export_blockers": blockers,
            "broad_claim": "allowed" if is_broad else "withheld"}


# Channel

def _check_statement(statement: Any) -> None:
    contract._fields(statement, {"schema_version", "kind", "record", "signer", "signature"})
    contract._version(statement["schema_version"])
    _choice(statement["kind"], ("exchange_statement",))
    contract._identifier(statement["signer"])
    signature = statement["signature"]
    _refuse(not isinstance(signature, str) or not signature.strip(), "invalid signature")
    record = statement["record"]
    contract._fields(record, {"schema_version", "kind", "channel_protocol", "runs", "valid_until"})
    contract._version(record["schema_version"])
    _choice(record["kind"], ("channel_qualification",))
    contract._identifier(record["channel_protocol"])
    contract._timestamp(record["valid_until"])
    _refuse(len(delivery._records(record["runs"])) != 2, "a qualification needs two runs")
    for run in record["runs"]:
        contract._fields(run, {"root_identity", "operator", "trace_digest", "outcome_digest"})
        contract._identifier(run["root_identity"])
        contract._identifier(run["operator"])
        contract._hash(run["trace_digest"])
        contract._hash(run["outcome_digest"])


def check_channel(channel: Any, cutoff: Any, verified: Any) -> Json:
    """Judge the signed qualification of the channel. Only the answer `True` verifies it."""
    contract._timestamp(cutoff)
    if not delivery._is_known_observation(channel):
        reason = channel["reason"]
        _choice(reason, _NO_CHANNEL)
        return {"channel_qualified": False, "reasons": [f"channel_{reason}"],
                "qualification_digest": _withheld(reason), "valid_until": _withheld(reason)}
    statement = channel["value"]
    _check_statement(statement)
    digest = contract.content_id(statement)
    record = statement["record"]
    first, second = record["runs"]

    def is_equal(*names: str) -> bool:
        return all(first[name] == second[name] for name in names)

    reasons = sorted(_applying({
        "channel_unverified": verified is not True,
        "channel_runs_dependent": (is_equal("root_identity") or is_equal("operator")
                                   or statement["signer"] in (first["operator"],
                                                              second["operator"])),
        "channel_runs_differ": not is_equal("trace_digest", "outcome_digest"),
        "channel_expired":
            contract._instant(record["valid_until"]) <= contract._instant(cutoff)}))
    return {"channel_qualified": not reasons, "reasons": reasons,
            "qualification_digest": _value(digest), "valid_until": _value(record["valid_until"])}


# Feedback

def _ratio(numerator: Any, denominator: int | None) -> Json:
    """Divide a count or an amount and show both parts."""
    if denominator == 0:
        result = _withheld("empty_denominator")
    elif numerator is None or denominator is None:
        result = _withheld("measure_unknown")
    else:
        amount = _amount(numerator) if isinstance(numerator, str) else Fraction(numerator)
        result = _value(_text(amount / denominator))
    return {**result, "numerator": numerator, "denominator": denominator}


def feedback_value(audit: Any) -> Json:
    """Return the rates of an audit and the cost of a judgment on each level."""
    names = {name for pair in _FEEDBACK_RATES.values() for name in pair}
    contract._fields(audit, {*names, "basis", "unit", "levels"})
    contract._identifier(audit["basis"])
    contract._identifier(audit["unit"])
    counts = {name: _known(audit[name], contract.validate_counter) for name in sorted(names)}
    rates = {}
    for rate, (part, whole) in _FEEDBACK_RATES.items():
        _refuse(None not in (counts[part], counts[whole]) and counts[part] > counts[whole],
                "a part is larger than its whole")
        rates[rate] = _ratio(counts[part], counts[whole])
    levels = []
    for row in delivery._records(audit["levels"]):
        contract._fields(row, {"level", "cost", "judgments"})
        contract._identifier(row["level"])
        levels.append({"level": row["level"],
                       **_ratio(_known(row["cost"], _amount),
                                _known(row["judgments"], contract.validate_counter))})
    delivery._unique((row["level"] for row in levels), "repeated level")
    return {**rates, "basis": audit["basis"], "unit": audit["unit"],
            "level_costs": sorted(levels, key=lambda row: row["level"])}
