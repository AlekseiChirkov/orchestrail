"""Let a critic judge redacted facts first, demand a rival explanation and draw a conclusion.

The part is pure. It opens no file and uses no clock or network. Malformed input raises
`ValueError`, and no message repeats an unchecked value. A well-formed record that a rule
refuses gives fixed reason codes. A conclusion is evidence and grants nothing.

- `facts_packet` shows a critic the values, the cohort bounds with their metric and the criteria,
  and names every field that it withholds. A value for which the depth table has no baseline
  carries the gap of that table.
- `check_seal`, `check_disclosure` and `check_rebuttal` compare one step with the digest of the
  step before it.
- `select_test` and `check_hypothesis` accept an explanation only beside a rival that an
  affordable test can tell apart.
- `check_claim` and `check_generality` say how far two trials support a general claim.
- `conclude` applies the ordered conclusion table, and `validate_conclusion` derives a finished
  conclusion again.

Limits, because the records cannot show it or the recorded rules decide so:

- The packet checks the whole cohort, but only the shown part of the review input. The caller
  validates the whole input.
- Metrics, units and IDs of safeguards are shown as they are, because they are the criteria. The
  packet knows no arms, so an arm label, a cause or an ID that somebody wrote into such a name is
  shown with it. The metric of the cohort is shown also when no value has it.
- An observation states no unit. A value of the metric of the cohort in another unit is not
  noticed, neither here nor in the depth table.
- A name of a gap or an unknown value that is no lowercase code is replaced, and `withheld`
  says where. A short phrase that is written like a code cannot be told from one.
- Equal digests prove equal content. That a seal came before a draft, a hypothesis or a result
  is proven only by the order of the records that the caller keeps.
- Names and sessions of workers, stated exposure, states of checks and IDs of evidence are
  statements. Two names of one person look like two persons.
- Texts are not understood. A rival in other words than the mechanism counts as a rival.
- A replication counts only when no other listed trial used its task or its holdout, because
  the order of trials is unknown. A trial that the caller leaves out is not discovered, and the
  holdout of a trial without a subject cannot be compared.
"""
from __future__ import annotations

from collections.abc import Callable, Iterable
import copy
from fractions import Fraction
import hashlib
from pathlib import Path
import re
import sys
from typing import Any, NamedTuple
import unicodedata

if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import retro_delivery as delivery
import retro_triage as triage
import usage_telemetry_contract as contract
import usage_telemetry_outcomes as outcomes

Json = dict[str, Any]

NATURES = ("saving", "success", "problem", "claim")
CLOSURES = ("verified", "unverified", "unknown")
EVIDENCE_STATES = ("complete", "incomplete", "unknown")
SAFEGUARD_STATES = ("met", "lost", "unknown", "not_applicable")
DIRECTIONS = ("lower", "higher")
PREDICTIONS = (*DIRECTIONS, "unchanged")
JUDGMENTS = ("confirmed", "doubtful", "unknown")
CAUSES = ("reproduced", "suspected", "unknown")
VERDICTS = ("confirmed", "rejected", "undecided")
OPEN_STATES = ("reserved", "started", "unresolved", "conflicted")
TRIAL_STATES = (*OPEN_STATES, "released", "settled")
TRIAL_ROLES = ("original", "replication")
ROLES = ("author", "coordinator", "experimenter")

# Check: its settled state, then the state that keeps another explanation open
_WIN_CHECKS = {name: ("excluded", "possible")
               for name in ("cache", "model", "workload", "omitted_duties")}
_FAILURE_CHECKS = {name: ("reproduced", "suspected") for name in ("symptom", "earliest_cause")}
_ALL_CHECKS = {**_WIN_CHECKS, **_FAILURE_CHECKS}
_CACHE_CONDITIONS = {"warm", "cold"}

_COHORT_SHOWN = ("reference", "range", "noise", "metric", "unit", "direction")
_COHORT_WITHHELD = ("cohort_id", "revision", "members", "budget", "stop_rule",
                    "frozen_at")
_INPUT_READ = ("evidence", "safeguards", "expenses", "observations")
_INPUT_WITHHELD = ("project_id", "subject", "input_revision", "predecessor", "cohort_digest",
                   "report_digest", "draft_digest", "policy_digest")
_OBSERVATION_SHOWN = ("metric", "value")
_OBSERVATION_WITHHELD = ("finding_id", "nature", "depends_on", "critical", "broad", "mechanism",
                         "uncertainty", "inputs", "evidence_digests")
_SAFEGUARD_SHOWN = ("safeguard_id", "mandatory", "state")
_EXPENSE_WITHHELD = ("expense_id", "source_digest")
_WITHHELD = sorted((
    *_INPUT_WITHHELD, "safeguards.evidence_digest",
    *(f"cohort.{name}" for name in _COHORT_WITHHELD),
    *(f"observations.{name}" for name in _OBSERVATION_WITHHELD),
    *(f"expenses.{name}" for name in _EXPENSE_WITHHELD)))

_BASELINE_MISSING = "baseline_missing"  # A gap of the depth table

