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
- A missing or unknown count of harm is neither harm nor its absence. The flag `harm_unknown`
  withholds support, and `diagnostics.unknown_harm` names each safeguard and arm. A confirmed
  harm still counts.
- Under every safeguard the share of harmed blocks of the candidate is compared with that of
  the control, for absolute and comparative claims alike. A larger share is `safeguard_worse`,
  which withholds support also when each limit is within its margin. An unknown count is read
  in favor of the candidate here, because `harm_unknown` already withholds support. Harm of
  the shadow is shown and decides nothing here. Only a hard safeguard makes harm a failure,
  and then for every arm. `safeguards.harm` shows the harmed and the open blocks of each arm.
- `_work_records` collects what all records say about the work of an assignment. `_WORK_SIGNS`
  holds every kind of record that can show work, `_NO_WORK` every other kind that names an
  assignment, with the reason.
- An outcome contradicts the ledger with another acceptance, or with any sign of work beside
  a verified nonstart or an outcome that says "not started". The flag is `outcome_differs`.
- A row of `delivery_sets` holds one finished result of `delivery_expenses`, the assignments of
  this delivery, and purpose, category, shares and time of each of its expenses. The amounts
  come only from the set. The view adds these expenses to those of `ledger_input`, so all rules
  about expenses hold for them too. A set has no flag exactly when it is complete.
- A set does not say which result a gap belongs to. So every flag of it counts for each assignment
  that the row names. `deliveries.strata` shows them by arm and sampling stratum. A set with
  a flag gives `delivery_incomplete`, which withholds support.
- `delivery_missing` withholds support for an expense with an ID of a delivery that is in no
  set. As soon as there is one set, it does so too for every assignment without a set, except
  one with a verified zero. A series without any set stays possible: `deliveries.sets` is empty
  then, and all expenses are taken as stated.
- One proof counts for one result. When two assignments name the same digest of a coverage record
  or of an accepted decision, no acceptance of either counts. A rejection or a withdrawal stays.
  The flag is `proof_shared`. One digest for both kinds of acceptance of one result is allowed.
- The comparison of harm is also made in each cell, and a cell with a larger
  share of the candidate is a losing cell, which only withholds the broad claim. Harm belongs to
  the cell of the assignment that shows it. A block of several cells counts once in every cell
  with a harmed assignment, and cells are never added up. An unknown count proves neither a
  worse nor a kept cell. Harm of a whole team or project must be recorded at an assignment of
  every cell that it concerns.
- Accepted proofs, coverage records, delivery reports and provider responses of two trials are
  compared by `facts.subject.evidence_ids`: each digest of an accepted decision of both kinds,
  the digest of each delivery report, and each expense with an ID of a delivery. A replication
  that shares one of them with the series or with a counted replication has the reason
  `evidence_shared` and is no success. Its failure still counts. Of the expenses only a
  provider response has one ID in every project. The ID of any other expense contains its
  project, so it is listed and proves nothing between two projects. A bill that two deliveries
  share is not compared, because it can be legitimate. All other names are local, such as those
  of assignments, attempts, measures and own expenses, and source digests can name one file for
  many trials. They are not compared either.
- A plan can hold a cell without any task. Then every rate of this cell and of each arm is
  undefined with `cell_unassigned`, there is no saving, and only a failure can be proven.
- A charge in `realized` with the ID of a ledger expense must have its purpose and its whole amount
  in the same basis. Otherwise the request is refused. An unknown charge is not compared.
- The follow-up has its longest frozen length after the frozen plan and after the last of these
  records about a started assignment. Without a time in any of them it is incomplete.
- An observation before `frozen_at` has the flag `work_before_plan` and withholds support,
  because its result could have shaped the plan. All records of the work count, also one that
  shows no work, and beside them each nonstart, end of a follow-up, start of a compared work
  and repeat request. A time exactly at `frozen_at` is allowed. Costs of the whole trial may be
  older: every one-time expense, and an expense with a share for every registered assignment.
  The calibration may be older too. Outcomes, deliveries, harms, critical failures and
  exposures have no time of their own, so nothing here says that they are late enough.
- Two assignments of the compared arms are a pair when they have the same task, input and
  repetition. Arms with other tasks have no pair, which fails only the gate `obligations`.
- An unknown outcome of an arm that no safeguard compares has the flag `outcome_unknown`, and
  a refused repeat has the flag `repeat_refused`.
- Recomputed values count only for the same `input_digest`. An analyst takes it from a first
  report without a recomputation.

Statements: `verify` is asked about every ledger record, repeat, earlier trial, replication,
realized entry, channel statement and recomputation, and about the authority of the plan. The
records of nine groups have no evidence of their own. Each group is asked about once, also
when it is empty, with this closed record:

    {"schema_version": 1, "kind": "economics_statement", "plan_digest": <digest of the plan>,
     "group": <name>, "content": <value of the request, its rows in canonical order>}

The names are `outcomes`, `deliveries`, `events` and `critical_failures` for the four parts of
`outcomes`, `exposure`, `controls` for the controls of the plan, `comparisons` for those of the
coverage records, `audit`, whose levels are the rows, and `delivery_sets`. The last one asks
whether these are all delivery reports of the series, whether each belongs to its assignments,
and whether no other expense comes from a delivery. A refused group withholds support with
the flag `<name>_unverified`, a refused authority with `authority_unverified`. The report keeps
the values as stated, and a confirmed harm or critical failure still counts. A refusal permits
nothing more, but a failure for missing accepted results needs complete evidence, so a refusal
turns it into `inconclusive`.

Limits:

- `work_limit` is a `ValueError` for more than `MAX_ARMS` arms, more than `MAX_CELLS` cells
  or more draws than an archive holds, and for the limits of the planning part. They apply
  before `verify` is asked. Only the limits of a judgement depend on the records, on the count
  of harmed blocks and on the selected size, so they can also end a call later. There is no
  smaller result for a request that is too large.
- A record that the caller leaves out is not discovered, except where an assignment has none.
- An expense of a delivery that is given under another ID and source is not recognized, and
  neither is a delivery that is left out. A copy of a coverage record with a new `record_id` has
  another digest and is not seen as the same proof.
- Evidence that two trials share is not seen when one of them books the response under an own
  expense ID or as part of an aggregate, names a changed copy of the record, or replaced the
  shared proof by a later decision. A response has one ID only with an equal `provider_scope`, so
  the same response under two scopes is not seen. A shared calibration is not compared either.
- Of two honest trials whose technical proofs are files with equal bytes, only one counts, so a
  proof file must name its project.
- A charge in `realized` with an ID that the ledger does not have is not compared, and an expense
  that no charge names is not reported.
- A coverage record shows only its cutoff here. Evidence inside it that is older than the frozen
  plan is not seen.
- The view cannot know when a plan was really frozen. A plan with other content and the old
  `frozen_at` is found only by the verifier of the authority, or by a comparison of
  `frozen_digest`, which names the plan without `revision` and `authority`. The purpose and the
  shares of an old expense are taken as stated.
- `limits.max_attempts` is recorded and not enforced.
- A finished report proves that its parts agree, and never that a flag is absent. Only the view
  that is computed from the records shows every flag. So a report without a flag and without its
  other traces can be accepted, and can even show a saving.
- The check of a finished report derives every gate, sum and rate again that the report has
  the inputs for. Examples of values that it takes as stated, because no other part shows them:
  - digests of the inputs, evidence, frozen content and authorities, `revision`, IDs of
    controls, effects, realized expenses and audit levels, basis and unit of the audit
  - `frozen_at` and the flag `work_before_plan`, because the times of the records are no part of
    the report. The flag is required when the follow-up ends before `frozen_at`, or the cutoff is
    before it and a decision or a nonstart counts. A complete follow-up needs its length after it
  - draws, and what only they give: bounds, noise and the successes of a size
  - families of the history, except that a passed gate `holdout` excludes the own family
  - terms of the plan: minimum of blocks, reserve, forecast, effect, cost and budget of a size,
    release of the control and family of a holdout
  - the terms in `comparison`, when all parts that use them and both digests agree. A report
    can show a hard safeguard as soft and leave out its losses. It then has another
    `comparison_digest` and is no replication of the first comparison. With its plan, a
    replication that changes a term, its control or its holdout family is refused
  - gaps of the calibration beside its quantiles, and whether its table has all minima
  - the block of a task, when two tasks have the same assignments, results and costs
  - position and assigned cache of an exposure, and equal mandatory inputs of the arms
  - rates of a cell except the acceptance, and between its cells a rate per seeded defect or
    per start
  - gaps and conflicts of the ledger, a one-time expense that two arms share, critical events,
    missing assignments and joint keys of the cells
  - the number of harmed blocks of an arm that no limit uses. Under a hard safeguard its loss
    shows whether the number is above the permitted share
  - the number of harmed blocks and of blocks with an unknown count, for an arm that
    `unknown_harm` names
  - how the harmed blocks of an arm spread over its cells, within the sums that are possible
  - the evidence of a replication in `evidence_ids`. That of the series is derived again
  - the digest of a delivery set and its flags, when set, strata, evidence flags and
    `evidence_ids` agree
  - the absence of `proof_shared` and its exclusions. If later decisions replaced every acceptance
    that used the shared proof, a report without them can even show a saving
  - the absence of a delivery set without an expense, or of one whose expenses got other IDs. A
    report without it can show a saving too. Only the view computed from the records decides
  - reasons of an unknown amount, an exclusion, a comparison or a control, and the number of
    repeats, tasks, levels and realized entries
  - the gates `admission`, `release` and `holdout`, verification of a replication, and the
    flags of refused statements, of other contradictions and of a follow-up that is too short
    after the last work
- `comparison` holds the frozen terms that decide support, and `comparison_digest` names them.
  A replication counts only with an equal digest. All other choices of a plan are free, also
  the ordinary release of its control, which `portability` shows for each replication as
  `control_digest`. Another ordinary practice can make a saving larger or smaller, so a reader
  compares it with `facts.subject.control_digest`.
- Holdouts are compared by the ID of their family. The caller must name one reserve by one ID.
- So a finished report proves neither the origin of a value nor the resampling. Only a new
  call with the same request proves them.
- A replication whose verification is lost is excluded, so the register must keep every
  failed trial. A later revision must not replace a finished replication report by null or
  drop an adverse reason, also when the adverse value became unknown. One request cannot
  show this, so the caller has to refuse such a revision. `export_blockers` names every
  trial that closes the export.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Callable, Iterable, Iterator
import copy
from datetime import datetime, timedelta
from fractions import Fraction
from itertools import chain, permutations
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
    "recomputation", "repeats", "delivery_sets"}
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
_TASK_FIELDS = ("task_id", "input_digest", "repetition")
# The ledger gives this reason for a missing price although the costs are known.
_NO_RESULTS = "no_accepted_results"
# The reason and the flag of a proof that two results name
_SHARED = "proof_shared"
_EPOCH = datetime(1970, 1, 1)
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


class _Amounts:
    """Results and costs of any assignments, added from the rows of a finished ledger."""

    def __init__(self, finished: Json) -> None:
        self.basis = finished["basis"], finished["unit"]
        self.entries = {row["assignment_id"]: row for row in finished["rows"]}
        self.costs = {name: _total(row["costs"], self.basis)
                      for name, row in self.entries.items()}
        self.totals = {arm["arm_id"]: _total(arm["prices"], self.basis)
                       for arm in finished["arms"]}
        # The reason that withholds the table, or None
        self.unknown = min((total["reason"] for total in self.totals.values()
                            if total["value"] is None), default=None)
        open_arms = {row["arm_id"] for name, row in self.entries.items()
                     if self.costs[name]["value"] is None}
        # An expense without shares withholds an arm although all its rows are known.
        self.hidden = {arm: total["reason"] for arm, total in self.totals.items()
                       if total["value"] is None and arm not in open_arms}

    def sums(self, arm: str, names: Iterable[str]) -> Json:
        """Add the results and the costs of some assignments of one arm."""
        members = list(names)
        costs = [self.costs[name] for name in members]
        reasons = [cost["reason"] for cost in costs if cost["value"] is None]
        if arm in self.hidden:
            reasons = [self.hidden[arm]]
        total = sum((statistics._amount(cost["value"]) for cost in costs
                     if cost["value"] is not None), Fraction())
        return {"assigned": len(members),
                "accepted": sum(self.entries[name]["accepted"] for name in members),
                "cost": _withheld(min(reasons)) if reasons
                else _known(statistics.amount_text(total))}

    def group(self, roles: list[Json], names: Iterable[str]) -> Json:
        """Show the assignments of a population with the sums of every arm."""
        members = sorted(names)
        return {"assignment_ids": members, "arms": [
            {**role, **self.sums(role["arm_id"], [
                name for name in members if self.entries[name]["arm_id"] == role["arm_id"]])}
            for role in roles]}


def _table_of(blocks: list[Json], arms: list[str], weights: Json, minimum: Json) -> Json:
    """Return the table of the statistics from blocks whose costs are all known."""
    shown = [{**block, "rows": [{**row, "cost": row["cost"]["value"]} for row in block["rows"]]}
             for block in blocks]
    return {"schema_version": 1, "kind": "economics_table", "arms": arms, "required_arms": arms,
            "weights": weights, "minimum_blocks": minimum, "blocks": shown}


def _withheld_estimate(arms: list[str], cells: Iterable[str], blocks: int, reason: str) -> Json:
    """Return the estimate of a series with an unknown cost. No part of it has an amount."""
    unknown = _withheld(reason)
    prices = dict.fromkeys(arms, unknown)
    return {"schema_version": 1, "kind": "savings_estimate", "prices": prices,
            "savings": unknown, "interval": unknown, "undefined_draws": None,
            "independent_blocks": blocks, "undersized_strata": [],
            "diagnostics": {"shadow_overhead": unknown, "difference_to_shadow": unknown},
            "cells": {cell: {"prices": prices, "savings": unknown} for cell in cells},
            "leave_one_out": {"block_id": None, "savings": unknown}, "archive": None}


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


