"""Read the policy, the foreign records and the journal of a review, and guard its writes.

`Call` is the shared path of all operations: it checks the policy, reads and folds the journal
once, collects escalations, and appends the records of one step. `retro_review_results` judges
trials, and `retro_review` holds the operations. This module imports neither of them.

A reader returns `{value, reason}`. Every record, store or module that does not answer is an
unknown value with a fixed reason, so it is never an empty or a good result. Readers copy named
fields only, and no token of a lease leaves them.

Statements that this module takes as given, because the records cannot show them:

- that the policy is the one that its owner approved
- that the names of workers belong to different persons
- that a coverage record, a report and its envelope describe the work that they name
"""
from __future__ import annotations

from collections.abc import Callable, Iterable
import copy
from pathlib import Path
import sys
from typing import Any, NamedTuple

if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from delivery_locks import Blocked
import retro_assessment as assessment
import retro_audit as audit
import retro_delivery as delivery
import retro_delivery_report as delivery_report
import retro_journal
import retro_triage as triage
import retro_trials as trials
import usage_telemetry_contract as contract

Json = dict[str, Any]
Verifier = Callable[[Json], Any]

LOCAL_WARNING = "local_warning"  # The route of an escalation without a route in the policy
UNSTATED: Any = object()  # An expected head that the caller did not name. Null is an empty journal.

# Reason codes that more than one rule can give
AUDIT_MISS = "audit_miss_confirmed"
AUTHORITY_MISSING = "authority_missing"
INPUTS_CHANGED = "inputs_changed"
INPUT_INVALID = "input_invalid"
INPUT_MISSING = "input_missing"
KEY_CONFLICTED = "key_conflicted"
MODULE_UNAVAILABLE = "module_unavailable"
POLICY_CHANGED = "policy_changed"
REGISTRY_UNAVAILABLE = "registry_unavailable"
RESULT_NOT_DECIDED = "result_not_decided"
RESULT_REPLACED = "result_replaced"
SEAL_MISSING = "seal_missing"
STALE_HEAD = "stale_head"
STALE_REVISION = "stale_revision"
SUBJECT_UNKNOWN = "subject_unknown"
TRIAL_CHANGED = "trial_changed"
TRIAL_CONFLICTED = "trial_conflicted"

_POLICY_FIELDS = ("policy_id", "revision", "enabled", "project_id", "journal", "registry", "roles",
                  "trial_budget", "escalation", "retention", "follow_up_days")
_ROLES = ("author", "coordinator", "experimenter")


class Stop(Exception):
    """End an operation without a further record."""

    def __init__(self, status: str, *reasons: str, result: Any = None) -> None:
        super().__init__(status)
        self.status, self.reasons, self.result = status, reasons, result


class Stale(Exception):
    """Another writer was faster, so the guards have to be checked again."""


class VerifierFailed(Exception):
    """The verifier of the caller gave no answer."""


def refuse(condition: bool, *reasons: str) -> None:
    if condition:
        raise Stop("refused", *reasons)


def inconclusive(condition: bool, *reasons: str) -> None:
    if condition:
        raise Stop("inconclusive", *reasons)


def known(value: Any) -> Json:
    return {"value": value, "reason": None}


def unknown(reason: str) -> Json:
    return {"value": None, "reason": reason}


# Policy

def _check_escalation(escalation: Any) -> None:
    contract._fields(escalation, {"owner", "route"})
    contract._identifier(escalation["owner"])
    if escalation["route"] is not None:
        contract._identifier(escalation["route"])


def _check_retention(retention: Any) -> None:
    contract._fields(retention, {"confirmed", "evidence_digest"})
    triage._flag(retention["confirmed"])
    triage._optional_digest(retention["evidence_digest"])
    triage._refuse(retention["confirmed"] and retention["evidence_digest"] is None,
                   "a confirmed retention names its evidence")


def _check_roles(roles: Any) -> None:
    contract._fields(roles, set(_ROLES))
    for name in _ROLES:
        if name != "experimenter" or roles[name] is not None:
            assessment._check_worker(roles[name])


def validate_policy(policy: Any) -> None:
    """Check one `review_policy`. Who wrote it is taken as stated."""
    triage._header(policy, "review_policy", _POLICY_FIELDS)
    for name in ("policy_id", "project_id"):
        contract._identifier(policy[name])
    for name in ("revision", "follow_up_days"):
        triage._positive(policy[name])
    triage._flag(policy["enabled"])
    for name in ("journal", "registry"):
        delivery_report._require_path(policy[name])
    _check_roles(policy["roles"])
    if policy["trial_budget"] is not None:
        trials._check_budget(policy["trial_budget"])
    _check_escalation(policy["escalation"])
    _check_retention(policy["retention"])


# Event registry

def _reading(reason: str, read: Callable[[], Any]) -> Json:
    """Return what a reader finds, or an unknown fact with a fixed reason."""
    try:
        return known(read())
    except ImportError:
        return unknown(MODULE_UNAVAILABLE)
    except Stop as stop:
        return unknown(stop.reasons[0])
    except (ValueError, RecursionError, OSError, Blocked):
        return unknown(reason)


def _registry(directory: str, project_id: str) -> Json:
    import retro_events
    answer = retro_events.Registry(directory, project_id=project_id).snapshot()
    inconclusive(answer["status"] != "unchanged", answer["status"])
    return answer["registry"]


