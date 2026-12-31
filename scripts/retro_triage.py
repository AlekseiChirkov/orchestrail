"""Decide how deep a review goes, and route repeated notices to the work that they need.

The part is pure. It opens no file and uses no clock or network. Malformed input raises
`ValueError`, and no message repeats an unchecked value.

`triage` gives every observation of one event exactly one row of one ordered table.
`route_notices` joins equal discretionary work and never an escalation or a required duty.
A depth is no permission, `trial` tells only which kind of trial could be asked for, and
`positive_allowed` tells only that nothing known forbids a positive conclusion.

An unknown fact never lowers a depth:

- A cohort that is not available, or that measures another metric, is a missing baseline.
- A mandatory safeguard that is unknown, or that is called met or not applicable without
  evidence, makes the evidence of the whole event incomplete. The same holds for one
  observation without evidence. A stated loss needs no evidence to escalate.
- An event without any observation gives the finding `event`, which is never ordinary.

Limits, because the records cannot show it: whether a stated fact is true, whether the cohort
was frozen before the result was known, and whether two task inputs are really independent.
"""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
import copy
from fractions import Fraction
from pathlib import Path
import sys
from typing import Any

if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import retro_delivery as delivery
import usage_telemetry_contract as contract
import usage_telemetry_outcomes as outcomes

Json = dict[str, Any]
Key = tuple[Any, ...]

ANSWERS = ("yes", "no", "unknown")
CLOSURES = ("verified", "unverified", "unknown")
EVIDENCE_STATES = ("complete", "incomplete", "unknown")
# From the strongest measurement to the weakest one
POSITIONS = ("in_range", "within_noise", "beyond", "unknown")
FACTS = {"closure": CLOSURES, "critical": ANSWERS, "broad": ANSWERS, "position": POSITIONS,
         "mechanism": ANSWERS, "evidence": EVIDENCE_STATES, "uncertainty": ANSWERS}
ACTIONS = {1: "verify_with_critic", 2: "find_baseline_and_rivals", 3: "isolated_trial",
           4: "generality_test", 5: "escalate"}
# From the strictest answer to the widest one
TRIALS = ("none", "safe_only", "eligible")
SUBJECT_KINDS = ("closure", "signal")
# The products of a review are never reviewed themselves.
REVIEW_PRODUCTS = ("report", "summary", "draft", "decision")
DELIVERIES = ("not_managed", "provisional", "complete", "abandoned", "unknown")
PARENTS = ("none", "open", "closed", "unknown")
SAFEGUARD_STATES = ("met", "lost", "unknown", "not_applicable")
NATURES = ("saving", "success", "problem", "claim")
DIRECTIONS = ("lower", "higher")
DUTY_KINDS = ("event", "role", "critic")
EVENT_FINDING = "event"
SAFEGUARD_PREFIX = "safeguard:"

_COHORT_FIELDS = ("cohort_id", "revision", "metric", "unit", "direction", "members", "reference",
                  "range", "noise", "budget", "stop_rule", "frozen_at")
_INPUT_FIELDS = ("project_id", "subject", "input_revision", "predecessor", "cohort_digest",
                 "report_digest", "evidence", "safeguards", "expenses", "observations",
                 "draft_digest", "policy_digest")
_SUBJECT_FIELDS = {"kind", "event_id", "version", "task_id", "closure", "delivery", "parent",
                   "evidence_digest"}
_STATED_FACTS = ("critical", "broad", "mechanism", "uncertainty")
_OBSERVATION_FIELDS = {"finding_id", "nature", "metric", "value", "depends_on", *_STATED_FACTS,
                       "inputs", "evidence_digests"}
_DECISION_FIELDS = ("row", "depth", "reason", "action", "gaps", "trial")
_STANDING_FIELDS = ("positive_allowed", "provisional")
_FINDING_FIELDS = {"finding_id", "facts", *_DECISION_FIELDS, *_STANDING_FIELDS}
_RESULT_FIELDS = ("project_id", "subject", "input_revision", "status", "depth", "reason",
                  "action", "gaps", "trial", *_STANDING_FIELDS, "findings", "ordinary")
_KEY = ("project_id", "root_assignment", "finding_id", "evidence_revision")
_NOTICE_FIELDS = ("notice_id", *_KEY, "evidence_digest", "critical", "duty", "references")


# Checks of single values

def _refuse(condition: bool, reason: str) -> None:
    if condition:
        raise ValueError(reason)


def _choice(value: Any, choices: Iterable[str]) -> None:
    contract._choice(value, frozenset(choices))