_SEAL_FIELDS = ("packet_digest", "critic", "exposure", "judgment", "objection")
_REBUTTAL_FIELDS = ("seal_digest", "text", "evidence_digests")
_HYPOTHESIS_TEXTS = ("mechanism", "forecast", "rejection_condition", "rival", "stop_rule")
# Only these fields make another hypothesis and therefore another trial.
_HYPOTHESIS_KEY = (*_HYPOTHESIS_TEXTS, "factor", "safeguards", "tests")
_HYPOTHESIS_FIELDS = (*_HYPOTHESIS_KEY, "hypothesis_id", "revision", "seal_digest", "cap",
                      "remaining_trials", "checks", "evidence_digests")
_SUBJECT_DIGESTS = ("authority_digest", "candidate_digest", "comparison_digest",
                    "control_digest")
_SUBJECT_LISTS = ("earlier_families", "cells", "evidence_ids")
_TASK_FIELDS = ("project_id", "authorization_digest", "inputs")
_FACT_CHOICES = {"nature": NATURES, "cause": CAUSES, "closure": CLOSURES,
                 "evidence": EVIDENCE_STATES}
_FACT_FLAGS = ("remedy", "provisional", "positive_allowed", "across_projects")
_FACT_FIELDS = ("depth", *_FACT_CHOICES, *_FACT_FLAGS, "safeguards", "seal", "used_inputs",
                "trials")
_CONCLUSION_FIELDS = ("status", "verification", "reasons", "gaps", "escalations", "facts")

# With one of these reasons the recomputation judged something else than the reported trial.
_VOID_REASONS = {"plan_mismatch", "recomputation_conflict"}
_SAFEGUARD_LOST = "mandatory_safeguard_lost"
_LOSS_STATED = "candidate_loss_stated"
_REJECTED = "verdict_rejected"
_SEAL_MISSING = "seal_missing"
_CODE = re.compile(r"[a-z][a-z0-9_]{0,63}\Z")


# Checks of single values

def _refuse(condition: bool, reason: str) -> None:
    if condition:
        raise ValueError(reason)


def _choice(value: Any, choices: Iterable[str]) -> None:
    contract._choice(value, frozenset(choices))


def _flag(value: Any) -> None:
    _refuse(type(value) is not bool, "invalid flag")


def _text(value: Any) -> None:
    _refuse(not isinstance(value, str) or not value.strip()
            or any("\ud800" <= char <= "\udfff" for char in value), "invalid text")


def _optional(value: Any, check: Callable[[Any], Any]) -> None:
    if value is not None:
        check(value)


def _distinct(values: Any, check: Callable[[Any], Any]) -> None:
    for value in delivery._records(values):
        check(value)
    delivery._unique(values, "repeated value")


def _named(rows: Any, name: str, check: Callable[[Any], Any]) -> None:
    """Check every record of a list and that no two of them have the same ID."""
    for row in delivery._records(rows):
        check(row)
        contract._identifier(row[name])
    delivery._unique((row[name] for row in rows), "repeated ID")


def _number(value: Any) -> Fraction:
    return outcomes._comparison_amount(contract.validate_decimal(value))


def _observed(observation: Any, check: Callable[[Any], Any]) -> None:
    if delivery._is_known_observation(observation):
        check(observation["value"])


def _amount(value: Any) -> Fraction:
    contract._fields(value, {"amount", "basis", "unit"})
    contract._identifier(value["basis"])
    contract._identifier(value["unit"])
    return _number(value["amount"])


def _header(record: Any, kind: str, fields: Iterable[str]) -> None:
    contract._fields(record, {"schema_version", "kind", *fields})
    contract._version(record["schema_version"])
    _choice(record["kind"], (kind,))


def _applying(checks: dict[str, bool]) -> set[str]:
    return {reason for reason, applies in checks.items() if applies}


def _answer(reasons: set[str], **parts: Any) -> Json:
    return {"accepted": not reasons, "reasons": sorted(reasons), **parts}


# Facts packet

def _check_range(value: Any) -> None:
    ends = delivery._records(value)
    _refuse(len(ends) != 2, "invalid range")
    _refuse(_number(ends[0]) > _number(ends[1]), "invalid range")


def _shown_value(observation: Any, check: Callable[[Any], Any], place: str,
                 replaced: set[str]) -> Json:
    """Check one observation and replace a reason that could carry more than a code.

    The place of a replaced reason is added to `replaced`.
    """
    _observed(observation, check)
    if observation["reason"] is None or _CODE.match(observation["reason"]):
        return observation
    replaced.add(f"{place}.reason")
    return {"value": None, "reason": "unnamed_reason"}


def _shown_gaps(gaps: Any, replaced: set[str]) -> set[str]:
    """Return the gaps with one fixed code in place of every name that is no code."""
    _distinct(gaps, contract._identifier)
    codes = {gap for gap in gaps if _CODE.match(gap)}
    if len(codes) == len(gaps):
        return codes
    replaced.add("evidence.gaps.name")
    return codes | {"unnamed_gap"}


