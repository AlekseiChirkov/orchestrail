"""Private testing obligations and proof for each verified integration prefix.

The lease holder supplies reviewed applicability, actor identity, impact, reuse
eligibility and runner observations. No submitted command is executed here.
"""

from dataclasses import asdict
from pathlib import Path
from uuid import uuid4

from delivery_git import Entry, Merge
from delivery_state import Blocked, Lease, git, record_digest, refuse_credentials
from delivery_workspace import WorkspaceRefused
from finalization_evidence import blocks, composite_leaves, inactive_fixes, permanent_units
from finalization_support import Refusal, field
from testing_evidence import (
    accepted, artifact, checked_tree, checkout, counted, native_suite, parse_native, retain, snapshot,
)
from testing_methods import current_plan, participants, fields, require, text, unique
from testing_policy import verify


def independent(plan: dict, request: dict) -> dict:
    fields(request, "actor", "reason")
    actor = request["actor"]
    require(actor != plan["assessments"]["author"]["actor"] and actor not in plan["exposed"]
            and request.get("qualified") is True and request.get("verdict") == "accept",
            "independent candidate approval required")
    return {key: request[key] for key in ("actor", "reason", "qualified", "verdict")}


def prerequisites(task: Path, readiness: dict, stack: tuple[Entry, ...]) -> dict:
    """Resolve the active task and all shared branch members using Finalization's grammar."""
    try:
        state = (task / "state.md").read_text()
        items = blocks(state)
        inactive = inactive_fixes(state, task, items)
        indexed = {item["id"]: item for item in items if item["id"] not in inactive}
        positions = {}
        candidates = readiness["repositories"][0]["candidates"]
        require(len(stack) == len(candidates), "ambiguous stack")
        units = permanent_units(task, state, items, inactive)
        if units is not None:
            require(len(units) == len(stack), "incomplete permanent stack")
        for index, entry in enumerate(stack):
            branch = entry.pull.branch
            if units is not None:
                unit = units[index]
                require(branch == field(unit["body"], "branch") == candidates[index]["branch"]
                        and "members" in candidates[index], "incomplete permanent candidate")
                expected = {item["id"] for item in unit["active"]}
            else:
                expected = {name for name, item in indexed.items()
                            if not item["composite"] and field(item["body"], "branch") == branch}
            require(expected, "missing task membership for " + branch)
            if "members" in candidates[index]:
                members = [row.get("leaf", row.get("id")) for row in candidates[index]["members"]]
                unique(members)
                require(set(members) == expected, "incomplete PR membership")
            positions.update({name: index for name in expected})
        require(positions.keys() == {key for key, item in indexed.items() if not item["composite"]},
                "incomplete task coverage")
        return {key: sorted({positions[leaf["id"]] for leaf in composite_leaves(item, indexed, inactive)})
                for key, item in indexed.items()}
    except (Refusal, OSError, UnicodeError, AttributeError, TypeError, KeyError) as error:
        raise Blocked("cannot resolve candidate membership") from error