def _positive(value: Any) -> None:
    _refuse(contract.validate_counter(value) < 1, "invalid revision")


def _optional_digest(value: Any) -> None:
    if value is not None:
        contract._hash(value)


def _identifiers(value: Any) -> None:
    for item in delivery._records(value):
        contract._identifier(item)
    delivery._unique(value, "repeated ID")


def _digests(value: Any) -> None:
    for item in delivery._records(value):
        contract._hash(item)


def _text(value: Any) -> None:
    _refuse(not isinstance(value, str) or not value.strip()
            or any("\ud800" <= char <= "\udfff" for char in value), "invalid text")


def _amount(value: Any) -> Fraction:
    return outcomes._comparison_amount(contract.validate_decimal(value))


def _measured(observation: Any) -> Fraction | None:
    known = delivery._is_known_observation(observation)
    return _amount(observation["value"]) if known else None


def _header(record: Any, kind: str, fields: Iterable[str]) -> None:
    contract._fields(record, {"schema_version", "kind", *fields})
    contract._version(record["schema_version"])
    _choice(record["kind"], (kind,))


# Cohort and position

def _bounds(observation: Any) -> tuple[Fraction, Fraction] | None:
    if not delivery._is_known_observation(observation):
        return None
    ends = delivery._records(observation["value"])
    _refuse(len(ends) != 2, "invalid range")
    return _amount(ends[0]), _amount(ends[1])


def _check_range(cohort: Json) -> None:
    """Compare the parts that are known. An unknown part leaves the position unknown anyway."""
    reference, noise = _measured(cohort["reference"]), _measured(cohort["noise"])
    bounds = _bounds(cohort["range"])
    if bounds is None:
        return
    low, high = bounds
    if reference is not None:
        _refuse(not low <= reference <= high, "reference_outside_range")
        _refuse(noise is not None and max(reference - low, high - reference) > noise,
                "range_outside_noise")
    _refuse(low > high, "invalid range")


def validate_cohort(cohort: Any) -> None:
    """Check one frozen `review_cohort`. That it was frozen in time is taken as stated."""
    _header(cohort, "review_cohort", _COHORT_FIELDS)
    for name in ("cohort_id", "metric", "unit"):
        contract._identifier(cohort[name])
    _positive(cohort["revision"])
    _choice(cohort["direction"], DIRECTIONS)
    _identifiers(cohort["members"])
    _refuse(not cohort["members"], "a cohort needs members")
    budget = cohort["budget"]
    contract._fields(budget, {"amount", "basis", "unit"})
    _amount(budget["amount"])
    contract._identifier(budget["basis"])
    contract._identifier(budget["unit"])
    _text(cohort["stop_rule"])
    contract._timestamp(cohort["frozen_at"])
    _check_range(cohort)


def position(value: Any, cohort: Json | None) -> str:
    """Place an observed value. Both ends of the range and the noise distance are inclusive."""
    measured = _measured(value)
    if cohort is None:
        return "unknown"
    validate_cohort(cohort)
    reference, noise = _measured(cohort["reference"]), _measured(cohort["noise"])
    bounds = _bounds(cohort["range"])
    if measured is None or reference is None or noise is None or bounds is None:
        return "unknown"
    if bounds[0] <= measured <= bounds[1]:
        return "in_range"
    return "within_noise" if abs(measured - reference) <= noise else "beyond"


# Review input

def _check_subject(subject: Any) -> None:
    contract._fields(subject, _SUBJECT_FIELDS)
    _refuse(isinstance(subject["kind"], str) and subject["kind"] in REVIEW_PRODUCTS,
            "recursive_subject")
    _choice(subject["kind"], SUBJECT_KINDS)
    contract._identifier(subject["event_id"])
    _positive(subject["version"])
    if subject["task_id"] is not None:
        contract._identifier(subject["task_id"])
    _choice(subject["closure"], CLOSURES)
    _choice(subject["delivery"], DELIVERIES)
    _choice(subject["parent"], PARENTS)
    _optional_digest(subject["evidence_digest"])
    if subject["closure"] == "verified":
        _refuse(subject["kind"] == "signal", "a signal has no verified closure")
        _refuse(subject["evidence_digest"] is None, "a verified closure names its evidence")


def _check_evidence(evidence: Any, subject: Json) -> None:
    contract._fields(evidence, {"state", "gaps"})
    _choice(evidence["state"], EVIDENCE_STATES)
    _identifiers(evidence["gaps"])
    _refuse(evidence["state"] == "complete" and bool(evidence["gaps"]),
            "complete evidence has no gap")
    _refuse(subject["task_id"] is None and "task_unidentified" not in evidence["gaps"],
            "an unnamed task needs its gap")