def _cohort_bounds(digest: Any, cohort: Any, replaced: set[str]) -> Json:
    """Return the bounds of exactly the named cohort, or an unknown value without one."""
    _optional(digest, contract._hash)
    if cohort is None:
        return {"value": None, "reason": "cohort_missing"}
    _header(cohort, "review_cohort", (*_COHORT_SHOWN, *_COHORT_WITHHELD))
    contract._bounded_tree(cohort)
    _refuse(digest is None or contract.content_id(cohort) != digest, "cohort_mismatch")
    triage.validate_cohort(cohort)
    measured = {name: _shown_value(cohort[name], check, f"cohort.{name}", replaced)
                for name, check in (("reference", _number), ("noise", _number),
                                    ("range", _check_range))}
    named = {name: cohort[name] for name in ("metric", "unit", "direction")}
    return {"value": {**named, **measured}, "reason": None}


def _check_safeguard(row: Any) -> None:
    contract._fields(row, {*_SAFEGUARD_SHOWN, "evidence_digest"})
    _flag(row["mandatory"])
    _choice(row["state"], SAFEGUARD_STATES)


def _check_observation(row: Any) -> None:
    contract._fields(row, {*_OBSERVATION_SHOWN, *_OBSERVATION_WITHHELD})
    contract._identifier(row["metric"])


def _check_expense(row: Any) -> None:
    contract._fields(row, {"costs", *_EXPENSE_WITHHELD})
    delivery._validate_costs(row["costs"])


def _baseline_gap(row: Json, cohort: Json | None) -> str | None:
    """Return the gap of a value that the depth table cannot place, or None."""
    fits = cohort is not None and cohort["metric"] == row["metric"]
    place = triage.position(row["value"], cohort if fits else None)
    return _BASELINE_MISSING if place == "unknown" else None


def _shown_observations(rows: Any, cohort: Json | None, replaced: set[str]) -> list[Json]:
    """Order the values by their content, so that a label says nothing about its source."""
    _named(rows, "finding_id", _check_observation)
    shown = sorted(({"metric": row["metric"], "value": _shown_value(
        row["value"], _number, "observations.value", replaced)} for row in rows),
        key=contract.canonical_bytes)
    return [{"label": f"observation-{number}", **row, "gap": _baseline_gap(row, cohort)}
            for number, row in enumerate(shown, 1)]


def _shown_safeguards(rows: Any) -> list[Json]:
    _named(rows, "safeguard_id", _check_safeguard)
    return [{name: row[name] for name in _SAFEGUARD_SHOWN}
            for row in sorted(rows, key=lambda row: row["safeguard_id"])]


def _total(basis: tuple[str, str], costs: list[Json], count: int) -> Json:
    """Add the amounts of one basis. An amount that one expense lacks leaves it unknown."""
    values = [cost["value"] for cost in costs]
    reason = ("expense_unknown" if None in values
              else "amount_absent" if len(values) < count else None)
    total = None if reason else outcomes._ratio_text(sum(map(_number, values), Fraction()), 1)
    return {"basis": basis[0], "unit": basis[1], "value": total, "reason": reason}


def _expense_totals(rows: Any) -> Json:
    _named(rows, "expense_id", _check_expense)
    costs = [cost for row in rows for cost in row["costs"]]
    return {"count": len(rows), "totals": [
        _total(basis, [cost for cost in costs if delivery._basis(cost) == basis], len(rows))
        for basis in sorted(set(map(delivery._basis, costs)))]}


def facts_packet(review_input: Any, cohort: Any) -> Json:
    """Return what a critic may see before the first judgment.

    The cohort is the one that the input names by digest, or None when it is not available.
    The packet does not show whether the input as a whole is valid.
    """
    _header(review_input, "review_input", (*_INPUT_READ, *_INPUT_WITHHELD))
    evidence = review_input["evidence"]
    contract._fields(evidence, {"state", "gaps"})
    _choice(evidence["state"], EVIDENCE_STATES)
    replaced: set[str] = set()
    bounds = _cohort_bounds(review_input["cohort_digest"], cohort, replaced)
    observations = _shown_observations(review_input["observations"], cohort, replaced)
    # Without any observation nothing was compared, so the depth table has no baseline either.
    missing = {row["gap"] for row in observations} or {_BASELINE_MISSING}
    gaps = (_shown_gaps(evidence["gaps"], replaced) | {bounds["reason"]} | missing) - {None}
    return copy.deepcopy({
        "schema_version": 1, "kind": "facts_packet", "cohort": bounds,
        "observations": observations,
        "safeguards": _shown_safeguards(review_input["safeguards"]),
        "evidence": {"state": evidence["state"], "gaps": sorted(gaps)},
        "expenses": _expense_totals(review_input["expenses"]),
        "withheld": sorted((*_WITHHELD, *replaced))})


# Sealed judgment, disclosure and rebuttal

def _check_worker(worker: Any) -> None:
    contract._fields(worker, {"worker_id", "session_digest"})
    contract._identifier(worker["worker_id"])
    contract._hash(worker["session_digest"])