def _matched(rows: Iterable[Json], control: str, candidate: str) -> list[tuple[str, str]]:
    """Return the assignments of both compared arms with the same task, input and repetition."""
    groups: dict[tuple[Any, ...], dict[str, str]] = defaultdict(dict)
    for row in rows:
        groups[tuple(row[field] for field in _TASK_FIELDS)][row["arm_id"]] = row["assignment_id"]
    return sorted((group[control], group[candidate]) for group in groups.values()
                  if group.keys() >= {control, candidate})


def _pairs_gate(pairs: list[Json]) -> Json:
    """Require an equal comparison of every pair with two accepted results, and one at least."""
    states = {pair["state"] for pair in pairs}
    return _gate(_applying({
        "obligations_unknown": "unknown" in states, "obligations_denied": "denied" in states,
        "comparison_missing": "missing" in states or states <= {"not_compared"}}))


def _sizing_gate(selection: Json, allocations: dict[str, Json], blocks: list[Json]) -> Json:
    """Require a selected size and at least its blocks in every stratum."""
    needed = allocations.get(selection["selected"]["value"], {})
    present = Counter(block["stratum_id"] for block in blocks)
    is_short = any(present[stratum] < count for stratum, count in needed.items())
    return _gate([*selection["gate"]["reasons"], *(["blocks_below_size"] if is_short else [])])


def _has_unknown_outcome(arms: list[Json], compared: Iterable[str]) -> bool:
    """Tell whether an arm that no safeguard compares has an unknown outcome."""
    measured = (*decision._COMPARED, decision._DELAY)
    return any(arm["rates"][name]["reason"] == "measure_unknown" for arm in arms
               if arm["arm_id"] not in set(compared) for name in measured)


def _least_harm(arm: Json) -> Fraction:
    """Return the share of blocks with confirmed harm."""
    return Fraction(arm["harmed"], arm["blocks"])


def _most_harm(arm: Json) -> Fraction:
    """Return the share of harmed blocks when every unknown count hides a harm."""
    return Fraction(arm["harmed"] + arm["unknown"], arm["blocks"])


def _permitted_harm(claim: str, control: Json) -> Fraction:
    """Return the share of harmed blocks that a hard safeguard permits an arm."""
    return _most_harm(control) if claim == planning._COMPARATIVE else Fraction(0)


def _hard_losses(harm: list[Json], safeguards: list[Json], roles: list[Json],
                 control: str) -> list[Json]:
    """Name every arm with a confirmed loss under a hard safeguard.

    An absolute claim permits no harm. A comparative one permits the share that the control
    may have at most, so it can never blame the control. An unknown count is no loss here,
    but `unknown_harm` names it and it withholds support.
    """
    claims = {item["safeguard_id"]: item["claim"] for item in safeguards if item["hard"]}
    losses = []
    for row in harm:
        name, arms = row["safeguard_id"], {arm["arm_id"]: arm for arm in row["arms"]}
        if name in claims:
            permitted = _permitted_harm(claims[name], arms[control])
            losses += [{**role, "safeguard_id": name} for role in roles
                       if _least_harm(arms[role["arm_id"]]) > permitted]
    return sorted(losses, key=canonical_json)


def _without_allocations(finished: Json) -> set[str]:
    """Return the IDs of all expenses that end in no row and in no arm."""
    gaps = {gap["kind"]: gap["ids"] for gap in finished["gaps"]}
    disputed = [item["id"] for item in finished["conflicts"] if item["kind"] == "expense_identity"]
    return {*finished["unresolved_expense_ids"], *finished["unallocated_expense_ids"], *disputed,
            *gaps.get(ledger._WITHHELD["unlisted"], [])}


def _ledger_expenses(finished: Json) -> set[str]:
    """Return the ID of every expense that a ledger shows, wherever it ends."""
    return {*chain(*(row["expense_ids"] for row in finished["rows"])),
            *finished["investment"]["expense_ids"], *_without_allocations(finished)}


def _proof_users(finished: Json) -> dict[str, set[str]]:
    """Return the assignments of every digest that an accepted decision of a ledger names."""
    users: dict[str, set[str]] = defaultdict(set)
    for row in finished["rows"]:
        for settled in row["decisions"].values():
            if settled["state"] == "accepted":
                for digest in settled["evidence"]:
                    users[digest].add(row["assignment_id"])
    return users


def _evidence_ids(finished: Json, sets: list[Json]) -> list[str]:
    """Name the evidence of a trial. An expense is named too when its ID holds the project."""
    return sorted({*_proof_users(finished), *(found["input_digest"] for found in sets),
                   *filter(ledger.is_delivery_expense, _ledger_expenses(finished))})


def _deliveries(sets: list[Json], finished: Json, strata: dict[str, str]) -> Json:
    """Join the shown sets to the ledger and count their flags in every arm and stratum.

    `strata` names the stratum of every assignment.
    """
    by_name: dict[str, list[Json]] = {name: [] for name in strata}
    for found in sets:
        for name in found["assignment_ids"]:
            by_name[name].append(found)
    groups: dict[tuple[str, str], list[str]] = defaultdict(list)
    for row in finished["rows"]:
        groups[row["arm_id"], strata[row["assignment_id"]]].append(row["assignment_id"])
    booked = {name for found in sets for name in found["expense_ids"]}
    idle = {row["assignment_id"] for row in finished["rows"]
            if row["cost_state"] == "verified_zero"}

    def flags(names: list[str]) -> list[Json]:
        counts = Counter(flag for name in names for flag in {
            (flag["kind"], flag["name"]) for found in by_name[name] for flag in found["flags"]})
        return [{"kind": kind, "name": flag, "assignments": count}
                for (kind, flag), count in sorted(counts.items())]

    return {"sets": sets, "missing": {
        "expense_ids": sorted(name for name in _ledger_expenses(finished) - booked
                              if ledger.is_delivery_expense(name)),
        "assignment_ids": sorted(name for name, found in by_name.items()
                                 if sets and not found and name not in idle)},
        "strata": [{"arm_id": arm, "stratum_id": stratum, "assigned": len(names),
                    "delivered": sum(bool(by_name[name]) for name in names),
                    "incomplete": sum(any(not found["complete"] for found in by_name[name])
                                      for name in names), "flags": flags(names)}
                   for (arm, stratum), names in sorted(groups.items())]}


def _delivery_flags(shown: Json) -> dict[str, bool]:
    return {"delivery_incomplete": any(not found["complete"] for found in shown["sets"]),
            "delivery_missing": any(shown["missing"].values())}


def _harm_state(control: Json, candidate: Json) -> str:
    """Compare two arms. Only a difference that no unknown count can change is a state."""
    if not control["blocks"] or not candidate["blocks"]:
        return decision._UNKNOWN
    if _least_harm(candidate) > _most_harm(control):
        return decision._WORSE
    is_kept = _most_harm(candidate) <= _least_harm(control)
    return decision._KEPT if is_kept else decision._UNKNOWN


def _compare_harm(rows: list[Json], control: str, candidate: str) -> Json:
    """Judge the harm of the candidate against that of the control under every safeguard."""
    judged = []
    losing: set[str] = set()
    for row in rows:
        arms = {arm["arm_id"]: arm for arm in row["arms"]}
        losing |= {first["cell_id"] for first, second in zip(
            arms[control]["cells"], arms[candidate]["cells"])
            if _harm_state(first, second) == decision._WORSE}
        judged.append({"safeguard_id": row["safeguard_id"], "arms": row["arms"],
                       "state": _harm_state(arms[control], arms[candidate])})
    is_worse = any(row["state"] == decision._WORSE for row in judged)
    return {"gate": _gate([decision._WORSE_SAFEGUARD] if is_worse else []),
            "losing_cells": sorted(losing), "safeguards": judged}


def _safeguards_gate(comparison: Json, harm: Json) -> Json:
    """Join the rates of the outcomes and the harm to the one gate of the verdict."""
    return _gate([*comparison["gate"]["reasons"], *harm["gate"]["reasons"]])


def _losing_cells(sensitivity: Json, comparison: Json, harm: Json) -> list[str]:
    """List every cell that loses savings in any case, has a worse safeguard or more harm."""
    return sorted({*chain(*(part["losing_cells"] for part in (sensitivity, comparison, harm)))})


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


def _check_size(plan: Json) -> None:
    """Bound the plan before its register and its orders are listed."""
    _require(len(plan["arms"]) <= MAX_ARMS and len(plan["cells"]) <= MAX_CELLS, "work_limit")


def _budget(plan: Json) -> str:
    """Return the smaller budget of the plan and of its authority."""
    return min(plan["limits"]["budget"], plan["authority"]["budget"], key=statistics._amount)


def _check_limits(plan: Json, calibration: Json | None) -> None:
    """Bound every estimate, every simulation and every safeguard before the first one runs."""
    frozen, limit = plan["statistics"], statistics._amount(_budget(plan))
    blocks = max(len(plan["blocks"]), len(calibration["blocks"]) if calibration else 0)
    planning._bound(frozen["draws"] * blocks, planning.ARCHIVE_LIMIT)
    planning._check_frozen(frozen)
    planning._bound_sizing(frozen, [size for size in frozen["sizes"]
                                    if planning._cost(size) <= limit], len(plan["cells"]))
    for claim in planning._claims(plan["safeguards"]):
        planning._needed_units(claim)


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
    _require(plan is None or (_subject(plan).items() <= report["facts"]["subject"].items()
                              and _frozen(plan).items() <= report.items()),
             "a replication contradicts its plan")
    _require(contract._instant(item["registered_at"]) <= contract._instant(report["cutoff"]),
             "a replication was registered after its result")


def _requested_tasks(request: Json) -> dict[str, str]:
    """Return the task of every assignment of the plan and of all requested repeats."""
    plan = request["plan"]
    repeated = {item["block_id"] for item in request["repeats"]}
    rows = chain(protocol.build_register(plan)["rows"],
                 *(protocol._repeat_rows(plan, block) for block in sorted(repeated)))
    return {row["assignment_id"]: row["task_id"] for row in rows}


def _check_delivery_sets(request: Json) -> None:
    """Check every finished set and refuse a second source of its expenses."""
    rows, tasks = delivery._records(request["delivery_sets"]), _requested_tasks(request)
    expenses = list(chain(*map(ledger.expenses_of_delivery, rows)))
    digests = delivery._unique((row["set"]["input_digest"] for row in rows),
                               "a delivery is given twice")
    _require(all(row["set"]["project_id"] == request["plan"]["project_id"] for row in rows),
             "a delivery describes another project")
    _require(all(tasks.get(name, row["set"]["task_id"]) == row["set"]["task_id"]
                 for row in rows for name in row["assignment_ids"]),
             "a delivery describes another task")
    given = request["ledger_input"]["expenses"]
    names = {expense["expense_id"] for expense in expenses}
    _require(not any(expense["expense_id"] in names or expense["source_digest"] in digests
                     for expense in given), "an expense of a delivery has two sources")


def _joined_request(request: Json) -> Json:
    """Return the request with the expenses of its deliveries among those of the ledger."""
    given = request["ledger_input"]
    booked = chain(*map(ledger.expenses_of_delivery, request["delivery_sets"]))
    return {**request, "ledger_input": {**given, "expenses": [*given["expenses"], *booked]}}


def _check_charges(entries: list[Json], expenses: list[Json]) -> None:
    """Require the purpose and the amount of the ledger for every known charge of its expenses.

    The text of the refusal is fixed, because an amount or an ID could be private.
    """
    claims: dict[str, list[Json]] = defaultdict(list)
    for expense in expenses:
        claims[expense["expense_id"]].append(expense)
    for entry in entries:
        amount = _read(entry["amount"])
        if entry["kind"] not in planning._CHARGES or amount is None:
            continue
        for expense in claims[entry["entry_id"]]:
            costs = {delivery._basis(cost): _read({name: cost[name] for name in (
                "value", "reason")}) for cost in expense["costs"]}
            _require((entry["kind"], amount) == (
                expense["purpose"], costs.get((entry["basis"], entry["unit"]))),
                "a realized charge contradicts the ledger")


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
    _check_size(plan)
    contract._hash(request["register_digest"])
    _require(request["register_digest"] == contract.content_id(protocol.build_register(plan)),
             "the register is not that of the plan")
    _check_calibration(request["calibration"], plan)
    _check_limits(plan, request["calibration"])
    _check_ledger_input(request["ledger_input"], plan)
    _check_outcomes(request["outcomes"], plan)
    listed = _check_rows(request["exposure"],
                         {"assignment_id", "cache", "reading_mode", "position"})
    protocol._checked_exposure(request["exposure"], listed)
    _check_coverage(request["coverage"])
    _check_repeats(request["repeats"], plan)
    _check_delivery_sets(request)
    protocol._checked_history(plan, request["history"])
    _check_rows(request["replications"], _REPLICATION_FIELDS, "replication_id")
    for item in request["replications"]:
        _check_replication(item)
    decision.check_channel(request["channel"], request["ledger_input"]["cutoff"], False)
    decision.feedback_value(request["audit"])
    planning.realized_net(request["realized"], basis=plan["contrast"]["basis"],
                          unit=plan["contrast"]["unit"])
    _check_charges(request["realized"], _joined_request(request)["ledger_input"]["expenses"])
    _check_recomputation(request["recomputation"])


# Time

def _moment(timestamp: str) -> Fraction:
    """Return the exact seconds of a timestamp, however many places its fraction has."""
    whole, fraction = contract._instant(timestamp)
    seconds = (datetime.fromisoformat(whole) - _EPOCH) // timedelta(seconds=1)
    return seconds + Fraction(f"0.{fraction or 0}")