def name_or_none(value: Any) -> str | None:
    """Return an identifier, or None for anything else."""
    try:
        contract._identifier(value)
    except ValueError:
        return None
    return value


def _closure(event: Json, row: Json, is_waiting: bool) -> Json:
    return {
        "event_id": event["event_id"], "generation": event["generation"],
        "task_id": name_or_none(event["task_id"]), "state": row["state"],
        "closure": "unknown" if is_waiting else "verified", "delivery": row["delivery_status"],
        "parent": row["parent_status"] or ("none" if row["mode"] == "standalone" else "unknown"),
        **{name: row[name] for name in ("version", "proof_digest", "finish_revision", "closure_id",
                                        "mode", "cost_status")}}


def _closures(registry: Json) -> Json:
    waiting = {(item["event_id"], item["generation"], item["version"])
               for item in registry["reconciliation"]}
    return {"clock": registry["clock"], "links": [
        {"result_id": item["result_id"], "task_id": name_or_none(item["task_id"])}
        for item in registry["links"]], "closures": [
        _closure(event, row, (event["event_id"], event["generation"], row["version"]) in waiting)
        for event in registry["events"] for row in event["versions"]]}


def _notices(registry: Json) -> list[Json]:
    return [{"event_id": contract.content_id(row["key"]), "key": copy.deepcopy(row["key"]),
             **{name: row[name] for name in ("state", "signal_digest", "observed_at")}}
            for row in registry["triage"]]


def read_closures(directory: str, project_id: str) -> Json:
    """Return the clock, the links and every closure version with its state.

    A version that waits for reconciliation is `unknown`, and so is a parent that was not
    observed. A task whose name is no identifier is null.
    """
    return _reading(REGISTRY_UNAVAILABLE, lambda: _closures(_registry(directory, project_id)))


def read_triage(directory: str, project_id: str) -> Json:
    """Return every provisional notice of the observer. Its event ID is the digest of its key."""
    return _reading(REGISTRY_UNAVAILABLE, lambda: _notices(_registry(directory, project_id)))


def read_events(directory: str, project_id: str) -> Json:
    """Return the closures and the notices of one and the same state of the registry."""
    def read() -> Json:
        registry = _registry(directory, project_id)
        return {**_closures(registry), "notices": _notices(registry)}
    return _reading(REGISTRY_UNAVAILABLE, read)


def read_corrections(directory: str, project_id: str, proof_digest: str) -> Json:
    """Return the corrections of one proof. Their IDs can be any text, so they are digested."""
    def read() -> list[Json]:
        import retro_events
        proof = retro_events.Registry(directory, project_id=project_id).proof(proof_digest)
        return [{"correction_id": f"correction-{contract.content_id(item['correction_id'])}",
                 **{name: item[name] for name in ("decision", "evidence_digest",
                                                  "finish_revision")}}
                for item in proof["corrections"]]
    return _reading(REGISTRY_UNAVAILABLE, read)


# Delivery report and unfinished work

def _report_gaps(report: Json, found: Json) -> list[str]:
    gaps = {item["kind"] for item in (*report["gaps"], *found["flags"])}
    return sorted(gaps if found["complete"] else {*gaps, "expenses_incomplete"})


def read_report(envelope: Any, report: Any) -> Json:
    """Return the expenses of a delivery report. What it does not prove is a gap."""
    def read() -> Json:
        import economics_ledger
        delivery.validate_report(report)
        found = economics_ledger.delivery_expenses(envelope, report)
        return copy.deepcopy({
            "project_id": report["project_id"], "task_id": report["task_id"],
            "report_digest": contract.content_id(report), "status": report["status"],
            "expenses": [{"expense_id": item["expense_id"], "costs": item["costs"],
                          "source_digest": found["input_digest"]} for item in found["expenses"]],
            "gaps": _report_gaps(report, found)})
    return _reading("report_unavailable", read)


_INTERRUPTED = ("signals", "assignments", "inventory", "watermarks", "captures", "expenses")


def read_interrupted(records: Any) -> Json:
    """Return the known spend of unfinished work, which never has an accepted result."""
    def read() -> Json:
        import usage_telemetry_outcomes as outcomes
        contract._fields(records, set(_INTERRUPTED))
        for item in delivery._records(records["assignments"]):
            outcomes.validate_assignment(item)
        found = outcomes.project_signals(records["signals"], **{
            name: records[name] for name in _INTERRUPTED[1:]})
        distinct = {contract.content_id(item): item for item in records["expenses"]}
        return copy.deepcopy({
            "result_ids": sorted({item["result_id"] for item in records["assignments"]}),
            "assignments": sorted({(item["result_id"], item["root_result_id"])
                                   for item in records["assignments"]}),
            "source_digest": contract.content_id(records),
            "expenses": [{**item, "source_digest": digest}
                         for digest, item in sorted(distinct.items())],
            "gaps": sorted(item["kind"] for item in found["gaps"]),
            **{name: found[name] for name in ("coverage", "spend", "missing_attempt_ids",
                                              "accepted_count")}})
    return _reading("records_unavailable", read)


# Coverage of the obligations

_LOSING = {"failed", "missing"}
_UNDECIDED = {"inconclusive", "stale", "conflicting", "pending"}
_FROM_BEST = ("met", "unknown", "lost")  # Of two readings of one obligation the worse one counts.