def validate_seal(seal: Any) -> None:
    """Check the shape of one `critic_seal`. All that the critic writes is a statement."""
    _header(seal, "critic_seal", _SEAL_FIELDS)
    contract._hash(seal["packet_digest"])
    _check_worker(seal["critic"])
    _distinct(seal["exposure"], contract._identifier)
    _text(seal["objection"])
    judgment = seal["judgment"]
    contract._fields(judgment, {"cost", "quality", "text"})
    _choice(judgment["cost"], JUDGMENTS)
    _choice(judgment["quality"], JUDGMENTS)
    _text(judgment["text"])


def _is_same_worker(first: Json, other: Json | None) -> bool:
    return other is not None and any(first[name] == other[name] for name in first)


def check_seal(seal: Any, *, packet_digest: Any, roles: Any) -> Json:
    """Tell whether an independent critic judged exactly this packet.

    `roles` names the author, the coordinator and the experimenter. None for the experimenter
    means that nobody is appointed yet. Without the other two, independence is not shown.
    """
    validate_seal(seal)
    contract._hash(packet_digest)
    contract._fields(roles, set(ROLES))
    for role in ROLES:
        _optional(roles[role], _check_worker)
    return _answer(_applying({
        "packet_differs": seal["packet_digest"] != packet_digest,
        "exposure_declared": bool(seal["exposure"]),
        "role_unknown": roles["author"] is None or roles["coordinator"] is None,
        "critic_not_independent": any(_is_same_worker(seal["critic"], roles[role])
                                      for role in ROLES),
    }), seal_digest=contract.content_id(seal))


def _check_optional_seal(seal: Any, packet_digest: Any, roles: Any) -> Json:
    if seal is None:
        return _answer({_SEAL_MISSING}, seal_digest=None)
    return check_seal(seal, packet_digest=packet_digest, roles=roles)


def check_disclosure(draft: Any, *, draft_digest: Any, packet_digest: Any, seal: Any,
                     roles: Any) -> Json:
    """Tell whether the author draft may be shown now. The answer never contains the draft.

    `draft_digest` is the SHA-256 of the draft bytes that was fixed with the review input.
    """
    _refuse(type(draft) is not bytes, "a draft is given as bytes")
    _optional(draft_digest, contract._hash)
    sealed = _check_optional_seal(seal, packet_digest, roles)
    changed = draft_digest is not None and hashlib.sha256(draft).hexdigest() != draft_digest
    reasons = _applying({"draft_missing": draft_digest is None, "draft_changed": changed})
    return _answer(reasons.union(sealed["reasons"]), draft_digest=draft_digest,
                   seal_digest=sealed["seal_digest"])


def check_rebuttal(rebuttal: Any, seal: Any) -> Json:
    """Tell whether a rebuttal answers exactly this seal. It has no field for a new judgment."""
    _header(rebuttal, "review_rebuttal", _REBUTTAL_FIELDS)
    contract._hash(rebuttal["seal_digest"])
    _text(rebuttal["text"])
    _distinct(rebuttal["evidence_digests"], contract._hash)
    validate_seal(seal)
    digest = contract.content_id(seal)
    return _answer(_seal_difference(rebuttal, digest), seal_digest=digest,
                   rebuttal_digest=contract.content_id(rebuttal))


def _seal_difference(record: Json, seal_digest: str | None) -> set[str]:
    """Compare the named seal with the given one. A missing seal has a reason of its own."""
    return _applying({"seal_differs": seal_digest not in (None, record["seal_digest"])})


# Hypothesis, rival and test

def _check_test(test: Any) -> None:
    contract._fields(test, {"test_id", "cost", "predictions"})
    _amount(test["cost"])
    predictions = test["predictions"]
    contract._fields(predictions, {"author", "rival"})
    for prediction in predictions.values():
        _refuse(not isinstance(prediction, dict) or not prediction, "invalid prediction")
        for condition, value in prediction.items():
            contract._identifier(condition)
            _choice(value, PREDICTIONS)
    _refuse(predictions["author"].keys() != predictions["rival"].keys(),
            "the predictions name different conditions")


def _check_states(checks: Any) -> None:
    _refuse(not isinstance(checks, dict), "invalid checks")
    for name, state in checks.items():
        _choice(name, _ALL_CHECKS)
        _choice(state, (*_ALL_CHECKS[name], "unknown"))


def validate_hypothesis(hypothesis: Any) -> None:
    """Check the shape of one `review_hypothesis`. Its texts and states are statements."""
    _header(hypothesis, "review_hypothesis", _HYPOTHESIS_FIELDS)
    contract._identifier(hypothesis["hypothesis_id"])
    _refuse(contract.validate_counter(hypothesis["revision"]) < 1, "invalid revision")
    contract.validate_counter(hypothesis["remaining_trials"])
    contract._hash(hypothesis["seal_digest"])
    contract._identifier(hypothesis["factor"])
    for name in _HYPOTHESIS_TEXTS:
        _text(hypothesis[name])
    _distinct(hypothesis["safeguards"], contract._identifier)
    _refuse(not hypothesis["safeguards"], "a hypothesis names its safeguards")
    _distinct(hypothesis["evidence_digests"], contract._hash)
    _amount(hypothesis["cap"])
    _named(hypothesis["tests"], "test_id", _check_test)
    _check_states(hypothesis["checks"])