def _check_safeguards(safeguards: Any) -> None:
    for item in delivery._records(safeguards):
        contract._fields(item, {"safeguard_id", "mandatory", "state", "evidence_digest"})
        contract._identifier(item["safeguard_id"])
        contract._identifier(SAFEGUARD_PREFIX + item["safeguard_id"])  # It names a finding.
        _refuse(type(item["mandatory"]) is not bool, "invalid flag")
        _choice(item["state"], SAFEGUARD_STATES)
        _optional_digest(item["evidence_digest"])
    delivery._unique((item["safeguard_id"] for item in safeguards), "repeated safeguard")


def _check_expenses(expenses: Any) -> None:
    for item in delivery._records(expenses):
        contract._fields(item, {"expense_id", "costs", "source_digest"})
        contract._identifier(item["expense_id"])
        delivery._validate_costs(item["costs"])
        contract._hash(item["source_digest"])
    delivery._unique((item["expense_id"] for item in expenses), "repeated expense")


def _check_observation(item: Any, safeguards: set[str]) -> None:
    contract._fields(item, _OBSERVATION_FIELDS)
    contract._identifier(item["finding_id"])
    _refuse(item["finding_id"] == EVENT_FINDING
            or item["finding_id"].startswith(SAFEGUARD_PREFIX), "reserved_finding_id")
    _choice(item["nature"], NATURES)
    contract._identifier(item["metric"])
    _measured(item["value"])
    _identifiers(item["depends_on"])
    _refuse(not safeguards.issuperset(item["depends_on"]), "unknown safeguard")
    for name in _STATED_FACTS:
        _choice(item[name], ANSWERS)
    _digests(item["inputs"])  # Repeats are allowed: several opinions can share one input.
    _digests(item["evidence_digests"])
    delivery._unique(item["evidence_digests"], "repeated evidence")


def validate_input(record: Any) -> None:
    """Check one `review_input`. Whether its facts and digests are true is taken as stated."""
    _header(record, "review_input", _INPUT_FIELDS)
    _check_subject(record["subject"])
    contract._identifier(record["project_id"])
    _positive(record["input_revision"])
    for name in ("predecessor", "cohort_digest", "report_digest", "draft_digest"):
        _optional_digest(record[name])
    _refuse((record["input_revision"] == 1) != (record["predecessor"] is None),
            "exactly a later revision names its predecessor")
    contract._hash(record["policy_digest"])
    _check_evidence(record["evidence"], record["subject"])
    _check_safeguards(record["safeguards"])
    _check_expenses(record["expenses"])
    safeguards = {item["safeguard_id"] for item in record["safeguards"]}
    for item in delivery._records(record["observations"]):
        _check_observation(item, safeguards)
    delivery._unique((item["finding_id"] for item in record["observations"]), "repeated finding")


# Depth table

def _gap_checks(facts: Json) -> dict[str, bool]:
    """List each gap once. The first one that applies is the reason of the last row."""
    return {"baseline_missing": facts["position"] == "unknown",
            "mechanism_missing": facts["position"] == "beyond" and facts["mechanism"] != "yes",
            "evidence_incomplete": facts["evidence"] != "complete",
            "critical_unknown": facts["critical"] == "unknown",
            "broad_unknown": facts["broad"] == "unknown",
            "competing_explanation": facts["uncertainty"] != "no",
            "inside_noise": facts["position"] == "within_noise"}


def _table_row(facts: Json, gaps: list[str]) -> tuple[str, int, str]:
    """Return name, depth and reason of the first matching row. Their order is the rule."""
    critical = facts["critical"] == "yes"
    if facts["closure"] != "verified":
        return (("D1", 5, "critical_before_closure") if critical
                else ("D2", 2, "provisional_signal"))
    if critical:
        return "D3", 5, "critical_risk"
    if facts["broad"] == "yes":
        return "D4", 4, "broad_claim"
    if facts["position"] == "beyond" and facts["mechanism"] == "yes":
        return "D5", 3, "plausible_departure"
    # Without a higher row, the ordinary one is exactly the one without any gap.
    return ("D7", 2, gaps[0]) if gaps else ("D6", 1, "ordinary_result")


