"""Join a frozen plan and all its records into one report about absolute savings.

The view is pure. It opens no file and uses no clock or network. The parts own every rule:
the plan, the ledger, the statistics, the planning, the verdict and the obligations. This
module checks the request, joins the records to the register of the plan, passes the joined
values to the parts and reports their results. `golden_report` offers both functions and
loads this module only when one of them is called.

The whole request is checked before `verify` is asked and before any result is computed. A
malformed or contradictory request raises `ValueError` and gives no report. `verify(record)`
receives a copy, only the answer `True` counts, and its exceptions are not caught.

How records count:

- The register is built from the plan. An assignment without a record is missing evidence,
  and a record about any other assignment is extra evidence. Both withhold support.
- A procedural acceptance counts only when it names the `record_digest` of a finished
  coverage record of the same task. That record was checked after the work, is complete, is
  not later than the cutoff and covers the delivered revision. An acceptance without such a
  record counts as unknown, not as rejected.
- An executed repeat has a request in `repeats`. Its rows come from the plan, and its costs
  stay in the block of the original assignments.
- Recomputed values count only for the same `input_digest`. An analyst takes it from a first
  report without a recomputation.

Limits:

- `work_limit` is a `ValueError` for more than `MAX_ARMS` arms, more than `MAX_CELLS` cells
  or more draws than an archive holds. The planning part has further limits with the same
  code. There is no smaller result for a request that is too large.
- A finished report shows that its parts fit each other. It proves neither the origin of a
  value nor the resampling. Only a new call with the same request proves them.
- A replication whose verification is lost is excluded, so the register must keep every
  failed trial. A later revision must not replace a finished replication report by null or
  drop an adverse reason, also when the adverse value became unknown. One request cannot
  show this, so the caller has to refuse such a revision. `export_blockers` names every
  trial that closes the export.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Callable, Iterable
import copy
from datetime import datetime, timedelta
from fractions import Fraction
from math import ceil
from pathlib import Path
import sys
from typing import Any, cast

if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import economics_decision as decision
import economics_ledger as ledger
import economics_planning as planning
import economics_protocol as protocol
import economics_statistics as statistics
from golden_cases import canonical_json, loads_json
from golden_manifest import (
    Check, Schema, _Array, _Nullable, _as_object, _boolean, _choice, _integer, _nonempty, _validate,
    _version,
)
import obligation_coverage as coverage
import retro_delivery as delivery
import usage_telemetry_contract as contract

Json = dict[str, Any]
Verifier = Callable[[Json], Any]

# More arms or a wider table would take long before the limits of the parts apply.
MAX_ARMS, MAX_CELLS = 6, 100
MAX_DEPTH = 40
EXPOSURES = protocol.EXPOSURE_GROUPS
_REQUEST_FIELDS = {
    "schema_version", "kind", "plan", "register_digest", "calibration", "ledger_input", "exposure",
    "outcomes", "coverage", "history", "replications", "channel", "audit", "realized",
    "recomputation", "repeats"}
_REPLICATION_FIELDS = {
    "schema_version", "kind", "replication_id", "project_id", "candidate_digest", "managed",
    "authority_digest", "registered_at", "plan", "report"}
_RECOMPUTED = ("savings", "lower", "upper", "noise", "h", "net")
_VERDICT_FIELDS = (
    "outcome", "reasons", "failed_arms", "adoption_scope", "component", "portability",
    "export_allowed", "export_blockers", "broad_claim")
_OWN_FIELDS = ("series_id", "project_id", "revision", "stage")
_LISTED_FIELDS = ("assignment_id", "result_id", "arm_id")
_PLACE_FIELDS = ("arm_id", "cell_id", "block_id")
# The ledger gives this reason for a missing price although the costs are known.
_NO_RESULTS = "no_accepted_results"
_PLANNING_GATES = ("threshold", "sizing", "sensitivity", "precision")


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def _known(value: Any) -> Json:
    return {"value": value, "reason": None}


def _withheld(reason: str) -> Json:
    return {"value": None, "reason": reason}


def _gate(reasons: Iterable[str]) -> Json:
    found = sorted(set(reasons))
    return {"passed": not found, "reasons": found}


def _applying(checks: dict[str, bool]) -> list[str]:
    return sorted(name for name, applies in checks.items() if applies)


# Rules that the view and the check of a finished report share

def _cost_reasons(row: Json) -> list[str]:
    """Return why a total is unknown. A missing result is no reason, only for the price."""
    return [reason for reason in row["reasons"] if reason != _NO_RESULTS]


def _in_basis(rows: list[Json], basis: tuple[str, str]) -> Json:
    """Return the only row of a basis. It has either a total or the reasons against it."""
    found = [row for row in rows if (row["basis"], row["unit"]) == basis]
    _require(len(found) == 1, "one total of the basis is required")
    _require((found[0]["total"] is None) is bool(_cost_reasons(found[0])),
             "a total contradicts its reasons")
    return found[0]


def _total(rows: list[Json], basis: tuple[str, str]) -> Json:
    """Return the total in one basis, or the first reason that withholds it."""
    row = _in_basis(rows, basis)
    return _withheld(_cost_reasons(row)[0]) if row["total"] is None else _known(row["total"])


def _bound(estimate: Json, name: str) -> Json:
    interval = estimate["interval"]
    return _withheld(interval["reason"]) if interval["value"] is None else _known(
        interval["value"][name])


def _interval_gate(estimate: Json) -> Json:
    reason = estimate["interval"]["reason"]
    return _gate([] if reason is None else [reason])


def _cost_gate(finished: Json) -> Json:
    """Require known costs of every arm and of the pilot in the basis of the contrast.

    A full price has every reason that withholds the regular price or the investment. An arm
    without accepted results has known costs. Its lack is a reason of the verdict.
    """
    basis = finished["basis"], finished["unit"]
    parts = [*(arm["full_prices"] for arm in finished["arms"]),
             finished["investment"]["pilot_spend"]]
    return _gate(reason for part in parts for reason in _cost_reasons(_in_basis(part, basis)))


def _pairs_gate(pairs: list[Json]) -> Json:
    """Require an equal comparison of every pair with two accepted results, and one at least."""
    states = {pair["state"] for pair in pairs}
    return _gate(_applying({
        "obligations_unknown": "unknown" in states, "obligations_denied": "denied" in states,
        "comparison_missing": "missing" in states or states <= {"not_compared"}}))


def _losing_cells(sensitivity: Json, comparison: Json) -> list[str]:
    """List every cell that loses savings in any case or has a worse safeguard."""
    return sorted({*sensitivity["losing_cells"], *comparison["losing_cells"]})


# Check of the request

def _check_json(value: Any, depth: int = 0) -> None:
    """Refuse what no JSON file of these records holds, before anything reads or copies it."""
    _require(depth <= MAX_DEPTH, "a value is nested too deeply")
    if isinstance(value, dict):
        _require(all(isinstance(key, str) for key in value), "invalid key")
        for item in value.values():
            _check_json(item, depth + 1)
    elif isinstance(value, list):
        for item in value:
            _check_json(item, depth + 1)
    else:
        _require(value is None or type(value) in (str, int, bool), "invalid value")


def _check_kind(record: Any, fields: set[str], kind: str) -> None:
    contract._fields(record, fields)
    contract._version(record["schema_version"])
    _require(record["kind"] == kind, "invalid kind")


def _check_rows(rows: Any, fields: set[str], name: str = "assignment_id") -> set[str]:
    """Check the fields and the ID of every row and return all IDs. None may repeat."""
    for row in delivery._records(rows):
        contract._fields(row, fields)
        contract._identifier(row[name])
    return delivery._unique((row[name] for row in rows), "repeated ID")


def _check_limits(plan: Json) -> None:
    """Bound the work of every estimate before the first one draws."""
    _require(len(plan["arms"]) <= MAX_ARMS and len(plan["cells"]) <= MAX_CELLS, "work_limit")
    planning._bound(plan["statistics"]["draws"] * len(plan["blocks"]), planning.ARCHIVE_LIMIT)


def _amounts(weights: Json) -> dict[str, Fraction]:
    return {cell: statistics._amount(weight) for cell, weight in weights.items()}


def _weights(plan: Json) -> dict[str, str]:
    return {cell["cell_id"]: cell["weight"] for cell in plan["cells"]}


def _check_calibration(table: Any, plan: Json) -> None:
    """Require the table that the plan binds. Without a digest the trial calibrates itself."""
    digest = plan["statistics"]["calibration_digest"]
    if digest is None:
        _require(table is None, "the plan binds no calibration table")
        return
    statistics.validate_table(table)
    unordered = (("arms",), ("required_arms",), ("blocks",), ("blocks", "rows"))
    _require(contract.content_id(table, set_paths=unordered) == digest,
             "the plan binds another calibration table")
    _require(len(table["required_arms"]) == 2, "a calibration compares two arms")
    _require(_amounts(table["weights"]) == _amounts(_weights(plan)),
             "trial and calibration need the same weights")


def _check_ledger_input(value: Any, plan: Json) -> None:
    # The finished report would show the same contradictions, but only after the verifier ran.
    contrast = plan["contrast"]
    ledger._check_input(value)
    _require(value["series_id"] == plan["series_id"], "the ledger belongs to another series")
    _require((value["basis"], value["unit"]) == (contrast["basis"], contrast["unit"]),
             "the ledger has another basis than the contrast")


def _check_outcomes(given: Any, plan: Json) -> None:
    contract._fields(given, {"rows", "deliveries", "events", "critical_failures"})
    decision._read_rows(given["rows"], decision._read_weights(_weights(plan)))
    _check_rows(given["deliveries"], {"assignment_id", "delivered_revision"})
    for row in given["deliveries"]:
        decision._known(row["delivered_revision"], coverage._text)
    names = {item["safeguard_id"] for item in plan["safeguards"]}
    for row in delivery._records(given["events"]):
        contract._fields(row, {"safeguard_id", "assignment_id", "events"})
        contract._choice(row["safeguard_id"], frozenset(names))
        contract._identifier(row["assignment_id"])
        decision._known(row["events"], contract.validate_counter)
    delivery._unique(((row["safeguard_id"], row["assignment_id"]) for row in given["events"]),
                     "repeated event")
    _check_rows(given["critical_failures"], {"event_id", "assignment_id"}, "event_id")
    for row in given["critical_failures"]:
        contract._identifier(row["assignment_id"])


def _check_coverage(given: Any) -> None:
    contract._fields(given, {"records", "comparisons"})
    _check_rows(given["records"], {"assignment_id", "record"})
    for row in given["records"]:
        coverage.validate_coverage(row["record"])
    for row in delivery._records(given["comparisons"]):
        contract._fields(row, {"control_id", "candidate_id", "comparison"})
        contract._identifier(row["control_id"])
        contract._identifier(row["candidate_id"])
        coverage._validate_comparison(row["comparison"])
    delivery._unique(((row["control_id"], row["candidate_id"]) for row in given["comparisons"]),
                     "repeated comparison")


def _check_repeats(requests: Any, plan: Json) -> None:
    for item in delivery._records(requests):
        protocol._check_request(plan, item)
    delivery._unique(map(contract.canonical_bytes, requests), "repeated request")


def _check_replication(item: Json) -> None:
    """Check one registered trial and refuse one that contradicts its own plan or report."""
    _check_kind(item, _REPLICATION_FIELDS, "economics_replication")
    contract._identifier(item["project_id"])
    contract._hash(item["candidate_digest"])
    contract._hash(item["authority_digest"])
    contract._timestamp(item["registered_at"])
    _require(type(item["managed"]) is bool, "invalid flag")
    named = _named(item)
    plan = decision._known(item["plan"], protocol.validate_plan)
    report = decision._known(item["report"], validate_report)
    _require(plan is None or named.items() <= _subject(plan).items(),
             "a replication contradicts its plan")
    if report is None:
        contract._choice(item["report"]["reason"], frozenset(decision._UNFINISHED))
        return
    _require(named.items() <= report["facts"]["subject"].items(),
             "a replication contradicts its report")
    _require(plan is None or report["plan_digest"] == protocol.plan_digest(plan),
             "a replication reports another plan")
    _require(contract._instant(item["registered_at"]) <= contract._instant(report["cutoff"]),
             "a replication was registered after its result")


def _read(observation: Json) -> Fraction | None:
    """Return the exact amount of an observation. The reason of an unknown one is no value."""
    return (planning._signed(observation["value"])
            if delivery._is_known_observation(observation) else None)


def _check_recomputation(given: Any) -> None:
    if not delivery._is_known_observation(given):
        return
    record = given["value"]
    _check_kind(record, {"schema_version", "kind", "input_digest", "analyst", "prices",
                         *_RECOMPUTED}, "economics_recomputation")
    contract._hash(record["input_digest"])
    contract._identifier(record["analyst"])
    _require(isinstance(record["prices"], dict), "invalid prices")
    for arm, price in record["prices"].items():
        contract._identifier(arm)
        _read(price)
    for name in _RECOMPUTED:
        _read(record[name])


def _check_request(request: Any, verify: Any) -> None:
    _check_json(request)
    _check_kind(request, _REQUEST_FIELDS, "economics_request")
    _require(callable(verify), "a verifier is required")
    plan = protocol.validate_plan(request["plan"])
    _check_limits(plan)
    contract._hash(request["register_digest"])
    _require(request["register_digest"] == contract.content_id(protocol.build_register(plan)),
             "the register is not that of the plan")
    _check_calibration(request["calibration"], plan)
    _check_ledger_input(request["ledger_input"], plan)
    _check_outcomes(request["outcomes"], plan)
    listed = _check_rows(request["exposure"],
                         {"assignment_id", "cache", "reading_mode", "position"})
    protocol._checked_exposure(request["exposure"], listed)
    _check_coverage(request["coverage"])
    _check_repeats(request["repeats"], plan)
    protocol._checked_history(plan, request["history"])
    _check_rows(request["replications"], _REPLICATION_FIELDS, "replication_id")
    for item in request["replications"]:
        _check_replication(item)
    decision.check_channel(request["channel"], request["ledger_input"]["cutoff"], False)
    decision.feedback_value(request["audit"])
    planning.realized_net(request["realized"], basis=plan["contrast"]["basis"],
                          unit=plan["contrast"]["unit"])
    _check_recomputation(request["recomputation"])


# Assignments of the plan

def _cell_digest(cell: Json) -> str:
    """Name a cell by its joint key, because two plans can use one ID for different work."""
    return cast(str, contract.content_id({name: cell[name] for name in protocol._CELL_KEY}))


def _subject(plan: Json) -> Json:
    candidate = next(arm for arm in plan["arms"]
                     if arm["arm_id"] == plan["contrast"]["candidate"])
    return {"project_id": plan["project_id"], "authority_digest": plan["authority"]["digest"],
            "candidate_digest": candidate["release_digest"],
            "cells": sorted(map(_cell_digest, plan["cells"]))}


def _named(item: Json) -> Json:
    return {name: item[name] for name in ("project_id", "authority_digest", "candidate_digest")}


class _Trial:
    """One frozen plan with every registered and every repeated assignment."""

    def __init__(self, plan: Json, requests: list[Json], verify: Verifier) -> None:
        contrast, frozen = plan["contrast"], plan["statistics"]
        self.plan = plan
        self.register: Json = protocol.build_register(plan)
        self.control, self.candidate = contrast["control"], contrast["candidate"]
        self.compared = {"control": self.control, "candidate": self.candidate}
        self.roles = {arm["arm_id"]: arm["role"]
                      for arm in sorted(plan["arms"], key=lambda arm: arm["arm_id"])}
        self.weights = _weights(plan)
        self.basis = contrast["basis"], contrast["unit"]
        self.resampling = {"seed": frozen["seed"], "draws": frozen["draws"]}
        self.repeats: list[Json] = []
        self.refused: list[Json] = []
        self._add_repeats(requests, verify)
        self.rows = {row["assignment_id"]: row for row in (*self.register["rows"], *self.repeats)}

    def _add_repeats(self, requests: list[Json], verify: Verifier) -> None:
        """Derive the rows of every permitted repeat in the order of the requests in time."""
        for item in sorted(requests, key=lambda item: (contract._instant(item["requested_at"]),
                                                       contract.canonical_bytes(item))):
            result = protocol.plan_repeat(self.plan, item, verify, self.repeats)
            self.repeats += result["rows"]
            if not result["gate"]["passed"]:
                self.refused.append(_exclusion("repeat", item["block_id"],
                                               result["gate"]["reasons"]))

    def role_rows(self) -> list[Json]:
        return [{"arm_id": arm, "role": role} for arm, role in self.roles.items()]


def _exclusion(kind: str, identifier: str, reasons: list[str]) -> Json:
    return {"kind": kind, "id": identifier, "reasons": sorted(reasons)}


# Records of the assignments

class _Evidence:
    """All records of a trial, joined to its assignments. Extra and missing IDs are kept."""

    def __init__(self, trial: _Trial, request: Json, verify: Verifier) -> None:
        self.trial, self.verify = trial, verify
        self.cutoff = request["ledger_input"]["cutoff"]
        self.missing: set[str] = set()
        self.extra: set[str] = set()
        self.exclusions = list(trial.refused)
        self.exposure = list(self._join(request["exposure"]).values())
        given = request["outcomes"]
        self.outcomes = self._outcomes(given["rows"])
        self.delivered = {name: row["delivered_revision"]["value"]
                          for name, row in self._join(given["deliveries"]).items()}
        self.events = self._events(given["events"])
        self.failures = self._failures(given["critical_failures"])
        self.records = {name: row["record"]
                        for name, row in self._join(request["coverage"]["records"]).items()}
        self.proofs = self._proofs()
        self.ledger = self._ledger(request["ledger_input"])
        self.entries = {row["assignment_id"]: row for row in self.ledger["rows"]}
        self.pairs = self._pairs(request["coverage"]["comparisons"])
        self.exclusions += [_exclusion("assignment", name, ["not_registered"])
                            for name in sorted(self.extra)]

    def _join(self, rows: list[Json], fields: Iterable[str] = (), *,
              required: bool = False) -> dict[str, Json]:
        """Return the rows of the trial by ID. They must agree with the register in `fields`."""
        found = {row["assignment_id"]: row for row in rows}
        assigned = self.trial.rows
        self.extra |= found.keys() - assigned.keys()
        if required:
            self.missing |= assigned.keys() - found.keys()
        joined = {name: found[name] for name in assigned if name in found}
        _require(all(row[field] == assigned[name][field]
                     for name, row in joined.items() for field in fields),
                 "a record contradicts the register")
        return joined

    def _outcomes(self, rows: list[Json]) -> list[Json]:
        """Return one outcome for every assignment. A missing one is unknown in every value."""
        found = self._join(rows, _PLACE_FIELDS, required=True)
        measured = (*decision._FLAGS, *decision._COUNTS, "follow_up_end")
        absent = {name: _withheld("outcome_missing") for name in measured}
        return [found.get(name) or {"assignment_id": name, **absent,
                                    **{field: row[field] for field in _PLACE_FIELDS}}
                for name, row in self.trial.rows.items()]

    def _events(self, events: list[Json]) -> list[Json]:
        """Return the harms of every safeguard and assignment. A missing count is unknown."""
        found = {(row["safeguard_id"], row["assignment_id"]): row["events"] for row in events}
        self.extra |= {assignment for _, assignment in found} - self.trial.rows.keys()
        names = sorted(item["safeguard_id"] for item in self.trial.plan["safeguards"])
        return [{"safeguard_id": name, "block_id": row["block_id"], "arm_id": row["arm_id"],
                 "events": found.get((name, assignment), _withheld("event_missing"))}
                for name in names for assignment, row in self.trial.rows.items()]

    def _failures(self, failures: list[Json]) -> list[Json]:
        rows = self.trial.rows
        self.extra |= {row["assignment_id"] for row in failures} - rows.keys()
        arms = {row["event_id"]: rows[row["assignment_id"]]["arm_id"]
                for row in failures if row["assignment_id"] in rows}
        return [{"arm_id": arms[event], "role": self.trial.roles[arms[event]], "event_id": event}
                for event in sorted(arms)]

    # Acceptance and costs

    def _proofs(self) -> dict[str, str]:
        """Return the digest of the coverage record that proves each covered result."""
        proofs = {}
        for name, record in self.records.items():
            row = self.trial.rows[name]
            _require(all(record[field] == row[field] for field in ("project_id", "task_id")),
                     "a coverage record describes another task")
            reasons = self._coverage_reasons(record, self.delivered.get(name))
            if reasons:
                self.exclusions.append(_exclusion("coverage", name, reasons))
            else:
                proofs[row["result_id"]] = record["record_digest"]
        return proofs

    def _coverage_reasons(self, record: Json, delivered: str | None) -> list[str]:
        covered = record["delivered_revision"]["value"]
        is_unknown = delivered is None or covered is None
        return _applying({
            "check_not_after": record["check"] != "after",
            "coverage_incomplete": record["decision"] != "complete",
            "coverage_after_cutoff":
                contract._instant(record["cutoff"]) > contract._instant(self.cutoff),
            "revision_unknown": is_unknown,
            "revision_differs": not is_unknown and delivered != covered})

    def _is_evidence(self, record: Json) -> Any:
        """Verify a ledger record. A procedural acceptance must also name its proof."""
        is_procedural = "result_id" in record and (
            (record["kind"], record["state"]) == ("procedural", "accepted"))
        if is_procedural and self.proofs.get(record["result_id"]) != record["evidence_digest"]:
            return False
        return self.verify(record)

    def _ledger(self, given: Json) -> Json:
        """Build the ledger over the register and never over the list of the caller."""
        self._join(given["assignments"], _LISTED_FIELDS, required=True)
        listed = [{field: row[field] for field in _LISTED_FIELDS}
                  for row in self.trial.rows.values()]
        finished: Json = ledger.build_ledger({**given, "assignments": listed}, self._is_evidence)
        # Observation times are no part of a result, so claims that differ only in them are one.
        for conflict in finished["conflicts"]:
            claims = ({name: value for name, value in claim.items() if name != "observed_at"}
                      for claim in conflict["claims"])
            distinct = {canonical_json(claim): claim for claim in claims}
            conflict["claims"] = [distinct[key] for key in sorted(distinct)]
        return finished

    # Obligations

    def _matched(self) -> list[tuple[str, str]]:
        """Return the assignments of both compared arms with the same task and input."""
        groups: dict[tuple[Any, ...], dict[str, str]] = defaultdict(dict)
        for name, row in self.trial.rows.items():
            key = row["task_id"], row["input_digest"], row["repetition"]
            groups[key][row["arm_id"]] = name
        names = self.trial.control, self.trial.candidate
        return sorted((group[names[0]], group[names[1]]) for group in groups.values()
                      if group.keys() >= set(names))

    def _pairs(self, comparisons: list[Json]) -> list[Json]:
        """Compare every matched pair. Only a pair with two accepted results is judged."""
        matched, results = self._matched(), {}
        for row in comparisons:
            pair = row["control_id"], row["candidate_id"]
            strangers = set(pair) - self.trial.rows.keys()
            self.extra |= strangers
            if not strangers:
                _require(pair in matched, "a comparison names no matched pair")
                results[pair] = self._compared(pair, row["comparison"])
        absent = {"equivalence": "missing", "reasons": []}
        pairs = []
        for pair in matched:
            result = results.get(pair, absent)
            if not all(self.entries[name]["accepted"] for name in pair):
                result = {"equivalence": "not_compared", "reasons": []}
            pairs.append({"control_id": pair[0], "candidate_id": pair[1],
                          "state": result["equivalence"], "reasons": result["reasons"]})
        return pairs

    def _compared(self, pair: tuple[str, str], comparison: Json) -> Json:
        for name, arm in zip(pair, ("control", "candidate")):
            used, record = comparison["arms"][arm], self.records.get(name)
            _require(record is not None and record["record_digest"] == used["record_digest"],
                     "a comparison uses another coverage record")
        return coverage.compare_arms(comparison)

    # Completeness and harm

    def flags(self, follow_up: Json) -> list[str]:
        """Name every incomplete part of the evidence beside missing and extra IDs."""
        return _applying({
            "ledger_incomplete": not self.ledger["complete"],
            "outcome_differs": any(
                row["accepted"]["value"] not in (
                    None, self.entries[row["assignment_id"]]["accepted"])
                for row in self.outcomes),
            "follow_up_incomplete": not self._is_followed(follow_up["value"])})

    def _is_followed(self, end: str | None) -> bool:
        """Tell whether the common follow-up can have its frozen length before the cutoff."""
        if end is None:
            return False
        plan = self.trial.plan
        length = max(plan["follow_up"]["duration_ms"],
                     *(item["follow_up_ms"] for item in plan["safeguards"]))
        begin, last = map(datetime.fromisoformat, (plan["frozen_at"], end))
        return (contract._instant(end) <= contract._instant(self.cutoff)
                and (last - begin) // timedelta(milliseconds=1) >= length)

    def _harmed(self, safeguard: str, arm: str, *, unknown: bool) -> Fraction:
        """Return the share of harmed blocks. `unknown` says how an unknown count is read."""
        blocks: dict[str, bool] = defaultdict(bool)
        for row in self.events:
            if (row["safeguard_id"], row["arm_id"]) == (safeguard, arm):
                count = row["events"]["value"]
                blocks[row["block_id"]] |= unknown if count is None else count > 0
        return Fraction(sum(blocks.values()), len(blocks))

    def hard_losses(self) -> list[Json]:
        """Name every arm with a confirmed loss under a hard safeguard.

        An absolute claim permits no harm. A comparative one permits the share that the
        control may have at most, so it can never blame the control.
        """
        losses = []
        for item in self.trial.plan["safeguards"]:
            name, is_compared = item["safeguard_id"], item["claim"] == "comparative"
            limit = (self._harmed(name, self.trial.control, unknown=True) if is_compared
                     else Fraction(0))
            losses += [{**arm, "safeguard_id": name} for arm in self.trial.role_rows()
                       if item["hard"] and self._harmed(name, arm["arm_id"], unknown=False) > limit]
        return sorted(losses, key=canonical_json)


# Table, statistics and planning

class _Results:
    """The amounts of a trial as the statistics and the planning part return them."""

    def __init__(self, trial: _Trial, evidence: _Evidence, calibration: Json | None) -> None:
        self.trial, self.evidence = trial, evidence
        self.totals = {arm["arm_id"]: _total(arm["prices"], trial.basis)
                       for arm in evidence.ledger["arms"]}
        self.investment = _total(evidence.ledger["investment"]["costs"], trial.basis)
        self.blocks = self._blocks()
        # The reason that withholds the table, or None
        self.unknown = min((total["reason"] for total in self.totals.values()
                            if total["value"] is None), default=None)
        self.table = self._table() if self.unknown is None else None
        self.estimate = self._estimate()
        self.ordinary = self.table if calibration is None else calibration
        self.planning = self._planning()

    def sums(self, arm: str, names: list[str]) -> Json:
        """Add the results and the costs of some assignments of one arm."""
        entries = [self.evidence.entries[name] for name in names]
        costs = [_total(entry["costs"], self.trial.basis) for entry in entries]
        reasons = [cost["reason"] for cost in costs if cost["value"] is None]
        if not reasons and self._has_hidden_cost(arm):
            reasons = [self.totals[arm]["reason"]]
        total = sum((statistics._amount(cost["value"]) for cost in costs
                     if cost["value"] is not None), Fraction())
        return {"assigned": len(names), "accepted": sum(entry["accepted"] for entry in entries),
                "cost": _withheld(min(reasons)) if reasons
                else _known(statistics.amount_text(total))}

    def _has_hidden_cost(self, arm: str) -> bool:
        """Tell whether an expense without shares withholds an arm although its rows are known."""
        return self.totals[arm]["value"] is None and all(
            _total(row["costs"], self.trial.basis)["value"] is not None
            for row in self.evidence.ledger["rows"] if row["arm_id"] == arm)

    def _blocks(self) -> list[Json]:
        """Sum assignments, acceptances and costs of every block, arm and cell."""
        groups: dict[str, dict[tuple[str, str], list[str]]] = defaultdict(
            lambda: defaultdict(list))
        strata = {}
        for name, row in self.trial.rows.items():
            groups[row["block_id"]][row["arm_id"], row["cell_id"]].append(name)
            strata[row["block_id"]] = row["stratum_id"]
        return [{"block_id": block, "stratum_id": strata[block], "rows": [
            {"arm_id": arm, "cell_id": cell, **self.sums(arm, names)}
            for (arm, cell), names in sorted(groups[block].items())]} for block in sorted(groups)]

    def _table(self) -> Json:
        required = list(self.trial.roles)
        blocks = [{**block, "rows": [{**row, "cost": row["cost"]["value"]}
                                     for row in block["rows"]]} for block in self.blocks]
        return {"schema_version": 1, "kind": "economics_table", "arms": required,
                "required_arms": required, "weights": self.trial.weights,
                "minimum_blocks": self.trial.plan["minimum_blocks"], "blocks": blocks}

    def _estimate(self) -> Json:
        roles = self.trial.roles
        shadow = next((arm for arm, role in roles.items() if role == "shadow"), None)
        if self.table is not None:
            return cast(Json, statistics.estimate_savings(
                self.table, **self.trial.compared, **self.trial.resampling, shadow=shadow))
        unknown = _withheld(cast(str, self.unknown))
        prices = dict.fromkeys(roles, unknown)
        return {"schema_version": 1, "kind": "savings_estimate", "prices": prices,
                "savings": unknown, "interval": unknown, "undefined_draws": None,
                "independent_blocks": len(self.blocks), "undersized_strata": [],
                "diagnostics": {"shadow_overhead": unknown, "difference_to_shadow": unknown},
                "cells": {cell: {"prices": prices, "savings": unknown}
                          for cell in self.trial.weights},
                "leave_one_out": {"block_id": None, "savings": unknown}, "archive": None}

    def _planning(self) -> Json:
        plan, estimate = self.trial.plan, self.estimate
        booked = {"investment": self.investment, "reserve": plan["economics"]["risk_reserve"],
                  "forecast": plan["economics"]["acceptance_forecast"]}
        pair: Json = {}
        calibration, noise = None, _withheld(cast(str, self.unknown))
        if self.ordinary is not None:
            pair = dict(zip(("first", "second"), sorted(self.ordinary["required_arms"])))
            calibration = planning.calibrate(self.ordinary, **pair, **self.trial.resampling)
            noise = calibration["noise"]
        threshold = planning.threshold(noise=noise, savings=estimate["savings"],
                                       lower=_bound(estimate, "lower"), **booked)
        return {"calibration": calibration, "threshold": threshold,
                "sensitivity": self._sensitivity(pair, booked),
                "sizing": self._sizing(pair, threshold["h"]),
                "precision": planning.check_precision(
                    plan["safeguards"], self.evidence.events, **self.trial.compared)}

    def _sensitivity(self, pair: Json, booked: Json) -> Json:
        if self.table is not None and self.ordinary is not None:
            return cast(Json, planning.stress(
                self.table, self.ordinary, self.trial.plan["economics"]["adverse"], **pair,
                **self.trial.compared, **self.trial.resampling, **booked))
        return {"base": None, "cases": [], "missing": list(planning.ADVERSE_KINDS),
                "investment": self.investment, "losing_cells": sorted(self.trial.weights),
                "sign_reversed": False, "broad_claim": "withheld",
                "gate": _gate(["sensitivity_missing"]), "archives": {}}

    def _sizing(self, pair: Json, h: Json) -> Json:
        """Size the trial with its actual threshold and compare the result with its blocks."""
        if self.ordinary is None:
            return {"simulated": None, "selection": None,
                    "gate": _gate([cast(str, self.unknown)])}
        plan = self.trial.plan
        frozen, effect = plan["statistics"], plan["contrast"]["effect"]
        budget = min(plan["limits"]["budget"], plan["authority"]["budget"], key=statistics._amount)
        simulated = planning.simulate_sizes(self.ordinary, frozen, **pair, effect=effect, h=h,
                                            budget=budget)
        selection = planning.select_size(frozen, simulated, budget=budget,
                                         minimum_blocks=plan["minimum_blocks"],
                                         safeguards=plan["safeguards"])
        needed = next((size["allocation"] for size in frozen["sizes"]
                       if size["size_id"] == selection["selected"]["value"]), {})
        present = Counter(block["stratum_id"] for block in self.blocks)
        is_short = any(present[stratum] < count for stratum, count in needed.items())
        return {"simulated": simulated, "selection": selection,
                "gate": _gate([*selection["gate"]["reasons"],
                               *(["blocks_below_size"] if is_short else [])])}


# Input digest and recomputation

def _without_order(value: Any) -> Any:
    """Sort every list by its canonical bytes. The result serves only as input of a digest."""
    if isinstance(value, dict):
        return {key: _without_order(item) for key, item in value.items()}
    if isinstance(value, list):
        return sorted(map(_without_order, value), key=canonical_json)
    return value


def _without_times(value: Any, cutoff: Any) -> Any:
    """Keep of an observation time only what decides: whether it is after the cutoff."""
    if isinstance(value, dict):
        return {key: contract._instant(item) > cutoff if key == "observed_at"
                else _without_times(item, cutoff) for key, item in value.items()}
    if isinstance(value, list):
        return [_without_times(item, cutoff) for item in value]
    return value


def _input_digest(request: Json) -> str:
    """Name the input without its order, observation times and the recomputation.

    The recomputation names this digest, so it cannot be a part of it.
    """
    given, covered = request["ledger_input"], request["coverage"]
    whole = {name: value for name, value in request.items()
             if name not in ("recomputation", "coverage", "replications", "channel", "plan",
                             "calibration", "ledger_input")}
    records = [{**row, "record": row["record"]["record_digest"]} for row in covered["records"]]
    comparisons = [{**row, "comparison": {
        **row["comparison"], "arms": {arm: record["record_digest"] for arm, record
                                      in row["comparison"]["arms"].items()}}}
                   for row in covered["comparisons"]]
    replications = [{**item, "plan": _digested(item["plan"], protocol.plan_digest),
                     "report": _digested(item["report"], contract.content_id)}
                    for item in request["replications"]]
    # The register digest covers the plan, and the plan binds the calibration table.
    return cast(str, contract.content_id({
        **_without_order({**whole, "records": records, "comparisons": comparisons,
                          "replications": replications,
                          "ledger_input": _without_times(given, contract._instant(
                              given["cutoff"]))}),
        "channel": request["channel"]}))


def _digested(observation: Json, name: Callable[[Json], str]) -> Json:
    value = observation["value"]
    return observation if value is None else _known(name(value))


def _recomputation(given: Json, digest: str, results: _Results, verify: Verifier) -> Json:
    """Compare the results with those of an independent analyst for exactly this input."""
    record = given["value"]
    if record is None:
        return {"differences": [], "gate": _gate(["recomputation_absent"])}
    estimate, threshold = results.estimate, results.planning["threshold"]
    own = {"savings": estimate["savings"],
           **{name: _bound(estimate, name) for name in ("lower", "upper")},
           **{name: threshold[name] for name in ("noise", "h", "net")}}

    def read_all(prices: Json) -> dict[str, Fraction | None]:
        return {arm: _read(price) for arm, price in prices.items()}

    differences = _applying({
        **{name: _read(record[name]) != _read(own[name]) for name in _RECOMPUTED},
        "prices": read_all(record["prices"]) != read_all(estimate["prices"]),
        "input_digest": record["input_digest"] != digest})
    return {"differences": differences, "gate": _gate(_applying({
        "recomputation_conflict": bool(differences),
        "recomputation_absent": not verify(record)}))}


# Records beside the assignments

def _replication(item: Json, verify: Verifier) -> Json:
    """Return the plain facts of one registered trial, finished or not."""
    plan, report = item["plan"]["value"], item["report"]["value"]
    frozen = dict.fromkeys(("stage", "prior_uses", "cells")) if plan is None else {
        "stage": plan["stage"], "prior_uses": plan["holdout"]["prior_uses"],
        "cells": _subject(plan)["cells"]}
    shown = item["report"] if report is None else _known({
        "outcome": report["outcome"], "reasons": report["reasons"],
        "evidence_complete": report["facts"]["evidence"]["complete"],
        "failed_arms": report["failed_arms"]})
    return {"replication_id": item["replication_id"], "verified": verify(item), **_named(item),
            "managed": item["managed"], **frozen, "report": shown}


def _realized(entries: list[Json], trial: _Trial, verify: Verifier) -> Json:
    """Take the evidence from every entry that is not verified."""
    basis, unit = trial.basis
    return cast(Json, planning.realized_net(
        [entry if entry["evidence_digest"] is None or verify(entry)
         else {**entry, "evidence_digest": None} for entry in entries], basis=basis, unit=unit))


def _channel(channel: Json, cutoff: str, verify: Verifier) -> Json:
    statement = channel["value"]
    return cast(Json, decision.check_channel(channel, cutoff,
                                             statement is not None and verify(statement)))


# Report

def _group(trial: _Trial, results: _Results, names: Iterable[str]) -> Json:
    """Show the assignments of a population with the sums of every arm."""
    members = sorted(names)
    return {"assignment_ids": members, "arms": [
        {**arm, **results.sums(arm["arm_id"], [
            name for name in members if trial.rows[name]["arm_id"] == arm["arm_id"]])}
        for arm in trial.role_rows()]}


def _populations(trial: _Trial, results: _Results) -> Json:
    tasks: dict[str, set[str]] = defaultdict(set)
    for row in trial.rows.values():
        tasks[row["block_id"]].add(row["task_id"])
    repeats = [{name: row[name] for name in ("assignment_id", "repeat_of")}
               for row in trial.repeats]
    return {**trial.compared, "primary": _group(trial, results, trial.rows),
            "repeats": sorted(repeats, key=lambda row: row["assignment_id"]),
            "blocks": [{"block_id": block, "task_ids": sorted(tasks[block])}
                       for block in sorted(tasks)]}


def _denominators(trial: _Trial, evidence: _Evidence, results: _Results) -> Json:
    return {"assigned": len(trial.rows),
            "accepted": sum(row["accepted"] for row in evidence.entries.values()),
            "independent_blocks": len(results.blocks), "draws": trial.resampling["draws"],
            "blocks": results.blocks}


def _judgements(trial: _Trial, evidence: _Evidence, results: _Results, request: Json,
                verify: Verifier) -> Json:
    """Ask the parts for every judgement beside the amounts."""
    plan, digest = trial.plan, _input_digest(request)
    return {
        "controls": protocol.check_controls(plan), "order": protocol.check_order(plan),
        "reading_modes": protocol.check_reading_modes(plan),
        "exposure": protocol.classify_exposure(plan, evidence.exposure, trial.repeats),
        "admitted": protocol.admit_contrast(plan, request["history"], verify),
        "safeguards": decision.compare_safeguards(
            evidence.outcomes, trial.weights, **trial.compared,
            max_mean_delay_ms=plan["limits"]["max_mean_delay_ms"]),
        "input_digest": digest,
        "recomputation": _recomputation(request["recomputation"], digest, results, verify),
        "channel": _channel(request["channel"], evidence.cutoff, verify),
        "replications": [_replication(item, verify) for item in sorted(
            request["replications"], key=lambda item: item["replication_id"])]}


def _gates(evidence: _Evidence, results: _Results, judged: Json) -> Json:
    """Return all gates of the verdict. Every stage has all of them."""
    names = ("controls", "order", "reading_modes", "exposure", "safeguards", "recomputation")
    return {**{name: judged[name]["gate"] for name in names}, **judged["admitted"],
            **{name: results.planning[name]["gate"] for name in _PLANNING_GATES},
            "interval": _interval_gate(results.estimate),
            "cost_basis": _cost_gate(evidence.ledger),
            "obligations": _pairs_gate(evidence.pairs)}


def _facts(trial: _Trial, evidence: _Evidence, results: _Results, judged: Json) -> Json:
    """Return the input of the verdict."""
    accepted = {arm["arm_id"]: arm["accepted"] for arm in evidence.ledger["arms"]}
    sensitivity, comparison = results.planning["sensitivity"], judged["safeguards"]
    return {
        "stage": trial.plan["stage"],
        "evidence": {"complete": not evidence.flags(comparison["follow_up_end"]),
                     "missing_ids": sorted(evidence.missing),
                     "extra_ids": sorted(evidence.extra)},
        "accepted": [{**arm, "count": accepted[arm["arm_id"]]} for arm in trial.role_rows()],
        "gates": _gates(evidence, results, judged), "hard_losses": evidence.hard_losses(),
        "critical_failures": evidence.failures,
        "losing_cells": _losing_cells(sensitivity, comparison),
        "sign_reversed": sensitivity["sign_reversed"], "subject": _subject(trial.plan),
        "replications": judged["replications"],
        "channel_qualified": judged["channel"]["channel_qualified"]}


def _diagnostics(evidence: _Evidence, judged: Json) -> Json:
    names = ("controls", "order", "reading_modes", "recomputation")
    return {**{name: judged[name] for name in names}, "exposure": judged["exposure"]["rows"],
            "evidence_flags": evidence.flags(judged["safeguards"]["follow_up_end"])}


def build_report(request: Any, verify: Any) -> Json:
    """Join the frozen plan and all records of one series into one `economics_report`."""
    _check_request(request, verify)

    def is_verified(record: Json) -> bool:
        # A copy, so that the verifier cannot change what is judged
        return verify(copy.deepcopy(record)) is True

    trial = _Trial(request["plan"], request["repeats"], is_verified)
    evidence = _Evidence(trial, request, is_verified)
    results = _Results(trial, evidence, request["calibration"])
    judged = _judgements(trial, evidence, results, request, is_verified)
    facts = _facts(trial, evidence, results, judged)
    obligations = {"gate": facts["gates"]["obligations"], "pairs": evidence.pairs}
    report = {
        "schema_version": 1, "kind": "economics_report",
        **{name: trial.plan[name] for name in _OWN_FIELDS},
        "plan_digest": trial.register["plan_digest"],
        "register_digest": request["register_digest"], "input_digest": judged["input_digest"],
        "cutoff": evidence.cutoff, "basis": trial.basis[0], "unit": trial.basis[1],
        "populations": _populations(trial, results),
        "exposure_groups": {name: _group(trial, results, judged["exposure"]["groups"][name])
                            for name in EXPOSURES},
        "ledger": evidence.ledger, "estimate": results.estimate, "planning": results.planning,
        "safeguards": {
            "outcomes": decision.measure_outcomes(evidence.outcomes, trial.weights),
            "comparison": judged["safeguards"], "obligations": obligations},
        "diagnostics": _diagnostics(evidence, judged),
        "feedback": decision.feedback_value(request["audit"]),
        "realized": _realized(request["realized"], trial, is_verified),
        "channel": {name: value for name, value in judged["channel"].items()
                    if name != "channel_qualified"},
        "facts": facts, **decision.decide(facts),
        "denominators": _denominators(trial, evidence, results),
        "exclusions": evidence.exclusions}
    # The way through JSON shares no part with the input and uses no part twice.
    return cast(Json, loads_json(canonical_json(report).decode("utf-8")))


# Shape of a finished report

def _rule(check: Callable[[Any], object]) -> Check:
    """Turn a check of a part into a rule of a schema."""
    def rule(value: Any, path: str) -> None:
        check(value)
    return rule


def _check_amount(value: Any) -> None:
    _require(statistics.amount_text(planning._signed(value)) == value,
             "an amount is not canonical")


def _check_codes(value: Any) -> None:
    decision._identifiers(value)
    _require(value == sorted(value), "reasons are not sorted")


def _check_gate(value: Any) -> None:
    contract._fields(value, {"passed", "reasons"})
    decision._identifiers(value["reasons"])
    _require(value["passed"] is (not value["reasons"]), "a gate contradicts its reasons")


def _check_claim(value: Any) -> None:
    """Check one side of a conflict. The report shows it without its observation time."""
    _require(isinstance(value, dict) and "observed_at" not in value, "invalid claim")
    check = ledger._check_expense if "expense_id" in value else ledger._check_measure
    check({**value, "observed_at": "2000-01-01T00:00:00Z"})


def _check_case_value(value: Any) -> None:
    """Check the changed value of an adverse case: a volume, an amount or a mix of cells."""
    if type(value) is not int:
        for amount in value.values() if isinstance(value, dict) else [value]:
            statistics._amount(amount)


def _maybe(rule: Schema) -> Check:
    """Return the rule of an observation."""
    def check(value: Any, path: str) -> None:
        if delivery._is_known_observation(value):
            _validate(value["value"], rule, path, set())
    return check


def _by_id(rule: Schema) -> Check:
    """Return the rule of an object with IDs as keys. `_check_names` compares the IDs."""
    def check(value: Any, path: str) -> None:
        for name, item in _as_object(value, path).items():
            contract._identifier(name)
            _validate(item, rule, path, set())
    return check


_ID, _DIGEST, _TIME = map(_rule, (contract._identifier, contract._hash, contract._timestamp))
_AMOUNT, _CODES, _GATE = map(_rule, (_check_amount, _check_codes, _check_gate))
_IDS = _rule(decision._identifiers)
_COUNT, _POSITIVE = _integer(0), _integer(1)
_AMOUNT_OR_NULL, _ID_OR_NULL = _Nullable(_AMOUNT, False), _Nullable(_ID, False)
_COUNT_OR_NULL = _Nullable(_COUNT, False)
_OBSERVED, _COUNTED = _maybe(_AMOUNT), _maybe(_COUNT)
# `decide` reads the facts again, and the verdict is compared with its answer.
_DERIVED = _rule(lambda value: None)


def _archive(**fields: Schema) -> Check:
    """Return the rule of an archive of draws, whose digest covers all other fields."""
    shape: dict[str, Schema] = {
        "algorithm": _choice(statistics.ALGORITHM), "seed": _COUNT, "draws": _POSITIVE,
        "strata": _Array({"stratum_id": _ID, "block_ids": _IDS}), "digest": _DIGEST, **fields}

    def check(value: Any, path: str) -> None:
        _validate(value, shape, path, set())
        rest = {name: item for name, item in value.items() if name != "digest"}
        _require(value["digest"] == contract.content_id(rest), "an archive was changed")
    return check


_INDICES = _Array(_Array(_Array(_COUNT)))
_DRAWS = _archive(stream=_choice("interval", "noise"), indices=_INDICES)
_SIZE_DRAWS = _archive(simulations=_POSITIVE, sizes=_Array(
    {"size_id": _ID, "sample": _INDICES, "nested": _INDICES}))


def _ledger_shape() -> Schema:
    total: dict[str, Schema] = {"known_amount": _AMOUNT_OR_NULL, "total": _AMOUNT_OR_NULL,
                                "reasons": _CODES}
    cost = {"basis": _ID, "unit": _ID, **total}
    prices = _Array({**cost, "price": _AMOUNT_OR_NULL})
    measure = {"measure": _choice(*ledger.MEASURES), "unit": _ID, **total}
    decided = {"state": _choice(*ledger.DECISION_STATES), "reason": _ID_OR_NULL,
               "evidence": _Array(_DIGEST)}
    row = {"assignment_id": _ID, "result_id": _ID, "arm_id": _ID,
           "cost_state": _choice(*ledger.COST_STATES), "costs": _Array(cost),
           "expense_ids": _IDS, "accepted": _boolean,
           "decisions": {kind: decided for kind in ledger.DECISION_KINDS},
           "measures": _Array(measure)}
    arm = {"arm_id": _ID, "assigned": _POSITIVE, "accepted": _COUNT, "acceptance": _AMOUNT,
           "expense_ids": _IDS, "one_time_expense_ids": _IDS, "prices": prices,
           "full_prices": prices}
    conflict = {"kind": _choice("expense_identity", "measure_identity"), "id": _ID,
                "claims": _Array(_rule(_check_claim))}
    return {
        "schema_version": _version, "kind": _choice("economics_ledger"), "series_id": _ID,
        "cutoff": _TIME, "basis": _ID, "unit": _ID, "rows": _Array(row), "arms": _Array(arm),
        "investment": {"expense_ids": _IDS, "costs": _Array(cost), "pilot_spend": _Array(cost)},
        "unresolved_expense_ids": _IDS, "unallocated_expense_ids": _IDS,
        "conflicts": _Array(conflict), "gaps": _Array({"kind": _ID, "ids": _IDS}),
        "measures": _Array({"arm_id": _ID, **measure}), "cash_savings": _OBSERVED,
        "complete": _boolean}


_INTERVAL = _maybe({
    "lower": _AMOUNT, "upper": _AMOUNT, "level": _choice(statistics.LEVEL), "draws": _POSITIVE,
    "lower_rank": _POSITIVE, "upper_rank": _POSITIVE})
_UNDERSIZED = _Array({"stratum_id": _ID, "blocks": _COUNT, "minimum": _POSITIVE})
_ESTIMATE: Schema = {
    "schema_version": _version, "kind": _choice("savings_estimate"),
    "prices": _by_id(_OBSERVED), "savings": _OBSERVED, "interval": _INTERVAL,
    "undefined_draws": _COUNT_OR_NULL, "independent_blocks": _COUNT,
    "undersized_strata": _UNDERSIZED,
    "diagnostics": {"shadow_overhead": _OBSERVED, "difference_to_shadow": _OBSERVED},
    "cells": _by_id({"prices": _by_id(_OBSERVED), "savings": _OBSERVED}),
    "leave_one_out": {"block_id": _ID_OR_NULL, "savings": _OBSERVED},
    "archive": _Nullable(_DRAWS, False)}
_THRESHOLD: Schema = {
    "noise": _OBSERVED, "investment": _OBSERVED, "reserve": _AMOUNT, "forecast": _COUNTED,
    "h": _OBSERVED, "net": _OBSERVED, "break_even_volume": _COUNTED, "gate": _GATE}


def _planning_shape() -> Schema:
    kinds = _choice(*planning.ADVERSE_KINDS)
    part: dict[str, Schema] = {
        "savings": _OBSERVED, "interval": _INTERVAL, "noise": _OBSERVED, "threshold": _THRESHOLD,
        "cells": _by_id(_OBSERVED), "losing_cells": _IDS, "undefined_draws": _COUNT,
        "undefined_noise_draws": _COUNT}
    calibration = {
        "gaps": _Array({"block_id": _ID, "value": _AMOUNT_OR_NULL, "reason": _ID_OR_NULL}),
        "median": _OBSERVED, "lower_quartile": _OBSERVED, "upper_quartile": _OBSERVED,
        "undefined_pairs": _COUNT, "noise": _OBSERVED, "rank": _POSITIVE,
        "undefined_draws": _COUNT, "independent_blocks": _COUNT,
        "undersized_strata": _UNDERSIZED, "gate": _GATE, "archive": _DRAWS}
    simulated = {
        "effect": _AMOUNT, "h": _OBSERVED, "gate": _GATE, "archive": _SIZE_DRAWS,
        "sizes": _Array({"size_id": _ID, "allocation": _by_id(_POSITIVE), "successes": _COUNTED,
                         "undefined_draws": _COUNT_OR_NULL})}
    selection = {
        "selected": _maybe(_ID), "exploratory": _boolean, "budget": _AMOUNT,
        "target_power": _AMOUNT, "gate": _GATE,
        "sizes": _Array({"size_id": _ID, "blocks": _POSITIVE, "cost": _AMOUNT,
                         "power": _OBSERVED, "reasons": _CODES})}
    case = {"kind": kinds, "value": _rule(_check_case_value), **part, "sign_reversed": _boolean}
    safeguard = {
        "safeguard_id": _ID, "claim": _choice(*planning._CLAIMS), "margin": _AMOUNT,
        "alpha": _AMOUNT, "minimum_units": _POSITIVE, "units": _by_id(_COUNT),
        "events": _by_id(_COUNTED), "limit": _OBSERVED, "limit_percent": _maybe(_nonempty),
        "gate": _GATE}
    return {
        "calibration": _Nullable(calibration, False), "threshold": _THRESHOLD,
        "sizing": {"simulated": _Nullable(simulated, False),
                   "selection": _Nullable(selection, False), "gate": _GATE},
        "sensitivity": {
            "base": _Nullable(part, False), "cases": _Array(case), "missing": _Array(kinds),
            "investment": _OBSERVED, "losing_cells": _IDS, "sign_reversed": _boolean,
            "broad_claim": _choice("allowed", "withheld"), "gate": _GATE,
            "archives": _by_id(_DRAWS)},
        "precision": {"gate": _GATE, "safeguards": _Array(safeguard)}}


def _safeguards_shape() -> Schema:
    arm: dict[str, Schema] = {"assigned": _COUNT,
                              "rates": dict.fromkeys(decision._RATES, _OBSERVED)}
    side = _Nullable(_choice(*coverage.ARMS), False)
    return {
        "outcomes": {"follow_up_end": _maybe(_TIME), "arms": _Array(
            {"arm_id": _ID, **arm, "cells": _Array({"cell_id": _ID, **arm})})},
        "comparison": {
            "gate": _GATE, "max_mean_delay_ms": _COUNTED, "follow_up_end": _maybe(_TIME),
            "losing_cells": _IDS, "comparisons": _Array({
                "measure": _choice(*decision._COMPARED, decision._DELAY), "control": _OBSERVED,
                "candidate": _OBSERVED, "state": _choice("kept", "worse", "unknown")})},
        "obligations": {"gate": _GATE, "pairs": _Array({
            "control_id": _ID, "candidate_id": _ID,
            "state": _choice("equal", "denied", "unknown", "missing", "not_compared"),
            "reasons": _Array({"reason": _ID, "arm": side})})}}


def _diagnostics_shape() -> Schema:
    modes = _choice(*protocol.READING_MODES)
    return {
        "controls": {"gate": _GATE, "controls": _Array({
            "class": _choice(*protocol.CONTROL_CLASSES), "control_id": _ID_OR_NULL,
            "reasons": _IDS})},
        "order": {"gate": _GATE, "uses": _Array(
            {"stratum_id": _ID, "arm_ids": _IDS, "count": _COUNT})},
        "reading_modes": {"gate": _GATE, "modes": _by_id(modes)},
        "exposure": _Array({
            "assignment_id": _ID, "arm_id": _ID, "group": _choice(*EXPOSURES),
            "cache": _maybe(_choice(*protocol.CACHE_STATES)), "reading_mode": _maybe(modes),
            "position": _COUNTED, "reasons": _IDS}),
        "recomputation": {"differences": _CODES, "gate": _GATE}, "evidence_flags": _CODES}


def _feedback_shape() -> Schema:
    part: dict[str, Schema] = {"value": _AMOUNT_OR_NULL, "reason": _ID_OR_NULL,
                               "denominator": _COUNT_OR_NULL}
    cost = _Nullable(_rule(statistics._amount), False)
    return {**dict.fromkeys(decision._FEEDBACK_RATES, {**part, "numerator": _COUNT_OR_NULL}),
            "basis": _ID, "unit": _ID,
            "level_costs": _Array({"level": _ID, **part, "numerator": cost})}


def _report_shape() -> dict[str, Schema]:
    sums: dict[str, Schema] = {"assigned": _COUNT, "accepted": _COUNT, "cost": _OBSERVED}
    group: Schema = {"assignment_ids": _IDS,
                     "arms": _Array({"arm_id": _ID, "role": _ID, **sums})}
    return {
        "schema_version": _version, "kind": _choice("economics_report"), "series_id": _ID,
        "project_id": _ID, "revision": _POSITIVE, "stage": _ID, "plan_digest": _DIGEST,
        "register_digest": _DIGEST, "input_digest": _DIGEST, "cutoff": _TIME, "basis": _ID,
        "unit": _ID,
        "populations": {
            "control": _ID, "candidate": _ID, "primary": group,
            "repeats": _Array({"assignment_id": _ID, "repeat_of": _ID}),
            "blocks": _Array({"block_id": _ID, "task_ids": _IDS})},
        "exposure_groups": dict.fromkeys(EXPOSURES, group),
        "ledger": _ledger_shape(), "estimate": _ESTIMATE, "planning": _planning_shape(),
        "safeguards": _safeguards_shape(), "diagnostics": _diagnostics_shape(),
        "feedback": _feedback_shape(),
        "realized": {"basis": _ID, "unit": _ID, "credited": _OBSERVED, "charged": _OBSERVED,
                     "net": _OBSERVED, "effect_ids": _IDS, "expense_ids": _IDS, "gate": _GATE},
        "channel": {"reasons": _CODES, "qualification_digest": _maybe(_DIGEST),
                    "valid_until": _maybe(_TIME)},
        "facts": _DERIVED, **dict.fromkeys(_VERDICT_FIELDS, _DERIVED),
        "denominators": {
            "assigned": _POSITIVE, "accepted": _COUNT, "independent_blocks": _POSITIVE,
            "draws": _POSITIVE, "blocks": _Array({
                "block_id": _ID, "stratum_id": _ID,
                "rows": _Array({"arm_id": _ID, "cell_id": _ID, **sums})})},
        "exclusions": _Array({"kind": _choice("assignment", "coverage", "repeat"), "id": _ID,
                              "reasons": _CODES})}


_REPORT = _report_shape()


# Relations inside a finished report

def _same(first: Any, second: Any, message: str) -> None:
    """Compare bytes, because a flag equals the number one."""
    _require(canonical_json(first) == canonical_json(second), message)


def _sum(costs: list[Json]) -> Fraction | None:
    values = [_read(cost) for cost in costs]
    return sum((value for value in values if value is not None), Fraction()) if (
        None not in values) else None


def _check_verdict(report: Json) -> None:
    facts, flags = report["facts"], report["diagnostics"]["evidence_flags"]
    _same({name: report[name] for name in _VERDICT_FIELDS}, decision.decide(facts),
          "the verdict contradicts the facts")
    _require(facts["gates"].keys() == set(decision.GATES), "a gate is missing")
    _require((report["stage"], report["project_id"])
             == (facts["stage"], facts["subject"]["project_id"]),
             "the facts belong to another series")
    _require(facts["channel_qualified"] is (not report["channel"]["reasons"]),
             "the channel contradicts its reasons")
    _require(facts["evidence"]["complete"] is (not flags), "the evidence contradicts its flags")
    _require(("ledger_incomplete" in flags) is (not report["ledger"]["complete"]),
             "the evidence contradicts the ledger")


def _check_assignments(report: Json) -> None:
    """Require the same assignments in the ledger, the groups and the blocks."""
    finished, denominators = report["ledger"], report["denominators"]
    fields = ("series_id", "cutoff", "basis", "unit")
    _same([finished[name] for name in fields], [report[name] for name in fields],
          "the ledger belongs to another series")
    names = sorted(row["assignment_id"] for row in finished["rows"])
    _same(report["populations"]["primary"]["assignment_ids"], names,
          "the population differs from the ledger")
    grouped = [name for group in report["exposure_groups"].values()
               for name in group["assignment_ids"]]
    _same(sorted(grouped), names, "the exposure groups differ from the ledger")
    _same([block["block_id"] for block in report["populations"]["blocks"]],
          [block["block_id"] for block in denominators["blocks"]], "the blocks differ")
    _same([denominators[name] for name in ("assigned", "accepted", "independent_blocks")],
          [len(names), sum(arm["accepted"] for arm in finished["arms"]),
           len(denominators["blocks"])], "the denominators differ")


def _check_arms(report: Json) -> None:
    """Require the same roles, results and costs of every arm in all parts."""
    basis = report["basis"], report["unit"]
    arms = {arm["arm_id"]: arm for arm in report["ledger"]["arms"]}
    shown = {row["arm_id"]: row for row in report["populations"]["primary"]["arms"]}
    counts = {row["arm_id"]: row for row in report["facts"]["accepted"]}
    _require(shown.keys() == arms.keys() == counts.keys(), "the arms differ")
    populations = report["populations"]
    _require(all(arm["accepted"] == counts[name]["count"] for name, arm in arms.items()),
             "the accepted results differ")
    _require(populations["control"] in counts and populations["candidate"] in counts
             and counts[populations["control"]]["role"] == "control"
             and counts[populations["candidate"]]["role"] in ("candidate", "ordinary_repeat"),
             "the compared arms have other roles")
    for name, arm in arms.items():
        parts = [row for block in report["denominators"]["blocks"] for row in block["rows"]
                 if row["arm_id"] == name]
        total = _read(_total(arm["prices"], basis))
        expected = {"role": counts[name]["role"], "assigned": arm["assigned"],
                    "accepted": arm["accepted"]}
        _same({field: shown[name][field] for field in expected}, expected, "an arm differs")
        _same([sum(row[field] for row in parts) for field in ("assigned", "accepted")],
              [arm["assigned"], arm["accepted"]], "the blocks differ from an arm")
        _require(_read(shown[name]["cost"]) == total == _sum([row["cost"] for row in parts]),
                 "the costs of an arm differ")


def _check_names(report: Json) -> None:
    """Require every object with IDs as keys to name all arms, cells or strata."""
    populations, estimate = report["populations"], report["estimate"]
    sensitivity, sizing = (report["planning"][name] for name in ("sensitivity", "sizing"))
    blocks = report["denominators"]["blocks"]
    arms = {row["arm_id"] for row in report["facts"]["accepted"]}
    cells, strata = estimate["cells"].keys(), {block["stratum_id"] for block in blocks}
    judged = {"absolute": {populations["candidate"]},
              "comparative": {populations["control"], populations["candidate"]}}
    named = [(report["diagnostics"]["reading_modes"]["modes"], arms), (estimate["prices"], arms)]
    named += [(cell["prices"], arms) for cell in estimate["cells"].values()]
    named += [(part["cells"], cells) for part in _parts(sensitivity)]
    named += [(row[name], judged[row["claim"]]) for name in ("units", "events")
              for row in report["planning"]["precision"]["safeguards"]]
    named += [(size["allocation"], strata)
              for size in (sizing["simulated"] or {"sizes": []})["sizes"]]
    _require(all(value.keys() == names for value, names in named), "an object names other IDs")
    _require(len(cells) == len(report["facts"]["subject"]["cells"])
             and cells >= {row["cell_id"] for block in blocks for row in block["rows"]},
             "the cells differ")


def _check_gates(report: Json) -> None:
    """Require every gate of the verdict to be the gate of its part."""
    shown, diagnostics = report["planning"], report["diagnostics"]
    gates, safeguards = report["facts"]["gates"], report["safeguards"]
    obligations, recomputation = safeguards["obligations"], diagnostics["recomputation"]
    expected = {
        **{name: diagnostics[name]["gate"] for name in ("controls", "order", "reading_modes")},
        **{name: shown[name]["gate"] for name in _PLANNING_GATES},
        "interval": _interval_gate(report["estimate"]), "cost_basis": _cost_gate(report["ledger"]),
        "safeguards": safeguards["comparison"]["gate"], "recomputation": recomputation["gate"],
        "obligations": _pairs_gate(obligations["pairs"])}
    _same({name: gates[name] for name in expected}, expected, "a gate contradicts the values")
    _same(obligations["gate"], expected["obligations"], "a gate contradicts the pairs")
    reasons = {reason for row in diagnostics["exposure"] for reason in row["reasons"]}
    _require(set(gates["exposure"]["reasons"]) == reasons, "a gate contradicts the exposure")
    _same(shown["precision"]["gate"],
          _gate(reason for row in shown["precision"]["safeguards"]
                for reason in row["gate"]["reasons"]), "a gate contradicts the safeguards")
    _require(("recomputation_conflict" in recomputation["gate"]["reasons"])
             is bool(recomputation["differences"]), "a gate contradicts the recomputation")


def _check_savings(report: Json) -> None:
    """Require savings that follow from the prices, and the ranks of the frozen draws."""
    estimate, arms = report["estimate"], report["populations"]
    for part in (estimate, *estimate["cells"].values()):
        prices = [part["prices"][arms[name]] for name in ("control", "candidate")]
        control, candidate = map(_read, prices)
        expected = (_withheld(prices[0]["reason"] or prices[1]["reason"])
                    if control is None or candidate is None
                    else _known(statistics.amount_text(control - candidate)))
        _same(part["savings"], expected, "savings contradict the prices")
    interval, draws = estimate["interval"]["value"], report["denominators"]["draws"]
    if interval is not None:
        _require(estimate["undefined_draws"] == 0 and not estimate["undersized_strata"],
                 "an interval in spite of its gate")
        _same([interval[name] for name in ("draws", "lower_rank", "upper_rank")],
              [draws, ceil(Fraction(1, 40) * draws), ceil(Fraction(39, 40) * draws)],
              "an interval of other ranks")
        _require(planning._signed(interval["lower"]) <= planning._signed(interval["upper"]),
                 "the lower bound is above the upper one")


def _check_threshold(shown: Json, noise: Json, part: Json) -> None:
    """Derive H, net, volume and gate again from the terms that the report shows."""
    expected = planning.threshold(
        noise=noise, investment=shown["investment"], reserve=shown["reserve"],
        forecast=shown["forecast"], savings=part["savings"], lower=_bound(part, "lower"))
    _same(shown, expected, "a threshold contradicts its terms")


def _parts(sensitivity: Json) -> list[Json]:
    """Return the base and all cases. There is no base without a table."""
    return [part for part in (sensitivity["base"], *sensitivity["cases"]) if part is not None]


def _check_planning(report: Json) -> None:
    shown, estimate = report["planning"], report["estimate"]
    threshold, calibration = shown["threshold"], shown["calibration"]
    investment = _total(report["ledger"]["investment"]["costs"], (report["basis"], report["unit"]))
    _same([threshold["investment"], shown["sensitivity"]["investment"]], [investment] * 2,
          "the investment differs")
    _require(calibration is not None or threshold["noise"]["value"] is None,
             "a noise without its draws")
    _check_threshold(threshold, calibration["noise"] if calibration else threshold["noise"],
                     estimate)
    for row in shown["precision"]["safeguards"]:
        limit = _read(row["limit"])
        _same(row["limit_percent"],
              row["limit"] if limit is None else _known(planning._percent(limit)),
              "a shown limit differs")


def _check_sensitivity(report: Json) -> None:
    shown, facts = report["planning"]["sensitivity"], report["facts"]
    base, cases, parts = shown["base"], shown["cases"], _parts(shown)
    for part in parts:
        _check_threshold(part["threshold"], part["noise"], part)
    if base is not None:
        _same([base[name] for name in ("savings", "interval", "threshold")],
              [report["estimate"]["savings"], report["estimate"]["interval"],
               report["planning"]["threshold"]], "the adverse cases start elsewhere")
    _require(sorted([*(case["kind"] for case in cases), *shown["missing"]])
             == sorted(planning.ADVERSE_KINDS), "an adverse case is missing")
    reasons = {reason for case in cases for reason in case["threshold"]["gate"]["reasons"]}
    _same(shown["gate"], _gate(_applying({
        "sensitivity_missing": bool(shown["missing"]) or "threshold_missing" in reasons,
        "sensitivity_failed": "savings_not_above_threshold" in reasons})),
        "the adverse cases contradict their gate")
    losing = ({cell for part in parts for cell in part["losing_cells"]} if parts
              else set(report["estimate"]["cells"]))
    _require(set(shown["losing_cells"]) == losing, "the losing cells differ")
    _same(facts["losing_cells"], _losing_cells(shown, report["safeguards"]["comparison"]),
          "the facts name other losing cells")
    is_reversed = any(case["sign_reversed"] for case in cases)
    _require(shown["sign_reversed"] is is_reversed is facts["sign_reversed"],
             "the reversals differ")
    is_broad = shown["gate"]["passed"] and not (shown["losing_cells"] or is_reversed)
    _require((shown["broad_claim"] == "allowed") is is_broad, "a contradictory broad claim")


def _check_realized(report: Json) -> None:
    shown = report["realized"]
    credited, charged, net = amounts = [shown[name] for name in ("credited", "charged", "net")]
    _require((shown["basis"], shown["unit"]) == (report["basis"], report["unit"]),
             "the realized net has another basis")
    reasons = shown["gate"]["reasons"]
    if reasons:
        _same(amounts, [_withheld(reasons[0])] * 3, "a withheld net shows an amount")
        return
    _require(None not in map(_read, amounts), "a net has no amount")
    gain, cost = (statistics._amount(item["value"]) for item in (credited, charged))
    _require(gain - cost == _read(net), "a net contradicts its sums")


_RELATIONS = (_check_verdict, _check_assignments, _check_arms, _check_names, _check_gates,
              _check_savings, _check_planning, _check_sensitivity, _check_realized)


def validate_report(report: Any) -> Json:
    """Return a finished `economics_report` unchanged or raise `ValueError`.

    The shape is closed, and the parts must fit each other.
    """
    _check_json(report)
    _validate(report, _REPORT, "$", set())
    for check in _RELATIONS:
        check(report)
    return cast(Json, report)