def hypothesis_digest(hypothesis: Any) -> str:
    """Return the identity of the content that a trial tests.

    New evidence, a new name, another cap or another order of rows keeps the digest.
    """
    validate_hypothesis(hypothesis)
    return contract.content_id({
        **{name: hypothesis[name] for name in _HYPOTHESIS_KEY},
        "safeguards": sorted(hypothesis["safeguards"]),
        "tests": sorted(hypothesis["tests"], key=lambda test: test["test_id"])})


def _tells_apart(test: Json, needs_cache: bool) -> bool:
    """Tell whether author and rival expect different results, and of the cache if needed."""
    author, rival = test["predictions"]["author"], test["predictions"]["rival"]
    conditions = _CACHE_CONDITIONS if needs_cache else author.keys()
    return conditions <= author.keys() and any(author[name] != rival[name]
                                               for name in conditions)


def _fits(cost: Json, limit: Json) -> bool:
    return (delivery._basis(cost) == delivery._basis(limit)
            and _number(cost["amount"]) <= _number(limit["amount"]))


def select_test(hypothesis: Any, remaining: Any) -> Json:
    """Return the cheapest test that tells the rival from the author and fits both limits.

    While a cache effect is possible, only a different forecast for a warm or a cold cache
    counts, because a cheaper test of something else would leave that effect open.
    """
    validate_hypothesis(hypothesis)
    _amount(remaining)
    needs_cache = hypothesis["checks"].get("cache") == _WIN_CHECKS["cache"][1]
    fitting = [test for test in hypothesis["tests"]
               if _tells_apart(test, needs_cache) and _fits(test["cost"], hypothesis["cap"])
               and _fits(test["cost"], remaining)]
    if not fitting:
        return {"test": None, "reasons": ["no_distinguishing_test"]}
    cheapest = min(fitting, key=lambda test: (_number(test["cost"]["amount"]), test["test_id"]))
    return {"test": copy.deepcopy(cheapest), "reasons": []}


def _plain(text: str) -> str:
    """Return a text without case, white space and punctuation."""
    return "".join(char for char in text.casefold()
                   if not char.isspace() and not unicodedata.category(char).startswith("P"))


def check_hypothesis(hypothesis: Any, *, nature: Any, seal: Any, packet_digest: Any, roles: Any,
                     remaining: Any) -> Json:
    """Tell whether a hypothesis can be tested, and name the test and all open checks.

    A problem needs its symptom and earliest cause. Every other nature needs the checks of a
    win. That the seal was recorded before the hypothesis is up to the caller.
    """
    selected = select_test(hypothesis, remaining)
    _choice(nature, NATURES)
    contract._hash(packet_digest)
    sealed = _check_optional_seal(seal, packet_digest, roles)
    required = _FAILURE_CHECKS if nature == "problem" else _WIN_CHECKS
    states = {name: hypothesis["checks"].get(name) for name in required}
    reasons = _applying({
        "check_missing": None in states.values(),
        "check_unknown": "unknown" in states.values(),
        "rival_not_distinct": _plain(hypothesis["rival"]) == _plain(hypothesis["mechanism"])})
    reasons |= _seal_difference(hypothesis, sealed["seal_digest"])
    return _answer(
        reasons.union(sealed["reasons"], selected["reasons"]), test=selected["test"],
        open_checks=sorted(name for name in required if states[name] == required[name][1]),
        hypothesis_digest=hypothesis_digest(hypothesis))


# General claims

def _check_subject(subject: Any) -> None:
    contract._fields(subject, {"project_id", "holdout_family", *_SUBJECT_LISTS,
                               *_SUBJECT_DIGESTS})
    contract._identifier(subject["project_id"])
    contract._identifier(subject["holdout_family"])
    for name in _SUBJECT_DIGESTS:
        contract._hash(subject[name])
    for name in _SUBJECT_LISTS:
        _distinct(subject[name], contract._identifier)
    _refuse(not subject["cells"], "no claimed cell")


def _is_used_reserve(first: Json, other: Json) -> bool:
    """Tell whether a holdout was used before.

    The other trial can follow the first one, so its history may name the family of the first.
    A family in the own history of a trial was used before that trial.
    """
    family = other["holdout_family"]
    return (family in (first["holdout_family"], *first["earlier_families"],
                       *other["earlier_families"])
            or first["holdout_family"] in first["earlier_families"])