def _trial(facts: Json, depth: int) -> str:
    if facts["closure"] != "verified" or facts["evidence"] != "complete":
        return "none"
    if depth == 5:  # Nobody can judge a dangerous case without a baseline.
        return "none" if facts["position"] == "unknown" else "safe_only"
    return "eligible" if depth in (3, 4) and facts["critical"] == "no" else "none"


def decide(facts: Any) -> Json:
    """Apply the depth table to the seven facts of one observation."""
    contract._fields(facts, set(FACTS))
    for name, choices in FACTS.items():
        _choice(facts[name], choices)
    gaps = [gap for gap, applies in _gap_checks(facts).items() if applies]
    row, depth, reason = _table_row(facts, gaps)
    return {"row": row, "depth": depth, "reason": reason, "action": ACTIONS[depth],
            "gaps": gaps, "trial": _trial(facts, depth)}


# Facts of one event

def _evidence_state(record: Json) -> str:
    """Return the stated evidence, lowered by a mandatory safeguard that is not proven."""
    unproven = any(
        item["mandatory"] and (item["state"] == "unknown" or
                               item["state"] != "lost" and item["evidence_digest"] is None)
        for item in record["safeguards"])
    stated = record["evidence"]["state"]
    return "incomplete" if stated == "complete" and unproven else stated


def _observed_facts(item: Json, common: Json, cohort: Json | None, lost: set[str]) -> Json:
    comparable = cohort is not None and cohort["metric"] == item["metric"]
    unproven = common["evidence"] == "complete" and not item["evidence_digests"]
    return {**common, "mechanism": item["mechanism"], "uncertainty": item["uncertainty"],
            "critical": "yes" if lost.intersection(item["depends_on"]) else item["critical"],
            "broad": "yes" if len(set(item["inputs"])) > 1 else item["broad"],
            "position": position(item["value"], cohort if comparable else None),
            "evidence": "incomplete" if unproven else common["evidence"]}


def _loss_facts(observed: list[Json], common: Json) -> Json:
    """Describe a lost safeguard. It concerns the event, so it takes the weakest measurement."""
    beyond = [facts for facts in observed if facts["position"] == "beyond"]
    return {**common, "critical": "yes", "broad": "no",
            "position": max((facts["position"] for facts in observed), key=POSITIONS.index,
                            default="unknown"),
            "mechanism": ("yes" if all(facts["mechanism"] == "yes" for facts in beyond)
                          else "unknown"),
            "uncertainty": max((facts["uncertainty"] for facts in observed),
                               key=("no", "unknown", "yes").index, default="no")}


def _event_facts(record: Json, cohort: Json | None) -> dict[str, Json]:
    """Return the facts of every finding by its ID."""
    common = {"closure": record["subject"]["closure"], "evidence": _evidence_state(record)}
    lost = {item["safeguard_id"] for item in record["safeguards"]
            if item["mandatory"] and item["state"] == "lost"}
    rows = {item["finding_id"]: _observed_facts(item, common, cohort, lost)
            for item in record["observations"]}
    loss = _loss_facts(list(rows.values()), common)
    rows |= {SAFEGUARD_PREFIX + name: loss for name in lost}
    return rows or {EVENT_FINDING: {**dict.fromkeys(FACTS, "unknown"), **common}}


# Result of one event

def _is_settled(subject: Json) -> bool:
    return (subject["closure"] == "verified" and subject["delivery"] in ("not_managed", "complete")
            and subject["parent"] in ("none", "closed"))


def _build_result(record: Json, rows: dict[str, Json], ordinary: int) -> Json:
    """Build the result from the facts of its findings and the count of ordinary observations."""
    findings = [{"finding_id": name, "facts": facts, **decide(facts)}
                for name, facts in rows.items()]
    findings.sort(key=lambda item: (-item["depth"], item["finding_id"]))
    settled = _is_settled(record["subject"])
    harmless = all(facts["critical"] == "no" and facts["evidence"] == "complete"
                   for facts in rows.values())
    standing = {"positive_allowed": settled and harmless, "provisional": not settled}
    for item in findings:
        item.update(standing)
    # The result shares no part with the input, and its findings share none with each other.
    return copy.deepcopy({
        "schema_version": 1, "kind": "review_triage", "project_id": record["project_id"],
        "subject": record["subject"], "input_revision": record["input_revision"],
        **_lead(findings), **standing,
        "findings": [{**item, "facts": dict(item["facts"])} for item in findings],
        "ordinary": ordinary})


