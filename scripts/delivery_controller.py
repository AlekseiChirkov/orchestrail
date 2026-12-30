"""Verify child handoffs and retain delivery evidence without mutating Git refs.

A request with a recovery part is guarded over sessions: every attempt is saved with its effect
before the request is returned, and the next one needs proof of nonapplication, an unused grant
and the pinned runtime. The recovery modules are loaded only for such a delivery.

The runtime is measured directly before the first write, inside the short lock that all deliveries
of the repository share for provider effects. While a version probe is slow, another delivery can
therefore be refused because this lock is busy. It sends nothing and can ask again.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
from math import ceil, isfinite
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
from time import monotonic, time
from typing import Any

from delivery_closure import Change, FirstClosure, accepted_finish, check_review, closure_delta, leftover_paths
from delivery_closure import open_paths, recorded_changes, store_files, store_first_tree
import testing_candidate
from testing_policy import verify as verify_testing_policy
from delivery_git import (
    Entry, Merge, Pull, changes_between, commit_tree, encoded_tree_id, freeze, freeze_ready_stack,
    is_ancestor, paths_overlap, plan_merge, reaches, verify_integrated, verify_merge, verify_moved_path,
)
from delivery_locks import LockRefused
from delivery_numbers import refuse_collisions
from delivery_state import (
    RECORD_LIMIT, STAGES, STARTING_STAGES, Binding, Blocked, Lease, OID, Work, active_delivery_task, bind,
    check_authorization, check_starting_tip, file_digest, git, load_record, overlap, refuse_credentials,
    refuse_overlap, reserved_branches, reviewed_draft, spec_selector, specification, unresolved_deliveries,
    upstream_tip,
)
from delivery_workspace import WorkspaceRefused, load_workspace, timestamp


OperationKey = tuple[str, str, int, str, str]
RECONCILIATION_SECONDS = 900
POLL_SECONDS = 15
INTEGRATION_WAIT_SECONDS = 1200
INTEGRATION_RETRY_SECONDS = 5
MOVED_CHECKS = 3
REBUILDS = 3
MERGING_STAGES = ("integration", "closure")
INTENT_FIELDS = {"stage", "action", "repository", "number", "branch", "head", "original_base", "target",
                 "target_tip", "tree"}
REQUEST_FIELDS = ("stage", "action", "repository", "number", "branch", "head", "target")
UNNUMBERED_ACTIONS = ("push", "create")
PART_FIELDS = {"schema_version", "kind", "project_id", "task_id", "policy_generation", "pin", "grant", "purpose",
               "remaining_reservation", "snapshot", "artifact", "obligations", "repair_budget", "review",
               "cost_reference", "measurements"}
PART_BYTES = 64 * 1024  # In canonical JSON. A part names facts by reference and digest, so it stays small.
COPIED_FIELDS = ("policy_generation", "artifact", "obligations", "repair_budget", "review", "cost_reference",
                 "measurements")


def recovery_modules() -> tuple[Any, Any]:
    """Load the recovery modules only for a delivery that uses them."""
    try:
        import recovery_decision
        import recovery_runtime
    except ImportError as error:
        raise Blocked("a guarded provider request needs the recovery modules") from error
    return recovery_decision, recovery_runtime


def program_paths(pin: dict[str, Any]) -> dict[str, Any]:
    """Tell for every pinned helper which path this process uses for it.

    A helper file beside this module that is not loaded is measured as the file that would run. That
    is no proof that it ran. Any other helper that is not loaded stays unknown.
    """
    own = os.path.dirname(os.path.realpath(__file__))
    files = (getattr(module, "__file__", None) for module in list(sys.modules.values()))
    loaded = {os.path.basename(path): os.path.realpath(path) for path in files if isinstance(path, str)}
    paths = {}
    for row in (row for row in pin["components"] if row["kind"] == "helper"):
        name = os.path.basename(row["location"])
        beside = os.path.join(own, name)
        path = loaded.get(name)
        if path is None and os.path.isdir(row["location"]):
            path = own
        elif path is None and os.path.isfile(beside):
            path = os.path.realpath(beside)
        paths[row["component_id"]] = {"value": path, "reason": None if path else "not loaded by this program"}
    return paths


def recovery_part(request: dict[str, Any]) -> dict[str, Any]:
    """Return the keyword for the recovery part exactly when a request has one; null is no part."""
    if "recovery" not in request:
        return {}
    Checkpoints.check_part(request["recovery"])
    return {"recovery": request["recovery"]}


class RecoveryStop(Blocked):
    """A provider request that the saved attempts and the supplied facts do not allow."""

    def __init__(self, decision: dict[str, Any]) -> None:
        key = decision["operation_key"]
        super().__init__(f"recovery stopped the provider request: {decision['reason']}; next: "
                         f"{decision['next_action']}" + (f"; operation {key}" if key else ""))
        self.decision = decision


@dataclass
class PollWindow:
    opened: float
    deadline: float
    earliest: float
    evidence_needed: bool = True


class Checkpoints:
    def __init__(self, binding: Binding, lease: Lease) -> None:
        if lease.binding != binding:
            raise Blocked("checkpoint lease and delivery binding differ")
        self.binding = binding
        self.lease = lease
        self.publication_attempts: dict[OperationKey, int] = {}
        self.retry_times: dict[OperationKey, float] = {}
        self.clock = monotonic
        self.wall_clock = time
        self.draft_policy_tip: str | None = None
        self.poll_windows: dict[OperationKey, PollWindow] = {}
        self.waiting_since: float | None = None
        # The target tips whose candidate check this invocation started for the next merge.
        self.candidate_tips: set[str] = set()
        # The candidate checks that this invocation started; the record tells which of them are open.
        self.candidate_runs: set[str] = set()
        # The closures that this invocation planned again after the base moved.
        self.rebuilds = 0

    def check_policy(self, policy: dict[str, Any], target_tip: str) -> None:
        self.draft_policy_tip = None
        if upstream_tip(self.binding.root, self.binding.base) != target_tip:
            raise Blocked("provider preflight target does not match the verified upstream")
        if self.lease.read()["stage"] in STARTING_STAGES:
            check_starting_tip(self.binding, target_tip)
        self.require_policy(policy, target_tip)
        self.draft_policy_tip = target_tip

    def require_draft_policy(self) -> None:
        if self.draft_policy_tip is None:
            raise Blocked("provider preflight must pass before drafting")
        # A refusal clears the preflight, so the next attempt has to repeat it.
        self.draft_policy_tip = None
        live_tip = upstream_tip(self.binding.root, self.binding.base)
        check_starting_tip(self.binding, live_tip)
        if git(self.binding.root, "rev-parse", "HEAD") != self.binding.starting_tip:
            raise Blocked("draft checkout no longer matches the verified starting target generation")
        self.draft_policy_tip = live_tip

    def begin_draft(self) -> None:
        intent = {"spec": self.binding.spec, "original_digest": self.binding.original_digest,
                  "original_blob": self.binding.original_blob}
        current = self.lease.read()
        if (current["stage"] == "draft" and current["intent"]
                and all(current["intent"].get(name) == value for name, value in intent.items())):
            return
        self.lease.begin("draft", intent)

    def recover_draft_write(self) -> dict[str, str]:
        current = self.lease.read()
        if current["stage"] != "draft" or not current["intent"]:
            raise Blocked("draft write has no active intent")
        path, _ = specification(self.binding.root, self.binding.spec)
        observed = file_digest(path)
        reviewed_draft(self.binding, observed)
        pending = current["intent"].get("write")
        if pending and observed == pending["after"]:
            return {"outcome": "needs-review", "digest": observed}
        starting = pending["before"] if pending else self.binding.original_digest
        if observed != starting:
            raise Blocked("unattributed draft bytes differ from the persisted write intent")
        return {"outcome": "before", "digest": observed}

    def begin_draft_write(self, digest: str) -> None:
        if not isinstance(digest, str) or not re.fullmatch("[0-9a-f]{64}", digest):
            raise Blocked("draft write requires the intended SHA-256 digest")
        observed = self.recover_draft_write()
        current = self.lease.read()
        pending = current["intent"].get("write")
        if pending and pending["after"] == digest:
            return
        if pending and observed["outcome"] == "before":
            raise Blocked("the pending draft write must be reconciled first")
        current["intent"]["write"] = {"before": observed["digest"], "after": digest}
        self.lease.write(current)

    def draft_ready(self, report: dict[str, Any]) -> None:
        if (
            report.get("verdict") != "READY FOR DEVELOPMENT"
            or report.get("spec") != self.binding.spec
            or report.get("original_digest") != self.binding.original_digest
            or not isinstance(report.get("reviewed_digest"), str)
            or not isinstance(report.get("review_evidence"), str)
            or not report["review_evidence"].strip()
        ):
            raise Blocked("draft handoff lacks exact reviewed evidence")
        observed = self.recover_draft_write()
        if self.lease.read()["intent"].get("write") and observed["outcome"] != "needs-review":
            raise Blocked("planned draft bytes are not present for review")
        if report["reviewed_digest"] != observed["digest"]:
            raise Blocked("reviewed draft digest differs from the reconciled write")
        paths = reviewed_draft(self.binding, report["reviewed_digest"])
        self.lease.accept("draft", {**report, "admitted_paths": list(paths)})

    def begin_development(self) -> None:
        reports = self.stage_evidence("draft")
        if len(reports) != 1:
            raise Blocked("development requires one accepted draft receipt")
        report, = reports
        check_starting_tip(self.binding, upstream_tip(self.binding.root, self.binding.base))
        intent = {
            "spec": self.binding.spec, "reviewed_digest": report["reviewed_digest"],
            "base": self.binding.base, "draft_receipt": report["review_evidence"],
        }
        current = self.lease.read()
        if current["intent"] is None:
            reviewed_draft(self.binding, report["reviewed_digest"])
        else:
            verify_testing_policy(self.binding, current)
        self.lease.begin("development", intent)

    def testing_policy(self) -> dict | None:
        current = self.lease.read()
        if current["stage"] != "integration" and (current["stage"] != "development" or not current["intent"]):
            raise Blocked("testing policy requires active development")
        return verify_testing_policy(self.binding, current)

    def record_decision(self, decision: dict[str, Any]) -> None:
        record = self.lease.read()
        if record["stage"] != "development" or not record["intent"] or decision.get("scope") != "delegated":
            raise Blocked("decision is outside the active delegated development scope")
        fields = ("id", "checkpoint", "receipt", "answer", "authority", "rationale")
        if any(not isinstance(decision.get(field), str) or not decision[field].strip() for field in fields):
            raise Blocked("decision requires its checkpoint, authority and rationale")
        options = decision.get("options")
        if (not isinstance(options, list) or any(not isinstance(option, str) or not option.strip() for option in options)
                or len(set(options)) < 2 or decision["answer"] not in options):
            raise Blocked("decision must select one of the recorded options")
        red = decision.get("red_commit")
        if decision["checkpoint"] == "execution:red" and red is None:
            raise Blocked("execution decision requires the accepted RED commit")
        if red is not None:
            self.verify_red_checkpoint(decision["receipt"], red)
        decisions = record.setdefault("decisions", [])
        for previous in decisions:
            if previous["id"] == decision["id"]:
                if previous != decision:
                    raise Blocked("delegated decision conflicts with the recorded answer")
                return
        decisions.append(decision)
        self.lease.write(record)

    def verify_red_checkpoint(self, event: str, red: str) -> None:
        root = self.binding.root
        if (not isinstance(red, str) or not OID.fullmatch(red) or red == self.binding.starting_tip
                or not is_ancestor(root, red, git(root, "rev-parse", "HEAD"))):
            raise Blocked("the recorded RED commit is unavailable in the current checkpoint")
        if not event.endswith(".red") or Path(event).name != event:
            raise Blocked("decision lacks an accepted RED checkpoint receipt")
        task = active_delivery_task(self.binding)
        receipt = task / "checkpoints/receipts" / f"{event}.json"
        helper = Path(__file__).resolve().with_name("controller-step.py")
        arguments = [sys.executable, "-I", str(helper), "reconcile", "--work", str(root), "--task", str(task)]
        try:
            result = subprocess.run(arguments, cwd=root, capture_output=True, timeout=20, check=True,
                                    env={**os.environ, "ORCHESTRAIL_HOME": str(helper.parent.parent)})
            evidence = json.loads(result.stdout)
            if not any(item.get("event_id") == event and item.get("expected") == "red"
                       and item.get("state") == "receipted"
                       for item in evidence.get("events", [])) or receipt.resolve(strict=True) != receipt:
                raise Blocked("decision lacks an accepted RED checkpoint receipt")
            with receipt.open("rb") as stream:
                data = stream.read(RECORD_LIMIT + 1)
            observed = json.loads(data) if len(data) <= RECORD_LIMIT else {}
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            raise Blocked("unable to verify the accepted RED checkpoint receipt") from error
        if observed.get("event_id") != event or (observed.get("commit") or {}).get("sha") != red:
            raise Blocked("the accepted RED checkpoint receipt identifies a different commit")

    def report(self, blocker: str | None = None) -> dict[str, Any]:
        record = self.lease.read()
        complete = record["stage"] == "complete"
        if not complete and (not isinstance(blocker, str) or not blocker.strip()):
            raise Blocked("an incomplete report requires the exact current blocker")
        development = self.stage_evidence("development")
        finalization = self.stage_evidence("finalization")
        closure = self.stage_evidence("closure")
        integrated = self.stage_evidence("integration")
        if complete and not all((development, finalization, closure, integrated)):
            raise Blocked("completed delivery is missing terminal evidence")
        original_task = development[0]["task"] if development else None
        outcome = {
            "outcome": "complete" if complete else "blocked", "stage": record["stage"],
            "target": self.binding.base, "repository": self.binding.origin,
            "spec_original": self.binding.spec, "spec_current": record.get("spec_current", self.binding.spec),
            "task_original": original_task,
            "task_current": finalization[0]["resolution"]["task_path"] if finalization else original_task,
            "pull_requests": [
                {"url": f"https://github.com/{row['repository']}/pull/{row['number']}",
                 "merge_commit": row["merge_commit"], "head": row["head"]}
                for row in integrated
            ],
            "starting_tip": self.binding.starting_tip,
            "integration_tip": integrated[-1]["merge_commit"] if integrated else None,
            "finalization": finalization[0]["status"] if finalization else "pending",
            "deployment": finalization[0].get("outcomes", {}).get("deployment", "unverified")
            if finalization else "unverified",
            "closure": closure[-1] if closure else {"outcome": "pending"},
            "decisions": record.get("decisions", []), "recovered_errors": record.get("recovered_errors", []),
        }
        if closure and closure[-1]["outcome"] == "published":
            published = closure[-1]
            outcome["pull_requests"].append({
                "url": f"https://github.com/{published['repository']}/pull/{published['number']}",
                "head": published["head"], "merge_commit": published["merge_commit"],
            })
        if not complete:
            outcome.update(blocker=blocker, resume=shlex.join(["/deliver-spec", self.binding.spec, "--base", self.binding.base]))
        if record.get("terminal_report") != outcome:
            record["terminal_report"] = outcome
            self.lease.write(record)
        self.leave_integration()
        return outcome

    def ready_stack(
        self, task: Path, readiness: dict[str, Any], observed: Iterable[Pull],
        *, testing: dict | None = None,
    ) -> tuple[Entry, ...]:
        record = self.lease.read()
        policy = verify_testing_policy(self.binding, record)
        if record["stage"] != "development" or not record["intent"]:
            raise Blocked("no active development to accept")
        expected = active_delivery_task(self.binding)
        if task != expected:
            raise Blocked("development selected a different task")
        entries = freeze_ready_stack(self.binding, task, readiness, observed)
        if policy:
            testing_candidate.freeze(self.lease, task, readiness, entries, testing or {})
        self.lease.accept("development", {
            "task": str(task), "stack": [asdict(entry) for entry in entries],
            "readiness": readiness,
        })
        return entries

    def stage_evidence(self, stage: str) -> list[dict[str, Any]]:
        return [row["evidence"] for row in self.lease.read()["receipts"] if row.get("stage") == stage]

    def frozen_stack(self) -> tuple[Entry, ...]:
        rows = self.stage_evidence("development")
        if len(rows) != 1:
            raise Blocked("no unique verified stack receipt")
        return tuple(
            Entry(
                Pull(**entry["pull"]), entry["point"], entry["target"],
                tuple((number, head) for number, head in entry["predecessors"]),
                tuple((path, None if identity is None else tuple(identity))
                      for path, identity in entry["changes"]),
            )
            for entry in rows[0]["stack"]
        )

    def pending_merge(self) -> Merge:
        """Restore the exact pre-operation plan for authoritative reconciliation."""
        current = self.lease.read()
        intent = current["intent"]
        if current["stage"] != "integration" or not intent:
            raise Blocked("no unresolved integration plan")
        entries = self.frozen_stack()
        accepted = self.stage_evidence("integration")
        index = len(accepted)
        if index >= len(entries) or entries[index].pull.number != intent.get("number"):
            raise Blocked("persisted merge plan is out of stack order")
        restored = self.next_merge(intent["target_tip"])
        if restored.tree != intent.get("expected_tree") or restored.entry.pull.head != intent.get("head"):
            raise Blocked("persisted merge plan no longer matches repository objects")
        return restored

    def next_merge(self, live_tip: str, closure_paths: Iterable[str] = ()) -> Merge:
        entries = self.frozen_stack()
        accepted = self.stage_evidence("integration")
        if len(accepted) >= len(entries):
            raise Blocked("all stack entries are already integrated")
        if [row["number"] for row in accepted] != [entry.pull.number for entry in entries[:len(accepted)]]:
            raise Blocked("existing integration receipts are out of order")
        accepted_tip = accepted[-1]["merge_commit"] if accepted else self.binding.starting_tip
        remaining = set(closure_paths)
        for entry in entries[len(accepted) + 1:]:
            remaining.update(path for path, _ in entry.changes)
        return plan_merge(
            self.binding.root, entries[len(accepted)], accepted_tip, live_tip,
            [row["merge_commit"] for row in accepted], remaining_paths=remaining,
        )

    def begin_merge(self, plan: Merge, verified_tree: str) -> None:
        if plan.tree != verified_tree or self.next_merge(plan.target_tip) != plan:
            raise Blocked("independent candidate check does not match the next stack merge")
        self.check_candidate(plan)
        self.lease.begin("integration", {
            "number": plan.entry.pull.number, "head": plan.entry.pull.head,
            "original_base": plan.entry.pull.base, "destination": plan.entry.target,
            "target_tip": plan.target_tip, "expected_tree": plan.tree,
        })

    def check_candidate(self, plan: Merge) -> None:
        """Require the candidate check of a plan, and stop when the base keeps moving during these checks."""
        try:
            testing_candidate.check(self.lease, plan)
        except Blocked as error:
            if len(self.candidate_tips - {plan.target_tip}) < MOVED_CHECKS:
                raise
            self.leave_integration()
            raise WorkspaceRefused("base-moving", f"the base moved during {MOVED_CHECKS} candidate checks of "
                                                  f"pull request #{plan.entry.pull.number}: {error}") from error

    def refuse_open_candidate(self) -> None:
        """Keep the integration lock free while a candidate check of this invocation can still count."""
        if not self.candidate_runs:
            return
        record = self.lease.read()
        intent = record["intent"] or {}
        current = intent["target_tip"] if "merged" in intent else upstream_tip(self.binding.root, self.binding.base)
        for tip, guarantee in testing_candidate.open_checks(record, self.candidate_runs):
            # A check on a tip that the base left proves nothing for the next plan and cannot be finished.
            if tip == current:
                raise Blocked(f"finish the candidate check {guarantee} before the integration lock is acquired")

    def acquire_integration(self) -> dict[str, Any]:
        """Try once to own merges into the base; the caller repeats the request until the limit."""
        stage, now = self.lease.read()["stage"], self.clock()
        if stage not in MERGING_STAGES:
            raise Blocked(f"a delivery in stage {stage} has nothing to merge and takes no integration lock")
        self.refuse_open_candidate()
        try:
            self.lease.locks.acquire_integration(self.binding.origin, self.binding.base)
        except LockRefused as error:
            if self.waiting_since is None:
                self.waiting_since = now
            remaining = self.waiting_since + INTEGRATION_WAIT_SECONDS - now
            if remaining <= 0:
                raise LockRefused("integration-lock-timeout", error.holder, "the integration lock") from error
            return {"acquired": False, "holder": error.holder, "wait_seconds": INTEGRATION_RETRY_SECONDS,
                    "remaining_seconds": ceil(remaining)}
        if self.waiting_since is not None:
            # Waiting for another run does not use up the time that the provider has for its checks.
            # A window that opened during the wait lost only the rest of it.
            for window in self.poll_windows.values():
                window.deadline += now - max(self.waiting_since, window.opened)
            self.waiting_since = None
        return {"acquired": True}

    def release_integration(self) -> dict[str, Any]:
        if self.lease.read().get("pending_provider_effects"):
            raise Blocked("a pending provider effect keeps the integration lock until its result is known")
        self.leave_integration()
        return {"released": True}

    def leave_integration(self) -> None:
        """Let other runs merge, unless the result of an own request is still unknown."""
        if not self.lease.read().get("pending_provider_effects"):
            self.lease.locks.release_integration()
            self.waiting_since = None

    def replan_merge(self, target_tip: str, verified_tree: str) -> Merge:
        """Replace the plan of the next merge after the base moved; a failed check changes nothing."""
        record = self.lease.read()
        stage, intent = record["stage"], record["intent"] or {}
        if record.get("pending_provider_effects"):
            raise Blocked("a pending provider effect must be reconciled before a new plan")
        planned = (intent.get("merge") or {}).get("tip") if stage == "closure" else intent.get("target_tip")
        if stage not in MERGING_STAGES or planned is None or "merged" in intent:
            raise Blocked("no merge plan to replace")
        if not reaches(self.binding.root, planned, target_tip):
            raise Blocked(f"the base diverged: {target_tip} does not contain the planned tip {planned}")
        plan = self.plan_at(stage, target_tip)
        if plan.tree != verified_tree:
            raise Blocked("independent candidate check does not match the new merge plan")
        if target_tip == planned:
            return plan
        if stage == "integration":
            self.check_candidate(plan)
        self.replace_plan(plan)
        return plan

    def plan_at(self, stage: str, target_tip: str) -> Merge:
        """Plan the merge of the current stage on another tip of the base."""
        return self.next_merge(target_tip) if stage == "integration" else self.closure_plan(target_tip)

    def replace_plan(self, plan: Merge, merged: Pull | None = None,
                     recovery: list[dict[str, Any]] | None = None) -> None:
        """Bind the intent to another tip and keep the earlier intent, in one write.

        With the facts of a confirmed merge the same write settles its provider effect.
        """
        record = self.lease.read()
        stage, intent = record["stage"], record["intent"]
        record.setdefault("superseded_plans", []).append(intent)
        if stage == "closure":
            planned, tree = intent["merge"]["tip"], intent["merge"]["tree"]
            target = {"merge": self.closure_merge(plan)}
        else:
            planned, tree = intent["target_tip"], intent["expected_tree"]
            target = {"target_tip": plan.target_tip, "expected_tree": plan.tree}
        record["intent"] = {**intent, **target}
        if merged is not None:
            record["intent"]["merged"] = asdict(merged)
            if stage == "integration" and isinstance(record.get("testing_policy"), dict):
                record["intent"]["state"] = "awaiting-candidate"
            self.lease.merge_recovery(record, recovery, settled=True)
            record.update(pending_provider_effects={}, provider_retry_deadlines={})
        # The request stays the same one for the provider, so its waits and attempts still count.
        deadlines = record.get("provider_retry_deadlines") or {}
        for action in ("retarget", "merge"):
            operation = self.publication_intent(stage, plan, action)
            earlier = self.lease.provider_key({**operation, "target_tip": planned, "tree": tree})
            if earlier in deadlines:
                deadlines[self.lease.provider_key(operation)] = deadlines.pop(earlier)
        self.lease.write(record)
        for table in (self.poll_windows, self.retry_times, self.publication_attempts):
            for key in [key for key in table if key[-1] == planned]:
                table[(*key[:-1], plan.target_tip)] = table.pop(key)
        if merged is None:
            # The checks of the new plan took time, so its polls start anew; a landed merge gets no more time.
            now = self.clock()
            for key, window in self.poll_windows.items():
                if key[-1] == plan.target_tip:
                    window.opened, window.deadline = now, now + RECONCILIATION_SECONDS

    def accept_retarget(self, plan: Merge, authoritative: Pull, target_tip: str) -> None:
        original = plan.entry.pull
        if (
            original.base == plan.entry.target or target_tip != plan.target_tip
            or authoritative.repository != original.repository or authoritative.number != original.number
            or authoritative.branch != original.branch or authoritative.head != original.head
            or authoritative.base != plan.entry.target or authoritative.state != "open" or authoritative.draft
        ):
            raise Blocked("retarget did not preserve the authorized PR and checked target")
        if self.pending_merge() != plan:
            raise Blocked("retarget receipt differs from the in-flight merge plan")
        current = self.lease.read()["intent"]
        retarget = asdict(authoritative)
        retarget.pop("merge_commit")
        retarget.pop("merged_at")
        previous = current.get("retarget")
        if previous and all(previous.get(key) == value for key, value in retarget.items()):
            return
        self.lease.extend("integration", current, {"retarget": retarget})

    def accept_merge(self, plan: Merge, authoritative: Pull, live_tip: str,
                     recovery: list[dict[str, Any]] | None = None) -> str:
        before = dict(self.lease.read()["intent"] or {})
        retarget = before.pop("retarget", None)
        before.pop("merged", None)
        before.pop("state", None)
        if before != {
            "number": plan.entry.pull.number, "head": plan.entry.pull.head,
            "original_base": plan.entry.pull.base, "destination": plan.entry.target,
            "target_tip": plan.target_tip, "expected_tree": plan.tree,
        }:
            raise Blocked("merge evidence does not match the accepted intent")
        if plan.entry.pull.base != plan.entry.target and retarget is None:
            raise Blocked("stack PR retarget has no authoritative receipt")
        merge = verify_merge(self.binding.root, plan, authoritative, live_tip)
        acceptance = testing_candidate.check(self.lease, plan, observed=True)
        final = len(self.stage_evidence("integration")) + 1 == len(self.frozen_stack())
        self.lease.accept(
            "integration", {**asdict(authoritative), "accepted_target": merge,
                            "observed_target": live_tip, "retarget": retarget,
                            **({"candidate_digest": acceptance} if acceptance else {})},
            advance=final, recovery=recovery,
        )
        self.candidate_tips.clear()
        return merge

    def begin_finalization(self) -> None:
        stack = self.frozen_stack()
        merges = self.stage_evidence("integration")
        if not merges or len(stack) != len(merges):
            raise Blocked("stack integration is incomplete")
        self.lease.begin("finalization", {
            "task": self.stage_evidence("development")[0]["task"],
            "target_tip": merges[-1]["accepted_target"], "destination": self.binding.base,
        })

    def accept_finalization(self, trusted_result: dict[str, Any]) -> None:
        accepted = accepted_finish(self.binding.root, trusted_result)
        resolution = accepted["resolution"]
        intent = self.lease.read()["intent"]
        if intent is None or intent["task"] != resolution["original_task_path"]:
            raise Blocked("Finalization belongs to a different task")
        self.lease.accept("finalization", accepted, current_spec=Path(resolution["spec_path"]))

    def begin_closure(self, integrated_tip: str) -> tuple[Change, ...]:
        final = self.stage_evidence("finalization")
        if len(final) != 1:
            raise Blocked("closure requires accepted Finalization")
        merges = self.stage_evidence("integration")
        if not merges or not is_ancestor(self.binding.root, merges[-1]["merge_commit"], integrated_tip):
            raise Blocked("closure baseline does not contain the verified stack")
        delta = closure_delta(self.binding.root, integrated_tip, final[0])
        store_files(self.binding.root, delta)
        self.lease.begin("closure", {"tip": integrated_tip, "delta": [asdict(change) for change in delta]})
        if not delta:
            self.lease.accept("closure", {"outcome": "verified-no-op", "tip": integrated_tip})
        return delta

    def closure_intent(self) -> dict[str, Any]:
        current = self.lease.read()
        intent = current.get("intent")
        if current["stage"] != "closure" or not intent or not intent.get("delta"):
            raise Blocked("closure publication has no accepted delta")
        return intent

    # The closures of a delivery: the first one, and one more for each time the base moved over its paths

    @staticmethod
    def attempt(publication: dict[str, Any], replacements: list[dict[str, Any]]) -> dict[str, Any]:
        return {**{name: publication[name] for name in ("branch", "parent", "tree")}, "head": None, "number": None,
                "state": "planned", "replacements": replacements, "review": None, "superseded_at": None}

    def finalized_replacements(self) -> list[dict[str, Any]]:
        final, = self.stage_evidence("finalization")
        return final.get("knowledge_delta_replacements", [])

    def closure_attempts(self) -> list[dict[str, Any]]:
        """Return all closures in their order. An earlier version recorded only the intent of its one closure."""
        record = self.lease.read()
        intent = record["intent"]
        if "closure_attempts" in record or "publication" not in intent:
            return record.get("closure_attempts", [])
        head, number = intent.get("head"), intent.get("merge", {}).get("number")
        state = "published" if number else "committed" if head else "planned"
        only = self.attempt(intent["publication"], self.finalized_replacements())
        return [{**only, "head": head, "number": number, "state": state}]

    def store_closure(self, intent: dict[str, Any], attempts: list[dict[str, Any]], **fields: Any) -> None:
        self.lease.write({**self.lease.read(), "intent": intent, "closure_attempts": attempts, **fields})

    def unclosed_attempts(self) -> list[dict[str, Any]]:
        """Return the earlier closures whose pull requests are not known to be closed."""
        return [attempt for attempt in self.closure_attempts()[:-1] if attempt["state"] == "published"]

    @staticmethod
    def needs_review(attempts: list[dict[str, Any]]) -> bool:
        return len(attempts) > 1 and attempts[-1]["review"] is None

    def first_closure(self, attempts: list[dict[str, Any]]) -> FirstClosure:
        final, = self.stage_evidence("finalization")
        return FirstClosure(self.binding.root, final, attempts[0]["parent"], attempts[0]["head"])

    def closure_tip(self, attempt: dict[str, Any]) -> str:
        return git(self.binding.root, "for-each-ref", "--format=%(objectname)", f"refs/heads/{attempt['branch']}")

    def is_closure(self, attempt: dict[str, Any], commit: str) -> bool:
        """Tell whether a commit holds exactly the expected tree on the expected parent."""
        return bool(commit) and git(self.binding.root, "log", "-1", "--format=%P %T",
                                    commit) == f"{attempt['parent']} {attempt['tree']}"

    def branch_tip(self, attempt: dict[str, Any]) -> str:
        """Return the tip of a planned closure branch, or nothing. Only its parent and its commit are expected."""
        branch, tip = attempt["branch"], self.closure_tip(attempt)
        if tip and tip != attempt["parent"] and not self.is_closure(attempt, tip):
            raise Blocked(f"the closure branch {branch} is at {tip}, which is not the expected commit; "
                          f"rename it with `git branch -m {branch} <new name>`")
        return tip

    def closure_moved(self, intent: dict[str, Any], tip: str) -> bool:
        """Tell whether the base changed a path of the current closure after its parent."""
        root, parent = self.binding.root, intent["publication"]["parent"]
        if not reaches(root, parent, tip):
            raise Blocked(f"the base diverged: {tip} does not contain the parent {parent} of the closure")
        drift = changes_between(commit_tree(root, parent), commit_tree(root, tip))
        return paths_overlap((path for path, _ in drift), (row["path"] for row in intent["delta"]))

    def refuse_merged_closure(self, attempts: list[dict[str, Any]], tip: str) -> None:
        """Stop when somebody merged a closure without this delivery. Another one would publish it twice."""
        for attempt in attempts:
            if attempt["head"] and is_ancestor(self.binding.root, attempt["head"], tip):
                name = f"pull request #{attempt['number']}" if attempt["number"] else f"branch {attempt['branch']}"
                raise Blocked(f"the closure {name} with the commit {attempt['head']} is already merged; "
                              "the owner has to check the result on the base")
        if attempts[0]["head"] and self.first_closure(attempts).archived_on(tip):
            raise Blocked("the archived files are already on the base with equal contents, so somebody merged the "
                          "closure as another commit; the owner has to check the shared files on the base, correct "
                          "them with an ordinary change and abandon the record")

    def pushed_unrecorded(self, attempt: dict[str, Any]) -> bool:
        """Tell whether a closure was pushed, so that a pull request can exist which the record does not name."""
        return attempt["number"] is None and bool(
            git(self.binding.root, "for-each-ref", f"refs/remotes/origin/{attempt['branch']}"))

    def closure_step(self) -> dict[str, Any]:
        """Name the first unfinished step with its paths and its command. Only the lock can change.

        The integration lock stays held only for a merge, because other steps can wait for a person.
        """
        step = None
        try:
            answer = self.unfinished_step()
            step = answer["step"]
            return answer
        finally:
            if step not in ("merge", "reconcile"):
                self.leave_integration()

    def unfinished_step(self) -> dict[str, Any]:
        intent, attempts = self.closure_intent(), self.closure_attempts()
        if not attempts:
            raise Blocked("reserve the closure branch first")
        current, unclosed = attempts[-1], self.unclosed_attempts()
        step, paths = self.next_step(intent, attempts)
        answer = {"step": step, "branch": current["branch"], "parent": current["parent"], "tree": current["tree"],
                  "paths": [row["path"] for row in intent["delta"]] if paths is None else paths,
                  "number": unclosed[0]["number"] if step == "close" else current["number"]}
        return {**answer, "command": self.step_command(answer, first=len(attempts) == 1)}

    def step_command(self, step: dict[str, Any], *, first: bool) -> list[str] | None:
        """Return the exact command of a step. The other steps are actions of this session."""
        branch, paths = step["branch"], step["paths"]
        restore = ["git", "restore", "--staged", "--worktree"]
        write = ["git", "add", "--"] if first else [*restore, f"--source={step['tree']}", "--"]
        return {
            "clear": [*restore, "--source=HEAD", "--", *paths],
            "create": ["git", "switch", "--no-overwrite-ignore", "--no-track", "-c", branch, step["parent"]],
            "switch": ["git", "switch", "--no-overwrite-ignore", branch],
            "write": [*write, *paths],
            "commit": ["git", "commit", "-m", "docs: archive the delivered specification"],
            "publish": ["git", "push", "origin", branch],
            "close": ["gh", "pr", "close", str(step["number"]), "--repo", self.binding.origin],
        }.get(step["step"])

    def next_step(self, intent: dict[str, Any], attempts: list[dict[str, Any]]) -> tuple[str, list[str] | None]:
        """Return the step, and its paths when they are not all paths of the closure."""
        current, live_tip = attempts[-1], upstream_tip(self.binding.root, self.binding.base)
        if self.lease.read().get("pending_provider_effects") or "merged" in intent:
            return "reconcile", None
        self.refuse_merged_closure(attempts, live_tip)
        self.check_recorded_branch(current)
        if self.pushed_unrecorded(current):
            return ("publish", None) if current["head"] else self.commit_step(intent, attempts)
        if attempts[0]["head"] and self.closure_moved(intent, live_tip):
            return "rebuild", None
        if current["state"] == "planned":
            return self.commit_step(intent, attempts)
        if "merge" not in intent:
            return "publish", None
        return "close" if self.unclosed_attempts() else "merge", None

    def commit_step(self, intent: dict[str, Any], attempts: list[dict[str, Any]]) -> tuple[str, list[str] | None]:
        """Name the next step up to the recorded commit of the current closure."""
        root, current, rebuilt = self.binding.root, attempts[-1], len(attempts) > 1
        if not rebuilt:
            self.check_first_checkout(intent["tip"], current)
        tip, unreviewed = self.branch_tip(current), self.needs_review(attempts)
        if tip and tip != current["parent"]:
            return "review" if unreviewed else "record", None
        if not tip and rebuilt:
            leftover = leftover_paths(root, {row["branch"]: row["tree"] for row in attempts})
            if leftover:
                return "clear", leftover
            self.check_detached_commit()
            return "create", None
        unfinished = open_paths(root, recorded_changes(intent), current["tree"], rendered=rebuilt)
        if not tip:
            return "create", None
        if git(root, "rev-parse", "--abbrev-ref", "HEAD") != current["branch"]:
            self.check_detached_commit()
            return "switch", None
        if unfinished:
            return "write", unfinished
        return "review" if unreviewed else "commit", None

    def check_detached_commit(self) -> None:
        """Require a name for the commit of a detached checkout before `create` or `switch` leaves it."""
        root = self.binding.root
        if git(root, "rev-parse", "--abbrev-ref", "HEAD") != "HEAD":
            return
        head = git(root, "rev-parse", "HEAD")
        if not git(root, "for-each-ref", "--count=1", "--contains", head, "refs/heads", "refs/tags", "refs/remotes"):
            raise Blocked(f"no branch, tag or remote-tracking branch reaches the commit {head} of the detached checkout; keep it: run "
                          f"`git branch <new name> {head}`")

    def check_first_checkout(self, accepted: str, attempt: dict[str, Any]) -> None:
        """Require the checkout at the parent of the first closure, whose files no commit holds yet.

        From any other commit Git would refuse the next branch or take the files away. The way back moves only a
        branch of this delivery, and every commit keeps a name.
        """
        root, parent = self.binding.root, attempt["parent"]
        head, branch = git(root, "rev-parse", "HEAD"), git(root, "rev-parse", "--abbrev-ref", "HEAD")
        # Without a spec worktree the checkout may still be at the accepted tip, which has the same closure paths.
        if head in (parent, accepted) or self.is_closure(attempt, self.closure_tip(attempt)):
            return
        workspace = load_workspace(self.binding.common_dir, self.lease.locks.spec)
        own = {attempt["branch"], "HEAD", workspace["home_branch"] if workspace else None}
        keep = f"git branch <new name> {head}" if branch in own else "git switch --detach"
        raise Blocked(f"the checkout is at {head} and not at the parent {parent} of the first closure; keep that "
                      f"commit and go back without a change of any file: run `{keep}`, then "
                      f"`git reset --soft {parent}`")

    def check_recorded_branch(self, attempt: dict[str, Any]) -> None:
        """Require the branch of a recorded commit, which the publication, the merge and the cleanup use."""
        branch, head, tip = attempt["branch"], attempt["head"], self.closure_tip(attempt)
        if head is None or tip == head:
            return
        found = f"is at {tip}; rename it with `git branch -m {branch} <new name>`, and" if tip else "is gone;"
        raise Blocked(f"the closure branch {branch} with the recorded commit {head} {found} "
                      f"restore it with `git branch {branch} {head}`")

    def rebuild_closure(self, target_tip: str, replacements: list[dict[str, Any]] | None = None) -> dict[str, Any]:
        """Plan the closure again on the live base, or with other replacements after its review failed.

        Conflicts are returned with the files for the reviewer and store nothing. Every answer and every refusal
        frees the integration lock, because a reviewer or a person comes next. A pending merge keeps it.
        """
        try:
            return self.plan_rebuild(target_tip, replacements)
        finally:
            self.leave_integration()

    def plan_rebuild(self, target_tip: str, replacements: list[dict[str, Any]] | None) -> dict[str, Any]:
        intent, attempts = self.closure_intent(), self.closure_attempts()
        record = self.lease.read()
        if record.get("pending_provider_effects") or "merged" in intent:
            raise Blocked("a pending provider effect must be reconciled before a rebuild")
        if not attempts or attempts[0]["head"] is None:
            raise Blocked("commit and record the first closure on the pinned tip before a rebuild")
        if target_tip != upstream_tip(self.binding.root, self.binding.base):
            raise Blocked(f"{target_tip} is not the fetched tip of the base")
        self.refuse_merged_closure(attempts, target_tip)
        last = attempts[-1]
        chosen = last["replacements"] if replacements is None else replacements
        repeated = len(attempts) > 1 and (last["parent"], last["replacements"]) == (target_tip, chosen)
        moved = not repeated and self.check_rebuild(intent, attempts, chosen, target_tip)
        first = self.first_closure(attempts)
        first.check_rendering(attempts[0]["replacements"])
        rebuilt = first.on(target_tip, chosen)
        if rebuilt.conflicts:
            return {"status": "conflicts", "conflicts": rebuilt.conflicts, "previews": rebuilt.previews}
        plan = {"branch": last["branch"] if repeated else self.free_branch(attempts),
                "parent": target_tip, "tree": rebuilt.tree}
        delta = [asdict(change) for change in rebuilt.delta]
        if not repeated:
            self.supersede(last)
            publication = {**intent["publication"], **plan}
            with self.exclusive_publication("publish", branch=plan["branch"]):
                self.store_closure({"tip": target_tip, "delta": delta, "publication": publication},
                                   [*attempts, self.attempt(publication, chosen)],
                                   superseded_plans=[*record.get("superseded_plans", []), intent])
            self.rebuilds += moved
        return {"status": "planned", **plan, "delta": delta}

    def check_rebuild(self, intent: dict[str, Any], attempts: list[dict[str, Any]],
                      replacements: list[dict[str, Any]], target_tip: str) -> bool:
        """Require a reason for another closure and tell whether it is a moved base, which has a limit.

        The other reason is another text for a rebuilt closure that no reviewer accepted.
        """
        last = attempts[-1]
        if self.pushed_unrecorded(last):
            raise Blocked(f"the closure branch {last['branch']} was pushed; record its pull request first")
        if not self.closure_moved(intent, target_tip):
            if last["state"] == "planned" and self.needs_review(attempts) and replacements != last["replacements"]:
                return False
            raise Blocked("the base changed none of the closure paths")
        if self.rebuilds >= REBUILDS:
            raise WorkspaceRefused("base-moving", f"the base moved over the closure paths after {REBUILDS} rebuilds")
        return True

    def supersede(self, attempt: dict[str, Any]) -> None:
        """End a closure without a pull request. The cleanup needs the head of its commit, also when the
        session ended before the commit was recorded. A published one ends when its pull request is closed.
        """
        if attempt["number"] is not None:
            return
        if attempt["head"] is None:
            tip = self.branch_tip(attempt)
            attempt["head"] = None if tip in ("", attempt["parent"]) else tip
        attempt.update(state="superseded", superseded_at=timestamp())

    def free_branch(self, attempts: list[dict[str, Any]]) -> str:
        """Number the next branch after the first one. Skip names of refs and of other open deliveries."""
        first, number = attempts[0]["branch"], len(attempts) + 1
        refs = git(self.binding.root, "for-each-ref", "--format=%(refname)", "refs/heads", "refs/remotes/origin")
        used = {ref.removeprefix("refs/heads/").removeprefix("refs/remotes/origin/") for ref in refs.splitlines()}
        used |= {attempt["branch"] for attempt in attempts}
        used |= reserved_branches(self.binding.common_dir, self.binding.key)
        while f"{first}-{number}" in used:
            number += 1
        return f"{first}-{number}"

    def accept_closure_review(self, review: Any) -> None:
        intent, attempts = self.closure_intent(), self.closure_attempts()
        if len(attempts) < 2 or attempts[-1]["state"] != "planned":
            raise Blocked("no rebuilt closure waits for a review")
        check_review(review, attempts[-1]["tree"], self.first_closure(attempts).authors)
        attempts[-1]["review"] = review
        self.store_closure(intent, attempts)

    def accept_superseded_closure(self, pull: Pull) -> None:
        """Record that the pull request of an earlier closure is closed without a merge."""
        intent, attempts = self.closure_intent(), self.closure_attempts()
        waiting = [attempt for attempt in attempts[:-1] if attempt["state"] == "published"]
        if not waiting or attempts[-1]["state"] != "published":
            raise Blocked("no superseded closure pull request waits to be closed")
        attempt = next((row for row in waiting if row["number"] == pull.number), waiting[0])
        if (pull.repository, pull.number, pull.branch, pull.head, pull.state) != (
                self.binding.origin, attempt["number"], attempt["branch"], attempt["head"], "closed"):
            raise Blocked(f"the superseded closure pull request #{attempt['number']} is not shown as closed with the "
                          f"recorded head {attempt['head']}; observed #{pull.number} {pull.state} with the head "
                          f"{pull.head}")
        attempt.update(state="superseded", superseded_at=timestamp())
        self.store_closure(intent, attempts)

    def reserve_closure_branch(self, branch: str, live_tip: str) -> None:
        """Record the expected branch and tree before creating any closure ref."""
        intent = self.closure_intent()
        existing = intent.get("publication")
        if existing is not None:
            if (existing["branch"], existing["parent"]) != (branch, live_tip):
                raise Blocked("closure branch already reserved under a different name or parent")
            return
        root = self.binding.root
        if not branch or branch.startswith("-") or git(root, "check-ref-format", "--branch", branch) != branch:
            raise Blocked("invalid closure branch")
        refs = {f"refs/heads/{branch}", f"refs/remotes/origin/{branch}"}
        names = git(root, "for-each-ref", "--format=%(refname)", *sorted(refs)).splitlines()
        if refs.intersection(names) or branch in {entry.pull.branch for entry in self.frozen_stack()}:
            raise Blocked("closure branch already exists or belongs to the delivery stack")
        accepted_tip = intent["tip"]
        if "workspace" in self.lease.read() and live_tip != accepted_tip:
            raise Blocked(f"the first closure of a spec worktree starts at the pinned tip {accepted_tip}")
        if not is_ancestor(root, accepted_tip, live_tip):
            raise Blocked("closure target advance is not a proven descendant")
        tree = commit_tree(root, live_tip)
        drift = changes_between(commit_tree(root, accepted_tip), tree)
        if paths_overlap((path for path, _ in drift), (row["path"] for row in intent["delta"])):
            raise Blocked("target advance overlaps the accepted closure delta")
        for change in intent["delta"]:
            if change["after"] is None:
                del tree[change["path"]]
            else:
                tree[change["path"]] = tuple(change["after"])
        algorithm = git(root, "rev-parse", "--show-object-format")
        publication = {"branch": branch, "base": self.binding.base, "repository": self.binding.origin,
                       "parent": live_tip, "tree": encoded_tree_id(tree, algorithm)}
        store_first_tree(root, live_tip, recorded_changes(intent))
        with self.exclusive_publication("publish", branch=branch):
            self.store_closure({**intent, "publication": publication},
                               [self.attempt(publication, self.finalized_replacements())])

    def accept_closure_commit(self, branch: str, head: str) -> None:
        """Bind the verified local commit before publishing it or opening a pull request."""
        intent = self.closure_intent()
        publication = intent.get("publication")
        root = self.binding.root
        if (not publication or publication["branch"] != branch or not OID.fullmatch(head)
                or git(root, "show-ref", "--verify", "--hash", f"refs/heads/{branch}") != head
                or git(root, "rev-list", "--parents", "-n", "1", head).split() != [head, publication["parent"]]
                or git(root, "rev-parse", f"{head}^{{tree}}") != publication["tree"]):
            raise Blocked("closure commit differs from the reserved branch, parent or tree")
        if "head" in intent:
            if intent["head"] != head:
                raise Blocked("closure commit already accepted at a different head")
            return
        attempts = self.closure_attempts()
        if self.needs_review(attempts):
            raise Blocked("a rebuilt closure needs an independent review of its tree before its commit is accepted")
        attempts[-1].update(head=head, state="committed")
        self.store_closure({**intent, "head": head}, attempts)

    def plan_closure(self, pull: Pull, live_tip: str) -> Merge:
        intent = self.closure_intent()
        self.check_closure_pull(intent, pull)
        attempts = self.closure_attempts()
        attempt = attempts[-1]
        if attempt["number"] not in (None, pull.number):
            raise Blocked(f"the closure already has the pull request #{attempt['number']}")
        found = attempt["number"] is None and pull.state == "open"
        if found:
            attempt.update(number=pull.number, state="published")
        try:
            plan = self.verified_closure(intent, pull, live_tip)
        except Blocked:
            if found:
                # The pull request exists, also when the base moved and no merge can be planned.
                self.store_closure(intent, attempts)
            raise
        merge = self.closure_merge(plan)
        if "merge" not in intent:
            self.store_closure({**intent, "merge": merge}, attempts)
        elif intent["merge"] != merge:
            raise Blocked("closure merge intent is unresolved or changed")
        return plan

    @staticmethod
    def closure_merge(plan: Merge) -> dict[str, Any]:
        return {"number": plan.entry.pull.number, "head": plan.entry.pull.head,
                "tip": plan.target_tip, "tree": plan.tree}

    def check_closure_pull(self, intent: dict[str, Any], pull: Pull) -> None:
        """Require the pull request of the reserved closure commit."""
        publication = intent.get("publication", {})
        if (pull.repository, pull.base, pull.branch, pull.head) != (
            publication.get("repository"), publication.get("base"), publication.get("branch"), intent.get("head"),
        ):
            raise Blocked("closure PR differs from the reserved closure commit")
        if pull.number in {entry.pull.number for entry in self.frozen_stack()}:
            raise Blocked("closure PR reuses a stack PR")

    def verified_closure(self, intent: dict[str, Any], pull: Pull, live_tip: str) -> Merge:
        """Check a closure pull request against the reserved commit and plan its merge without a write."""
        self.check_closure_pull(intent, pull)
        base = intent["publication"]["parent"]
        entry, = freeze(self.binding.root, self.binding.origin, self.binding.base, [(pull, base)])
        parents = git(self.binding.root, "rev-list", "--parents", "-n", "1", pull.head).split()
        if parents != [pull.head, base]:
            raise Blocked("closure PR must contain one commit from the verified target")
        expected = tuple((row["path"], None if row["after"] is None else tuple(row["after"]))
                         for row in intent["delta"])
        original = commit_tree(self.binding.root, base)
        if entry.changes != expected or any(
            original.get(row["path"]) != (None if row["before"] is None else tuple(row["before"]))
            for row in intent["delta"]
        ):
            raise Blocked("closure commit differs from the exact accepted delta")
        return plan_merge(self.binding.root, entry, base, live_tip, [])

    def pending_closure(self) -> Merge:
        """Restore the pre-merge plan after a lost closure publication response."""
        intent = self.closure_intent()
        plan = self.closure_plan((intent.get("merge") or {}).get("tip"))
        if intent["merge"] != self.closure_merge(plan):
            raise Blocked("closure merge intent is unresolved or changed")
        return plan

    def closure_plan(self, live_tip: str | None) -> Merge:
        """Plan the merge of the recorded closure pull request on a tip of the base."""
        intent = self.closure_intent()
        publication, merge = intent.get("publication"), intent.get("merge")
        if not publication or not merge:
            raise Blocked("no unresolved closure merge plan")
        pull = Pull(self.binding.origin, merge["number"], self.binding.base,
                    publication["branch"], merge["head"], "open", False)
        return self.verified_closure(intent, pull, live_tip)

    def publication_plan(self, stage: str) -> Merge:
        if stage == "integration":
            return self.pending_merge()
        if stage == "closure":
            return self.pending_closure()
        raise Blocked("delivery stage has no publication operation")

    def poll_key(self) -> OperationKey:
        record = self.lease.read()
        stage = record["stage"]
        plan = self.publication_plan(stage)
        effect = next(iter(record.get("pending_provider_effects", {}).values()), {})
        return (stage, effect.get("action", "checks"), plan.entry.pull.number,
                plan.entry.pull.head, plan.target_tip)

    @staticmethod
    def validate_retry_delay(delay: int | float) -> None:
        if type(delay) not in {int, float} or delay < 0 or (type(delay) is float and not isfinite(delay)):
            raise Blocked("provider retry delay must be finite and nonnegative")

    def schedule_poll(self, retry_after: int | float) -> None:
        """Record the earliest allowed read after a pending response."""
        self.validate_retry_delay(retry_after)
        key = self.poll_key()
        self.leave_integration()
        now = self.clock()
        window = self.poll_windows.setdefault(key, PollWindow(now, now + RECONCILIATION_SECONDS, now))
        wait = max(POLL_SECONDS, min(retry_after, RECONCILIATION_SECONDS))
        window.earliest = max(window.earliest, now + wait)
        window.evidence_needed = True
        if window.earliest >= window.deadline:
            raise Blocked("provider reconciliation budget exhausted")

    def poll_pending(self) -> dict[str, bool | int]:
        """Release one poll slot within the current invocation's wait budget."""
        window = self.poll_windows.get(self.poll_key())
        if window is None:
            raise Blocked("schedule a reconciliation poll for the prepared operation")
        now = self.clock()
        if now >= window.deadline or window.earliest >= window.deadline:
            raise Blocked("provider reconciliation budget exhausted")
        if now < window.earliest:
            return {"ready": False, "wait_seconds": ceil(window.earliest - now)}
        window.earliest = now + POLL_SECONDS
        window.evidence_needed = False
        return {"ready": True, "wait_seconds": 0}

    @staticmethod
    def publication_key(intent: dict[str, Any], action: str) -> OperationKey:
        return (intent["stage"], action, intent["number"], intent["head"], intent["target_tip"])

    def publication_intent(self, stage: str, plan: Merge, action: str) -> dict[str, Any]:
        pull = plan.entry.pull
        return {
            "stage": stage, "action": action, "repository": pull.repository,
            "number": pull.number, "branch": pull.branch, "head": pull.head,
            "original_base": pull.base, "target": plan.entry.target,
            "target_tip": plan.target_tip, "tree": plan.tree,
        }

    @staticmethod
    def check_intent(intent: Any) -> None:
        """Accept exactly the ten recorded fields of one of the four requests, or raise ValueError."""
        decision, _ = recovery_modules()
        decision._fields(intent, INTENT_FIELDS)
        decision._choice(intent["stage"], tuple(STAGES))
        decision._choice(intent["action"], ("retarget", "merge", *UNNUMBERED_ACTIONS))
        for name in ("repository", "branch", "original_base", "target"):
            decision._text(intent[name])
            intent[name].encode()
        for name in ("head", "target_tip", "tree"):
            if not isinstance(intent[name], str) or not OID.fullmatch(intent[name]):
                raise ValueError(f"expected a full object ID as {name}")
        if intent["action"] in UNNUMBERED_ACTIONS:
            if intent["number"] is not None:
                raise ValueError("a push or creation has no pull request number")
        else:
            decision._positive(intent["number"])
        if re.search("[#@:]", intent["repository"]) or ":" in intent["branch"] + intent["target"]:
            raise ValueError("a separator inside a name makes the target ambiguous")
        if intent["action"] == "push" and intent["branch"] != intent["target"]:
            raise ValueError("a push has its own branch as target")

    def request_identity(self, intent: dict[str, Any]) -> dict[str, str]:
        """Name a request of the provider so that a new plan of it keeps the name."""
        self.check_intent(intent)
        _, runtime = recovery_modules()
        place = f"@{intent['branch']}" if intent["number"] is None else f"#{intent['number']}"
        target = f"{intent['repository']}{place}:{intent['target']}"
        return {"operation_id": runtime._canonical_digest({name: intent[name] for name in REQUEST_FIELDS}),
                "target": target, "external_reference": f"{intent['action']}:{target}:{intent['head']}"}

    def saved_attempts(self) -> dict[str, list[dict[str, Any]]]:
        """Read all guarded attempts by request, and refuse a table that cannot be trusted."""
        operations = self.lease.read().get("recovery_operations", {})
        if operations == {}:
            return {}
        if not isinstance(operations, dict):
            raise Blocked("the saved recovery operations are unreadable")
        numbered: dict[str, dict[int, dict[str, Any]]] = {}
        for key, row in operations.items():
            ordinal = self.saved_ordinal(key, row)
            rows = numbered.setdefault(row["identity"]["operation_id"], {})
            if ordinal in rows:
                raise Blocked("two saved recovery operations are the same attempt")
            rows[ordinal] = row
        return {name: self.check_series(rows) for name, rows in numbered.items()}

    def saved_ordinal(self, key: str, row: Any) -> int:
        """Return the number of one saved attempt of this delivery."""
        decision, _ = recovery_modules()
        try:
            decision.validate_record(row)
            if decision.operation_key(row["identity"]) != key:
                raise ValueError("filed under another key")
        except ValueError as error:
            raise Blocked("a saved recovery operation is unreadable") from error
        identity = row["identity"]
        operation, _, ordinal = identity["attempt_id"].rpartition(".")
        if (operation != identity["operation_id"] or re.fullmatch("[1-9][0-9]*", ordinal) is None
                or (identity["assignment_id"], identity["role"], row["operation"]["type"]) != (
                    self.binding.key, "provider", "provider")):
            raise Blocked("a saved recovery operation belongs to another delivery")
        return int(ordinal)

    @staticmethod
    def check_series(rows: dict[int, dict[str, Any]]) -> list[dict[str, Any]]:
        """Return the attempts of one request in order. Only the last one can be anything but unapplied."""
        decision, _ = recovery_modules()
        ordered = [rows[number] for number in sorted(rows)]
        if sorted(rows) != list(range(1, len(rows) + 1)):
            raise Blocked("an earlier attempt of a saved recovery operation is missing")
        for earlier, row in zip(ordered, ordered[1:]):
            if earlier["state"] != "verified-unapplied":
                raise Blocked("a saved recovery operation has a later attempt without proof for the earlier one")
            if row["lineage"] not in (None, decision.operation_key(earlier["identity"])):
                raise Blocked("a saved recovery operation names another earlier attempt")
        return ordered

    def attempts_of(self, intent: dict[str, Any]) -> list[dict[str, Any]]:
        saved = self.saved_attempts()
        if not saved:
            return []
        identity = self.request_identity(intent)
        rows = saved.get(identity["operation_id"], [])
        for row in rows:
            if (row["operation"]["target"], row["operation"]["external_reference"]["value"]) != (
                    identity["target"], identity["external_reference"]):
                raise Blocked("a saved recovery operation names another target")
        return rows

    def recovery_attempts(self, intent: dict[str, Any]) -> list[dict[str, Any]]:
        """Return the saved attempts of a request, the first one first."""
        self.check_intent(intent)
        return self.attempts_of(intent)

    @staticmethod
    def check_part(part: Any) -> None:
        """Accept exactly one recovery part, or raise ValueError."""
        decision, runtime = recovery_modules()
        decision._version(part, "recovery_part")
        decision._fields(part, PART_FIELDS)
        decision._text(part["project_id"])
        decision._text(part["task_id"])
        if part["pin"] is not None:
            runtime._validate_pin(part["pin"])
        decision._validate_grant(part["grant"])
        decision._choice(part["purpose"], decision.PURPOSES)
        decision._snapshot(part["snapshot"])
        for name, validate in (("policy_generation", decision._positive),
                               ("remaining_reservation", decision._amount), ("artifact", decision._reference),
                               ("repair_budget", decision._repair_budget), ("review", decision._text),
                               ("cost_reference", decision._cost)):
            decision._observation(part[name], validate)
        decision._unique((row["obligation_id"], row["role"])
                         for row in decision._list(part["obligations"], decision._obligation))
        decision._measurements(part["measurements"])
        # Encoding also refuses text that the record could not hold.
        if len(json.dumps(part, ensure_ascii=False, separators=(",", ":")).encode()) > PART_BYTES:
            raise ValueError(f"a recovery part has at most {PART_BYTES} bytes in canonical JSON")

    def recovery_time(self) -> str:
        return datetime.fromtimestamp(self.wall_clock(), timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")

    def authorize_attempt(self, intent: dict[str, Any], recovery: dict[str, Any]) -> dict[str, Any]:
        """Decide without a write whether the request may be sent now."""
        self.check_intent(intent)
        self.check_part(recovery)
        return self.decide_attempt(intent, recovery)[0]

    def decide_attempt(self, intent: dict[str, Any], part: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
        """Return the decision and the snapshot with the runtime that was measured for it."""
        decision, runtime = recovery_modules()
        identity, attempts = self.request_identity(intent), self.attempts_of(intent)
        latest = attempts[-1] if attempts else None
        if latest and any(latest["identity"][name] != part[name] for name in ("project_id", "task_id")):
            raise ValueError("the recovery part belongs to another project or task")
        measured = None  # A read-back must stay possible with every runtime.
        if part["pin"] is not None and (latest is None or latest["state"] in decision.SETTLED_STATES):
            measured = runtime.measure(part["pin"], runtime.probe_version, program_paths(part["pin"]))
        proven = measured is not None and measured["state"] == "unchanged"
        snapshot = {**part["snapshot"], "runtime": {
            "value": measured["pin_digest"] if proven else None,
            "reason": None if proven else "the runtime does not match its pin"}}
        used = [row["grant"]["grant_id"] for rows in self.saved_attempts().values() for row in rows if row["grant"]]
        return decision.decide({
            "schema_version": 1, "kind": "recovery_request", "project_id": part["project_id"],
            "operation": self.saved_operation(intent, identity), "record": latest, "used_grant_ids": used,
            "snapshot": snapshot, "policy_generation": part["policy_generation"], "runtime": measured,
            "receipt": None, "grants": {"submit": part["grant"], "read_back": part["grant"]},
            "counters": {"launches": 0, "input_changes": 0, "attempts": len(attempts)},
            "purpose": part["purpose"], "remaining_reservation": part["remaining_reservation"],
            "new_risk": False, "now": self.recovery_time()}), snapshot

    def saved_operation(self, intent: dict[str, Any], identity: dict[str, str]) -> dict[str, Any]:
        return {"type": "provider", "target": identity["target"], "payload_digest": self.lease.provider_key(intent),
                "external_reference": {"value": identity["external_reference"], "reason": None}}

    def prepare_attempt(self, intent: dict[str, Any], part: dict[str, Any]) -> dict[str, Any]:
        """Return the record of the next attempt, or stop with the decision."""
        decision, runtime = recovery_modules()
        allowed, snapshot = self.decide_attempt(intent, part)
        if not allowed["submission_allowed"]:
            raise RecoveryStop(allowed)
        identity, attempts, grant = self.request_identity(intent), self.attempts_of(intent), part["grant"]
        operation = self.saved_operation(intent, identity)
        return decision.prepare({
            **{name: part[name] for name in COPIED_FIELDS}, "snapshot": snapshot,
            "identity": {"project_id": part["project_id"], "task_id": part["task_id"],
                         "assignment_id": self.binding.key, "role": "provider",
                         "attempt_id": f"{identity['operation_id']}.{len(attempts) + 1}",
                         "operation_id": identity["operation_id"]},
            "operation": operation,
            "grant": {name: grant[name] for name in ("grant_id", "expires_at", "authority")},
            "expected_effect": {"value": runtime._canonical_digest(operation), "reason": None},
            "pin": {"value": {"digest": snapshot["runtime"]["value"], "release": part["pin"]["release"]},
                    "reason": None},
            "lineage": decision.operation_key(attempts[-1]["identity"]) if attempts else None,
            "reason": None, "prepared_at": self.recovery_time()})

    def stop_open_attempt(self, part: dict[str, Any]) -> None:
        """Answer a further request with the key of the operation whose outcome is unknown."""
        effects = self.lease.read().get("pending_provider_effects") or {}
        if not isinstance(effects, dict) or len(effects) != 1:
            return
        intent, = effects.values()
        attempts = self.attempts_of(intent)
        if attempts and attempts[-1]["state"] in ("prepared", "uncertain"):
            raise RecoveryStop(self.decide_attempt(intent, part)[0])

    def refuse_unproven(self, intent: dict[str, Any]) -> None:
        """Refuse a request without the part while a saved attempt of it has not been applied."""
        attempts = self.attempts_of(intent)
        if attempts and attempts[-1]["state"] != "applied":
            decision, _ = recovery_modules()
            raise Blocked("the request has a guarded attempt that was not applied; continue it with the recovery "
                          f"part, operation {decision.operation_key(attempts[-1]['identity'])}")

    def settled_attempt(self, intent: dict[str, Any], observed: Pull, applied: bool,
                        part: dict[str, Any] | None) -> list[dict[str, Any]]:
        """Return the settled record of a pending effect, or nothing when no guard was used."""
        attempts = self.attempts_of(intent)
        if not attempts:
            if part is not None:
                raise Blocked("the pending provider effect has no recovery record; settle it without the part")
            return []
        decision, runtime = recovery_modules()
        latest = attempts[-1]
        if latest["state"] not in decision.OPEN_STATES or (
                latest["operation"]["payload_digest"] != self.lease.provider_key(intent)):
            raise Blocked("the recovery record contradicts the pending provider effect")
        if part is not None:
            allowed, _ = self.decide_attempt(intent, part)
            if not allowed["read_back_allowed"]:
                raise RecoveryStop(allowed)
        now = self.recovery_time()
        evidence = {"source": "provider observation", "reference": f"{observed.repository}#{observed.number}",
                    "digest": runtime._canonical_digest({"applied": applied, "observed": asdict(observed)}),
                    "authoritative": True, "observed_at": now,
                    **{name: latest["operation"][name]
                       for name in ("target", "payload_digest", "external_reference")}}
        try:
            return [decision.transition(latest, latest["revision"], "applied" if applied else "verified-unapplied",
                                        evidence, now)]
        except ValueError as error:
            raise Blocked("the observation is not later than the saved step; observe again") from error

    def settled_effects(self, record: dict[str, Any], observed: Pull,
                        part: dict[str, Any] | None) -> list[dict[str, Any]]:
        """Return the settled records of all effects that an external integration proves."""
        effects = record.get("pending_provider_effects")
        return [row for effect in (effects.values() if isinstance(effects, dict) else ())
                for row in self.settled_attempt(effect, observed, True, part)]

    def checked_publication(self, observed: Pull, target_tip: str, *, reconciling: bool = False) -> dict[str, Any]:
        record = self.lease.read()
        stage = record["stage"]
        plan = self.publication_plan(stage)
        if "merged" in record["intent"]:
            raise Blocked("the merge is already confirmed and needs no further request")
        if record.get("pending_provider_effects") and not reconciling:
            raise Blocked("reconcile the pending provider effect before another request")
        if stage == "integration" and not reconciling:
            testing_candidate.check(self.lease, plan)
        if target_tip != plan.target_tip:
            raise Blocked("hosted target revision changed since verification")
        original = plan.entry.pull
        if (observed.repository, observed.number, observed.branch, observed.head) != (
            original.repository, original.number, original.branch, original.head,
        ) or observed.state != "open" or observed.draft:
            raise Blocked("hosted PR differs from the prepared publication operation")
        if original.base != self.binding.base and not record["intent"].get("retarget"):
            if stage != "integration" or observed.base != original.base:
                raise Blocked("reconcile the retarget before another request")
            return self.publication_intent(stage, plan, "retarget")
        if observed.base != self.binding.base:
            raise Blocked("hosted PR does not target the selected integration branch")
        return self.publication_intent(stage, plan, "merge")

    @staticmethod
    def publication_argv(intent: dict[str, Any]) -> tuple[str, ...]:
        prefix = ("gh", "api", "--hostname", "github.com", "--method")
        endpoint = f"repos/{intent['repository']}/pulls/{intent['number']}"
        if intent["action"] == "retarget":
            return (*prefix, "PATCH", endpoint, "--raw-field", f"base={intent['target']}")
        return (*prefix, "PUT", endpoint + "/merge", "--raw-field", f"sha={intent['head']}",
                "--raw-field", "merge_method=merge")

    def publication_command(self, observed: Pull, target_tip: str) -> tuple[str, ...]:
        """Preview the exact GitHub CLI command without recording an attempt."""
        intent = self.checked_publication(observed, target_tip)
        self.refuse_unproven(intent)
        return self.publication_argv(intent)

    def require_policy(self, policy: dict[str, Any], target_tip: str, *, head: str | None = None,
                       stack_count: int = 0, source_refs_needed: bool = True) -> None:
        if (
            policy.get("repository"), policy.get("repository_id"), policy.get("target"), policy.get("target_tip")
        ) != (self.binding.origin, self.binding.repository_id, self.binding.base, target_tip):
            raise Blocked("provider policy does not match the verified repository and target generation")
        if self.binding.repository_id is not None and type(policy["repository_id"]) is not int:
            raise Blocked("effective provider policy needs an authoritative repository ID")
        fields = ("allow_merge_commit", "linear_history", "strict_up_to_date", "auto_delete_heads")
        if any(type(policy.get(field)) is not bool for field in fields):
            raise Blocked("effective provider branch rules are incomplete")
        if not policy["allow_merge_commit"]:
            raise Blocked("provider does not allow merge commits")
        if policy["linear_history"]:
            raise Blocked("provider requires linear history")
        if source_refs_needed and policy["auto_delete_heads"]:
            raise Blocked("provider automatically deletes required stack head refs")
        if policy["strict_up_to_date"] and (
            stack_count > 1 or (head is not None and not is_ancestor(self.binding.root, target_tip, head))
        ):
            raise Blocked("strict up-to-date rule cannot keep the reviewed stack eligible")

    @contextmanager
    def exclusive_publication(self, operation: str, *, branch: str, number: int | None = None) -> Iterator[None]:
        """Refuse a request that the record of another delivery can affect, and store it in this block.

        One short lock covers the check and the write, so no two sessions pass the check at once.
        """
        with self.lease.locks.ledger("provider-effects"):
            refuse_overlap(self.binding.common_dir, Work(
                operation, self.binding.root, key=self.binding.key, origin=self.binding.origin,
                base=self.binding.base, number=number, branch=branch))
            yield

    def check_merge_request(self, intent: dict[str, Any]) -> None:
        """Require the integration lock and a plan that contains the fetched base without a number collision."""
        if self.lease.locks.integration is None:
            raise WorkspaceRefused("integration-lock-required", "acquire the integration lock before a merge request")
        root, tip = self.binding.root, intent["target_tip"]
        fetched = upstream_tip(root, self.binding.base)
        if not reaches(root, fetched, tip):
            raise Blocked(f"the base moved to {fetched} after the plan on {tip}; plan the merge again")
        if intent["stage"] == "integration":
            # The plan accepts no other merge base than the branch point of the pull request.
            point, = (entry.point for entry in self.frozen_stack() if entry.pull.number == intent["number"])
            refuse_collisions(root, point, intent["head"], tip)

    def begin_publication(self, observed: Pull, target_tip: str, policy: dict[str, Any],
                          recovery: dict[str, Any] | None = None) -> dict[str, Any]:
        """Record the unresolved effect before handing it to the active GitHub transport."""
        if recovery is not None:
            self.check_part(recovery)
            self.stop_open_attempt(recovery)
        intent = self.checked_publication(observed, target_tip)
        if recovery is None:
            self.refuse_unproven(intent)
        integration, merging = intent["stage"] == "integration", intent["action"] == "merge"
        self.require_policy(policy, target_tip, head=observed.head,
                            stack_count=len(self.frozen_stack()) if integration else 1,
                            source_refs_needed=integration)
        if merging:
            self.check_merge_request(intent)
        if intent["stage"] == "closure" and self.unclosed_attempts():
            raise Blocked(f"close the superseded closure pull request #{self.unclosed_attempts()[0]['number']} first")
        github = {"repository_full_name": intent["repository"], "pr_number": intent["number"]}
        if intent["action"] == "retarget":
            github["base_branch"] = intent["target"]
        else:
            github.update(expected_head_sha=intent["head"], merge_method="merge")
        key = self.publication_key(intent, intent["action"])
        now = self.clock()
        checks = self.poll_windows.get(self.publication_key(intent, "checks"))
        if checks and now >= checks.deadline:
            raise Blocked("provider reconciliation budget exhausted")
        if checks and checks.evidence_needed:
            raise Blocked("pending checks require a fresh poll before publication")
        wait = max(self.retry_times.get(key, now) - now, self.lease.provider_retry_deadline(intent) - self.wall_clock())
        if wait > 0:
            raise Blocked(f"provider retry delay has {ceil(wait)} seconds remaining")
        attempts = self.publication_attempts.get(key, 0)
        if attempts >= 3:
            raise Blocked("provider attempt limit reached for this operation")
        with self.exclusive_publication("merge" if merging else "publish",
                                        number=intent["number"], branch=intent["branch"]):
            if recovery is None:
                self.lease.provider_pending(intent, True)
            guard = {} if recovery is None else self.save_attempt(intent, recovery)
        self.publication_attempts[key] = attempts + 1
        return {"action": intent["action"], "intent": intent,
                "argv": self.publication_argv(intent), "github": github, **guard}

    def save_attempt(self, intent: dict[str, Any], part: dict[str, Any]) -> dict[str, Any]:
        """Save the attempt with its effect, then mark it as sent before anybody can send it."""
        decision, _ = recovery_modules()
        row = self.prepare_attempt(intent, part)
        self.lease.provider_pending(intent, True, recovery=[row])
        try:
            sent = decision.transition(row, 1, "uncertain", None, self.recovery_time())
        except ValueError as error:
            raise Blocked("the clock went back while the attempt was saved; nothing was sent, so read back the "
                          f"operation {decision.operation_key(row['identity'])}") from error
        self.lease.provider_pending(intent, True, recovery=[sent])
        return {"operation_key": decision.operation_key(row["identity"]),
                "attempt": int(row["identity"]["attempt_id"].rsplit(".", 1)[1])}

    def confirm_unapplied(
        self, intent: dict[str, Any], observed: Pull, target_tip: str, provider_outcome: str,
        *, retry_after: int | float = 0, recovery: dict[str, Any] | None = None,
    ) -> None:
        """Allow a bounded retry only after an explicit provider refusal and unchanged facts."""
        if recovery is not None:
            self.check_part(recovery)
        if provider_outcome != "transient-no-effect":
            raise Blocked("retry requires an authoritative refusal without effect")
        current = self.checked_publication(observed, target_tip, reconciling=True)
        if current != intent or not self.lease.provider_pending(current):
            raise Blocked("the unapplied request differs from the pending provider effect")
        self.validate_retry_delay(retry_after)
        if retry_after >= RECONCILIATION_SECONDS:
            raise Blocked("provider retry delay exceeds the reconciliation budget")
        settled = self.settled_attempt(current, observed, False, recovery)
        key = self.publication_key(current, current["action"])
        self.retry_times[key] = self.clock() + retry_after
        deadline = self.wall_clock() + retry_after if retry_after else None
        self.lease.provider_pending(current, False, retry_not_before=deadline, confirmed_transient=True,
                                    recovery=settled)
        self.leave_integration()

    def reconcile_publication(self, observed: Pull, live_tip: str, *,
                              recovery: dict[str, Any] | None = None) -> str | None:
        """Accept one authoritative effect and retain the intent on every mismatch."""
        if recovery is not None:
            self.check_part(recovery)
        merge = self.accept_observation(observed, live_tip, recovery)
        self.leave_integration()
        return merge

    def accept_observation(self, observed: Pull, live_tip: str,
                           recovery: dict[str, Any] | None = None) -> str | None:
        record = self.lease.read()
        stage = record["stage"]
        accept = self.accept_merge if stage == "integration" else self.accept_closure
        merged = (record["intent"] or {}).get("merged")
        if merged is not None:
            if merged != asdict(observed):
                raise Blocked("the observation differs from the confirmed merge")
            return accept(self.publication_plan(stage), observed, live_tip)
        pending = tuple(record.get("pending_provider_effects", {}).values())
        if len(pending) != 1:
            raise Blocked("no unique pending provider effect")
        intent, = pending
        action = intent.get("action")
        plan = self.publication_plan(stage)
        if action not in {"merge", "retarget"} or intent != self.publication_intent(stage, plan, action):
            raise Blocked("pending provider effect differs from the verified publication plan")
        settled = self.settled_attempt(intent, observed, True, recovery)
        if stage == "integration" and action == "retarget":
            self.accept_retarget(plan, observed, live_tip)
            self.lease.provider_pending(intent, False, recovery=settled)
            self.poll_windows.pop(self.publication_key(intent, "checks"), None)
            return None
        if action != "merge":
            raise Blocked("the closure pull request must already target the integration branch")
        actual = self.plan_on_parent(stage, plan, observed)
        if actual != plan:
            verify_merge(self.binding.root, actual, observed, live_tip)
            self.replace_plan(actual, observed, settled)
            settled = []
            if "state" in self.lease.read()["intent"]:
                return None
        return accept(actual, observed, live_tip, settled)

    def plan_on_parent(self, stage: str, plan: Merge, observed: Pull) -> Merge:
        """Plan again for the first parent of a merge that landed on a later tip than planned."""
        root, commit = self.binding.root, observed.merge_commit or ""
        parents = git(root, "rev-list", "--parents", "-n", "1", commit).split()[1:] if OID.fullmatch(commit) else []
        if len(parents) == 2 and parents[0] != plan.target_tip and reaches(root, plan.target_tip, parents[0]):
            return self.plan_at(stage, parents[0])
        return plan

    def accept_closure(self, plan: Merge, receipt: Pull, live_tip: str,
                       recovery: list[dict[str, Any]] | None = None) -> str:
        intent = self.lease.read()["intent"]
        if not intent or intent.get("merge") != self.closure_merge(plan):
            raise Blocked("closure receipt differs from the approved intent")
        merge = verify_merge(self.binding.root, plan, receipt, live_tip)
        original = commit_tree(self.binding.root, plan.target_tip)
        merged = commit_tree(self.binding.root, merge)
        if changes_between(original, merged) != plan.entry.changes:
            raise Blocked("integrated closure delta differs from the approved PR")
        self.lease.accept("closure", {"outcome": "published", **asdict(receipt), "live_tip": live_tip},
                          recovery=recovery)
        return merge

    def recovery_report(self) -> dict[str, Any]:
        """Name the unmet evidence and the next action for a recovered record."""
        record = self.lease.read()
        effects = record.get("pending_provider_effects") or {}
        intent = record["intent"]
        unmet: list[str] = []
        if not isinstance(effects, dict):
            effects = {}
            unmet.append("a readable provider effect record")
        for effect in effects.values():
            if isinstance(effect, dict) and "number" in effect:
                unmet.append(f"authoritative observation of pull request #{effect['number']} "
                             f"for the pending {effect.get('action', 'operation')}")
            else:
                unmet.append("a readable provider effect record")
        if len(effects) > 1:
            unmet.append(f"one unambiguous pending provider effect, found {len(effects)}")
        deadlines = record.get("provider_retry_deadlines") or {}
        waiting = [value for value in deadlines.values() if type(value) in {int, float} and value > self.wall_clock()]
        if waiting:
            unmet.append(f"provider retry delay until {max(waiting)}")
        merged = intent.get("merged") if isinstance(intent, dict) else None
        if merged is not None:
            unmet.append(f"acceptance of the confirmed merge commit {merged['merge_commit']}")
        elif not effects and intent is not None:
            unmet.append(f"established outcome of the interrupted {record['stage']} operation")
        if len(effects) > 1 or any(not isinstance(row, dict) for row in effects.values()):
            action = ("inspect the pending effects in the delivery record, settle each with the provider, "
                      "then repair the record or abandon it with owner confirmation")
        elif effects:
            action = ("observe the pull request on the provider and reconcile with that observation, "
                      "or confirm an explicit refusal without effect")
        elif merged is not None:
            action = ("resume the delivery, run the candidate check on the merged tree if one is required and "
                      "reconcile with the same observation, or abandon the delivery with owner confirmation")
        elif intent is not None:
            action = ("verify the interrupted stage operation under this lease, "
                      "or abandon the delivery with owner confirmation")
        else:
            action = "no recovery is needed"
        recovery = getattr(self.lease, "recovery", None)
        return {"identity": record["identity"], "requested": getattr(recovery, "requested", None),
                "stage": record["stage"], "unmet_evidence": unmet, "next_action": action}

    def blocked_recovery(self, reason: str) -> dict[str, Any]:
        return {**self.recovery_report(), "status": "blocked", "reason": reason}

    def recovered_replay(self, record: dict[str, Any], observed: Pull) -> bool:
        """Recognize an observation that the record already accepted."""
        if observed.state == "merged":
            return any(
                row.get("stage") == "integration" and isinstance(row.get("evidence"), dict)
                and row["evidence"].get("number") == observed.number
                and row["evidence"].get("head") == observed.head
                and row["evidence"].get("merge_commit") == observed.merge_commit
                for row in record["receipts"]
            )
        intent = record["intent"]
        previous = intent.get("retarget") if isinstance(intent, dict) else None
        retarget = asdict(observed)
        retarget.pop("merge_commit")
        retarget.pop("merged_at")
        return bool(previous) and all(previous.get(key) == value for key, value in retarget.items())

    def reconcile_recovered(
        self, observed: Pull | None, live_tip: str | None, *, outcome: str | None = None,
        retry_after: int | float = 0, recovery: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Reconcile a recovered record fail-closed; unknown evidence changes nothing."""
        if recovery is not None:
            self.check_part(recovery)
        record = self.lease.read()
        effects = record.get("pending_provider_effects") or {}
        if observed is None or live_tip is None:
            return self.blocked_recovery("no authoritative provider observation was supplied")
        confirmed = isinstance(record["intent"], dict) and "merged" in record["intent"]
        if outcome is None and not effects and not confirmed:
            if self.recovered_replay(record, observed):
                return {**self.recovery_report(), "status": "resolved", "replayed": True}
            return self.blocked_recovery("no pending provider effect matches the observation")
        if (not isinstance(effects, dict) or len(effects) != (0 if confirmed else 1)
                or not all(isinstance(row, dict) for row in effects.values())):
            return self.blocked_recovery("the pending provider effects are ambiguous or malformed")
        try:
            if outcome is not None:
                if outcome != "transient-no-effect":
                    return self.blocked_recovery("the provider outcome is unknown")
                intent = next(iter(effects.values()), {})
                self.confirm_unapplied(intent, observed, live_tip, outcome, retry_after=retry_after, recovery=recovery)
                return {**self.recovery_report(), "status": "unapplied", "replayed": False}
            self.reconcile_publication(observed, live_tip, recovery=recovery)
        except RecoveryStop:
            raise
        except Blocked as error:
            return self.blocked_recovery(str(error))
        return {**self.recovery_report(), "status": "resolved", "replayed": False}


    def blocked_external(self, reason: str, pending: Iterable[Entry]) -> dict[str, Any]:
        """Report a retained block that names every pull request still lacking proof."""
        report = self.blocked_recovery(reason)
        report["unmet_evidence"] = [
            *report["unmet_evidence"],
            *(f"authoritative integration evidence for pull request #{entry.pull.number}" for entry in pending),
        ]
        return report

    def reconcile_external_integration(
        self, observations: Iterable[Pull] | None, live_tip: str, *, spec_current: str | None = None,
        recovery: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Accept pull requests integrated outside the controller, oldest first and fail closed.

        Only caller-supplied authoritative observations and reachable Git objects are used; a
        missing, contradictory or unverifiable fact changes nothing and names the gap.
        """
        if recovery is not None:
            self.check_part(recovery)
        try:
            entries = self.frozen_stack()
        except Blocked as error:
            return self.blocked_recovery(str(error))
        record = self.lease.read()
        accepted = [row for row in record["receipts"] if row.get("stage") == "integration"]
        pending = entries[len(accepted):]
        if observations is None or not OID.fullmatch(live_tip or ""):
            return self.blocked_external("no authoritative provider observation was supplied", pending)
        observed: dict[int, Pull] = {}
        for pull in observations:
            if observed.setdefault(pull.number, pull) != pull:
                return self.blocked_external("conflicting provider observations for one pull request", pending)
        if record["stage"] not in {"integration", "finalization"} or (
                record["stage"] == "finalization" and pending):
            return self.blocked_external("the delivery is not at a stage that accepts integration evidence", pending)
        root = self.binding.root
        relocated = None
        if spec_current is not None and spec_current != record.get("spec_current", self.binding.spec):
            try:
                relocated = verify_moved_path(root, self.binding.spec, spec_current,
                                              self.binding.starting_tip, live_tip)
            except Blocked as error:
                return self.blocked_external(str(error), pending)
        replayed = not pending
        for row in accepted:
            seen = observed.get(row["evidence"]["number"])
            if seen is not None and not self.recovered_replay(record, seen):
                return self.blocked_external("conflicting evidence for an already integrated pull request", pending)
        updated = {**record, "receipts": list(record["receipts"])}
        previous = accepted[-1]["evidence"]["accepted_target"] if accepted else self.binding.starting_tip
        gap: str | None = None
        for index, entry in enumerate(pending):
            pull = observed.get(entry.pull.number)
            if pull is None:
                gap = f"no authoritative observation for pull request #{entry.pull.number}"
                break
            try:
                merge = verify_integrated(root, entry, pull, previous, live_tip)
                acceptance = None
                if isinstance(record.get("testing_policy"), dict):
                    restored = self.pending_merge()
                    verify_merge(root, restored, pull, live_tip)
                    acceptance = testing_candidate.check(self.lease, restored, observed=True)
                settled = [] if index else self.settled_effects(record, pull, recovery)
            except RecoveryStop:
                raise
            except Blocked as error:
                gap = f"pull request #{entry.pull.number}: {error}"
                break
            intent = record["intent"]
            if index == 0 and intent is not None and intent.get("number") != entry.pull.number:
                gap = "the interrupted operation belongs to a different pull request"
                break
            if index or intent is None:
                intent = {"number": entry.pull.number, "head": entry.pull.head, "destination": entry.target,
                          "original_base": entry.pull.base, "target_tip": previous, "external": True}
            final = index == len(pending) - 1
            updated["receipts"].append({"stage": "integration", "intent": intent, "evidence": {
                **asdict(pull), "accepted_target": merge, "observed_target": live_tip,
                "retarget": intent.get("retarget"), "external": True,
                **({"candidate_digest": acceptance} if acceptance else {})}})
            self.lease.merge_recovery(updated, settled, settled=True)
            updated.update(intent=None, pending_provider_effects={}, provider_retry_deadlines={})
            if final:
                updated["stage"] = "finalization"
            previous = merge
        if relocated is not None and gap is None:
            updated["spec_current"] = relocated
        if updated != record:
            self.lease.write(updated)
        if gap is not None:
            return self.blocked_external(gap, pending[len(updated["receipts"]) - len(record["receipts"]):])
        return {**self.recovery_report(), "status": "integrated", "replayed": replayed and relocated is None}

    def require_recovery(self) -> Any:
        """Prior-record actions exist only in a session opened for that exact record."""
        recovery = getattr(self.lease, "recovery", None)
        if recovery is None:
            raise Blocked("this action requires a recovery session for the prior record")
        return recovery

    def continuation(self) -> dict[str, Any]:
        """List every unresolved record, then repeat the requested delivery's original preflight.

        Only a record that overlaps the requested delivery stops it.
        """
        requested = self.require_recovery().requested or {}
        root, common_dir = self.binding.root, self.binding.common_dir
        blockers: list[dict[str, Any]] = []

        def blocked(reason: str, action: str) -> dict[str, Any]:
            return {"status": "blocked", "blockers": blockers, "reason": reason, "next_action": action}

        try:
            blockers = unresolved_deliveries(common_dir)
        except Blocked as error:
            return blocked(str(error), "inspect the named record with the owner before a new delivery")
        try:
            spec = spec_selector(root, requested["spec"]).relative_to(root).as_posix()
            remaining = overlap(common_dir, Work("write", root, spec))
            if remaining is not None:
                return blocked(remaining, "recover or abandon that record with live owner authorization")
            fresh = bind(root, requested["spec"], requested["base"], requested["origin"],
                         requested["target_tip"], repository_id=requested.get("repository_id"),
                         run=requested.get("run"))
        except (KeyError, TypeError) as error:
            return blocked("the requested delivery is incomplete", "restart with the full delivery request")
        except Blocked as error:
            return blocked(str(error), "correct the requested delivery inputs and recheck")
        path = common_dir / "orchestrail-delivery" / f"{fresh.key}.json"
        if path.exists() and "abandonment" in load_record(path):
            return blocked("this delivery was abandoned; a later run needs a distinct run identity",
                           "request the delivery again with a new run identity")
        remaining = overlap(common_dir, Work("start", root, fresh.spec, fresh.key))
        if remaining is not None:
            return blocked(remaining, "resume or recover that delivery instead")
        return {"status": "continue", "blockers": blockers, "identity": fresh.identity}

    def recover_record(self, request: dict[str, Any]) -> dict[str, Any]:
        """Reconcile the prior record on live owner authorization, then report continuation."""
        self.require_recovery()
        record = self.lease.read()
        if "abandonment" in record:
            raise Blocked("the delivery was abandoned and cannot be recovered")
        check_authorization(record, self.binding.key, "recover", request.get("authorization"))
        if "observations" in request and "observed" in request:
            raise Blocked("supply either one observation or a list of observations, not both")
        live_tip = request.get("live_tip")
        part = recovery_part(request)
        if "observations" in request:
            if not isinstance(request["observations"], list) or not all(
                    isinstance(row, dict) for row in request["observations"]):
                raise ValueError("observations must be a list of structured pull requests")
            report = self.reconcile_external_integration(
                [Pull(**row) for row in request["observations"]], live_tip, spec_current=request.get("spec_current"),
                **part)
        else:
            observed = request.get("observed")
            if observed is not None and not isinstance(observed, dict):
                raise ValueError("observed must be structured")
            report = self.reconcile_recovered(
                None if observed is None else Pull(**observed), live_tip, outcome=request.get("outcome"),
                retry_after=request.get("retry_after", 0), **part)
        if report["status"] in {"resolved", "integrated"}:
            report["continuation"] = self.continuation()
        return report

    def abandon_record(self, request: dict[str, Any]) -> dict[str, Any]:
        """Abandon the prior record on exact live confirmation, or replay its durable disposition."""
        self.require_recovery()
        record = self.lease.read()
        reason = check_authorization(record, self.binding.key, "abandon", request.get("authorization"))
        stored = record.get("abandonment")
        if stored is not None:
            if reason != stored["reason"]:
                raise Blocked("delivery is already abandoned with a different reason")
            return {"status": "abandoned", "disposition": stored, "replayed": True,
                    "continuation": self.continuation()}
        refuse_credentials(reason, request.get("evidence"))
        disposition = self.lease.abandon(reason, request.get("confirmation"), evidence=request.get("evidence"))
        return {"status": "abandoned", "disposition": disposition, "replayed": False,
                "continuation": self.continuation()}