def check_generality(first: Any, other: Any, across_projects: Any) -> Json:
    """Compare the subjects of two trials with the codes of the economic protocol.

    That both trials are confirmed is up to the caller.
    """
    _check_subject(first)
    _check_subject(other)
    _flag(across_projects)
    reasons = _applying({
        "candidate_differs": first["candidate_digest"] != other["candidate_digest"],
        "comparison_differs": first["comparison_digest"] != other["comparison_digest"],
        "cells_unsupported": not set(first["cells"]) <= set(other["cells"]),
        "evidence_missing": not first["evidence_ids"] or not other["evidence_ids"],
        "evidence_shared": not set(first["evidence_ids"]).isdisjoint(other["evidence_ids"]),
        "holdout_used": _is_used_reserve(first, other),
        "project_not_independent": across_projects and any(
            first[name] == other[name] for name in ("project_id", "authority_digest"))})
    gaps = _applying({"control_differs": first["control_digest"] != other["control_digest"]})
    return {"supported": not reasons, "reasons": sorted(reasons), "gaps": sorted(gaps)}


def _check_task(task: Any) -> None:
    contract._fields(task, set(_TASK_FIELDS))
    contract._identifier(task["project_id"])
    _optional(task["authorization_digest"], contract._hash)
    _distinct(task["inputs"], contract._hash)


def _is_second_project(first: Json, other: Json) -> bool:
    return (other["project_id"] != first["project_id"]
            and other["authorization_digest"] not in (None, first["authorization_digest"]))


def check_claim(first: Any, other: Any, *, used_inputs: Any, across_projects: Any) -> Json:
    """Tell whether a second trial ran on an untouched task and in an authorized project.

    `other` is None without a second trial. `used_inputs` lists the task inputs of every other
    trial that was not released, whatever its verdict or order, and all inputs that were used
    before. A first trial without a named task cannot show that the second task is another one.
    """
    _check_task(first)
    _optional(other, _check_task)
    _distinct(used_inputs, contract._hash)
    _flag(across_projects)
    is_untouched = (other is not None and bool(first["inputs"]) and bool(other["inputs"])
                    and set(other["inputs"]).isdisjoint((*first["inputs"], *used_inputs)))
    reasons = _applying({
        "untouched_task_missing": not is_untouched,
        "second_project_missing": across_projects and (
            other is None or not _is_second_project(first, other))})
    return {"supported": not reasons, "reasons": sorted(reasons)}


# Facts of a conclusion

def _check_result(result: Any) -> None:
    contract._fields(result, {"complete", "reasons", "recomputation_digest", "verdict",
                              "subject", "broad", "stated_losses"})
    _flag(result["complete"])
    _distinct(result["reasons"], contract._identifier)
    _optional(result["recomputation_digest"], contract._hash)
    _choice(result["verdict"], VERDICTS)
    _optional(result["subject"], _check_subject)
    _optional(result["broad"], _flag)
    for loss in delivery._records(result["stated_losses"]):
        _refuse(not isinstance(loss, dict), "invalid loss")
        contract._bounded_tree(loss)
        contract.canonical_bytes(loss)


def _task(trial: Json) -> Json:
    return {name: trial[name] for name in _TASK_FIELDS}


def _check_trial(trial: Any) -> None:
    contract._fields(trial, {"trial_id", "role", "state", "result", *_TASK_FIELDS})
    _check_task(_task(trial))
    _choice(trial["role"], TRIAL_ROLES)
    _choice(trial["state"], TRIAL_STATES)
    _optional(trial["result"], _check_result)


def _check_seal_answer(answer: Any) -> None:
    contract._fields(answer, {"accepted", "reasons", "seal_digest"})
    _flag(answer["accepted"])
    _distinct(answer["reasons"], contract._identifier)
    contract._hash(answer["seal_digest"])
    _refuse(answer["accepted"] == bool(answer["reasons"]), "exactly a refused seal has reasons")


def _is_safeguard_lost(facts: Json) -> bool:
    return any(row["mandatory"] and row["state"] == "lost" for row in facts["safeguards"])


def _is_safeguard_unproven(facts: Json) -> bool:
    return any(row["mandatory"] and (row["state"] == "unknown" or row["evidence_digest"] is None)
               for row in facts["safeguards"])


def _check_facts(facts: Any) -> None:
    _header(facts, "conclusion_facts", _FACT_FIELDS)
    _refuse(type(facts["depth"]) is not int or not 1 <= facts["depth"] <= 5, "invalid depth")
    for name, choices in _FACT_CHOICES.items():
        _choice(facts[name], choices)
    for name in _FACT_FLAGS:
        _flag(facts[name])
    _named(facts["safeguards"], "safeguard_id", _check_safeguard)
    for row in facts["safeguards"]:
        _optional(row["evidence_digest"], contract._hash)
    _optional(facts["seal"], _check_seal_answer)
    _distinct(facts["used_inputs"], contract._hash)
    _named(facts["trials"], "trial_id", _check_trial)
    _refuse(sum(trial["role"] == "original" for trial in _kept(facts)) > 1,
            "more than one original trial")
    _refuse(facts["depth"] == 1 and (
        facts["closure"] != "verified" or facts["evidence"] != "complete"
        or _is_safeguard_lost(facts) or _is_safeguard_unproven(facts)),
        "the facts contradict an ordinary depth")
    _refuse(facts["depth"] == 5 and facts["positive_allowed"],
            "a critical depth permits no positive conclusion")


