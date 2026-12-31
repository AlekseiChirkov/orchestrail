#!/usr/bin/env python3
"""Hold the session locks for an active workflow and exchange JSON lines."""

from __future__ import annotations

import argparse
from dataclasses import asdict
import json
import os
from pathlib import Path
import subprocess
import sys
from typing import Any

from delivery_cleanup import cleanup
from delivery_closure import recorded_changes, verify_staged
from delivery_controller import Checkpoints, RecoveryStop, recovery_part
from delivery_git import Pull
from delivery_locks import LockRefused, exclusive_gate, held_locks
from delivery_numbers import KINDS, allocate
from delivery_state import (
    RECORD_LIMIT, Blocked, Lease, ProjectLease, RecoveryLease, SessionLease, active_delivery_task, bind,
    lookup_delivery, recovery_for_key, resume, session_spec, unresolved_deliveries, working_repository,
)
from delivery_workspace import (
    WorkspaceRefused, prepare_delivery, provision, record_setup, refuse_unfinished, require_setup,
)
from finalization_support import Refusal

RECOVERY_ACTIONS = {"blockers", "status", "recover", "abandon", "recheck"}


def dispatch(controller: Checkpoints, request: dict[str, Any]) -> Any:
    if not isinstance(request, dict) or any(
        name in request and not isinstance(request[name], dict)
        and not (name == "report" and request.get("action") in ("testing-evidence", "testing-candidate")
                 and request[name] == "vitest-junit")
        for name in ("report", "readiness", "pull", "intent", "decision", "policy", "evidence", "confirmation")
    ):
        raise ValueError("delivery session expects structured evidence")
    recovering = getattr(controller.lease, "recovery", None) is not None
    if recovering and request["action"] not in RECOVERY_ACTIONS:
        raise Blocked("this action is not available in a recovery session")
    record = controller.lease.read()
    # The controller stops a guarded request beside a pending effect itself and names the operation.
    guarded = request["action"] == "begin-publication" and request.get("recovery") is not None
    if (not recovering and not guarded and isinstance(record.get("testing_policy"), dict)
            and record.get("pending_provider_effects")
            and request["action"] not in {"status", "report", "blockers", "reconcile-publication",
                                          "confirm-unapplied", "schedule-poll", "poll-pending"}):
        raise Blocked("reconcile the pending provider effect first")
    match request["action"]:
        case "testing-candidate":
            from testing_candidate import handle
            return handle(controller, request)
        case "testing-evidence":
            from testing_evidence import handle
            return handle(controller.lease, request)
        case "testing-method":
            from testing_methods import handle
            return handle(controller.lease, request)
        case "testing-policy":
            return controller.testing_policy()
        case "selection-write" | "selection-read" | "selection-recover" | "selection-dispatch" | "selection-reconcile":
            from selection_checkpoint import handle
            if record["stage"] != "development" or not record["intent"]:
                raise Blocked("selection requires active development")
            controller.testing_policy()
            root = controller.binding.root
            if root / request["task"] != active_delivery_task(controller.binding):
                raise Blocked("selection task does not match the delivery spec")
            return handle(root, controller.lease, request)
        case "blockers":
            return unresolved_deliveries(controller.binding.common_dir)
        case "status":
            # Never expose private assessments through general progress queries.
            return {key: value for key, value in record.items()
                    if key == "testing_policy" or not key.startswith("testing_")}
        case "recover":
            return controller.recover_record(request)
        case "abandon":
            return controller.abandon_record(request)
        case "recheck":
            controller.require_recovery()
            return controller.continuation()
        case "begin-draft":
            controller.require_draft_policy()
            return controller.begin_draft()
        case "begin-draft-write":
            controller.require_draft_policy()
            return controller.begin_draft_write(request["digest"])
        case "recover-draft-write":
            return controller.recover_draft_write()
        case "accept-draft":
            return controller.draft_ready(request["report"])
        case "record-setup":
            return record_setup(controller.binding.common_dir, controller.lease.locks.spec, controller.binding.root,
                                request)
        case "begin-development":
            require_setup(controller.binding.common_dir, controller.lease.locks.spec)
            return controller.begin_development()
        case "check-policy":
            return controller.check_policy(request["policy"], request["target_tip"])
        case "record-decision":
            return controller.record_decision(request["decision"])
        case "report":
            return controller.report(request.get("blocker"))
        case "accept-ready-stack":
            entries = controller.ready_stack(Path(request["task"]), request["readiness"],
                                             [Pull(**row) for row in request["pulls"]],
                                             testing=request.get("testing"))
            return [asdict(entry) for entry in entries]
        case "next-merge" | "begin-merge":
            plan = controller.next_merge(request["target_tip"])
            if request["action"] == "begin-merge":
                controller.begin_merge(plan, request["verified_tree"])
            return asdict(plan)
        case "acquire-integration":
            return controller.acquire_integration()
        case "release-integration":
            return controller.release_integration()
        case "replan-merge":
            return asdict(controller.replan_merge(request["target_tip"], request["verified_tree"]))
        case "begin-publication":
            return controller.begin_publication(Pull(**request["pull"]), request["target_tip"], request["policy"],
                                                **recovery_part(request))
        case "schedule-poll":
            return controller.schedule_poll(request.get("retry_after", 0))
        case "poll-pending":
            return controller.poll_pending()
        case "reconcile-publication":
            return controller.reconcile_publication(Pull(**request["pull"]), request["target_tip"],
                                                    **recovery_part(request))
        case "confirm-unapplied":
            return controller.confirm_unapplied(request["intent"], Pull(**request["pull"]),
                                                request["target_tip"], request["provider_outcome"],
                                                retry_after=request.get("retry_after", 0),
                                                **recovery_part(request))
        case "begin-finalization":
            return controller.begin_finalization()
        case "accept-finalization":
            return controller.accept_finalization(request["report"])
        case "begin-closure":
            return [asdict(change) for change in controller.begin_closure(request["target_tip"])]
        case "reserve-closure-branch":
            return controller.reserve_closure_branch(request["branch"], request["target_tip"])
        case "verify-staged-closure":
            intent = controller.closure_intent()
            return verify_staged(controller.binding.root, intent["publication"]["parent"], recorded_changes(intent))
        case "accept-closure-commit":
            return controller.accept_closure_commit(request["branch"], request["head"])
        case "plan-closure":
            return asdict(controller.plan_closure(Pull(**request["pull"]), request["target_tip"]))
        case "closure-step":
            return controller.closure_step()
        case "rebuild-closure":
            return controller.rebuild_closure(request["target_tip"], request.get("replacements"))
        case "accept-closure-review":
            return controller.accept_closure_review(request["review"])
        case "accept-superseded-closure":
            return controller.accept_superseded_closure(Pull(**request["pull"]))
        case _:
            raise Blocked("unrecognized delivery session operation")