def _follow_up_length(terms: Json) -> Fraction:
    """Return the longest frozen follow-up of a comparison in seconds."""
    lengths = [terms["follow_up_ms"], *(item["follow_up_ms"] for item in terms["safeguards"])]
    return Fraction(max(lengths), 1000)


# Statements about groups of records

_GROUPS = ("outcomes", "deliveries", "events", "critical_failures", "exposure", "controls",
           "comparisons", "audit", "delivery_sets")
# Every reason beside missing and extra IDs that makes the evidence incomplete
_FLAGS = {"ledger_incomplete", "outcome_differs", "outcome_unknown", "harm_unknown",
          "repeat_refused", "follow_up_incomplete", "work_before_plan", "authority_unverified",
          "delivery_incomplete", "delivery_missing", "proof_shared",
          *(f"{name}_unverified" for name in _GROUPS)}


def _statements(request: Json) -> Json:
    """Return the content of every group whose records have no evidence of their own.

    The rows have the canonical order, so equal evidence gives equal statements. The rows
    themselves are exact, because a comparison holds finished records.
    """
    given, audit = request["outcomes"], request["audit"]
    groups = (given["rows"], given["deliveries"], given["events"], given["critical_failures"],
              request["exposure"], request["plan"]["controls"], request["coverage"]["comparisons"])
    # A set is a finished record too. Its assignments and bookings are rows of the caller.
    sets = [{**row, **{name: sorted(row[name], key=canonical_json)
                       for name in ("assignment_ids", "expenses")}}
            for row in request["delivery_sets"]]
    contents = [*(sorted(rows, key=canonical_json) for rows in groups),
                {**audit, "levels": sorted(audit["levels"], key=canonical_json)},
                sorted(sets, key=canonical_json)]
    return dict(zip(_GROUPS, contents))


def _unverified(request: Json, verify: Verifier) -> list[str]:
    """Ask once about every group. Return a flag for each refused one."""
    digest = protocol.plan_digest(request["plan"])
    asked = {name: {"schema_version": 1, "kind": "economics_statement", "plan_digest": digest,
                    "group": name, "content": content}
             for name, content in _statements(request).items()}
    return [f"{name}_unverified" for name, record in asked.items() if not verify(record)]


# Signs of work

# What one record says: an assignment or result, whether it shows work, and its time or None
_Sign = tuple[str, bool, str | None]


def _is_positive(amount: str | None) -> bool:
    """Tell whether an amount is above zero. An unknown one shows nothing by itself."""
    return amount is not None and statistics._amount(amount) > 0


def _expense_signs(row: Json) -> list[_Sign]:
    has_cost = any(_is_positive(cost["value"]) for cost in row["costs"])
    return [(share["assignment_id"], has_cost, row["observed_at"])
            for share in row["allocations"]["value"] or []]


def _measure_signs(row: Json) -> list[_Sign]:
    return [(row["assignment_id"], _is_positive(row["quantity"]["value"]), row["observed_at"])]


def _decision_signs(row: Json) -> list[_Sign]:
    """A result that never came can be rejected or left open, so only other states show work."""
    return [(row["result_id"], row["state"] in ledger.WORK_STATES, row["observed_at"])]


def _outcome_signs(row: Json) -> list[_Sign]:
    """A seeded defect belongs to the task, and the end of the follow-up to the series."""
    fields = ("started", *decision._WORK, "required_approvals", "unscheduled_help")
    return [(row["assignment_id"], any(row[field]["value"] for field in fields), None)]


def _delivery_signs(row: Json) -> list[_Sign]:
    """A delivery is work, also when its revision is unknown."""
    return [(row["assignment_id"], True, None)]


def _event_signs(row: Json) -> list[_Sign]:
    return [(row["assignment_id"], bool(row["events"]["value"]), None)]


def _failure_signs(row: Json) -> list[_Sign]:
    return [(row["assignment_id"], True, None)]


def _coverage_signs(row: Json) -> list[_Sign]:
    """Only a check before the work that knows no delivered revision shows no work."""
    record = row["record"]
    is_early = record["check"] == "before" and record["delivered_revision"]["value"] is None
    return [(row["assignment_id"], not is_early, record["cutoff"])]


# Every kind of record that can show the work of an assignment, by its place in the request
_WORK_SIGNS: dict[str, Callable[[Json], list[_Sign]]] = {
    "ledger_input.expenses": _expense_signs, "ledger_input.measures": _measure_signs,
    "ledger_input.decisions": _decision_signs, "outcomes.rows": _outcome_signs,
    "outcomes.deliveries": _delivery_signs, "outcomes.events": _event_signs,
    "outcomes.critical_failures": _failure_signs, "coverage.records": _coverage_signs}
# Every other kind that names an assignment, and why it shows no work
_NO_WORK = {
    "ledger_input.assignments": "The list repeats the register.",
    "ledger_input.nonstarts": "It is the claim that there was no work.",
    "exposure": "It describes the setting that an assignment has also without a start.",
    "delivery_sets": "Its expenses count as expenses, and it does not say whose attempt it has.",
    "coverage.comparisons": "It needs the coverage records of both assignments, which count."}


def _work_records(request: Json, rows: Json) -> dict[str, list[_Sign]]:
    """Collect for every assignment what all records say about its work."""
    names = {row[field]: name for name, row in rows.items()
             for field in ("assignment_id", "result_id")}
    found: dict[str, list[_Sign]] = {name: [] for name in rows}
    for kind, read in _WORK_SIGNS.items():
        part, field = kind.split(".")
        for record in request[part][field]:
            for sign in read(record):
                if sign[0] in names:
                    found[names[sign[0]]].append(sign)
    return found


def _is_trial_cost(row: Json, registered: set[str]) -> bool:
    """Tell whether an expense belongs to the whole trial and not to the work of some results."""
    shares = {share["assignment_id"] for share in row["allocations"]["value"] or []}
    return row["purpose"] == "one_time" or registered <= shares


def _observed_times(request: Json, rows: Json, registered: set[str]) -> Iterator[str | None]:
    """Yield the time of every observation except the costs of the whole trial."""
    given = request["ledger_input"]
    own = [row for row in given["expenses"] if not _is_trial_cost(row, registered)]
    work = _work_records({**request, "ledger_input": {**given, "expenses": own}}, rows)
    yield from (time for signs in work.values() for _, _, time in signs)
    # These records show no work or have a time of another kind.
    yield from (row["observed_at"] for row in given["nonstarts"])
    yield from (row["follow_up_end"]["value"] for row in request["outcomes"]["rows"])
    yield from (row["requested_at"] for row in request["repeats"])
    baselines = [row["comparison"]["baseline"] for row in request["coverage"]["comparisons"]]
    yield from (item["work_started_at"] for item in baselines if item is not None)


# Assignments of the plan

def _cell_digest(cell: Json) -> str:
    """Name a cell by its joint key, because two plans can use one ID for different work."""
    return cast(str, contract.content_id({name: cell[name] for name in protocol._CELL_KEY}))


def _comparison(plan: Json) -> Json:
    """Return the frozen terms that decide support. A replication must not tune any of them.

    Tasks, names of arms, seed, sizes, budget, dates and the economy of a project are no part.
    """
    contrast, frozen = plan["contrast"], plan["statistics"]
    return {**{name: contrast[name] for name in ("basis", "unit", "look")},
            **{name: frozen[name] for name in ("draws", "simulations", "target_power")},
            "safeguards": sorted(plan["safeguards"], key=lambda item: item["safeguard_id"]),
            "max_mean_delay_ms": plan["limits"]["max_mean_delay_ms"],
            "follow_up_ms": plan["follow_up"]["duration_ms"]}


def _frozen(plan: Json) -> Json:
    """Return what the report shows of the frozen content, which every revision keeps."""
    return {"frozen_at": plan["frozen_at"], "frozen_digest": protocol.frozen_digest(plan)}


def _subject(plan: Json) -> Json:
    releases = {arm["arm_id"]: arm["release_digest"] for arm in plan["arms"]}
    return {"project_id": plan["project_id"], "authority_digest": plan["authority"]["digest"],
            "candidate_digest": releases[plan["contrast"]["candidate"]],
            "control_digest": releases[plan["contrast"]["control"]],
            "comparison_digest": contract.content_id(_comparison(plan)),
            "holdout_family": plan["holdout"]["family"],
            "cells": sorted(map(_cell_digest, plan["cells"]))}


def _earlier_families(history: list[Json]) -> list[str]:
    """Name every holdout family of an earlier trial, also of one that is not verified."""
    return sorted({row["holdout_family"] for row in history})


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
        self.is_authorized = verify(plan["authority"])
        self._add_repeats(requests, verify)
        self.rows = {row["assignment_id"]: row for row in (*self.register["rows"], *self.repeats)}

    def _add_repeats(self, requests: list[Json], verify: Verifier) -> None:
        """Derive the rows of every permitted repeat in the order of the requests in time."""
        def is_verified(record: Json) -> bool:
            # The one answer about the authority serves every request.
            is_known = record == self.plan["authority"]
            return self.is_authorized if is_known else verify(record)

        for item in sorted(requests, key=lambda item: (contract._instant(item["requested_at"]),
                                                       contract.canonical_bytes(item))):
            result = protocol.plan_repeat(self.plan, item, is_verified, self.repeats)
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
        self.harm = self._harm()
        self.failures = self._failures(given["critical_failures"])
        self.records = {name: row["record"]
                        for name, row in self._join(request["coverage"]["records"]).items()}
        self.sharing = self._sharing(request["ledger_input"]["decisions"])
        self.proofs = self._proofs()
        self.ledger = self._ledger(request["ledger_input"])
        self.deliveries = self._delivery_part(request["delivery_sets"])
        self.amounts = _Amounts(self.ledger)
        self.entries = self.amounts.entries
        self.work = _work_records(request, trial.rows)
        registered = {row["assignment_id"] for row in trial.register["rows"]}
        frozen = _moment(trial.plan["frozen_at"])
        self.is_older = any(time is not None and _moment(time) < frozen for time in
                            _observed_times(request, trial.rows, registered))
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
                 "cell_id": row["cell_id"],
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

    def _sharing(self, decisions: list[Json]) -> set[str]:
        """Return the assignments that name a proof of another one.

        Neither of them can count, because nothing shows whose proof it is. An acceptance that
        a later decision replaces has used its proof too.
        """
        results = {row["result_id"]: name for name, row in self.trial.rows.items()}
        users: dict[str, set[str]] = defaultdict(set)
        for name, record in self.records.items():
            users[record["record_digest"]].add(name)
        for item in decisions:
            if item["state"] == "accepted" and item["result_id"] in results:
                users[item["evidence_digest"]].add(results[item["result_id"]])
        sharing = set(chain(*(names for names in users.values() if len(names) > 1)))
        self.exclusions += [_exclusion("proof", name, [_SHARED]) for name in sorted(sharing)]
        self.unproven = {self.trial.rows[name]["result_id"] for name in sharing}
        return sharing

    def _delivery_part(self, rows: list[Json]) -> Json:
        """Show every set with its registered assignments and the kinds and names of its flags."""
        sets = []
        for row in rows:
            named, found = set(row["assignment_ids"]), row["set"]
            self.extra |= named - self.trial.rows.keys()
            flags = {(flag["kind"], flag["name"]) for flag in found["flags"]}
            sets.append({
                "input_digest": found["input_digest"], "task_id": found["task_id"],
                "assignment_ids": sorted(named & self.trial.rows.keys()),
                "expense_ids": sorted(item["expense_id"] for item in found["expenses"]),
                "complete": found["complete"],
                "flags": [{"kind": kind, "name": name} for kind, name in sorted(flags)]})
        return _deliveries(sorted(sets, key=lambda item: cast(str, item["input_digest"])),
                           self.ledger, {name: row["stratum_id"]
                                         for name, row in self.trial.rows.items()})

    def _is_evidence(self, record: Json) -> Any:
        """Verify a ledger record. A procedural acceptance must also name its proof."""
        if record.get("result_id") in self.unproven and record["state"] == "accepted":
            return False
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

    def _pairs(self, comparisons: list[Json]) -> list[Json]:
        """Compare every matched pair. Only a pair with two accepted results is judged."""
        matched, results = _matched(self.trial.rows.values(), **self.trial.compared), {}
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
        """Name every incomplete part of the joined records beside missing and extra IDs."""
        return _applying({
            "ledger_incomplete": not self.ledger["complete"],
            "outcome_differs": any(map(self._differs, self.outcomes)),
            "harm_unknown": bool(self.unknown_harm()),
            "repeat_refused": bool(self.trial.refused), "proof_shared": bool(self.sharing),
            **_delivery_flags(self.deliveries), "work_before_plan": self.is_older,
            "follow_up_incomplete": not self._is_followed(follow_up["value"])})

    def _differs(self, row: Json) -> bool:
        """Tell whether an outcome contradicts the ledger or shows work without a start."""
        name = row["assignment_id"]
        entry = self.entries[name]
        if row["accepted"]["value"] not in (None, entry["accepted"]):
            return True
        is_idle = row["started"]["value"] is False or entry["cost_state"] == "verified_zero"
        return is_idle and any(shows_work for _, shows_work, _ in self.work[name])

    def _is_followed(self, end: str | None) -> bool:
        """Tell whether the common follow-up has its frozen length after all work.

        It starts with the frozen plan or with the last work, whichever is later, and it ends
        before the cutoff. Work without a known time leaves it incomplete.
        """
        if end is None or _moment(end) > _moment(self.cutoff):
            return False
        times = [[time for _, _, time in self.work[name] if time is not None]
                 for name, entry in self.entries.items() if entry["cost_state"] != "verified_zero"]
        begin = max(map(_moment, (self.trial.plan["frozen_at"], *chain(*times))))
        return all(times) and _moment(end) - begin >= _follow_up_length(
            _comparison(self.trial.plan))

    def unknown_harm(self) -> list[Json]:
        """Name every safeguard and arm with a missing or unknown count of harm."""
        found = {(row["safeguard_id"], row["arm_id"]) for row in self.events
                 if row["events"]["value"] is None}
        return [{"safeguard_id": safeguard, "arm_id": arm} for safeguard, arm in sorted(found)]

    def _harm(self) -> list[Json]:
        """Count the blocks with confirmed and with open harm in every arm and in its cells."""
        counts: dict[tuple[str, ...], dict[str, list[int | None]]] = defaultdict(
            lambda: defaultdict(list))
        for row in self.events:
            place = row["safeguard_id"], row["arm_id"]
            for key in (place, (*place, row["cell_id"])):
                counts[key][row["block_id"]].append(row["events"]["value"])

        def shown(*key: str) -> Json:
            blocks = counts[key].values()
            return {"blocks": len(blocks), "harmed": sum(map(any, blocks)),
                    "unknown": sum(None in block and not any(block) for block in blocks)}

        return [{"safeguard_id": name, "arms": [
            {"arm_id": arm, **shown(name, arm), "cells": [
                {"cell_id": cell, **shown(name, arm, cell)} for cell in sorted(self.trial.weights)]}
            for arm in self.trial.roles]} for name in sorted({key[0] for key in counts})]

    def hard_losses(self) -> list[Json]:
        return _hard_losses(self.harm, self.trial.plan["safeguards"], self.trial.role_rows(),
                            self.trial.control)