def _safeguard_id(row: Json) -> str:
    """Name an obligation by role, phase and ID, or by a digest where these could collide."""
    parts = [row["role"], row["phase"], row["obligation_id"]]
    name = ":".join(parts)
    if any(":" in part for part in parts) or name_or_none(
            triage.SAFEGUARD_PREFIX + name) is None:
        return f"obligation-{contract.content_id(parts)}"
    return name


def _safeguard_state(row: Json, is_finished: bool) -> str:
    """Judge one expected obligation. Only a finished check can show a loss."""
    states = {row["technical"], row["procedural"], row["reading"]}
    if not is_finished or row["condition_result"] == "unknown":
        return "unknown"
    if states & _LOSING:
        return "lost"
    return "unknown" if states & _UNDECIDED else "met"


def read_coverage(record: Any) -> Json:
    """Return one mandatory safeguard for each expected or disputed obligation."""
    def read() -> Json:
        import obligation_coverage
        obligation_coverage.validate_coverage(record)
        is_finished, digest = record["check"] == "after", record["record_digest"]
        states: dict[str, str] = {}
        for name, state in (*((_safeguard_id(row), "unknown") for row in record["conflicting"]),
                            *((_safeguard_id(row), _safeguard_state(row, is_finished))
                              for row in record["expected"])):
            states[name] = max(state, states.get(name, "met"), key=_FROM_BEST.index)
        gaps = {item["reason"] for item in record["gaps"]}
        return {"project_id": record["project_id"], "task_id": record["task_id"],
                "source_digest": digest, "check": record["check"], "decision": record["decision"],
                "safeguards": [{"safeguard_id": name, "mandatory": True, "state": state,
                                "evidence_digest": digest}
                               for name, state in sorted(states.items())],
                "gaps": sorted(gaps if is_finished else {*gaps, "coverage_not_finished"})}
    return _reading("coverage_unavailable", read)


# All sources of one subject

class Sources(NamedTuple):
    """What the foreign records of one subject say."""

    facts: Json  # Fields of a review input
    digests: Json  # The digest of each source that was read
    owners: list[tuple[str, str]]  # Project and task of each source that names them
    is_foreign: bool  # Interrupted work belongs to another result.
    failures: list[str]


def _readings(sources: Json) -> dict[str, Json]:
    """Read every source that was given."""
    readings = {}
    if sources["envelope"] is not None or sources["report"] is not None:
        readings["report"] = read_report(sources["envelope"], sources["report"])
    if sources["coverage"] is not None:
        readings["coverage"] = read_coverage(sources["coverage"])
    if sources["interrupted"] is not None:
        readings["interrupted"] = read_interrupted(sources["interrupted"])
    return readings


def _match_results(found: Json, results: set[str]) -> str:
    """Compare interrupted work with the results of the subject: own, foreign or unknown."""
    if not found["assignments"] or not results:
        return "unknown"
    is_own = all(results.intersection(names) for names in found["assignments"])
    return "own" if is_own else "foreign"


def read_sources(sources: Any, subject: Json, results: set[str]) -> Sources:
    """Join the readers of a subject. What is missing or not proven is a gap.

    Interrupted work names results instead of a task. It is only booked if these are results of
    the subject.
    """
    contract._fields(sources, {"envelope", "report", "coverage", "interrupted"})
    readings = _readings(sources)
    values = {name: item["value"] for name, item in readings.items() if item["reason"] is None}
    gaps = {gap for value in values.values() for gap in value["gaps"]}
    if subject["kind"] == "closure":
        gaps |= {f"{name}_missing" for name in ("report", "coverage") if name not in readings}
    if subject["task_id"] is None:
        gaps.add("task_unidentified")
    match = _match_results(values["interrupted"], results) if "interrupted" in values else "own"
    if match == "unknown":
        gaps.add("result_unidentified")
    booked = [item for name, value in values.items() if name != "interrupted" or match == "own"
              for item in value.get("expenses", [])]
    report = values.get("report")
    digests = {name: value["report_digest" if name == "report" else "source_digest"]
               for name, value in values.items()}
    return Sources({
        "report_digest": report and report["report_digest"],
        "evidence": {"state": "incomplete" if gaps else "complete", "gaps": sorted(gaps)},
        "safeguards": values["coverage"]["safeguards"] if "coverage" in values else [],
        "expenses": booked},
        digests, [(value["project_id"], value["task_id"]) for value in values.values()
                  if "task_id" in value], match == "foreign",
        [item["reason"] for item in readings.values() if item["reason"] is not None])


# Folded journal

class Saved(NamedTuple):
    """One verified record of the journal."""

    digest: str
    number: int
    time: str
    kind: str
    key: str
    body: Json


class Step(NamedTuple):
    """One record that an operation wants to append."""

    kind: str
    key: str
    body: Json


def event_key(event_id: Any, input_revision: Any) -> str:
    contract._identifier(event_id)
    triage._positive(input_revision)
    return f"{event_id}:{input_revision}"


def cohort_key(cohort: Json) -> str:
    return f"{cohort['cohort_id']}:{cohort['revision']}"


def decided_key(saved: Saved) -> tuple[Any, ...]:
    """Name what a decision is about: event, input revision, finding, hypothesis revision."""
    return tuple(saved.body["decision"][name] for name in (
        "event_id", "input_revision", "finding_id", "hypothesis_revision"))