def reply(**fields: Any) -> None:
    print(json.dumps(fields, sort_keys=True), flush=True)


def refuse(error: Exception) -> int:
    """Report a refusal with its code, and with the holder when a lock is busy."""
    if isinstance(error, RecoveryStop):
        reply(ok=False, error=str(error), code=error.decision["reason"], recovery=error.decision)
    elif isinstance(error, LockRefused):
        reply(ok=False, error=str(error), code=error.code, holder=error.holder)
    elif isinstance(error, WorkspaceRefused):
        reply(ok=False, error=str(error), code=error.code)
    elif isinstance(error, Refusal):
        reply(ok=False, error=f"{error.check}: {error.reason}", code=error.check)
    else:
        reply(ok=False, error=str(error))
    return 1


def standalone_lease(work: Path, spec: str | None, names: list[str]) -> SessionLease:
    """Choose the locks of a writer in one checkout, or in the repositories of a project root."""
    try:
        root, common_dir = working_repository(work)
    except Blocked as error:
        if not names:
            raise Blocked(f"{work} is not a Git repository; a multi-repository project names each participating "
                          "repository with --repo <directory>") from error
        project = work.resolve()
        selected = None if spec is None else session_spec(project, spec)
        return ProjectLease(project, participating_repositories(project, names), selected)
    if names:
        raise Blocked("--repo needs a project root that is not a Git repository")
    return SessionLease(root, common_dir, None if spec is None else session_spec(root, spec))


def participating_repositories(project: Path, names: list[str]) -> list[tuple[Path, Path]]:
    """Resolve repositories that are direct children of a project root."""
    present = os.listdir(project)
    checkouts = []
    for name in names:
        path = project / name
        if name not in present or names.count(name) > 1:
            raise Blocked(f"--repo has to name a different directory directly below {project}: {name}")
        try:
            found = working_repository(path)
        except Blocked:
            found = None
        if found is None or found[0] != path:
            raise Blocked(f"--repo names no Git repository: {name}")
        checkouts.append(found)
    return checkouts


def list_locks(root: Path) -> int:
    """List held locks and their holders without taking one or writing."""
    try:
        _, common_dir = working_repository(root)
        reply(ok=True, locks=held_locks(common_dir))
    except (Blocked, OSError) as error:
        return refuse(error)
    return 0


def inspect(root: Path) -> int:
    """Answer blocker listings before binding, without taking the lease or writing."""
    try:
        _, common_dir = working_repository(root)
        reply(ok=True, mode="inspect")
        while line := sys.stdin.buffer.readline(RECORD_LIMIT + 1):
            try:
                if len(line) > RECORD_LIMIT:
                    raise Blocked("delivery session request exceeds byte limit")
                request = json.loads(line)
                if not isinstance(request, dict) or request.get("action") != "blockers":
                    raise Blocked("unrecognized delivery session operation")
                reply(ok=True, result=unresolved_deliveries(common_dir))
            except Blocked as error:
                reply(ok=False, error=str(error))
            except ValueError:
                reply(ok=False, error="invalid delivery session request")
    except (Blocked, OSError) as error:
        reply(ok=False, error=str(error))
        return 1
    return 0