def freeze(lease: Lease, task: Path, readiness: dict, stack: tuple[Entry, ...], request: dict) -> None:
    record = lease.read()
    require(record["stage"] in ("development", "integration") and not record.get("pending_provider_effects"),
            "cannot freeze candidate obligations")
    fields(request, "task_review")
    refuse_credentials(request)
    positions = prerequisites(task, readiness, stack)
    leaves = request.get("leaves")
    require(isinstance(leaves, dict) and leaves.keys() == record.get("testing_methods", {}).keys(),
            "include every reviewed testing decision")
    rules = {}
    covered = set()
    for leaf, row in leaves.items():
        fields(row, "block", "evidence")
        block = row["block"]
        require(block in positions and block not in covered, "unknown or duplicate task assignment")
        covered.add(block)
        plan = current_plan(record, leaf)
        require(request.get("actor") not in participants(record), "inventory reviewer participated in a leaf")
        review = independent(plan, request)
        proof = accepted(lease, record, leaf)
        require(proof["digest"] == row["evidence"], "stale evidence for " + leaf)
        dependencies = row.get("prerequisites", {})
        reasons = row.get("reasons", {})
        require(isinstance(dependencies, dict) and isinstance(reasons, dict)
                and dependencies.keys() <= plan["guarantees"].keys(), "invalid prerequisites")
        for name, guarantee in plan["guarantees"].items():
            extra = dependencies.get(name, [])
            unique(extra)
            require(set(extra) <= positions.keys(), "unknown guarantee prerequisites")
            needed = sorted({i for source in [block, *extra] for i in positions[source]})
            reason = "requires the listed PRs for " + block
            if max(needed) > max(positions[block]):
                reason = reasons.get(name)
                require(text(reason), "explicit deferral rationale required")
            rule = dict(leaf=leaf, block=block, guarantee=name, first=max(needed),
                        prerequisites=[stack[i].pull.number for i in needed],
                        reason=reason, behavior=guarantee["behavior"],
                        obligation=record_digest(dict(guarantee=guarantee)))
            rules[record_digest(dict(leaf=leaf, guarantee=name))] = rule
    require(covered == positions.keys(), "incomplete task or composite obligations")
    require({rule["first"] for rule in rules.values()} == set(range(len(stack))),
            "every PR needs an applicable guarantee of its own")
    inventory = dict(rules=rules, evidence={leaf: row["evidence"] for leaf, row in leaves.items()},
                     review=review, task_review=request["task_review"],
                     stack=record_digest(dict(entries=list(map(asdict, stack)))))
    if record["stage"] == "integration":
        old = record.get("testing_inventory")
        if not old:
            old = next((item["testing_inventory"] for item in reversed(record.get("testing_history", []))
                        if "testing_inventory" in item), None)
        require(old and old["stack"] == inventory["stack"] and
                all(rules.get(key) == rule for key, rule in old["rules"].items()),
                "renewal cannot drop, replace or defer a frozen guarantee")
        if old == inventory and "testing_candidate" in record:
            return
        if "testing_inventory" in record:
            record.setdefault("testing_superseded", []).append(dict(
                testing_inventory=old, testing_candidate=record.pop("testing_candidate", {})))
    record["testing_inventory"] = inventory
    record["testing_candidate"] = {}
    # Policy reconciliation archives private testing fields. Outstanding reruns
    # belong to the actual tree and guarantee, independent of the review revision.
    if "testing_rechecks" not in record:
        record["testing_rechecks"] = next((item["testing_rechecks"].copy()
                                           for item in reversed(record.get("testing_history", []))
                                           if "testing_rechecks" in item), {})
    lease.write(record)


def prefix(lease: Lease, record: dict, plan: Merge) -> tuple[dict, dict, dict]:
    inventory = record.get("testing_inventory")
    require(inventory and inventory["evidence"].keys() == record.get("testing_methods", {}).keys(),
            "renew candidate inventory")
    stacks = [row["evidence"]["stack"] for row in record["receipts"] if row["stage"] == "development"]
    require(len(stacks) == 1 and inventory["stack"] == record_digest(dict(entries=stacks[0])),
            "candidate inventory does not match the accepted stack")
    for leaf, digest in inventory["evidence"].items():
        require(accepted(lease, record, leaf)["digest"] == digest, "renew evidence for " + leaf)
    merges = [row["evidence"]["merge_commit"] for row in record["receipts"] if row["stage"] == "integration"]
    index = len(merges)
    required, deferred = {}, {}
    for key, rule in inventory["rules"].items():
        (required if rule["first"] <= index else deferred)[key] = rule
    identity = dict(inventory=record_digest(inventory), number=plan.entry.pull.number,
                    head=plan.entry.pull.head, target_tip=plan.target_tip, tree=plan.tree, predecessors=merges)
    histories = record.setdefault("testing_candidate", {})
    candidate = histories.setdefault(record_digest(identity), dict(identity=identity, proofs={}, observations={}))
    require(candidate["identity"] == identity and required, "candidate has no matching prefix")
    return candidate, required, deferred


def materialized(lease: Lease, plan: Merge, request: dict, entry: dict, manual: bool) -> dict:
    root = checkout(lease, request)
    require(root != lease.binding.root and root.resolve() == root, "isolated candidate required")
    try:
        if manual:
            tree, _ = checked_tree(root)
            require(tree == plan.tree, "unexpected manual tree")
            return dict(root=str(root), tree=tree, head=git(root, "rev-parse", "HEAD"))
        current = snapshot(root, request, plan.tree)
        require(current["inputs"] == entry["frozen"]["inputs"], "candidate inputs changed")
        return current
    except OSError as error:
        raise Blocked("candidate inputs unavailable") from error


def same_inputs(current: dict, approved: dict) -> bool:
    """A replacement checkout must use the original runner inputs and dependency snapshot."""
    return all(current.get(key) == approved.get(key) for key in ("inputs", "lockfile"))


def validate_cases(native: str, cases: dict, entry: dict) -> None:
    vitest = entry.get("frozen", {}).get("inputs", {}).get("report") == "vitest-junit"
    results = parse_native(native, 0, {} if vitest else None)
    require(cases and cases.keys() <= results.keys(), "required candidate case missing")