def finding_names(body: Json) -> list[str]:
    """Return the findings of an input. An ordinary one has only the event itself."""
    return [item["finding_id"] for item in body["triage"]["findings"]] or [triage.EVENT_FINDING]


class Answers(NamedTuple):
    """The answers of an audit after every entry was applied in its order."""

    active: list[Json]
    withdrawn: list[Json]
    expenses: list[Json]  # A withdrawn answer stays paid. The report counts equal copies once.
    given: dict[str, int]  # The number of the record that has given each active answer last


class Records:
    """The verified records in their order, and what follows from them."""

    def __init__(self, rows: Iterable[Json]) -> None:
        self.rows = [Saved(row["digest"], *(row["record"][name] for name in (
            "sequence", "recorded_at", "record_kind", "key", "body"))) for row in rows]
        self.register: dict[str, Json] = {}  # The current row of each trial
        self.sources: dict[str, Saved] = {}  # The record that gave this row
        self.copies: list[Json] = []
        for saved in self.rows:
            for row in saved.body.get("rows", ()):
                self.register[row["trial_id"]] = row
                self.sources[row["trial_id"]] = saved
            self.copies += saved.body.get("copies", ())

    def of(self, kind: str, key: str | None = None) -> list[Saved]:
        return [row for row in self.rows if row.kind == kind and key in (None, row.key)]

    def last(self, kind: str, key: str) -> Saved | None:
        return next(reversed(self.of(kind, key)), None)

    def trials(self) -> list[Json]:
        return [self.register[name] for name in sorted(self.register)]

    def decisions(self) -> list[Saved]:
        return self.of("review_decision")

    def input(self, event_id: str, revision: int) -> Json | None:
        found = self.of("review_input", event_id)
        return found[revision - 1].body if 0 < revision <= len(found) else None

    def latest_inputs(self) -> dict[str, Json]:
        """Return the body of the latest input of every event."""
        return {row.key: row.body for row in self.of("review_input")}

    def kept_tasks(self) -> dict[str, str]:
        """Return the first task that a decision of each event has named. The event keeps it."""
        found: dict[str, str] = {}
        for row in self.decisions():
            decision = row.body["decision"]
            if (task := decision["subject"]["task_id"]) is not None:
                found.setdefault(decision["event_id"], task)
        return found

    def cohort(self, digest: Any) -> Saved | None:
        return next((row for row in self.of("review_cohort")
                     if row.body["cohort_digest"] == digest), None)

    def scopes(self, body: Json) -> tuple[str, str | None]:
        """Name the keys that an input depends on: its event and its cohort."""
        cohort = self.cohort(body["input"]["cohort_digest"])
        return body["input"]["subject"]["event_id"], cohort and cohort.key

    def gives_rows(self, saved: Saved) -> bool:
        """Tell whether the register still holds the rows of a record."""
        return all(self.sources[row["trial_id"]] is saved for row in saved.body.get("rows", ()))

    def cohort_trials(self, digest: str) -> list[Json]:
        """Return the rows of all trials that were reserved or accepted here for a cohort.

        A row that was only imported names no cohort, so it is not among them.
        """
        names = {row.key for row in self.of("trial_reservation")
                 if row.body["plan"]["cohort_digest"] == digest}
        return [self.register[name] for name in sorted(names)]

    def trials_left(self, event_id: str, finding_id: str, hypothesis_digest: str) -> int:
        """Return how many trials a saved hypothesis still permits for its finding.

        Each statement of its number counts from its own record, and the smallest rest holds. So
        a later one can lower the limit and never raise it. A trial that was reserved or accepted
        after a statement is used, unless it was released.
        """
        def is_about(body: Json) -> bool:
            return (body["event_id"], body["finding_id"], body["hypothesis_digest"]) == (
                event_id, finding_id, hypothesis_digest)

        stated = [(row.number, row.body["hypothesis"]["remaining_trials"])
                  for row in self.of("review_hypothesis") if is_about(row.body)]
        used = [row.number for row in self.of("trial_reservation")
                if is_about(row.body) and self.register[row.key]["state"] != "released"]
        return min(remaining - sum(later > number for later in used)
                   for number, remaining in stated)

    def seal(self, key: str) -> Json | None:
        saved = self.last("critic_seal", key)
        return saved and saved.body["seal"]

    def settlement(self, row: Json) -> Json | None:
        """Return the saved settlement that a row of the register names."""
        return next((item.body["settlement"]
                     for item in self.of("trial_settlement", row["trial_id"])
                     if item.body["rows"][0]["outcome_digest"] == row["outcome_digest"]), None)

    def expenses(self, events: set[str]) -> list[Json]:
        """Return every saved copy of every expense of these events and of their trials."""
        reserved = {row.key for row in self.of("trial_reservation")
                    if row.body["event_id"] in events}
        return [*(item for row in self.of("review_input") if row.key in events
                  for item in row.body["input"]["expenses"]),
                *(item for row in self.of("trial_settlement") if row.key in reserved
                  for item in row.body["settlement"]["expenses"])]

    def judgments(self) -> list[Json]:
        """Return every decision as a judgment, numbered within its finding and input."""
        counts: dict[tuple[Any, ...], int] = {}
        rows = []
        for saved in self.decisions():
            key = decided_key(saved)[:3]
            counts[key] = counts.get(key, 0) + 1
            rows.append({
                **dict(zip(("event_id", "input_revision", "finding_id"), key)),
                "revision": counts[key], "recorded_at": saved.time,
                **{name: saved.body["decision"][name] for name in ("depth", "reason")},
                **{name: saved.body[name] for name in ("reviewer", "facts_digest")}})
        return rows

    def answers(self, audit_id: str) -> Answers:
        active: dict[str, Json] = {}
        given: dict[str, int] = {}
        withdrawn, paid = [], []
        for saved in self.of("audit_answer", audit_id):
            body = saved.body
            paid += body["expenses"]
            if body["answer"] is not None:
                active[body["answer_digest"]] = body["answer"]
                given[body["answer_digest"]] = saved.number
            else:
                answer = active.pop(body["withdrawn"])
                withdrawn.append({
                    "case": answer["case"], "depth": answer["depth"]["value"],
                    "answer_digest": body["withdrawn"], "confirmed_by": body["confirmed_by"],
                    "recorded_at": saved.time})
        return Answers([*active.values()], withdrawn, paid, given)

    def audit_misses(self) -> list[Json]:
        """Return every confirmed answer that is deeper than its judgment and opens the event.

        Only a decision about a later input ends this: one that was saved after the answer, or an
        earlier one that is at least as deep. It does not matter whether the audit counts the
        answer, because its confirmation is enough to look again.
        """
        judged = {audit.judgment_id(*decided_key(row)[:3]): row.body["decision"]
                  for row in self.decisions()}

        def is_reviewed(decision: Json, depth: int, given: int) -> bool:
            return any(
                later["event_id"] == decision["event_id"]
                and later["input_revision"] > decision["input_revision"]
                and (row.number > given or later["depth"] >= depth)
                for row in self.decisions() for later in [row.body["decision"]])

        rows = []
        for drawn in self.of("audit_draw"):
            cases = {row["draw"]: judged[row["judgment_id"]]
                     for row in drawn.body["draw"]["cases"]}
            known = self.answers(drawn.key)
            for answer in known.active:
                decision, depth = cases[answer["case"]], answer["depth"]["value"]
                digest = contract.content_id(answer)
                if (answer["confirmation_digest"] is not None and depth is not None
                        and depth > decision["depth"]
                        and not is_reviewed(decision, depth, known.given[digest])):
                    rows.append({
                        "audit_id": drawn.key, "case": answer["case"], "answer_digest": digest,
                        **{name: decision[name] for name in (
                            "event_id", "input_revision", "finding_id")},
                        "judged_depth": decision["depth"], "depth": depth})
        return rows

    def open_conflicts(self) -> list[Saved]:
        settled = {(row.key, row.body["offered_digest"]) for row in self.of("reconciliation")}
        return [row for row in self.of("conflict")
                if (row.key, row.body["offered_digest"]) not in settled]

    def last_decisions(self) -> dict[tuple[str, str], Saved]:
        """Return the last decision of every finding, whatever its input or hypothesis."""
        return {decided_key(row)[::2]: row for row in self.decisions()}

    def _row_before(self, trial_id: str, number: int) -> Json | None:
        """Return the row of a trial as a record with this number has seen it."""
        return next((row for saved in reversed(self.rows) if saved.number < number
                     for row in saved.body.get("rows", ()) if row["trial_id"] == trial_id), None)

    def _trial_gap(self, name: str, decision: Saved | None) -> str | None:
        """Name why the last decision of a finding does not settle one of its trials.

        A decision holds as long as every trial that it has seen is unchanged. Only the start of
        a reserved trial changes nothing, because nothing has ended by it.
        """
        row, settled = self.register[name], self.last("trial_settlement", name)
        seen = decision and self._row_before(name, decision.number)
        is_late = settled is not None and (decision is None or settled.number > decision.number)
        if seen is None:
            return RESULT_NOT_DECIDED if is_late or self.settled_rows(name) else None
        if row["state"] == "conflicted":
            return TRIAL_CONFLICTED
        same = [seen, {**seen, "state": "started"}] if seen["state"] == "reserved" else [seen]
        if trials.row_digest(row) in map(trials.row_digest, same):
            return RESULT_NOT_DECIDED if is_late else None
        if seen["state"] == "settled":
            return RESULT_REPLACED
        return RESULT_NOT_DECIDED if row["state"] == "settled" else TRIAL_CHANGED

    def settled_rows(self, name: str) -> list[Json]:
        """Return the settled row of a trial, or every settled copy while it is in conflict."""
        row = self.register[name]
        rows = [item["row"] for item in self.copies if item["trial_id"] == name
                ] if row["state"] == "conflicted" else [row]
        return [item for item in rows if item["state"] == "settled"]

    def undecided_trials(self) -> list[tuple[Saved, str]]:
        """Return the reservations of all trials that open their finding again, and why.

        These are a result that no last decision has seen, and every changed trial that the last
        decision has seen. If a conflict ends with the row that the decision has seen, the
        decision holds again.
        """
        last = self.last_decisions()
        found = {row.key: row for row in self.of("trial_reservation")}
        gaps = {name: self._trial_gap(name, last.get((
            found[name].body["event_id"], found[name].body["finding_id"])))
            for name in sorted(found)}
        return [(found[name], gap) for name, gap in gaps.items() if gap]

    def opened(self, event_id: str) -> set[str]:
        """Return the findings of an event that a trial has opened again."""
        return {row.body["finding_id"] for row, _ in self.undecided_trials()
                if row.body["event_id"] == event_id}

    def can_follow(self, event_id: str, revision: int, finding_id: str | None = None, *,
                   is_new: bool = False) -> bool:
        """Tell whether an earlier input still decides a finding that later ones do not name.

        It has to be the last input that names the finding, and a trial must have opened the
        finding again. Without `is_new` this also holds for the calls that have decided it since.
        """
        inputs = self.of("review_input", event_id)
        if revision >= len(inputs):
            return False
        named = {item["finding_id"]: number for number, saved in enumerate(inputs, 1)
                 for item in saved.body["triage"]["findings"]}
        found = self.opened(event_id)
        if not is_new:
            found |= {name for (event, name), row in self.last_decisions().items()
                      if event == event_id and row.number > inputs[-1].number}
        return any(named.get(name) == revision for name in found if finding_id in (None, name))

    def provisional(self) -> dict[str, list[str]]:
        """Return the findings of every latest input whose last decision is provisional."""
        found: dict[str, list[str]] = {}
        for (event, name), row in sorted(self.last_decisions().items()):
            decision = row.body["decision"]
            if decision["provisional"] and decision["input_revision"] == len(
                    self.of("review_input", event)):
                found.setdefault(event, []).append(name)
        return found

    def undecided(self) -> dict[str, list[str]]:
        """Return the findings of every latest input that have no decision yet.

        A new hypothesis revision opens its finding again, so an earlier decision never stands
        alone while a later trial of the same finding waits for its own. Each of the
        `undecided_trials` and of the `audit_misses` does the same, also for a finding that the
        latest input does not have.
        """
        decided = {decided_key(row) for row in self.decisions()}
        found = {event: self._undecided(event, body, decided)
                 for event, body in self.latest_inputs().items()}
        opened = [*(row.body for row, _ in self.undecided_trials()), *self.audit_misses()]
        for row in opened:
            names, name = found[row["event_id"]], row["finding_id"]
            if name not in names:
                names.append(name)
        return {event: names for event, names in sorted(found.items()) if names}

    def _undecided(self, event: str, body: Json, decided: set[tuple[Any, ...]]) -> list[str]:
        revision = body["input"]["input_revision"]
        return [name for name in finding_names(body)
                if (event, revision, name, len(self.of(
                    "review_hypothesis", audit.judgment_id(event, revision, name))) or None)
                not in decided]

    def unjudged(self) -> set[str]:
        """Return the events whose latest input has a finding without any decision."""
        decided = {decided_key(row)[:3] for row in self.decisions()}
        return {event for event, body in self.latest_inputs().items()
                if any((event, body["input"]["input_revision"], name) not in decided
                       for name in finding_names(body))}