def _ordered_result(result: Json | None) -> Json | None:
    if result is None:
        return None
    subject = result["subject"]
    return {**result, "reasons": sorted(result["reasons"]),
            "stated_losses": sorted(result["stated_losses"], key=contract.canonical_bytes),
            "subject": subject and {**subject, **{name: sorted(subject[name])
                                                  for name in _SUBJECT_LISTS}}}


def _ordered(facts: Json) -> Json:
    """Copy checked facts with every unordered list sorted, so equal facts have equal bytes."""
    seal = facts["seal"]
    return copy.deepcopy({
        **facts, "used_inputs": sorted(facts["used_inputs"]),
        "seal": seal and {**seal, "reasons": sorted(seal["reasons"])},
        "safeguards": sorted(facts["safeguards"], key=lambda row: row["safeguard_id"]),
        "trials": [{**trial, "inputs": sorted(trial["inputs"]),
                    "result": _ordered_result(trial["result"])}
                   for trial in sorted(facts["trials"], key=lambda row: row["trial_id"])]})


# Conclusion table

def _kept(facts: Json) -> list[Json]:
    """Leave out released trials, because nothing ran in them."""
    return [trial for trial in facts["trials"] if trial["state"] != "released"]


def _verdict(trial: Json) -> str | None:
    """Return the verdict that counts, or None without a complete recomputed result."""
    result = trial["result"]
    if (trial["state"] != "settled" or result is None or not result["complete"]
            or result["recomputation_digest"] is None):
        return None
    return result["verdict"] if _VOID_REASONS.isdisjoint(result["reasons"]) else "undecided"


def _escalations(facts: Json) -> list[Json]:
    """Return every stated loss of the candidate. An indication is enough for a warning."""
    return [{"reason": _LOSS_STATED, "trial_id": trial["trial_id"],
             "losses": copy.deepcopy(trial["result"]["stated_losses"])}
            for trial in facts["trials"] if trial["result"] and trial["result"]["stated_losses"]]


def _is_sealed(facts: Json) -> bool:
    return facts["seal"] is not None and facts["seal"]["accepted"]


def _open_reasons(facts: Json) -> set[str]:
    """Return what keeps an investigation open."""
    states = {f"trial_{trial['state']}" for trial in _kept(facts)
              if trial["state"] in OPEN_STATES}
    return states | _applying({"cause_not_reproduced":
                               facts["depth"] == 5 and facts["cause"] != "reproduced"})


def _standing_gaps(facts: Json) -> set[str]:
    """Return what is missing or speaks against the finding, whichever row matches."""
    refusals = facts["seal"]["reasons"] if facts["seal"] else []
    return _applying({
        "closure_not_verified": facts["closure"] != "verified",
        "provisional": facts["provisional"],
        "evidence_incomplete": facts["evidence"] != "complete",
        "critic_missing": not _is_sealed(facts),
        _SAFEGUARD_LOST: _is_safeguard_lost(facts),
        "safeguard_unproven": _is_safeguard_unproven(facts),
        _REJECTED: any(_verdict(trial) == "rejected" for trial in _kept(facts)),
        _LOSS_STATED: bool(_escalations(facts))}).union(refusals)


def _result_gaps(trial: Json | None) -> set[str]:
    """Return why the original trial supports nothing."""
    if trial is None:
        return {"trial_missing"}
    result = trial["result"]
    if result is None:
        return {"result_incomplete"}
    gaps = _applying({"result_incomplete": not result["complete"],
                      "recomputation_missing": result["recomputation_digest"] is None,
                      "verdict_undecided": _verdict(trial) == "undecided"})
    return gaps.union(result["reasons"]) if gaps else gaps


def _missing(facts: Json, original: Json | None) -> set[str]:
    return _standing_gaps(facts) | _result_gaps(original) | _applying({
        "positive_not_allowed": not facts["positive_allowed"]})


def _compare_trials(original: Json, other: Json, across_projects: bool) -> Json:
    """Compare the results of two trials. Only two broad confirmed ones can agree."""
    if _verdict(other) != "confirmed":
        return {"reasons": ["replication_unconfirmed"], "gaps": []}
    first, second = original["result"], other["result"]
    reasons = _applying({
        "claim_not_broad": not (first["broad"] and second["broad"]),
        "subject_missing": first["subject"] is None or second["subject"] is None})
    if "subject_missing" in reasons:
        return {"reasons": reasons, "gaps": []}
    compared = check_generality(first["subject"], second["subject"], across_projects)
    return {"reasons": reasons.union(compared["reasons"]), "gaps": compared["gaps"]}


def _family(trial: Json) -> str | None:
    subject = trial["result"] and trial["result"]["subject"]
    return subject["holdout_family"] if subject else None