def _unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate request fields")
    return result


def serve(controller: Checkpoints | None, root: Path, writer: SessionLease) -> None:
    while line := sys.stdin.buffer.readline(RECORD_LIMIT + 1):
        if len(line) > RECORD_LIMIT:
            raise Blocked("delivery session request exceeds byte limit")
        try:
            request = json.loads(line, object_pairs_hook=_unique)
            if not isinstance(request, dict):
                raise ValueError("expected session request")
            if controller is None and request.get("action") == "record-setup":
                result = record_setup(writer.directory.parent, writer.locks.spec, root, request)
            elif controller is None:
                from selection_checkpoint import handle
                result = handle(root, writer, request)
            else:
                result = dispatch(controller, request)
            reply(ok=True, result=result)
        except (Blocked, Refusal) as error:
            refuse(error)
        except (TypeError, ValueError, KeyError, RecursionError):
            reply(ok=False, error="invalid delivery session request")


def reconcile_testing(args: argparse.Namespace, base: str) -> None:
    from testing_policy import proposal, reconcile
    binding, _ = lookup_delivery(args.root, args.spec, base, args.origin, args.target_tip,
                                 repository_id=args.repository_id)
    with Lease(binding) as lease:
        reply(ok=True, proposal=proposal(lease, args.target_tip)[2])
        line = sys.stdin.buffer.readline(RECORD_LIMIT + 1)
        try:
            request = json.loads(line, object_pairs_hook=_unique)
            if len(line) > RECORD_LIMIT or not isinstance(request, dict):
                raise ValueError()
        except (ValueError, RecursionError) as error:
            raise Blocked("invalid testing policy authorization") from error
        reconcile(lease, args.target_tip, request)
        reply(ok=True, renewed_reviews_required=True)