# One run of one operation

class Subject(NamedTuple):
    """The present subject of an event."""

    facts: Json
    reason: str | None  # Why it is not known completely
    results: set[str]  # The results that belong to it
    moved: list[Json]  # The row of `moved_tasks` about this event, if there is one


class Operation(NamedTuple):
    name: str
    run: Callable[..., Any]
    kinds: tuple[str, ...]  # What it can append, beside a conflict
    is_reading: bool  # Saved records stay readable after the policy was disabled.
    warns_first: bool  # It finds what has to be escalated before it needs the journal.
    parts: frozenset[str]  # The names of its arguments, and those that it cannot do without
    required: frozenset[str]


class Call:
    """One run of one operation: its policy, its records and what it has to report."""

    def __init__(self, operation: Operation, read_policy: Callable[[], Any],
                 verify: Verifier | None, now: Any, expected: Any) -> None:
        self.operation, self.now, self.expected, self.verify = operation, now, expected, verify
        self._ask_policy = read_policy
        self.policy = self._read_policy()
        self.policy_digest = contract.content_id(self.policy)
        self.project = self.policy["project_id"]
        self.escalations: list[Json] = []
        self.has_written = False
        self.records = Records(())
        self._journal = retro_journal.Journal(self.policy["journal"])
        self._stop: Stop | None = None
        self._read_journal()
        self._check_time()

    # Policy and journal

    def _check_time(self) -> None:
        """Refuse a malformed time or head later than a loss, which is reported in any case."""
        try:
            contract._timestamp(self.now)
            if self.expected is not UNSTATED:
                triage._optional_digest(self.expected)
        except ValueError:
            self.stop_later(Stop("invalid", INPUT_INVALID))

    def _read_policy(self) -> Json:
        try:
            policy = copy.deepcopy(self._ask_policy())
            if policy is not None:
                validate_policy(policy)
        except (ValueError, RecursionError):
            raise Stop("inconclusive", "policy_invalid") from None
        except Exception:  # The reader belongs to the caller and can fail in any way.
            raise Stop("inconclusive", "policy_unavailable") from None
        refuse(policy is None, "policy_missing")
        if not self.operation.is_reading:
            refuse(not policy["enabled"], "policy_disabled")
            refuse(not policy["retention"]["confirmed"], "retention_unconfirmed")
        return policy

    def _read_journal(self) -> None:
        answer = self._journal.records()
        if answer["status"] == "unchanged":
            self.records = Records(answer["records"])
            self._set_head(answer["head"])
        else:
            self._stop = self._lose_head(answer)

    def _set_head(self, digest: str | None) -> None:
        self.head = unknown("journal_empty") if digest is None else known(digest)

    def _lose_head(self, answer: Json) -> Stop:
        """Forget the head, because a missing one must not look like an empty journal."""
        self.head = unknown(answer["status"])
        return Stop("inconclusive", answer["status"], *answer.get("reasons", ()))

    def stop_later(self, stop: Stop) -> None:
        """End the call as soon as everything that has to be escalated is known."""
        self._stop = stop

    def require_journal(self) -> None:
        """Continue only with a verified journal and a well-formed call."""
        if self._stop is not None:
            raise self._stop

    def warn(self, reason: str, detail: Any, event_id: str | None = None,
             finding_id: str | None = None) -> None:
        """Collect an escalation. It is returned whatever happens afterwards."""
        self.escalations.append(copy.deepcopy({
            "reason": reason, "event_id": event_id, "finding_id": finding_id,
            "route": self.policy["escalation"]["route"] or LOCAL_WARNING, "detail": detail}))

    # Guards

    def require_open(self, *scopes: str | None) -> None:
        """Refuse a key that has two contents until the owner has reconciled it."""
        refuse(any(row.body["scope"] in scopes for row in self.records.open_conflicts()),
               KEY_CONFLICTED)

    def require_owner(self, name: Any, *, allows_coordinator: bool, without: Iterable[str] = ()
                      ) -> None:
        """Accept a confirmation of the owner, or also of the coordinator, and of nobody else."""
        contract._identifier(name)
        allowed = {self.policy["escalation"]["owner"]}
        if allows_coordinator:
            allowed.add(self.policy["roles"]["coordinator"]["worker_id"])
        refuse(name not in allowed.difference(without), AUTHORITY_MISSING)

    def require_input(self, event_id: Any, input_revision: Any) -> Json:
        """Return the body of a saved input."""
        event_key(event_id, input_revision)
        found = self.records.input(event_id, input_revision)
        refuse(found is None, INPUT_MISSING)
        return found

    def require_latest_input(self, event_id: Any, input_revision: Any) -> Json:
        """Return the body of the latest input of an event that has no open conflict."""
        found = self.require_input(event_id, input_revision)
        refuse(len(self.records.of("review_input", event_id)) != input_revision, STALE_REVISION)
        self.require_open(event_id)
        return found

    def require_decidable_input(self, event_id: Any, input_revision: Any,
                                finding_id: str | None = None, *, is_new: bool = False) -> Json:
        """Return the latest input, or the last one that names a finding which is open again."""
        found = self.require_input(event_id, input_revision)
        if not self.records.can_follow(event_id, input_revision, finding_id, is_new=is_new):
            return self.require_latest_input(event_id, input_revision)
        self.require_open(event_id)
        return found

    def require_seal(self, key: str) -> Json:
        seal = self.records.seal(key)
        refuse(seal is None, SEAL_MISSING)
        return seal

    def role_reasons(self, worker: Any) -> list[str]:
        """Tell why a worker may not judge, by the same check that a seal has to pass."""
        packet = contract.content_id(None)
        return assessment.check_seal({
            "schema_version": 1, "kind": "critic_seal", "packet_digest": packet,
            "critic": worker, "exposure": [], "objection": "none",
            "judgment": {"cost": "unknown", "quality": "unknown", "text": "none"}},
            packet_digest=packet, roles=self.policy["roles"])["reasons"]

    def trial_roles(self, seal: Json | None) -> Json:
        roles = self.policy["roles"]
        return {"critic": seal and seal["critic"]["worker_id"],
                **{name: roles[name]["worker_id"] for name in ("coordinator", "author")}}

    # Facts of the present

    def subject(self, event_id: str) -> Subject:
        """Return the present subject of an event, and why it is not known completely.

        A notice whose task was decided once keeps this task, wherever its result is linked now.
        """
        events = read_events(self.policy["registry"], self.project)
        subject = {"kind": "closure", "event_id": event_id, "version": 1, "task_id": None,
                   "closure": "unknown", "delivery": "unknown", "parent": "unknown",
                   "evidence_digest": None}
        if events["reason"] is not None:
            return Subject(subject, events["reason"], set(), [])
        found = events["value"]
        links = found["links"]
        rows = [row for row in found["closures"] if row["event_id"] == event_id]
        if rows:
            facts = closure_facts(rows[-1], found["clock"])
            return Subject({**subject, **facts}, None, {
                link["result_id"] for link in links
                if None is not link["task_id"] == facts["task_id"]}, [])
        signal = next((row for row in found["notices"] if row["event_id"] == event_id), None)
        if signal is None:
            return Subject(subject, SUBJECT_UNKNOWN, set(), [])
        facts = _signal_facts(signal, links)
        kept = self.records.kept_tasks().get(event_id, facts["task_id"])
        return Subject({**subject, **facts, "task_id": kept}, None,
                       {signal["key"]["result_id"]},
                       self.moved_tasks({**found, "notices": [signal]}))

    def moved_tasks(self, events: Json) -> list[Json]:
        """Return every notice that keeps a task while the registry does not link it to this one.

        The event ID of a finish names its task, so only the task of a notice can change.
        """
        kept = self.records.kept_tasks()
        rows = [{"event_id": row["event_id"], "task_id": kept[row["event_id"]],
                 "registry_tasks": sorted(filter(None, linked_tasks(row, events["links"])))}
                for row in events["notices"] if row["event_id"] in kept]
        return [row for row in rows if row["registry_tasks"] != [row["task_id"]]]

    def is_current(self, body: Json) -> bool:
        """Tell whether an input is still the latest one about an unchanged subject."""
        event_id = body["input"]["subject"]["event_id"]
        subject, reason, *_ = self.subject(event_id)
        if reason not in (None, SUBJECT_UNKNOWN):
            raise Stop("inconclusive", reason)
        latest = self.records.of("review_input", event_id)[-1].body
        return latest["input_digest"] == body["input_digest"] and (
            subject == body["input"]["subject"])

    # Records

    def replays(self, saved: Saved | None, request: str | None, inputs: str | None = None,
                *before: Step) -> bool:
        """Tell whether an equal call was saved. Its answer needs the same policy and inputs."""
        if saved is None or saved.body.get("request") != request:
            return False
        self.require_unchanged(saved, inputs, *before)
        return True

    def require_unchanged(self, saved: Saved, inputs: str | None = None, *before: Step) -> None:
        """Accept a saved record as the answer. `before` are the other records of its call."""
        inconclusive(saved.body["policy"]["digest"] != self.policy_digest, POLICY_CHANGED)
        inconclusive(saved.body.get("inputs") != inputs, INPUTS_CHANGED)
        self.require_expected(saved, *filter(None, map(self._repeated, before)))

    def _repeated(self, step: Step) -> Saved | None:
        """Return the equal last record of a key while the register still follows from it."""
        last = self.records.last(step.kind, step.key)
        is_equal = last is not None and _content(last.body) == step.body
        return last if is_equal and self.records.gives_rows(last) else None

    def conflict(self, saved: Saved, request: str, scope: str, reason: str) -> None:
        """Save the digest of other content for a taken key, once, and close the key."""
        target = f"{saved.kind}:{saved.key}:{saved.number}"
        offered = {row.body["offered_digest"] for row in self.records.of("conflict", target)}
        if request not in offered:
            self.commit(Step("conflict", target, {
                "record_kind": saved.kind, "scope": scope, "saved_digest": saved.body["request"],
                "offered_digest": request}))
        raise Stop("conflict", reason)

    def commit(self, *steps: Step) -> None:
        """Append every step whose equal record is not already the last one of its key.

        The first step follows the head that the guards have read, and each other one follows the
        step before it. So no record of another writer can lie between them.

        A record whose rows have changed since is no repeat, so the same change is saved again.
        So a call that was interrupted between two records continues when it is repeated.
        """
        own = [self._repeated(step) for step in steps]
        self.require_expected(*(row for row in own if row is not None))
        for step, row in zip(steps, own):
            if row is None:
                self._append(step)

    def require_expected(self, *own: Saved) -> None:
        """Accept records after the expected head only if this same call has written them."""
        if self.expected is UNSTATED:
            return
        digests = [None, *(row.digest for row in self.records.rows)]
        refuse(self.expected not in digests, STALE_HEAD)
        later = digests[digests.index(self.expected) + 1:]
        refuse(not {row.digest for row in own}.issuperset(later), STALE_HEAD)

    def _append(self, step: Step) -> None:
        inconclusive(contract.content_id(self._read_policy()) != self.policy_digest,
                     POLICY_CHANGED)
        policy = {"policy_id": self.policy["policy_id"], "revision": self.policy["revision"],
                  "digest": self.policy_digest}
        answer = self._journal.append(
            step.kind, step.key, len(self.records.of(step.kind, step.key)) + 1,
            {**step.body, "policy": policy}, self.now, self.head["value"])
        status = answer["status"]
        if status in ("journal_unavailable", "journal_damaged"):
            raise self._lose_head(answer)
        self._set_head(answer["head"])
        if status in ("unchanged", STALE_HEAD):
            # Another writer has saved this record or others that no guard has read. The next
            # reading also compares them with the expected head.
            raise Stale
        refuse(status != "appended", status)
        self.has_written = True


def _content(body: Json) -> Json:
    return {name: value for name, value in body.items() if name != "policy"}


def closure_facts(row: Json, clock: str) -> Json:
    """Return the facts of a closure. An uncertain clock leaves its delivery unknown."""
    return {**{name: row[name] for name in ("version", "task_id", "closure", "parent")},
            "delivery": row["delivery"] if clock == "ok" else "unknown",
            "evidence_digest": row["proof_digest"]}


def linked_tasks(signal: Json, links: list[Json]) -> set[str | None]:
    return {link["task_id"] for link in links
            if link["result_id"] == signal["key"]["result_id"]}


def notice_task(signal: Json, links: list[Json]) -> str | None:
    """Return the task of a provisional notice if exactly one is linked."""
    tasks = linked_tasks(signal, links)
    return tasks.pop() if len(tasks) == 1 else None


def _signal_facts(signal: Json, links: list[Json]) -> Json:
    return {"kind": "signal", "closure": "unverified", "delivery": "provisional",
            "task_id": notice_task(signal, links),
            "evidence_digest": signal["signal_digest"]}