def unsuccessful(native: str, exit_code: int) -> bool:
    """Tell whether a consistent report shows that a finished run failed, for whatever reason."""
    root, suite = native_suite(native)
    cases = suite.findall("testcase")
    # The runner leaves a case without a name when it is interrupted.
    require(all("name" in case.attrib for case in cases), "interrupted run")
    # A case can hold several results or be listed again, and the total of tests includes results that are not shown.
    results = [result.tag for case in cases for result in case]
    failures, errors, skipped = map(results.count, ("failure", "error", "skipped"))
    require(counted(root, suite, failures=failures, errors=errors, skipped=skipped), "inconsistent native counts")
    # The runner exits with 1 after failed cases and with 2 when it could not collect them.
    return failures + errors > 0 and type(exit_code) is int and exit_code in (1, 2)


def open_checks(record: dict, invocations: set[str]) -> list[tuple[str, str]]:
    """List the target tip and guarantee of each given check that has not ended."""
    rules = record.get("testing_inventory", {}).get("rules", {})
    return [(candidate["identity"]["target_tip"], f"{rules[key]['leaf']}/{rules[key]['guarantee']}")
            for candidate in record.get("testing_candidate", {}).values()
            for key, run in candidate["observations"].items()
            if run.get("invocation") in invocations and not run.get("complete")]


def recheck_key(plan: Merge, key: str) -> str:
    return record_digest(dict(number=plan.entry.pull.number, tree=plan.tree, guarantee=key))


def check(lease: Lease, plan: Merge, *, observed: bool = False) -> str | None:
    """Gate every outgoing attempt. Reconcile against sealed proof even after checkout cleanup."""
    record = lease.read()
    # The accepted policy governs an already issued request. A subsequent policy
    # change must not prevent recording the actual effect or permit another write.
    if not isinstance(record.get("testing_policy"), dict):
        verify(lease.binding, record)
        return None
    if not observed:
        verify(lease.binding, record, plan.target_tip)
    require(record["stage"] == "integration" and (observed or not record["pending_provider_effects"]),
            "inactive or pending integration")
    candidate, required, _ = prefix(lease, record, plan)
    for key, rule in required.items():
        leaf, name = rule["leaf"], rule["guarantee"]
        proof = candidate["proofs"].get(key)
        require(recheck_key(plan, key) not in record.get("testing_rechecks", {})
                and proof and proof["digest"] == record_digest(proof["approved"]),
                f"unresolved candidate guarantee {leaf}/{name}")
        approved = proof["approved"]
        require(approved["candidate"] == record_digest(candidate["identity"]) and approved["key"] == key,
                "candidate approval mismatch")
        entry = record["testing_evidence"][leaf]
        if "artifact" in approved:
            validate_cases(artifact(lease, approved["artifact"]), entry["cases"][name], entry)
        if not observed:
            binding = proof.get("restored", approved)
            current = materialized(lease, plan, binding["request"], entry, rule["behavior"] == "n-a")
            require(current == binding["snapshot"] and same_inputs(current, approved["snapshot"]),
                    "candidate checkout or inputs changed")
    return record_digest(dict(identity=candidate["identity"], proofs=candidate["proofs"]))