def _lead(findings: list[Json]) -> Json:
    """Return what the deepest findings say, with every gap and the strictest trial."""
    if not findings:
        return {"status": "no_signal", "depth": 1, "reason": "ordinary_result",
                "action": ACTIONS[1], "gaps": [], "trial": "none"}
    first = findings[0]
    leading = [item for item in findings if item["depth"] == first["depth"]]
    found = {gap for item in findings for gap in item["gaps"]}
    order = list(_gap_checks(first["facts"]))
    # Only the last row has several reasons, and these are gaps. Others are equal at one depth.
    reasons = {item["reason"] for item in leading}
    return {"status": "signal", "depth": first["depth"],
            "reason": next((gap for gap in order if gap in reasons), first["reason"]),
            "action": first["action"], "gaps": [gap for gap in order if gap in found],
            "trial": min((item["trial"] for item in leading), key=TRIALS.index)}


def triage(record: Any, cohort: Any) -> Json:
    """Return the `review_triage` of one `review_input`.

    `cohort` is the record that the input names by digest, or None when it is not available.
    A missing cohort never holds back a critical signal, but another one is refused.
    """
    validate_input(record)
    if cohort is not None:
        validate_cohort(cohort)
        _refuse(contract.content_id(cohort) != record["cohort_digest"], "cohort_mismatch")
    rows = _event_facts(record, cohort)
    findings = {name: facts for name, facts in rows.items() if decide(facts)["depth"] > 1}
    return _build_result(record, findings, len(rows) - len(findings))


def _check_finding(item: Any, subject: Json) -> None:
    contract._fields(item, _FINDING_FIELDS)
    contract._identifier(item["finding_id"])
    facts = item["facts"]
    _refuse(decide(facts)["depth"] == 1, "an ordinary observation is no finding")
    _refuse(facts["closure"] != subject["closure"], "a finding has another closure")
    _refuse(item["finding_id"].startswith(SAFEGUARD_PREFIX) and facts["critical"] != "yes",
            "a lost safeguard is critical")
    _refuse(subject["task_id"] is None and facts["evidence"] == "complete",
            "an unnamed task has incomplete evidence")


def _check_ordinary(result: Json) -> None:
    """An ordinary observation needs a verified closure and complete evidence."""
    names = delivery._unique((item["finding_id"] for item in result["findings"]),
                             "repeated finding")
    count, subject = contract.validate_counter(result["ordinary"]), result["subject"]
    _refuse(not names and not count, "a result needs an observation")
    _refuse(EVENT_FINDING in names and len(names) + count > 1, "the event finding stands alone")
    _refuse(count > 0 and (subject["closure"] != "verified" or subject["task_id"] is None),
            "an ordinary observation is not possible here")


def validate_result(result: Any) -> None:
    """Derive a finished `review_triage` again from the facts of its findings.

    Taken as stated: project, subject and revision, the facts themselves with the finding that
    they belong to, and the number of ordinary observations. The input alone can prove them.
    """
    _header(result, "review_triage", _RESULT_FIELDS)
    contract._identifier(result["project_id"])
    _check_subject(result["subject"])
    _positive(result["input_revision"])
    for item in delivery._records(result["findings"]):
        _check_finding(item, result["subject"])
    _check_ordinary(result)
    rows = {item["finding_id"]: item["facts"] for item in result["findings"]}
    derived = _build_result(result, rows, result["ordinary"])
    _refuse(contract.canonical_bytes(derived) != contract.canonical_bytes(result),
            "result_not_derived")


# Notices

def _check_key(record: Json) -> None:
    contract._identifier(record["project_id"])
    contract._identifier(record["finding_id"])
    _positive(record["evidence_revision"])
    contract._hash(record["evidence_digest"])


def validate_notice(notice: Any) -> None:
    """Check one `review_notice`. A null root means that the assignment is not known."""
    _header(notice, "review_notice", _NOTICE_FIELDS)
    contract._identifier(notice["notice_id"])
    _check_key(notice)
    if notice["root_assignment"] is not None:
        contract._identifier(notice["root_assignment"])
    _choice(notice["critical"], ANSWERS)
    duty = notice["duty"]
    if duty is not None:
        contract._fields(duty, {"kind", "duty_id"})
        _choice(duty["kind"], DUTY_KINDS)
        contract._identifier(duty["duty_id"])
    _identifiers(notice["references"])


def _check_job(job: Any) -> None:
    contract._fields(job, {*_KEY, "evidence_digest"})
    _check_key(job)
    contract._identifier(job["root_assignment"])


def _key(record: Json) -> Key:
    return tuple(record[name] for name in _KEY)