def deployment_gate(command: list[str]) -> int:
    """Acquire each physical repository once before starting any deployment writes."""
    descriptors = []
    try:
        engine = Path(__file__).with_name("deploy-skills.py")
        selected = subprocess.run([sys.executable, "-IB", str(engine), "list-repositories"],
                                  stdout=subprocess.PIPE, text=True)
        if selected.returncode:
            return selected.returncode
        projects: dict[Path, set[str]] = {}
        for line in selected.stdout.splitlines():
            project, checkout = json.loads(line)
            root, common = working_repository(Path(checkout))
            if root != Path(checkout):
                raise Blocked(f"cannot identify registered checkout {checkout}")
            projects.setdefault(common, set()).add(project)
        busy = False
        for common in sorted(projects):
            try:
                descriptors.append(exclusive_gate(common))
            except Blocked as error:
                busy = True
                names = ", ".join(sorted(projects[common]))
                print(f"deployment blocked: {names} ({common}): {error}", file=sys.stderr)
                for lock in held_locks(common):
                    print(json.dumps(lock["holder"]), file=sys.stderr)
        if busy:
            return 4
        # Keep the gates held even if the supervisor dies before its child.
        status = subprocess.run(command, pass_fds=descriptors).returncode
        return status if status >= 0 else 128 - status
    except (OSError, Blocked, ValueError) as error:
        print(f"deployment gate failed: {error}", file=sys.stderr)
        return 1
    finally:
        for descriptor in descriptors:
            os.close(descriptor)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    if sys.argv[1:2] == ["--deployment-gate"]:
        if len(sys.argv) < 4 or sys.argv[2] != "--":
            parser.error("--deployment-gate requires -- <command>")
        return deployment_gate(sys.argv[3:])
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--standalone", action="store_true")
    parser.add_argument("--spec")
    parser.add_argument("--base")
    parser.add_argument("--origin")
    parser.add_argument("--target-tip")
    parser.add_argument("--repository-id", type=int)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--reconcile-testing-policy", action="store_true")
    parser.add_argument("--inspect", action="store_true")
    parser.add_argument("--locks", action="store_true")
    parser.add_argument("--recover", metavar="KEY")
    parser.add_argument("--run")
    parser.add_argument("--repo", action="append", default=[], metavar="DIRECTORY")
    parser.add_argument("--provision", action="store_true")
    parser.add_argument("--recreate", type=Path, metavar="PATH")
    parser.add_argument("--allocate", choices=KINDS)
    parser.add_argument("--slug")
    parser.add_argument("--cleanup", action="store_true")
    parser.add_argument("--without-delivery", action="store_true")
    args = parser.parse_args()
    if (args.allocate is None) != (args.slug is None):
        parser.error("--allocate and --slug require each other")
    if args.allocate is not None:
        if any(value != parser.get_default(name) for name, value in vars(args).items()
               if name not in ("root", "allocate", "slug")):
            parser.error("--allocate accepts only --root and --slug")
        try:
            reply(ok=True, number=allocate(args.root, args.allocate, args.slug))
        except (Blocked, OSError) as error:
            return refuse(error)
        return 0
    if args.without_delivery and not args.cleanup:
        parser.error("--without-delivery requires --cleanup")
    if args.cleanup:
        if args.spec is None or any(value != parser.get_default(name) for name, value in vars(args).items()
                                    if name not in ("root", "spec", "cleanup", "without_delivery")):
            parser.error("--cleanup requires --spec and accepts only --root, --spec and --without-delivery")
        try:
            reply(ok=True, **cleanup(args.root, args.spec, args.without_delivery))
        except (Blocked, OSError) as error:
            return refuse(error)
        return 0
    if args.repo and not args.standalone:
        parser.error("--repo requires --standalone")
    if args.recreate is not None and not args.provision:
        parser.error("--recreate requires --provision")
    if args.provision:
        if args.spec is None or args.base is None:
            parser.error("--provision requires --spec and --base")
        if (args.standalone or args.resume or args.inspect or args.locks or args.reconcile_testing_policy
                or any(value is not None for value in (args.origin, args.target_tip, args.repository_id,
                                                       args.recover, args.run))):
            parser.error("--provision accepts only --root, --spec, --base and --recreate")
        try:
            reply(ok=True, **provision(args.root, args.spec, args.base, args.recreate))
        except (Blocked, OSError) as error:
            return refuse(error)
        return 0
    if args.reconcile_testing_policy and not args.resume:
        parser.error("--reconcile-testing-policy requires --resume")
    binding_args = (args.spec, args.origin, args.target_tip, args.repository_id)
    if args.locks and (args.inspect or args.standalone or args.resume or args.base is not None
                       or args.recover is not None or args.run is not None
                       or any(value is not None for value in binding_args)):
        parser.error("--locks accepts only --root")
    if args.inspect and (args.standalone or args.resume or args.base is not None
                         or any(value is not None for value in binding_args)):
        parser.error("--inspect accepts only --root")
    if args.recover is not None and (args.inspect or args.standalone or args.resume):
        parser.error("--recover cannot be combined with --inspect, --standalone or --resume")
    if args.run is not None and (args.inspect or args.standalone or args.resume):
        parser.error("--run applies only to a new delivery or a recovery request")
    if args.inspect:
        return inspect(args.root)
    if args.locks:
        return list_locks(args.root)
    if args.standalone and (any(value is not None for value in binding_args[1:]) or args.base is not None
                            or args.resume):
        parser.error("--standalone accepts only --root and --spec")
    if not args.standalone and any(value is None for value in binding_args):
        parser.error("delivery requires --spec, --origin, --target-tip and --repository-id")
    try:
        if args.standalone:
            with standalone_lease(args.root, args.spec, args.repo) as writer:
                writer.require_resolved()
                reply(ok=True, mode="standalone")
                serve(None, writer.root, writer)
            return 0
        if args.recover is not None:
            requested = {"spec": args.spec, "base": "dev" if args.base is None else args.base,
                         "origin": args.origin, "target_tip": args.target_tip,
                         "repository_id": args.repository_id, "run": args.run}
            recovery = recovery_for_key(args.root, args.recover, requested)
            with RecoveryLease(recovery) as lease:
                controller = Checkpoints(recovery.binding, lease)
                reply(ok=True, mode="recovery", stage=lease.read()["stage"], identity=recovery.binding.identity)
                serve(controller, controller.binding.root, lease)
            return 0
        base = "dev" if args.base is None else args.base
        root, common_dir = working_repository(args.root)
        refuse_unfinished(common_dir, root)  # The lease repeats this; missing files would hide the cause here.
        if args.reconcile_testing_policy:
            reconcile_testing(args, base)
            return 0
        if args.resume:
            binding = resume(args.root, args.spec, base, args.origin, args.target_tip,
                             repository_id=args.repository_id)
        else:
            prepare_delivery(args.root, args.spec, base, args.origin, args.target_tip)
            binding = bind(args.root, args.spec, base, args.origin, args.target_tip,
                           repository_id=args.repository_id, run=args.run)
        with Lease(binding) as lease:
            controller = Checkpoints(binding, lease)
            reply(ok=True, stage=lease.read()["stage"], identity=binding.identity)
            serve(controller, controller.binding.root, lease)
    except (Blocked, OSError) as error:
        return refuse(error)
    return 0


if __name__ == "__main__":
    sys.exit(main())