def _reuse_reasons(facts: Json, original: Json, trial: Json, across_projects: bool) -> set[str]:
    """Return why the task, the project or the holdout of a replication is not a fresh one."""
    others = [other for other in _kept(facts) if other["trial_id"] != trial["trial_id"]]
    used = {*facts["used_inputs"], *(name for other in others for name in other["inputs"])}
    claim = check_claim(_task(original), _task(trial), used_inputs=sorted(used),
                        across_projects=across_projects)
    return _applying({
        # A trial without a named task could have used any task.
        "untouched_task_missing": not all(other["inputs"] for other in others),
        "holdout_used": _family(trial) is not None
        and _family(trial) in map(_family, others)}).union(claim["reasons"])


class _Support(NamedTuple):
    is_reached: bool
    gaps: set[str]


def _support(facts: Json, original: Json, across_projects: bool) -> _Support:
    """Tell whether one replication supports the claim. One that does is enough.

    A gap of a supporting one is closed by another supporting one without it. The reasons of
    every refused one stay visible.
    """
    supporting, refused, refused_gaps = [], set(), set()
    replications = [trial for trial in _kept(facts) if trial["role"] == "replication"]
    for trial in replications:
        compared = _compare_trials(original, trial, across_projects)
        reasons = _reuse_reasons(facts, original, trial, across_projects).union(
            compared["reasons"])
        if reasons:
            refused |= reasons
            refused_gaps.update(compared["gaps"])
        else:
            supporting.append(set(compared["gaps"]))
    if not replications:
        refused = set(check_claim(_task(original), None, used_inputs=[],
                                  across_projects=across_projects)["reasons"])
    if supporting:
        return _Support(True, refused | set.intersection(*supporting))
    return _Support(False, refused | refused_gaps)


class _Row(NamedTuple):
    status: str
    reasons: set[str]
    gaps: set[str] = frozenset()


def _positive_row(facts: Json, original: Json) -> _Row:
    """Return the widest claim that the confirmed trials support, and what stops a wider one."""
    own = _support(facts, original, False)
    wide = _support(facts, original, True) if facts["across_projects"] else None
    status = ("supported_candidate" if wide and wide.is_reached
              else "replicated_practice" if own.is_reached else "conditional_success")
    return _Row(status, {"verdict_confirmed"},
                (wide or own).gaps.union(original["result"]["reasons"]))


def _first_row(facts: Json) -> _Row:
    """Return the first matching row of the conclusion table. Their order is the rule."""
    trials = _kept(facts)
    original = next((trial for trial in trials if trial["role"] == "original"), None)
    rejected = [trial["result"] for trial in trials if _verdict(trial) == "rejected"]
    if facts["depth"] == 1:
        return _Row("no_signal", {"ordinary_result"})
    if facts["nature"] in ("saving", "success") and _is_safeguard_lost(facts):
        return _Row("refuted", {_SAFEGUARD_LOST})
    if open_reasons := _open_reasons(facts):
        return _Row("unresolved_investigation", open_reasons)
    if rejected:
        return _Row("ineffective_remedy" if facts["remedy"] else "refuted",
                    {_REJECTED}.union(*(result["reasons"] for result in rejected)))
    if facts["nature"] == "problem" and facts["cause"] == "reproduced":
        return _Row("local_problem", {"earliest_cause_reproduced"})
    if missing := _missing(facts, original):
        return _Row("missing_data", missing)
    return _positive_row(facts, original)


def conclude(facts: Any) -> Json:
    """Apply the ordered conclusion table to the facts of one finding.

    `reasons` belong to the matching row, and `gaps` name what else is missing or stops a wider
    claim. `escalations` holds every stated loss, whichever row matches. The facts carry only
    whether a seal was accepted. So `no_signal`, like every other status, does not include the
    judgment of the critic, and a doubt of the critic must be shown beside it by the caller.
    """
    _check_facts(facts)
    known = _ordered(facts)
    row = _first_row(known)
    return {"schema_version": 1, "kind": "review_conclusion", "status": row.status,
            "verification": "verified" if _is_sealed(known) else "unverified",
            "reasons": sorted(row.reasons),
            "gaps": sorted((_standing_gaps(known) | row.gaps) - row.reasons),
            "escalations": _escalations(known), "facts": known}


def _is_equal(derived: Any, given: Any) -> bool:
    """Compare two values with their types, no deeper than the derived one goes."""
    if type(derived) is not type(given):
        return False
    if isinstance(derived, dict):
        return derived.keys() == given.keys() and all(
            _is_equal(value, given[name]) for name, value in derived.items())
    if isinstance(derived, list):
        return len(derived) == len(given) and all(map(_is_equal, derived, given))
    return derived == given


def validate_conclusion(conclusion: Any) -> None:
    """Derive a finished conclusion again from its own facts and require the same.

    The facts themselves are taken as stated: the depth, the accepted seal, the states and
    verdicts of the trials, and what was used or authorized before.
    """
    _header(conclusion, "review_conclusion", _CONCLUSION_FIELDS)
    _refuse(not _is_equal(conclude(conclusion["facts"]), conclusion),
            "the conclusion differs from its facts")