def _order(key: Key) -> Key:
    """Make a key without a root comparable. No identifier is empty."""
    project, root, *rest = key
    return (project, root or "", *rest)


def _is_discretionary(notice: Json) -> bool:
    return notice["critical"] != "yes" and notice["duty"] is None


def _distinct(notices: list[Json]) -> list[Json]:
    """Return every notice once by key and ID, however often it arrived."""
    by_id: dict[str, Json] = {}
    for notice in notices:
        _refuse(by_id.setdefault(notice["notice_id"], notice) != notice, "notice_conflict")
    return sorted(by_id.values(), key=lambda item: (_order(_key(item)), item["notice_id"]))


def _references(notices: list[Json]) -> list[str]:
    return sorted({name for notice in notices for name in notice["references"]})


def _route(kind: str, notices: list[Json], duty: Json | None = None) -> Json:
    first = notices[0]
    return {"route": kind, **{name: first[name] for name in (*_KEY, "evidence_digest")},
            "duty": duty, "count": len(notices),
            "notice_ids": sorted({notice["notice_id"] for notice in notices}),
            "references": _references(notices)}


def _duties(notices: list[Json]) -> list[Json]:
    """Keep one route for every notice with a duty, also when two of them name the same one."""
    required = [notice for notice in notices if notice["duty"] is not None]
    required.sort(key=lambda item: (_order(_key(item)), item["duty"]["kind"],
                                    item["duty"]["duty_id"], item["notice_id"]))
    return [_route("required_duty", [notice], notice["duty"]) for notice in required]


def _conflict(reason: str, key: Key, digests: Iterable[str], names: Iterable[str]) -> Json:
    return {"reason": reason, **dict(zip(_KEY, key)), "evidence_digests": sorted(digests),
            "notice_ids": sorted(names)}


def _conflicts(notices: list[Json], jobs: list[Json]) -> list[Json]:
    """List each key with different evidence, and each optional notice without a known root."""
    rows = [_conflict("root_missing", _key(notice), [notice["evidence_digest"]],
                      [notice["notice_id"]])
            for notice in notices if notice["root_assignment"] is None
            and _is_discretionary(notice)]
    digests: defaultdict[Key, set[str]] = defaultdict(set)
    names: defaultdict[Key, list[str]] = defaultdict(list)
    for record in (*notices, *jobs):
        if record["root_assignment"] is not None:
            digests[_key(record)].add(record["evidence_digest"])
    for notice in notices:
        names[_key(notice)].append(notice["notice_id"])
    rows += [_conflict("reconciliation_required", key, found, names[key])
             for key, found in digests.items() if len(found) > 1]
    return sorted(rows, key=lambda row: (_order(_key(row)), row["notice_ids"]))


def _provisional_jobs(notices: list[Json], blocked: set[Key]) -> list[Json]:
    """Join equal optional work to one job for each key that is not blocked."""
    groups: defaultdict[Key, list[Json]] = defaultdict(list)
    for notice in notices:
        if _is_discretionary(notice) and _key(notice) not in blocked:
            groups[_key(notice)].append(notice)
    return [_route("provisional_job", groups[key]) for key in sorted(groups, key=_order)]


def _joined(work: list[Json], funded: set[Key]) -> list[Json]:
    return [{**{name: job[name] for name in (*_KEY, "evidence_digest", "count")},
             "into": "existing" if _key(job) in funded else "new"}
            for job in work if _key(job) in funded or job["count"] > 1]


def route_notices(notices: Any, jobs: Any) -> Json:
    """Return escalations first, then every required duty, then one job for each open key.

    `jobs` lists the provisional jobs that exist already. Such a job is not funded again. A key
    with different evidence, or without a known root, gets no job until it is reconciled.
    A notice whose critical answer is unknown is no escalation and stays optional work.
    """
    for notice in delivery._records(notices):
        validate_notice(notice)
    for job in delivery._records(jobs):
        _check_job(job)
    distinct = _distinct(notices)
    conflicts = _conflicts(distinct, jobs)
    funded = {_key(job) for job in jobs}
    # An exact repeat is one notice, but it still counts as a joined delivery.
    work = _provisional_jobs(notices, {_key(row) for row in conflicts})
    escalations = [_route("escalation", [item]) for item in distinct if item["critical"] == "yes"]
    routes = [*escalations, *_duties(distinct),
              *(job for job in work if _key(job) not in funded)]
    return copy.deepcopy({"routes": routes, "references": _references(distinct),
                          "coalesced": _joined(work, funded), "conflicts": conflicts})