# Table, statistics and planning

class _Results:
    """The amounts of a trial as the statistics and the planning part return them."""

    def __init__(self, trial: _Trial, evidence: _Evidence, calibration: Json | None) -> None:
        self.trial, self.evidence = trial, evidence
        self.amounts = evidence.amounts
        self.unknown = self.amounts.unknown
        self.investment = _total(evidence.ledger["investment"]["costs"], trial.basis)
        self.blocks = self._blocks()
        self.table = _table_of(self.blocks, list(trial.roles), trial.weights,
                               trial.plan["minimum_blocks"]) if self.unknown is None else None
        self.estimate = self._estimate()
        self.ordinary = self.table if calibration is None else calibration
        self.planning = self._planning()

    def _blocks(self) -> list[Json]:
        """Sum assignments, acceptances and costs of every block, arm and cell."""
        groups: dict[str, dict[tuple[str, str], list[str]]] = defaultdict(
            lambda: defaultdict(list))
        strata = {}
        for name, row in self.trial.rows.items():
            groups[row["block_id"]][row["arm_id"], row["cell_id"]].append(name)
            strata[row["block_id"]] = row["stratum_id"]
        return [{"block_id": block, "stratum_id": strata[block], "rows": [
            {"arm_id": arm, "cell_id": cell, **self.amounts.sums(arm, names)}
            for (arm, cell), names in sorted(groups[block].items())]} for block in sorted(groups)]

    def _estimate(self) -> Json:
        roles = self.trial.roles
        shadow = next((arm for arm, role in roles.items() if role == "shadow"), None)
        if self.table is not None:
            return cast(Json, statistics.estimate_savings(
                self.table, **self.trial.compared, **self.trial.resampling, shadow=shadow))
        return _withheld_estimate(list(roles), self.trial.weights, len(self.blocks),
                                  cast(str, self.unknown))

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
        # The limits of a safeguard hold for whole blocks and know no cell.
        events = [{name: value for name, value in row.items() if name != "cell_id"}
                  for row in self.evidence.events]
        return {"calibration": calibration, "threshold": threshold,
                "sensitivity": self._sensitivity(pair, booked),
                "sizing": self._sizing(pair, threshold["h"]),
                "precision": planning.check_precision(
                    plan["safeguards"], events, **self.trial.compared)}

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
        budget = _budget(plan)
        simulated = planning.simulate_sizes(self.ordinary, frozen, **pair, effect=effect, h=h,
                                            budget=budget)
        selection = planning.select_size(frozen, simulated, budget=budget,
                                         minimum_blocks=plan["minimum_blocks"],
                                         safeguards=plan["safeguards"])
        allocations = {size["size_id"]: size["allocation"] for size in frozen["sizes"]}
        return {"simulated": simulated, "selection": selection,
                "gate": _sizing_gate(selection, allocations, self.blocks)}


# Input digest and recomputation

def _without_order(value: Any) -> Any:
    """Sort every list by its canonical bytes. The result serves only as input of a digest."""
    if isinstance(value, dict):
        return {key: _without_order(item) for key, item in value.items()}
    if isinstance(value, list):
        return sorted(map(_without_order, value), key=canonical_json)
    return value


def _without_times(value: Any, deciding: Callable[[Fraction], Json]) -> Any:
    """Keep of an observation time only what decides."""
    if isinstance(value, dict):
        return {key: deciding(_moment(item)) if key == "observed_at"
                else _without_times(item, deciding) for key, item in value.items()}
    if isinstance(value, list):
        return [_without_times(item, deciding) for item in value]
    return value