def handle(controller, request: dict) -> dict:
    lease = controller.lease
    record = lease.read()
    require(record["stage"] == "integration" and not record["pending_provider_effects"],
            "candidate requires active integration without pending effects")
    refuse_credentials(request)
    fields(request, "op", "target_tip")
    tip, op = request["target_tip"], request["op"]
    merged = (record["intent"] or {}).get("merged")
    if merged is None:
        require(verify(lease.binding, record, tip), "candidate testing disabled")
    else:
        # The merge is already on the base, so its own first parent and the accepted policy decide.
        require(isinstance(record.get("testing_policy"), dict) and tip == record["intent"]["target_tip"],
                "check the merged tree at the recorded first parent")
    plan = controller.next_merge(tip)
    if op == "renew":
        development, = controller.stage_evidence("development")
        freeze(lease, Path(development["task"]), development["readiness"], controller.frozen_stack(), request)
        return dict(renewed=True)
    candidate, required, deferred = prefix(lease, record, plan)
    rechecks = record.setdefault("testing_rechecks", {})
    if op == "status":
        return dict(**candidate["identity"], required=list(required.values()), deferred=list(deferred.values()),
                    rerun=[rule for key, rule in required.items() if recheck_key(plan, key) in rechecks],
                    unresolved=[rule for key, rule in required.items() if key not in candidate["proofs"]])
    fields(request, "leaf", "guarantee")
    leaf, name = request["leaf"], request["guarantee"]
    key = record_digest(dict(leaf=leaf, guarantee=name))
    require(key in required, "guarantee is not applicable")
    recheck = recheck_key(plan, key)
    entry = record["testing_evidence"][leaf]
    manual = required[key]["behavior"] == "n-a"
    identity = record_digest(candidate["identity"])
    observations = candidate["observations"]
    run = observations.get(key)
    if op == "review":
        require(run and run.get("complete") and request.get("digest") == record_digest(run),
                "missing candidate observation")
        current = materialized(lease, plan, run["request"], entry, manual)
        require(current == run["snapshot"], "changed candidate observation")
    else:
        if op == "finish":
            require(run and not run.get("complete") and run.get("invocation")
                    and request.get("invocation") == run["invocation"],
                    "stale candidate invocation")
            observations[key] = dict(incomplete=True)
            lease.write(record)
            current = materialized(lease, plan, request, entry, manual)
            if (merged is not None and current == run["snapshot"] and request.get("complete") is True
                    and request.get("exit_code") != 0
                    and unsuccessful(request.get("native"), request.get("exit_code"))):
                raise WorkspaceRefused("merged-candidate-failed", f"merge commit {merged['merge_commit']} fails "
                                       f"{leaf}/{name}; the owner decides on a repeated check or a new run")
            require(current == run["snapshot"] and request.get("complete") is True and
                    type(request.get("exit_code")) is int and request["exit_code"] == 0,
                    "partial or changed candidate run")
            native = request.get("native")
            validate_cases(native, entry["cases"][name], entry)
            run.update(artifact=retain(lease, native), complete=True)
            observations[key] = run
            lease.write(record)
            return dict(digest=record_digest(run))
        current = materialized(lease, plan, request, entry, manual)
        inputs = dict(root=current["root"])
        if not manual:
            inputs.update({k: request[k] for k in ("argv", "cwd", "environment", "tests", "fixtures",
                                                     "report", "lockfile") if k in request})
        if op == "restore":
            proof = candidate["proofs"].get(key)
            require(proof and same_inputs(current, proof["approved"]["snapshot"]),
                    "no equivalent candidate proof")
            proof["restored"] = dict(request=inputs, snapshot=current)
            lease.write(record)
            return dict(approved=proof["digest"])
        run = dict(snapshot=current, request=inputs, candidate=identity, key=key)
        if op in ("begin", "manual"):
            require(manual == (op == "manual"), "wrong candidate observation type")
            candidate["proofs"].pop(key, None)
            if manual:
                fields(request, "justification", "observation")
                run.update(justification=request["justification"], observation=request["observation"], complete=True)
            else:
                run.update(invocation=uuid4().hex)
            observations[key] = run
            rechecks[recheck] = identity
            lease.write(record)
            controller.candidate_tips.add(tip)
            controller.leave_integration()
            if manual:
                return dict(digest=record_digest(run))
            controller.candidate_runs.add(run["invocation"])
            return dict(invocation=run["invocation"])
        require(op == "reuse" and key not in observations and recheck not in rechecks
                and request.get("equivalent") is True and request.get("eligible") is True
                and request.get("impact", "unaffected") == "unaffected",
                "independent eligible input equivalence required")
        source = entry["accepted"]
        if "lockfile" in current:
            previous = entry["runs"][entry["latest"]["validation"]]["lockfile"]
            require(previous == current["lockfile"], "dependency lockfile changed")
        require(source["tree"] == plan.tree or request.get("impact") == "unaffected",
                "different tree requires unaffected impact or new proof")
        run.update(reused=source["digest"], equivalent=True, eligible=True)
    impact = request.get("impact")
    if required[key]["first"] < len(candidate["identity"]["predecessors"]):
        require(impact in ("affected", "uncertain", "unaffected") and
                (op != "reuse" or impact == "unaffected"), "prior guarantee needs reviewed impact")
    require(request.get("actor") not in participants(record), "candidate reviewer participated in a leaf")
    approved = dict(run, review=independent(current_plan(record, leaf), request), impact=impact)
    if op == "review":
        require(rechecks.get(recheck) == identity, "review must cover the latest candidate attempt")
        del rechecks[recheck]
    proof = candidate["proofs"][key] = dict(approved=approved, digest=record_digest(approved))
    observations.pop(key, None)
    lease.write(record)
    controller.candidate_tips.add(tip)
    return dict(approved=proof["digest"])