def _input_digest(request: Json) -> str:
    """Name the input without its order, observation times and the recomputation.

    The recomputation names this digest, so it cannot be a part of it.
    """
    given, covered = request["ledger_input"], request["coverage"]
    whole = {name: value for name, value in request.items()
             if name not in ("recomputation", "coverage", "replications", "channel", "plan",
                             "calibration", "ledger_input", "delivery_sets")}
    records = [{**row, "record": row["record"]["record_digest"]} for row in covered["records"]]
    comparisons = [{**row, "comparison": {
        **row["comparison"], "arms": {arm: record["record_digest"] for arm, record
                                      in row["comparison"]["arms"].items()}}}
                   for row in covered["comparisons"]]
    replications = [{**item, "plan": _digested(item["plan"], protocol.plan_digest),
                     "report": _digested(item["report"], contract.content_id)}
                    for item in request["replications"]]
    length = _follow_up_length(_comparison(request["plan"]))
    ends = {row["follow_up_end"]["value"] for row in request["outcomes"]["rows"]} - {None}
    deadlines = [_moment(end) - length for end in ends]
    frozen, cutoff = _moment(request["plan"]["frozen_at"]), _moment(given["cutoff"])

    def deciding(moment: Fraction) -> Json:
        """Compare a time with the plan, the cutoff and the last start of every follow-up."""
        return {"is_early": moment < frozen, "is_late": moment > cutoff,
                "follow_ups": sum(moment <= item for item in deadlines)}

    # The register digest covers the plan, and the plan binds the calibration table.
    return cast(str, contract.content_id({
        **_without_order({**whole, "records": records, "comparisons": comparisons,
                          "replications": replications, "delivery_sets": [
                              {**row, "expenses": _without_times(row["expenses"], deciding)}
                              for row in request["delivery_sets"]],
                          "ledger_input": _without_times(given, deciding)}),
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
    planned = {} if plan is None else _subject(plan)
    reported = {} if report is None else report["facts"]["subject"]
    frozen = {"stage": plan and plan["stage"], "prior_uses": plan and plan["holdout"]["prior_uses"],
              "cells": planned.get("cells"), "holdout_family": planned.get("holdout_family"),
              "control_digest": (planned or reported).get("control_digest"),
              # Without a report nothing is known about what the trial compared and used.
              "earlier_families": reported.get("earlier_families"),
              "comparison_digest": reported.get("comparison_digest"),
              "evidence_ids": reported.get("evidence_ids")}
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

def _populations(trial: _Trial, results: _Results) -> Json:
    tasks: dict[str, set[str]] = defaultdict(set)
    for row in trial.rows.values():
        tasks[row["block_id"]].add(row["task_id"])
    repeats = [{name: row[name] for name in ("assignment_id", "repeat_of")}
               for row in trial.repeats]
    return {**trial.compared,
            "primary": results.amounts.group(trial.role_rows(), trial.rows),
            "tasks": [{"assignment_id": name, **{field: row[field] for field in _TASK_FIELDS}}
                      for name, row in sorted(trial.rows.items())],
            "repeats": sorted(repeats, key=lambda row: row["assignment_id"]),
            "blocks": [{"block_id": block, "task_ids": sorted(tasks[block])}
                       for block in sorted(tasks)]}


def _denominators(trial: _Trial, evidence: _Evidence, results: _Results) -> Json:
    return {"assigned": len(trial.rows),
            "accepted": sum(row["accepted"] for row in evidence.entries.values()),
            "independent_blocks": len(results.blocks), "draws": trial.resampling["draws"],
            "weights": trial.weights, "minimum_blocks": trial.plan["minimum_blocks"],
            "blocks": results.blocks}


def _judgements(trial: _Trial, evidence: _Evidence, results: _Results, request: Json,
                verify: Verifier) -> Json:
    """Ask the parts for every judgement beside the amounts."""
    plan, digest = trial.plan, _input_digest(request)
    comparison = decision.compare_safeguards(
        evidence.outcomes, trial.weights, **trial.compared,
        max_mean_delay_ms=plan["limits"]["max_mean_delay_ms"])
    measured = decision.measure_outcomes(evidence.outcomes, trial.weights)
    is_unknown = _has_unknown_outcome(measured["arms"], trial.compared.values())
    return {
        "controls": protocol.check_controls(plan), "order": protocol.check_order(plan),
        "reading_modes": protocol.check_reading_modes(plan),
        "exposure": protocol.classify_exposure(plan, evidence.exposure, trial.repeats),
        "admitted": protocol.admit_contrast(plan, request["history"], verify),
        "safeguards": comparison, "outcomes": measured,
        "harm": _compare_harm(evidence.harm, **trial.compared),
        "flags": sorted([*evidence.flags(comparison["follow_up_end"]),
                         *(["outcome_unknown"] if is_unknown else []),
                         *([] if trial.is_authorized else ["authority_unverified"]),
                         *_unverified(request, verify)]),
        "input_digest": digest, "earlier_families": _earlier_families(request["history"]),
        "recomputation": _recomputation(request["recomputation"], digest, results, verify),
        "channel": _channel(request["channel"], evidence.cutoff, verify),
        "replications": [_replication(item, verify) for item in sorted(
            request["replications"], key=lambda item: item["replication_id"])]}


def _gates(evidence: _Evidence, results: _Results, judged: Json) -> Json:
    """Return all gates of the verdict. Every stage has all of them."""
    names = ("controls", "order", "reading_modes", "exposure", "recomputation")
    return {**{name: judged[name]["gate"] for name in names}, **judged["admitted"],
            **{name: results.planning[name]["gate"] for name in _PLANNING_GATES},
            "safeguards": _safeguards_gate(judged["safeguards"], judged["harm"]),
            "interval": _interval_gate(results.estimate),
            "cost_basis": _cost_gate(evidence.ledger),
            "obligations": _pairs_gate(evidence.pairs)}


def _facts(trial: _Trial, evidence: _Evidence, results: _Results, judged: Json) -> Json:
    """Return the input of the verdict."""
    accepted = {arm["arm_id"]: arm["accepted"] for arm in evidence.ledger["arms"]}
    sensitivity, comparison = results.planning["sensitivity"], judged["safeguards"]
    return {
        "stage": trial.plan["stage"],
        "evidence": {"complete": not judged["flags"],
                     "missing_ids": sorted(evidence.missing),
                     "extra_ids": sorted(evidence.extra)},
        "accepted": [{**arm, "count": accepted[arm["arm_id"]]} for arm in trial.role_rows()],
        "gates": _gates(evidence, results, judged), "hard_losses": evidence.hard_losses(),
        "critical_failures": evidence.failures,
        "losing_cells": _losing_cells(sensitivity, comparison, judged["harm"]),
        "sign_reversed": sensitivity["sign_reversed"],
        "subject": {**_subject(trial.plan), "earlier_families": judged["earlier_families"],
                    "evidence_ids": _evidence_ids(evidence.ledger, evidence.deliveries["sets"])},
        "replications": judged["replications"],
        "channel_qualified": judged["channel"]["channel_qualified"]}


def _diagnostics(evidence: _Evidence, judged: Json) -> Json:
    names = ("controls", "order", "reading_modes", "recomputation")
    return {**{name: judged[name] for name in names}, "exposure": judged["exposure"]["rows"],
            "evidence_flags": judged["flags"], "unknown_harm": evidence.unknown_harm()}


def build_report(request: Any, verify: Any) -> Json:
    """Join the frozen plan and all records of one series into one `economics_report`."""
    _check_request(request, verify)

    def is_verified(record: Json) -> bool:
        # A copy, so that the verifier cannot change what is judged
        return verify(copy.deepcopy(record)) is True

    trial = _Trial(request["plan"], request["repeats"], is_verified)
    evidence = _Evidence(trial, _joined_request(request), is_verified)
    results = _Results(trial, evidence, request["calibration"])
    judged = _judgements(trial, evidence, results, request, is_verified)
    facts = _facts(trial, evidence, results, judged)
    subject = facts["subject"]
    obligations = {"gate": facts["gates"]["obligations"], "pairs": evidence.pairs}
    report = {
        "schema_version": 1, "kind": "economics_report",
        **{name: trial.plan[name] for name in _OWN_FIELDS},
        "plan_digest": trial.register["plan_digest"], **_frozen(trial.plan),
        "register_digest": request["register_digest"], "input_digest": judged["input_digest"],
        "cutoff": evidence.cutoff, "basis": trial.basis[0], "unit": trial.basis[1],
        "comparison": _comparison(trial.plan), "comparison_digest": subject["comparison_digest"],
        "populations": _populations(trial, results),
        "exposure_groups": {
            name: results.amounts.group(trial.role_rows(), judged["exposure"]["groups"][name])
            for name in EXPOSURES},
        "ledger": evidence.ledger, "deliveries": evidence.deliveries,
        "estimate": results.estimate, "planning": results.planning,
        "safeguards": {
            "outcomes": judged["outcomes"],
            "comparison": judged["safeguards"], "harm": judged["harm"],
            "obligations": obligations},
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


def _check_shown_flag(value: Any) -> None:
    contract._fields(value, {"kind", "name"})
    ledger.check_flag_name(value["kind"], value["name"])


def _deliveries_shape() -> Schema:
    return {
        "sets": _Array({
            "input_digest": _DIGEST, "task_id": _ID, "assignment_ids": _IDS, "expense_ids": _IDS,
            "complete": _boolean, "flags": _Array(_rule(_check_shown_flag))}),
        "missing": {"expense_ids": _IDS, "assignment_ids": _IDS},
        "strata": _Array({
            "arm_id": _ID, "stratum_id": _ID, "assigned": _POSITIVE, "delivered": _COUNT,
            "incomplete": _COUNT, "flags": _Array({
                "kind": _choice(*ledger.FLAG_KINDS), "name": _ID, "assignments": _POSITIVE})})}


def _safeguards_shape() -> Schema:
    arm: dict[str, Schema] = {"assigned": _COUNT,
                              "rates": dict.fromkeys(decision._RATES, _OBSERVED)}
    side = _Nullable(_choice(*coverage.ARMS), False)
    state = _choice(decision._KEPT, decision._WORSE, decision._UNKNOWN)
    return {
        "outcomes": {"follow_up_end": _maybe(_TIME), "arms": _Array(
            {"arm_id": _ID, **arm, "cells": _Array({"cell_id": _ID, **arm})})},
        "comparison": {
            "gate": _GATE, "max_mean_delay_ms": _COUNTED, "follow_up_end": _maybe(_TIME),
            "losing_cells": _IDS, "comparisons": _Array({
                "measure": _choice(*decision._COMPARED, decision._DELAY), "control": _OBSERVED,
                "candidate": _OBSERVED, "state": state})},
        "harm": {"gate": _GATE, "losing_cells": _IDS, "safeguards": _Array({
            "safeguard_id": _ID, "state": state, "arms": _Array({
                "arm_id": _ID, "blocks": _POSITIVE, "harmed": _COUNT, "unknown": _COUNT,
                "cells": _Array({"cell_id": _ID, "blocks": _COUNT, "harmed": _COUNT,
                                 "unknown": _COUNT})})})},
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
        "recomputation": {"differences": _CODES, "gate": _GATE}, "evidence_flags": _CODES,
        "unknown_harm": _Array({"safeguard_id": _ID, "arm_id": _ID})}


def _feedback_shape() -> Schema:
    part: dict[str, Schema] = {"value": _AMOUNT_OR_NULL, "reason": _ID_OR_NULL,
                               "denominator": _COUNT_OR_NULL}
    cost = _Nullable(_rule(statistics._amount), False)
    return {**dict.fromkeys(decision._FEEDBACK_RATES, {**part, "numerator": _COUNT_OR_NULL}),
            "basis": _ID, "unit": _ID,
            "level_costs": _Array({"level": _ID, **part, "numerator": cost})}


_COMPARISON: dict[str, Schema] = {
    "basis": _ID, "unit": _ID, "look": _choice("single"), "draws": _POSITIVE,
    "simulations": _POSITIVE, "target_power": _AMOUNT, "max_mean_delay_ms": _COUNTED,
    "follow_up_ms": _POSITIVE, "safeguards": _rule(planning._claims)}


def _report_shape() -> dict[str, Schema]:
    sums: dict[str, Schema] = {"assigned": _COUNT, "accepted": _COUNT, "cost": _OBSERVED}
    group: Schema = {"assignment_ids": _IDS,
                     "arms": _Array({"arm_id": _ID, "role": _ID, **sums})}
    return {
        "schema_version": _version, "kind": _choice("economics_report"), "series_id": _ID,
        "project_id": _ID, "revision": _POSITIVE, "stage": _ID, "plan_digest": _DIGEST,
        "frozen_at": _TIME, "frozen_digest": _DIGEST,
        "register_digest": _DIGEST, "input_digest": _DIGEST, "cutoff": _TIME, "basis": _ID,
        "unit": _ID, "comparison": _COMPARISON, "comparison_digest": _DIGEST,
        "populations": {
            "control": _ID, "candidate": _ID, "primary": group,
            "tasks": _Array({"assignment_id": _ID, "task_id": _ID, "input_digest": _DIGEST,
                             "repetition": _POSITIVE}),
            "repeats": _Array({"assignment_id": _ID, "repeat_of": _ID}),
            "blocks": _Array({"block_id": _ID, "task_ids": _IDS})},
        "exposure_groups": dict.fromkeys(EXPOSURES, group),
        "ledger": _ledger_shape(), "deliveries": _deliveries_shape(),
        "estimate": _ESTIMATE, "planning": _planning_shape(),
        "safeguards": _safeguards_shape(), "diagnostics": _diagnostics_shape(),
        "feedback": _feedback_shape(),
        "realized": {"basis": _ID, "unit": _ID, "credited": _OBSERVED, "charged": _OBSERVED,
                     "net": _OBSERVED, "effect_ids": _IDS, "expense_ids": _IDS, "gate": _GATE},
        "channel": {"reasons": _CODES, "qualification_digest": _maybe(_DIGEST),
                    "valid_until": _maybe(_TIME)},
        "facts": _DERIVED, **dict.fromkeys(_VERDICT_FIELDS, _DERIVED),
        "denominators": {
            "assigned": _POSITIVE, "accepted": _COUNT, "independent_blocks": _POSITIVE,
            "draws": _POSITIVE, "weights": _by_id(_rule(statistics._amount)),
            "minimum_blocks": _by_id(_POSITIVE), "blocks": _Array({
                "block_id": _ID, "stratum_id": _ID,
                "rows": _Array({"arm_id": _ID, "cell_id": _ID, **sums})})},
        "exclusions": _Array({
            "kind": _choice("assignment", "coverage", "proof", "repeat"), "id": _ID,
            "reasons": _CODES})}


_REPORT = _report_shape()


# Relations inside a finished report

def _same(first: Any, second: Any, message: str) -> None:
    """Compare bytes, because a flag equals the number one."""
    _require(canonical_json(first) == canonical_json(second), message)


class _Shown:
    """A finished report with the values that several relations derive from it."""

    def __init__(self, report: Json) -> None:
        populations, denominators = report["populations"], report["denominators"]
        self.report = report
        self.roles = [{name: row[name] for name in ("arm_id", "role")}
                      for row in report["facts"]["accepted"]]
        self.arms = [row["arm_id"] for row in self.roles]
        self.compared = {name: populations[name] for name in ("control", "candidate")}
        self.weights, self.minimum = denominators["weights"], denominators["minimum_blocks"]
        self.blocks, self.draws = denominators["blocks"], denominators["draws"]
        self.strata = Counter(block["stratum_id"] for block in self.blocks)
        self.amounts = _Amounts(report["ledger"])
        self.names = sorted(self.amounts.entries)
        self.flags = set(report["diagnostics"]["evidence_flags"])
        self.table = None if self.amounts.unknown is not None else _table_of(
            self.blocks, self.arms, self.weights, self.minimum)

    def estimate(self, table: Json) -> Json:
        """Return the estimate of a table. One draw is enough for all values without draws."""
        shadow = next((row["arm_id"] for row in self.roles if row["role"] == "shadow"), None)
        found: Json = statistics.estimate_savings(table, **self.compared, seed=0, draws=1,
                                                  shadow=shadow)
        return {name: value for name, value in found.items()
                if name not in ("interval", "undefined_draws", "archive")}


def _check_series(shown: _Shown) -> None:
    """Require one series, one set of arms, cells, strata and blocks in all parts."""
    report, roles = shown.report, {row["arm_id"]: row["role"] for row in shown.roles}
    facts, denominators, finished = report["facts"], report["denominators"], report["ledger"]
    _require((report["stage"], report["project_id"])
             == (facts["stage"], facts["subject"]["project_id"]),
             "the facts belong to another series")
    _same([finished[name] for name in ("series_id", "cutoff", "basis", "unit")],
          [report[name] for name in ("series_id", "cutoff", "basis", "unit")],
          "the ledger belongs to another series")
    _require(shown.arms == sorted(roles), "a repeated arm")
    _same([[row["arm_id"], row["count"]] for row in facts["accepted"]],
          [[arm["arm_id"], arm["accepted"]] for arm in finished["arms"]],
          "the accepted results differ")
    _require(roles.get(shown.compared["control"]) == "control"
             and roles.get(shown.compared["candidate"]) in ("candidate", "ordinary_repeat"),
             "the compared arms have other roles")
    decision._read_weights(shown.weights)
    cells = shown.weights.keys()
    _require(len(cells) == len(facts["subject"]["cells"]) and cells >= {
        row["cell_id"] for block in shown.blocks for row in block["rows"]}, "the cells differ")
    blocks = [block["block_id"] for block in shown.blocks]
    _require(blocks == sorted(set(blocks))
             == [block["block_id"] for block in report["populations"]["blocks"]],
             "the blocks differ")
    _same([denominators[name] for name in ("assigned", "accepted", "independent_blocks")],
          [len(finished["rows"]), sum(row["accepted"] for row in finished["rows"]), len(blocks)],
          "the denominators differ")
    losses = [*facts["hard_losses"], *facts["critical_failures"]]
    _require(all(roles.get(row["arm_id"]) == row["role"] for row in losses),
             "a loss of an unknown arm")


def _check_terms(shown: _Shown) -> None:
    """Require the terms of the comparison in all parts that use them, and their digest."""
    report, terms = shown.report, shown.report["comparison"]
    sizing = report["planning"]["sizing"]
    names = [item["safeguard_id"] for item in terms["safeguards"]]
    _require(names == sorted(names), "the safeguards are not sorted")
    _require(contract.content_id(terms) == report["comparison_digest"]
             == report["facts"]["subject"]["comparison_digest"],
             "the digest names another comparison")
    used = {"basis": report["basis"], "unit": report["unit"], "draws": shown.draws,
            "max_mean_delay_ms": report["safeguards"]["comparison"]["max_mean_delay_ms"]}
    if sizing["simulated"] is not None and sizing["selection"] is not None:
        used |= {"simulations": sizing["simulated"]["archive"]["simulations"],
                 "target_power": sizing["selection"]["target_power"]}
    _same({name: terms[name] for name in used}, used, "a part uses other terms")


# Relations of the evidence

def _check_evidence(shown: _Shown) -> None:
    """Require every flag that the report itself can show."""
    report, flags = shown.report, shown.flags
    evidence, outcomes = report["facts"]["evidence"], report["safeguards"]["outcomes"]
    exclusions: dict[str, list[str]] = defaultdict(list)
    for row in report["exclusions"]:
        exclusions[row["kind"]].append(row["id"])
        _require(all((row["kind"] == kind) is (row["reasons"] == [reason]) for kind, reason in (
            ("assignment", "not_registered"), ("proof", _SHARED))),
            "an exclusion with another reason")
    _require(evidence["complete"] is (not flags) and flags <= _FLAGS,
             "the evidence contradicts its flags")
    derived = {
        "ledger_incomplete": not report["ledger"]["complete"],
        "harm_unknown": bool(report["diagnostics"]["unknown_harm"]),
        "repeat_refused": bool(exclusions["repeat"]), "proof_shared": bool(exclusions["proof"]),
        **_delivery_flags(report["deliveries"]),
        "outcome_unknown": _has_unknown_outcome(outcomes["arms"], shown.compared.values())}
    _require(all((name in flags) is applies for name, applies in derived.items()),
             "a flag contradicts the records")
    end = outcomes["follow_up_end"]["value"]
    _require("follow_up_incomplete" in flags
             or end is not None and _moment(end) <= _moment(report["cutoff"]),
             "a follow-up without its end")
    _check_frozen_time(shown, end)
    names, extra = set(shown.names), sorted(evidence["extra_ids"])
    _require(set(evidence["missing_ids"]) <= names and not names & set(extra)
             and sorted(exclusions["assignment"]) == extra, "the IDs contradict the exclusions")
    _require(all(name in names and not shown.amounts.entries[name]["accepted"]
                 for name in (*exclusions["coverage"], *exclusions["proof"])),
             "an accepted result without its proof")
    _require(len(set(exclusions["proof"])) != 1, "a shared proof of one result")
    _require(set(exclusions["repeat"]) <= {block["block_id"] for block in shown.blocks}
             and names >= {row[name] for row in report["populations"]["repeats"]
                           for name in ("assignment_id", "repeat_of")}, "an unknown repeat")


def _check_proofs(shown: _Shown) -> None:
    """Require another proof for every accepted decision of another result."""
    _require(all(len(names) == 1 for names in _proof_users(shown.report["ledger"]).values()),
             "one proof for two results")


def _check_evidence_ids(shown: _Shown) -> None:
    """Derive the global evidence of the series again and refuse a local name of another trial."""
    report, facts = shown.report, shown.report["facts"]
    _same(facts["subject"]["evidence_ids"],
          _evidence_ids(report["ledger"], report["deliveries"]["sets"]),
          "the evidence differs from the records")
    _require(all(_is_global(name) for row in facts["replications"]
                 for name in row["evidence_ids"] or ()), "a trial names local evidence")


def _is_global(name: str) -> bool:
    return ledger.is_delivery_expense(name) or contract._HASH.fullmatch(name) is not None


def _check_deliveries(shown: _Shown) -> None:
    """Join the shown sets to the ledger again and derive every count of their flags."""
    report, entries = shown.report, shown.amounts.entries
    part, finished = report["deliveries"], report["ledger"]
    tasks = {row["assignment_id"]: row["task_id"] for row in report["populations"]["tasks"]}
    digests = [found["input_digest"] for found in part["sets"]]
    _require(digests == sorted(set(digests)), "a repeated delivery")
    one_time = {arm["arm_id"]: set(arm["one_time_expense_ids"]) for arm in finished["arms"]}
    listed = _ledger_expenses(finished)
    for found in part["sets"]:
        names, booked = found["assignment_ids"], set(found["expense_ids"])
        flags = [(flag["kind"], flag["name"]) for flag in found["flags"]]
        _require(flags == sorted(set(flags)) and found["complete"] is (not flags),
                 "a delivery contradicts its flags")
        _require(booked <= listed and all(map(ledger.is_delivery_expense, booked)),
                 "a delivery has another expense")
        arms = {entries[name]["arm_id"] for name in names if name in entries}
        _require(all(tasks.get(name) == found["task_id"] for name in names)
                 and all(name in names or not booked & set(row["expense_ids"])
                         for name, row in entries.items())
                 and all(arm in arms or not booked & paid for arm, paid in one_time.items()),
                 "a delivery has another assignment")
    blocks = {task: block["block_id"] for block in report["populations"]["blocks"]
              for task in block["task_ids"]}
    strata = {block["block_id"]: block["stratum_id"] for block in shown.blocks}
    _same(part, _deliveries(part["sets"], finished, {
        name: strata[blocks[task]] for name, task in tasks.items()}),
        "the deliveries contradict their sets")


def _check_frozen_time(shown: _Shown, end: str | None) -> None:
    """Compare the frozen time with the follow-up and with the decisions up to the cutoff."""
    report, flags = shown.report, shown.flags
    frozen = _moment(report["frozen_at"])
    # Only a decision or a nonstart up to the cutoff leaves evidence or a verified zero.
    is_seen = any(row["cost_state"] == "verified_zero"
                  or any(settled["evidence"] for settled in row["decisions"].values())
                  for row in report["ledger"]["rows"])
    is_older = (end is not None and _moment(end) < frozen
                or is_seen and _moment(report["cutoff"]) < frozen)
    _require("work_before_plan" in flags or not is_older, "work before the plan without its flag")
    _require("follow_up_incomplete" in flags or end is not None
             and _moment(end) - frozen >= _follow_up_length(report["comparison"]),
             "a follow-up without its length")


def _check_harm_blocks(shown: _Shown) -> None:
    """Judge the harmed blocks again after a check of their safeguards, arms and numbers."""
    harm = shown.report["safeguards"]["harm"]
    limits = shown.report["planning"]["precision"]["safeguards"]
    _require([row["safeguard_id"] for row in harm["safeguards"]]
             == [row["safeguard_id"] for row in limits], "the harm has other safeguards")
    blocks = Counter(arm for block in shown.blocks
                     for arm in {row["arm_id"] for row in block["rows"]})
    parts = Counter(place for block in shown.blocks
                    for place in {(row["arm_id"], row["cell_id"]) for row in block["rows"]})
    for row in harm["safeguards"]:
        _require([arm["arm_id"] for arm in row["arms"]] == shown.arms, "the harm has other arms")
        _require(all(arm["blocks"] == blocks[arm["arm_id"]]
                     and arm["harmed"] + arm["unknown"] <= arm["blocks"] for arm in row["arms"]),
                 "the harm has other blocks")
        for arm in row["arms"]:
            _require([cell["cell_id"] for cell in arm["cells"]] == sorted(shown.weights),
                     "the harm has other cells")
            _require(all(cell["blocks"] == parts[arm["arm_id"], cell["cell_id"]]
                         and cell["harmed"] + cell["unknown"] <= cell["blocks"]
                         for cell in arm["cells"]), "the harm has other blocks")
    _same(harm, _compare_harm(harm["safeguards"], **shown.compared),
          "a harm contradicts its state")


def _check_harm(shown: _Shown) -> None:
    """Require the same unknown and confirmed harm in the flags, the losses and the limits."""
    _check_harm_blocks(shown)
    report = shown.report
    harm = {row["safeguard_id"]: {arm["arm_id"]: arm for arm in row["arms"]}
            for row in report["safeguards"]["harm"]["safeguards"]}
    safeguards = {row["safeguard_id"]: row
                  for row in report["planning"]["precision"]["safeguards"]}
    unknown = [(row["safeguard_id"], row["arm_id"])
               for row in report["diagnostics"]["unknown_harm"]]
    _require(unknown == sorted(set(unknown)) and all(
        name in safeguards and arm in shown.arms for name, arm in unknown), "an unknown safeguard")
    _require(all((count["value"] is None) is ((name, arm) in unknown)
                 for name, row in safeguards.items() for arm, count in row["events"].items())
             and all((name, arm) in unknown or not any(
                 part["unknown"] for part in (row, *row["cells"]))
                     for name, arms in harm.items() for arm, row in arms.items()),
             "a harm count contradicts its flag")
    _require(all(count["value"] in (None, harm[name][arm]["harmed"])
                 for name, row in safeguards.items() for arm, count in row["events"].items()),
             "a harm count contradicts its limit")
    losses = report["facts"]["hard_losses"]
    expected = _hard_losses(report["safeguards"]["harm"]["safeguards"], _shown_safeguards(shown),
                            shown.roles, shown.compared["control"])
    _require(all(loss in expected for loss in losses), "a loss without its harm")
    _same(losses, expected, "a harm without its loss")
    _require(all(_fits_its_cells(row) for arms in harm.values() for row in arms.values()),
             "the cells contradict the harm of an arm")


def _fits_its_cells(arm: Json) -> bool:
    """Compare the harm of an arm with the least and the most that its cells allow."""
    cells = arm["cells"]
    # A block with several cells is counted in each of them, and once in the arm.
    repeated = sum(cell["blocks"] for cell in cells) - arm["blocks"]
    for total, parts in ((arm["harmed"], [cell["harmed"] for cell in cells]),
                         (arm["harmed"] + arm["unknown"],
                          [cell["harmed"] + cell["unknown"] for cell in cells])):
        if not max(*parts, sum(parts) - repeated) <= total <= sum(parts):
            return False
    return bool(arm["unknown"] <= sum(cell["unknown"] for cell in cells))


# Relations of the ledger

def _added(parts: list[Json]) -> Json:
    """Add amounts of one basis as the ledger does. A known part stays beside a reason."""
    known = [statistics._amount(part["known_amount"]) for part in parts
             if part["known_amount"] is not None]
    reasons = sorted({reason for part in parts for reason in part["reasons"]})
    text = None if reasons and not known else statistics.amount_text(sum(known, Fraction()))
    return {"known_amount": text, "total": None if reasons else text, "reasons": reasons}


def _known_sum(parts: Iterable[Json]) -> Fraction:
    return statistics._amount(_added([{**part, "reasons": []} for part in parts])["known_amount"])


def _check_total(row: Json) -> None:
    """Require a total exactly without a reason, and then the known amount."""
    reasons = _cost_reasons(row)
    _require(row["total"] == (None if reasons else row["known_amount"])
             and (bool(reasons) or row["known_amount"] is not None),
             "a total contradicts its parts")


def _check_price(row: Json, accepted: int) -> None:
    _check_total(row)
    price = (None if row["total"] is None or not accepted else
             statistics.amount_text(statistics._amount(row["total"]) / accepted))
    _require(row["price"] == price and (_NO_RESULTS in row["reasons"]) is (not accepted),
             "a price contradicts its total")


def _check_entry(row: Json, basis: tuple[str, str]) -> None:
    """Check the acceptance, the cost state and the totals of one assignment."""
    for settled in row["decisions"].values():
        _require((settled["state"] == "unresolved") is (settled["reason"] is not None)
                 and (settled["reason"] == ledger._ABSENT) is (not settled["evidence"]),
                 "a decision contradicts its reason")
    _require(row["accepted"] is ledger._is_accepted(row["decisions"]),
             "an acceptance contradicts its decisions")
    for amount in (*row["costs"], *row["measures"]):
        _check_total(amount)
    is_idle = not row["expense_ids"] and all(cost["total"] == "0" for cost in row["costs"])
    works = any(settled["state"] in ledger.WORK_STATES for settled in row["decisions"].values())
    expected = ("unknown" if _in_basis(row["costs"], basis)["total"] is None
                else "verified_zero" if is_idle else "known")
    _require(row["cost_state"] == expected and not (is_idle and works),
             "a cost state contradicts its costs")
    _require(expected != "known" or bool(row["expense_ids"]), "a known cost without an expense")


def _check_ledger(shown: _Shown) -> None:
    """Derive every sum, price and state of the ledger again from its rows."""
    finished = shown.report["ledger"]
    rows, arms, invested = finished["rows"], finished["arms"], finished["investment"]
    names = [row["assignment_id"] for row in rows]
    _require(names == shown.names and len({row["result_id"] for row in rows}) == len(rows),
             "a repeated assignment")
    for row in rows:
        _check_entry(row, shown.amounts.basis)
    keys = [(cost["basis"], cost["unit"]) for cost in invested["costs"]]
    _require(keys == sorted(set(keys)) and all(
        [(cost["basis"], cost["unit"]) for cost in costs] == keys for costs in (
            invested["pilot_spend"], *(row["costs"] for row in rows),
            *(arm[name] for arm in arms for name in ("prices", "full_prices")))),
        "the bases differ")
    for arm in arms:
        _check_arm(arm, [row for row in rows if row["arm_id"] == arm["arm_id"]])
    _check_investment(finished, len(keys))
    _check_measures(finished)
    open_items = ("unresolved_expense_ids", "unallocated_expense_ids", "conflicts", "gaps")
    _require(finished["complete"] is not any(finished[name] for name in open_items),
             "a complete ledger with open items")
    _same(finished["cash_savings"], ledger._cash_savings(arms), "another reason for no cash")


def _check_arm(arm: Json, rows: list[Json]) -> None:
    accepted = sum(row["accepted"] for row in rows)
    expected = {"assigned": len(rows), "accepted": accepted,
                "acceptance": statistics.amount_text(Fraction(accepted, max(len(rows), 1))),
                "expense_ids": sorted({name for row in rows for name in row["expense_ids"]})}
    _same({name: arm[name] for name in expected}, expected, "an arm contradicts its rows")
    _require(not set(arm["one_time_expense_ids"]) & set(arm["expense_ids"]),
             "an expense with two purposes")
    for number, (price, full) in enumerate(zip(arm["prices"], arm["full_prices"])):
        _check_price(price, accepted)
        _check_price(full, accepted)
        added = _added([row["costs"][number] for row in rows])
        # An expense without shares adds its reason to an arm but to no row.
        reasons = set(_cost_reasons(price))
        _require(_known_sum([price]) == _known_sum([added]) and set(added["reasons"]) <= reasons
                 and reasons <= {*added["reasons"], *ledger._WITHHELD.values()},
                 "a price contradicts the rows")
        _require(_known_sum([full]) >= _known_sum([price]) and reasons <= set(full["reasons"]),
                 "a full price below the regular one")


def _check_investment(finished: Json, bases: int) -> None:
    """Require the allocated one-time costs in the full prices and in the pilot spend."""
    arms, invested = finished["arms"], finished["investment"]
    _require(sorted({name for arm in arms for name in arm["one_time_expense_ids"]})
             == invested["expense_ids"], "the investment has other expenses")
    is_placed = not (finished["unresolved_expense_ids"] or finished["unallocated_expense_ids"])
    for number in range(bases):
        cost, spend = (invested[name][number] for name in ("costs", "pilot_spend"))
        _check_total(cost)
        _check_total(spend)
        regular, full = (_known_sum(arm[name][number] for arm in arms)
                         for name in ("prices", "full_prices"))
        spent = _known_sum([spend])
        _require(full - regular == _known_sum([cost]), "the investment contradicts the prices")
        _require(spent == full if is_placed else spent >= full, "the spend contradicts the costs")


def _check_measures(finished: Json) -> None:
    expected = []
    for arm in finished["arms"]:
        rows = [row["measures"] for row in finished["rows"] if row["arm_id"] == arm["arm_id"]]
        _require(len(set(map(len, rows))) == 1, "a measure is missing")
        expected += [{"arm_id": arm["arm_id"], "measure": parts[0]["measure"],
                      "unit": parts[0]["unit"], **_added(list(parts))} for parts in zip(*rows)]
    _same(finished["measures"], expected, "the measures contradict the rows")


def _check_populations(shown: _Shown) -> None:
    """Derive every population from the ledger, and compare the blocks with their sum."""
    report, rows = shown.report, shown.report["diagnostics"]["exposure"]
    primary = report["populations"]["primary"]
    _same(primary, shown.amounts.group(shown.roles, shown.names),
          "the population differs from the ledger")
    arms = {name: row["arm_id"] for name, row in shown.amounts.entries.items()}
    _require(sorted(row["assignment_id"] for row in rows) == shown.names
             and all(arms[row["assignment_id"]] == row["arm_id"] for row in rows),
             "the exposure differs from the ledger")
    for name in EXPOSURES:
        members = [row["assignment_id"] for row in rows if row["group"] == name]
        _same(report["exposure_groups"][name], shown.amounts.group(shown.roles, members),
              "an exposure group differs from its rows")
    for arm in primary["arms"]:
        parts = [row for block in shown.blocks for row in block["rows"]
                 if row["arm_id"] == arm["arm_id"]]
        _same([sum(row[field] for row in parts) for field in ("assigned", "accepted")],
              [arm["assigned"], arm["accepted"]], "the blocks differ from an arm")
        costs = [_read(row["cost"]) for row in parts]
        total = None if None in costs else sum(filter(None, costs), Fraction())
        _require(_read(arm["cost"]) == total, "the costs of an arm differ")


def _check_tasks(shown: _Shown) -> None:
    """Derive the IDs of every assignment and its result again from the task."""
    report, tasks = shown.report, shown.report["populations"]["tasks"]
    series = {name: report[name] for name in ("series_id", "project_id")}
    _require([row["assignment_id"] for row in tasks] == shown.names, "the tasks differ")
    for row in tasks:
        entry = shown.amounts.entries[row["assignment_id"]]
        key = {**series, "arm_id": entry["arm_id"], **{field: row[field] for field in _TASK_FIELDS}}
        _require((entry["assignment_id"], entry["result_id"])
                 == (protocol._identity("a-", "assignment", key),
                     protocol._identity("r-", "result", key)), "an assignment has another task")
    _require(sorted(chain(*(block["task_ids"] for block in report["populations"]["blocks"])))
             == sorted({row["task_id"] for row in tasks}), "the blocks have other tasks")
    _check_block_tasks(shown)


def _joined(rows: list[Json]) -> Json:
    """Add the sums of several cells to the sums of their block, as `_Amounts.sums` does."""
    costs = [row["cost"] for row in rows]
    reasons = [cost["reason"] for cost in costs if cost["value"] is None]
    total = sum((statistics._amount(cost["value"]) for cost in costs
                 if cost["value"] is not None), Fraction())
    return {**{name: sum(row[name] for row in rows) for name in ("assigned", "accepted")},
            "cost": _withheld(min(reasons)) if reasons
            else _known(statistics.amount_text(total))}


def _check_block_tasks(shown: _Shown) -> None:
    """Add the assignments of the tasks of a block again and compare every arm with its rows."""
    arms = {name: row["arm_id"] for name, row in shown.amounts.entries.items()}
    by_task: dict[str, list[str]] = defaultdict(list)
    for row in shown.report["populations"]["tasks"]:
        by_task[row["task_id"]].append(row["assignment_id"])
    for listed, block in zip(shown.report["populations"]["blocks"], shown.blocks):
        members = [name for task in listed["task_ids"] for name in by_task[task]]
        for arm in shown.arms:
            rows = [row for row in block["rows"] if row["arm_id"] == arm]
            names = [name for name in members if arms[name] == arm]
            _require(not (names or rows) or shown.amounts.sums(arm, names) == _joined(rows),
                     "a block has other tasks")


# Relations of the statistics and the planning

def _check_estimate(shown: _Shown) -> None:
    """Derive all prices and savings again. Only the bounds depend on the resampling."""
    estimate = shown.report["estimate"]
    if shown.table is None:
        _same(estimate, _withheld_estimate(shown.arms, shown.weights, len(shown.blocks),
                                           cast(str, shown.amounts.unknown)),
              "an estimate in spite of an unknown cost")
        return
    _require(estimate["archive"] is not None and estimate["undefined_draws"] is not None,
             "an estimate without its draws")
    expected = shown.estimate(shown.table)
    _same({name: estimate[name] for name in expected}, expected,
          "the estimate contradicts the blocks")
    _check_interval(shown, estimate)


def _check_interval(shown: _Shown, part: Json) -> None:
    """Require an interval of the frozen ranks exactly when no reason withholds it."""
    interval, reason = part["interval"]["value"], part["interval"]["reason"]
    short = any(shown.strata[name] < least for name, least in shown.minimum.items())
    faults = [name for name, applies in (
        ("undefined_draw", part["undefined_draws"] > 0), ("stratum_undersized", short),
        ("minimum_missing", not shown.strata.keys() <= shown.minimum.keys())) if applies]
    _require(reason == (faults[0] if faults else None)
             and part["undefined_draws"] <= shown.draws, "an interval contradicts its gate")
    if interval is not None:
        _same([interval[name] for name in ("draws", "lower_rank", "upper_rank")],
              [shown.draws, ceil(Fraction(1, 40) * shown.draws),
               ceil(Fraction(39, 40) * shown.draws)], "an interval of other ranks")
        _require(planning._signed(interval["lower"]) <= planning._signed(interval["upper"]),
                 "the lower bound is above the upper one")


def _check_archives(shown: _Shown) -> None:
    """Require the same seed, draws and blocks in every archive."""
    report, shown_planning = shown.report, shown.report["planning"]
    estimate, calibration = report["estimate"], shown_planning["calibration"]
    simulated = shown_planning["sizing"]["simulated"]
    noise = calibration and calibration["archive"]
    is_drawn = estimate["archive"] is not None and calibration is not None
    _same(shown_planning["sensitivity"]["archives"],
          {"interval": estimate["archive"], "noise": noise} if is_drawn else {},
          "the adverse cases have other draws")
    archives = [item for item in (estimate["archive"], noise, simulated and simulated["archive"])
                if item]
    _require(all(item["draws"] == shown.draws and item["seed"] == archives[0]["seed"]
                 for item in archives), "an archive has other draws")
    blocks: dict[str, list[str]] = defaultdict(list)
    for block in shown.blocks:
        blocks[block["stratum_id"]].append(block["block_id"])
    if estimate["archive"] is not None:
        _require(estimate["archive"]["stream"] == "interval", "an archive of another use")
        _same(estimate["archive"]["strata"], [
            {"stratum_id": name, "block_ids": blocks[name]} for name in sorted(blocks)],
            "an archive has other blocks")
    if calibration is not None:
        listed = [name for stratum in noise["strata"] for name in stratum["block_ids"]]
        _require(noise["stream"] == "noise"
                 and sorted(listed) == [row["block_id"] for row in calibration["gaps"]],
                 "the noise has other blocks")
        _same(simulated and simulated["archive"]["strata"], noise["strata"],
              "the sizing has other blocks")


def _check_calibration_rows(shown: _Shown) -> None:
    """Derive the quantiles of the gaps. The noise itself depends on the resampling."""
    calibration = shown.report["planning"]["calibration"]
    if calibration is None:
        _require(shown.table is None, "known costs without a calibration")
        return
    _require(all(gap["reason"] == (None if gap["value"] is not None else "undefined_price")
                 for gap in calibration["gaps"]), "a gap contradicts its reason")
    gaps = Counter(planning._signed(gap["value"]) for gap in calibration["gaps"]
                   if gap["value"] is not None)
    quantiles = {"lower_quartile": Fraction(1, 4), "median": Fraction(1, 2),
                 "upper_quartile": Fraction(3, 4)}
    undefined = calibration["undefined_draws"]
    expected = {
        **{name: planning._observed(planning._nearest(gaps, share) if gaps
                                    else "no_defined_pairs") for name, share in quantiles.items()},
        "undefined_pairs": len(calibration["gaps"]) - sum(gaps.values()),
        "independent_blocks": len(calibration["gaps"]),
        "rank": planning._rank(planning._TAIL, shown.draws)}
    _same({name: calibration[name] for name in expected}, expected,
          "the calibration contradicts its gaps")
    # The minima of the ordinary pairs are no part of the report, so that fault is as stated.
    stated = calibration["gate"]["reasons"]
    reasons = [name for name, applies in (
        ("undefined_draw", undefined > 0),
        ("stratum_undersized", bool(calibration["undersized_strata"])),
        ("minimum_missing", "minimum_missing" in stated)) if applies]
    _require(set(stated) == set(reasons)
             and calibration["noise"]["reason"] == (reasons[0] if reasons else None)
             and undefined <= shown.draws
             and all(row["blocks"] < row["minimum"] for row in calibration["undersized_strata"]),
             "the noise contradicts its gate")


def _check_threshold(shown: Json, part: Json, noise: Json, booked: Json) -> None:
    """Derive H, net, volume and gate again from the terms that the report shows."""
    expected = planning.threshold(noise=noise, savings=part["savings"],
                                  lower=_bound(part, "lower"), **booked)
    _same(shown, expected, "a threshold contradicts its terms")


def _shown_safeguards(shown: _Shown) -> list[Json]:
    """Return the frozen safeguards, from which every limit follows."""
    return cast(list[Json], shown.report["comparison"]["safeguards"])


def _check_precision(shown: _Shown) -> None:
    """Derive every limit again from the harmed blocks of each arm."""
    precision = shown.report["planning"]["precision"]
    numbers = range(len(shown.blocks))
    observed = [{"safeguard_id": row["safeguard_id"], "arm_id": arm, "block_id": f"b{number}",
                 "events": count if count["value"] is None
                 else _known(int(number < count["value"]))}
                for row in precision["safeguards"] for arm, count in row["events"].items()
                for number in numbers]
    expected = planning.check_precision(_shown_safeguards(shown), observed, **shown.compared)
    _same(precision, expected, "a limit contradicts the harm")


def _check_sizing(shown: _Shown) -> None:
    """Select the size again from the simulated successes."""
    report = shown.report["planning"]
    simulated, selection = report["sizing"]["simulated"], report["sizing"]["selection"]
    _require((simulated is None) is (selection is None) is (report["calibration"] is None),
             "a sizing without its draws")
    if simulated is None or selection is None:
        _same(report["sizing"]["gate"], _gate([cast(str, shown.amounts.unknown)]),
              "a sizing in spite of an unknown cost")
        return
    _require(len(simulated["sizes"]) == len(selection["sizes"]), "the sizes differ")
    archive = simulated["archive"]
    frozen = {name: archive[name] for name in ("seed", "draws", "simulations")}
    frozen |= {"target_power": selection["target_power"], "calibration_digest": None, "sizes": [
        {"size_id": row["size_id"], "allocation": row["allocation"],
         "contrast_cost": judged["cost"], "shadow_cost": "0", "safeguard_cost": "0"}
        for row, judged in zip(simulated["sizes"], selection["sizes"])]}
    _same(simulated["h"], report["threshold"]["h"], "the sizing has another threshold")
    _same(selection, planning.select_size(
        frozen, simulated, budget=selection["budget"], minimum_blocks=shown.minimum,
        safeguards=_shown_safeguards(shown)), "the selection contradicts the simulation")
    allocations = {row["size_id"]: row["allocation"] for row in simulated["sizes"]}
    _same(report["sizing"]["gate"], _sizing_gate(selection, allocations, shown.blocks),
          "the sizing contradicts the blocks")


def _booked(shown: _Shown) -> Json:
    """Return the terms of the threshold beside noise and savings."""
    threshold = shown.report["planning"]["threshold"]
    costs = shown.report["ledger"]["investment"]["costs"]
    return {"investment": _total(costs, shown.amounts.basis), "reserve": threshold["reserve"],
            "forecast": threshold["forecast"]}


def _check_planning(shown: _Shown) -> None:
    report = shown.report["planning"]
    threshold, calibration = report["threshold"], report["calibration"]
    noise = calibration["noise"] if calibration else _withheld(cast(str, shown.amounts.unknown))
    _check_threshold(threshold, shown.report["estimate"], noise, _booked(shown))


def _case_terms(case: Json, booked: Json, shown: _Shown) -> tuple[Json, Json]:
    """Return the table and the booked terms that one adverse case changes."""
    kind, value, table = case["kind"], case["value"], cast(Json, shown.table)
    if kind == planning._VOLUME:
        return table, {**booked, "forecast": _known(value)}
    if kind == planning._ROLLBACK:
        invested = _read(booked["investment"])
        return table, booked if invested is None else {**booked, "investment": _known(
            statistics.amount_text(invested + statistics._amount(value)))}
    if kind == planning._MAINTENANCE:
        return planning._maintained(table, shown.compared["candidate"],
                                    statistics._amount(value)), booked
    return {**table, "weights": value}, booked


def _check_part(part: Json, table: Json, booked: Json, shown: _Shown) -> None:
    """Derive the savings, the losing cells and the threshold of the base or of a case."""
    expected = shown.estimate(table)
    cells = {name: cell["savings"] for name, cell in expected["cells"].items()}
    losing = [name for name in sorted(cells)
              if (_read(cells[name]) is None or cast(Fraction, _read(cells[name])) < 0)]
    _same([part[name] for name in ("savings", "cells", "losing_cells")],
          [expected["savings"], cells, losing], "an adverse case contradicts its table")
    _require(part["undefined_noise_draws"] <= shown.draws
             and (part["undefined_noise_draws"] == 0 or part["noise"]["value"] is None),
             "a noise in spite of an undefined draw")
    _check_interval(shown, part)
    _check_threshold(part["threshold"], part, part["noise"], booked)


def _check_sensitivity(shown: _Shown) -> None:
    report, facts = shown.report, shown.report["facts"]
    sensitivity, booked = report["planning"]["sensitivity"], _booked(shown)
    base, cases = sensitivity["base"], sensitivity["cases"]
    _same(sensitivity["investment"], booked["investment"], "the investment differs")
    _require((base is None) is (shown.table is None) and (base is not None or not cases),
             "adverse cases without a table")
    _same([case["kind"] for case in cases], [kind for kind in planning.ADVERSE_KINDS
                                             if kind not in sensitivity["missing"]],
          "an adverse case is missing")
    if base is not None:
        _check_cases(shown, base, cases, booked)
    parts = [part for part in (base, *cases) if part is not None]
    reasons = {reason for case in cases for reason in case["threshold"]["gate"]["reasons"]}
    _same(sensitivity["gate"], _gate(_applying({
        "sensitivity_missing": bool(sensitivity["missing"]) or "threshold_missing" in reasons,
        "sensitivity_failed": "savings_not_above_threshold" in reasons})),
        "the adverse cases contradict their gate")
    losing = {cell for part in parts for cell in part["losing_cells"]} if parts else shown.weights
    _same(sensitivity["losing_cells"], sorted(losing), "the losing cells differ")
    _same(facts["losing_cells"], _losing_cells(
        sensitivity, report["safeguards"]["comparison"], report["safeguards"]["harm"]),
          "the facts name other losing cells")
    is_reversed = any(case["sign_reversed"] for case in cases)
    _require(sensitivity["sign_reversed"] is is_reversed is facts["sign_reversed"],
             "the reversals differ")
    is_broad = sensitivity["gate"]["passed"] and not (losing or is_reversed)
    _require((sensitivity["broad_claim"] == "allowed") is is_broad, "a contradictory broad claim")


def _check_cases(shown: _Shown, base: Json, cases: list[Json], booked: Json) -> None:
    """Compare the base with the results, and every case with its own change of the base."""
    report, table = shown.report, cast(Json, shown.table)
    calibration = report["planning"]["calibration"]
    _same([base[name] for name in ("interval", "undefined_draws", "noise",
                                   "undefined_noise_draws")],
          [report["estimate"]["interval"], report["estimate"]["undefined_draws"],
           calibration["noise"], calibration["undefined_draws"]],
          "the adverse cases start elsewhere")
    _check_part(base, table, booked, shown)
    planning._read_adverse([{"kind": case["kind"], "value": case["value"]} for case in cases],
                           planning._read(booked["forecast"], planning._count),
                           set(shown.weights))
    for case in cases:
        _check_part(case, *_case_terms(case, booked, shown), shown)
        kept = [] if case["kind"] == planning._MIX else ["noise", "undefined_noise_draws"]
        if case["kind"] in (planning._VOLUME, planning._ROLLBACK):
            kept += ["interval", "undefined_draws"]
        _same([case[name] for name in kept], [base[name] for name in kept],
              "an adverse case changes more than its value")
        signs = planning._sign(base), planning._sign(case)
        _require(case["sign_reversed"] is (None not in signs and signs[0] != signs[1]),
                 "a reversal contradicts the savings")


# Relations of the safeguards and the diagnostics

def _rate(observation: Json) -> Any:
    """Return a rate as the decision part has it: an exact amount or a reason."""
    return observation["reason"] if observation["value"] is None else _read(observation)


def _check_outcomes_shown(shown: _Shown) -> None:
    """Compare the rates of every arm with its cells and its accepted results."""
    arms = shown.report["safeguards"]["outcomes"]["arms"]
    counts: dict[tuple[str, str], Counter[str]] = defaultdict(Counter)
    for block in shown.blocks:
        for row in block["rows"]:
            counts[row["arm_id"], row["cell_id"]].update(
                assigned=row["assigned"], accepted=row["accepted"])
    _same([[arm["arm_id"], arm["assigned"], [[cell["cell_id"], cell["assigned"]]
                                             for cell in arm["cells"]]] for arm in arms],
          [[name, sum(counts[name, cell]["assigned"] for cell in shown.weights),
            [[cell, counts[name, cell]["assigned"]] for cell in sorted(shown.weights)]]
           for name in shown.arms], "the outcomes have other assignments")
    for arm in arms:
        empty = {cell["cell_id"] for cell in arm["cells"] if not cell["assigned"]}
        for name in decision._RATES:
            _check_rate(name, _rate(arm["rates"][name]), {
                cell["cell_id"]: _rate(cell["rates"][name]) for cell in arm["cells"]},
                shown.weights, empty)
        for cell in arm["cells"]:
            count, rate = counts[arm["arm_id"], cell["cell_id"]], cell["rates"]["acceptance"]
            _require(rate["value"] is None or "outcome_differs" in shown.flags
                     or _read(rate) == Fraction(count["accepted"], count["assigned"]),
                     "an acceptance contradicts the ledger without a flag")


def _check_rate(name: str, whole: Any, cells: dict[str, Any], weights: Json,
                unassigned: set[str]) -> None:
    """Require the weighted mean of the cells, or a value between them if their base is open.

    A rate is undefined exactly in the cells without a task, and then also in the whole arm.
    """
    known = {cell: rate for cell, rate in cells.items() if isinstance(rate, Fraction)}
    reasons, empty = set(cells.values()) - set(known.values()), decision._RATES[name].empty
    _require({cell for cell, rate in cells.items() if rate == decision._UNASSIGNED} == unassigned,
             "a rate has another reason")
    reasons -= {decision._UNASSIGNED}
    _require(reasons <= {"measure_unknown", empty} - {""}, "a rate has another reason")
    if unassigned:
        _require(whole == decision._UNASSIGNED, "a rate without its cells")
    elif "measure_unknown" in reasons:
        _require(whole == "measure_unknown", "a rate hides an unknown cell")
    elif not known:
        _require(whole == empty, "a rate without its cells")
    elif not empty:
        _require(whole == sum(statistics._amount(weights[cell]) * rate
                              for cell, rate in known.items()), "a rate contradicts its cells")
    else:
        _require(isinstance(whole, Fraction)
                 and min(known.values()) <= whole <= max(known.values()),
                 "a rate contradicts its cells")


def _check_comparison(shown: _Shown) -> None:
    """Judge every safeguard again from the rates of both arms."""
    safeguards = shown.report["safeguards"]
    comparison, outcomes = safeguards["comparison"], safeguards["outcomes"]
    arms = {arm["arm_id"]: arm for arm in outcomes["arms"]}
    before, after = (arms[shown.compared[name]] for name in ("control", "candidate"))
    limit = comparison["max_mean_delay_ms"]["value"]
    rows = [{"measure": name, "control": before["rates"][name], "candidate": after["rates"][name],
             "state": decision._state(name, _rate(before["rates"][name]),
                                      _rate(after["rates"][name]), limit)}
            for name in (*decision._COMPARED, decision._DELAY)]
    losing = [first["cell_id"] for first, second in zip(before["cells"], after["cells"])
              if any(decision._state(name, _rate(first["rates"][name]),
                                     _rate(second["rates"][name])) == decision._WORSE
                     for name in decision._COMPARED)]
    end = outcomes["follow_up_end"]
    _same(comparison, {
        "gate": _gate(decision._safeguard_reasons(rows, limit, end)), "comparisons": rows,
        "max_mean_delay_ms": comparison["max_mean_delay_ms"], "follow_up_end": end,
        "losing_cells": losing}, "a safeguard contradicts its rates")


def _check_pairs(shown: _Shown) -> None:
    """Require exactly the pairs that the tasks give."""
    entries, pairs = shown.amounts.entries, shown.report["safeguards"]["obligations"]["pairs"]
    arms = {name: entry["arm_id"] for name, entry in entries.items()}
    tasks = [{**row, "arm_id": arms[row["assignment_id"]]}
             for row in shown.report["populations"]["tasks"]]
    used = [(pair["control_id"], pair["candidate_id"]) for pair in pairs]
    _require(all(arms.get(name) == arm for names in used
                 for name, arm in zip(names, shown.compared.values())), "a pair has other arms")
    _require(used == _matched(tasks, **shown.compared), "a pair is missing or unknown")
    for pair, names in zip(pairs, used):
        _require((pair["state"] == "not_compared")
                 is not all(entries[name]["accepted"] for name in names),
                 "a pair contradicts the accepted results")


def _check_exposure(shown: _Shown) -> None:
    """Derive the group of every assignment and all reasons that the report can show."""
    diagnostics = shown.report["diagnostics"]
    modes = diagnostics["reading_modes"]["modes"]
    for row in diagnostics["exposure"]:
        seen = {name: row[name]["value"] for name in ("cache", "reading_mode", "position")}
        reasons = set(row["reasons"])
        differs = seen["reading_mode"] not in (None, modes[row["arm_id"]])
        unknown = reasons & {"exposure_missing", "exposure_unknown"}
        group = ("mode_violation" if differs else
                 "unknown" if None in (seen["cache"], seen["reading_mode"]) else seen["cache"])
        # The assigned cache and position are no part of the report.
        _require(("mode_violation" in reasons) is differs and row["group"] == group
                 and len(unknown) == int(None in seen.values())
                 and ("exposure_missing" not in reasons or set(seen.values()) == {None})
                 and not ("cache_differs" in reasons and seen["cache"] is None)
                 and not ("order_differs" in reasons and seen["position"] is None)
                 and reasons <= {*unknown, "mode_violation", "cache_differs", "order_differs"},
                 "an exposure contradicts its reasons")


def _orders(shown: _Shown) -> Json:
    """Return the uses of every order. The blocks of a stratum take the orders in turn."""
    orders = list(permutations(shown.arms))
    uses = [{"stratum_id": stratum, "arm_ids": list(order),
             "count": blocks // len(orders) + (number < blocks % len(orders))}
            for stratum, blocks in sorted(shown.strata.items())
            for number, order in enumerate(orders)]
    return {"gate": _gate(["order_unbalanced"] if any(not use["count"] for use in uses) else []),
            "uses": uses}


def _check_diagnostics(shown: _Shown) -> None:
    diagnostics = shown.report["diagnostics"]
    controls, modes = diagnostics["controls"], diagnostics["reading_modes"]
    rows = controls["controls"]
    _require({row["class"] for row in rows} == set(protocol.CONTROL_CLASSES)
             and all((row["control_id"] is None) is ("control_missing" in row["reasons"])
                     for row in rows), "a class of faults without its control")
    _same(controls["gate"], _gate(reason for row in rows for reason in row["reasons"]),
          "a gate contradicts the controls")
    _same(diagnostics["order"], _orders(shown), "the orders contradict the blocks")
    _require(modes["modes"].keys() == set(shown.arms), "the arms differ")
    ordinary = "ordinary" if "ordinary" in modes["modes"].values() else "full"
    _require(("ordinary_control_missing" in modes["gate"]["reasons"])
             is (modes["modes"][shown.compared["control"]] != ordinary),
             "a gate contradicts the reading modes")
    recomputation = diagnostics["recomputation"]
    _require(("recomputation_conflict" in recomputation["gate"]["reasons"])
             is bool(recomputation["differences"]), "a gate contradicts the recomputation")


def _check_gates(shown: _Shown) -> None:
    """Require every gate of the verdict to be the gate of its part."""
    report, diagnostics = shown.report, shown.report["diagnostics"]
    gates, safeguards = report["facts"]["gates"], report["safeguards"]
    pairs = _pairs_gate(safeguards["obligations"]["pairs"])
    expected = {
        **{name: diagnostics[name]["gate"]
           for name in ("controls", "order", "reading_modes", "recomputation")},
        **{name: report["planning"][name]["gate"] for name in _PLANNING_GATES},
        "exposure": _gate(reason for row in diagnostics["exposure"] for reason in row["reasons"]),
        "interval": _interval_gate(report["estimate"]), "cost_basis": _cost_gate(report["ledger"]),
        "safeguards": _safeguards_gate(safeguards["comparison"], safeguards["harm"]),
        "obligations": pairs}
    _require(gates.keys() == set(decision.GATES), "a gate is missing")
    subject = report["facts"]["subject"]
    _require(not gates["holdout"]["passed"]
             or subject["holdout_family"] not in subject["earlier_families"],
             "a used holdout has a passed gate")
    _require(all(gates[name]["passed"] is gate["passed"]
                 and set(gates[name]["reasons"]) == set(gate["reasons"])
                 for name, gate in expected.items()), "a gate contradicts the values")
    _same(safeguards["obligations"]["gate"], pairs, "a gate contradicts the pairs")


# Relations of the values beside the verdict

def _check_feedback(shown: _Shown) -> None:
    """Divide the counts and costs of the audit again."""
    feedback = shown.report["feedback"]
    shares, levels = [feedback[name] for name in decision._FEEDBACK_RATES], feedback["level_costs"]
    for row in (*shares, *levels):
        parts = row["numerator"], row["denominator"]
        _same({name: row[name] for name in ("value", "reason", "numerator", "denominator")},
              decision._ratio(*parts), "a rate contradicts its parts")
    _require(all(None in (row["numerator"], row["denominator"])
                 or row["numerator"] <= row["denominator"] for row in shares),
             "a part is larger than its whole")
    names = [row["level"] for row in levels]
    _require(names == sorted(set(names)), "a repeated level")


def _check_channel(shown: _Shown) -> None:
    channel, cutoff = shown.report["channel"], shown.report["cutoff"]
    reasons, digest, end = (channel[name] for name in ("reasons", "qualification_digest",
                                                       "valid_until"))
    _require(shown.report["facts"]["channel_qualified"] is (not reasons),
             "the channel contradicts its reasons")
    if digest["value"] is None:
        _require(end == digest and reasons == [f"channel_{digest['reason']}"],
                 "an absent channel contradicts its reason")
        return
    _require(end["value"] is not None and ("channel_expired" in reasons)
             is (_moment(end["value"]) <= _moment(cutoff)), "the validity contradicts the reasons")


def _check_realized(shown: _Shown) -> None:
    realized = shown.report["realized"]
    credited, charged, net = amounts = [realized[name] for name in ("credited", "charged", "net")]
    _require((realized["basis"], realized["unit"]) == shown.amounts.basis,
             "the realized net has another basis")
    reasons = realized["gate"]["reasons"]
    if reasons:
        _same(amounts, [_withheld(reasons[0])] * 3, "a withheld net shows an amount")
        _require(not (realized["effect_ids"] or realized["expense_ids"]), "a withheld net has IDs")
        return
    _require(None not in map(_read, amounts), "a net has no amount")
    gain, cost = (statistics._amount(item["value"]) for item in (credited, charged))
    _require(gain - cost == _read(net), "a net contradicts its sums")


_RELATIONS = (
    _check_series, _check_terms, _check_evidence, _check_ledger, _check_proofs,
    _check_populations, _check_tasks, _check_deliveries, _check_evidence_ids,
    _check_estimate, _check_precision, _check_harm, _check_calibration_rows, _check_planning,
    _check_archives, _check_sizing, _check_sensitivity, _check_outcomes_shown, _check_comparison,
    _check_pairs, _check_diagnostics, _check_exposure, _check_gates, _check_feedback,
    _check_channel, _check_realized)


def validate_report(report: Any) -> Json:
    """Return a finished `economics_report` unchanged or raise `ValueError`.

    The shape is closed. Every value that the report has the inputs for is derived again, and
    the module text gives examples of the others. No finished report proves that a flag is absent.
    """
    _check_json(report)
    _validate(report, _REPORT, "$", set())
    _same({name: report[name] for name in _VERDICT_FIELDS}, decision.decide(report["facts"]),
          "the verdict contradicts the facts")
    shown = _Shown(report)
    for check in _RELATIONS:
        check(shown)
    return cast(Json, report)
