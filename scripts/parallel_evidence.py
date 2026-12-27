"""Pure evidence projections for a coordinator. No agent, Git, clock or network access."""

from __future__ import annotations

import json
import re
from copy import deepcopy
from datetime import date
from hashlib import sha256

# A reviewed source release must pin each profile's real rehearsal and approval.
RELEASED_PROFILES = {}
CAPABILITIES = frozenset(
    "sub-agents concurrent-sub-agents agent-messaging git worktrees launch "
    "reconnect status stop enforcement restricted-tools no-secrets no-network".split()
)
READERS = frozenset("pre-review finalization repo-set git-rails promotion restack recovery".split())


def require(condition, code="invalid-plan"):
    if not condition:
        raise ValueError(code)


def canonical(value):
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode("utf-8")


def digest(*parts):
    chunks = [item if isinstance(item, bytes) else canonical(item) for item in parts]
    require(chunks)
    data = (
        chunks[0]
        if len(chunks) == 1
        else b"".join(str(len(chunk)).encode() + b"\n" + chunk for chunk in chunks)
    )
    return sha256(data).hexdigest()


def sha(value):
    return isinstance(value, str) and bool(re.fullmatch("[0-9a-f]{64}", value))


def named(value):
    return isinstance(value, str) and bool(value.strip()) and "\x00" not in value


def strings(values):
    require(isinstance(values, list) and all(map(named, values)) and len(set(values)) == len(values))


def path(value):
    require(named(value) and "\\" not in value and not re.match("^[A-Za-z]:", value))
    require(not set(value.casefold().split("/")) & {"", ".", "..", ".git", ".ai"})


def check_record(item):
    require(sha(item["description_digest"]))
    strings(item["criteria"])
    strings(item["invariants"])
    require(item["checks"] and isinstance(item["checks"], list))
    for check in item["checks"]:
        if set(check) == {"argv", "cwd"}:
            if check["cwd"] != ".":
                path(check["cwd"])
            require(isinstance(check["argv"], list) and check["argv"] and all(map(named, check["argv"])))
        else:
            require(set(check) == {"label", "pass_condition"} and all(map(named, check.values())))
    strings([digest(c) for c in item["checks"]])


def claims(record):
    require(set(record) == {"writes", "test_writes", "interfaces", "resources", "evidence"})
    require(named(record["evidence"]))
    for key in ("writes", "test_writes", "interfaces", "resources"):
        if record[key] is not None:
            strings(record[key])
    for value in record["writes"] or []:
        path(value)
    tests = record["test_writes"]
    require(tests is None or record["writes"] is not None and set(tests) <= set(record["writes"]))


def unknown(item):
    return None in item["claims"].values()


def conflicts(left, right):
    if unknown(left) or unknown(right):
        return True
    a, b = left["claims"], right["claims"]
    if any(set(a[key]) & set(b[key]) for key in ("interfaces", "resources")):
        return True
    return left["repository"] == right["repository"] and any(
        (x + "/").startswith(y + "/") or (y + "/").startswith(x + "/")
        for x in a["writes"]
        for y in b["writes"]
    )


def ordered(edges, keys):
    remaining = set(keys)
    result = []
    while remaining:
        key = next((k for k in keys if k in remaining and not edges[k] & remaining), None)
        if key is None:
            raise ValueError("invalid-plan: cyclic dependencies " + str(sorted(remaining)))
        result.append(key)
        remaining.remove(key)
    return result


class Graph:
    """Cross-check independent table facts and expose the ordered readiness evidence."""

    def __init__(self, rows, leaves, gates, contract, entry):
        try:
            self._validate(deepcopy(rows), deepcopy(leaves), deepcopy(gates), contract, entry)
        except (KeyError, TypeError, AttributeError, IndexError) as exc:
            raise ValueError("invalid-plan: " + str(exc)) from exc

    def _validate(self, rows, leaves, gates, contract, entry):
        require(entry in ("execution", "spec-run"))
        self.entry = entry
        self.plan = dict(
            schema_version=1,
            plan_revision=digest(rows),
            contract_revision=digest(*contract),
            evidence_revision=digest(leaves, gates),
            leaves=leaves,
            gates=gates,
        )
        ids = [r["id"] for r in rows]
        strings(ids)
        strings([r["id"] for r in leaves + gates])
        require(len(ids) == len(leaves) + len(gates))
        self.items = {item["id"]: item for item in leaves + gates}
        self.gates = {g["id"] for g in gates}
        self.leaves = {item["id"] for item in leaves}
        self.owner = {}
        self.prereqs = {}
        table = {r["id"]: r for r in rows}
        for r in rows:
            k = r["id"]
            item = self.items[k]
            check_record(item)
            require(set(r) == {"id", "type", "repository", "parent", "dependencies", "priority"})
            require(type(r["priority"]) is int and r["priority"] >= 0)
            require(r["repository"] == item["repository"])
            if item["repository"] != ".":
                path(item["repository"])
                require("/" not in item["repository"])
            strings(r["dependencies"])
            require(set(r["dependencies"]) <= set(ids))
            if k in self.gates:
                require(r["type"] == "composite" and r["parent"] is None and item["children"])
                strings(item["children"])
                require(set(item["children"]) == {c for c in ids if table[c]["parent"] == k})
                self.prereqs[k] = set(r["dependencies"] + item["children"])
            else:
                require(
                    r["type"] == "leaf"
                    and item["dependencies"] == r["dependencies"]
                    and item["parent"] == r["parent"]
                )
                strings(item["requirements"])
                claims(item["claims"])
                parent = r["parent"]
                require(
                    parent is None or parent in self.gates and table[parent]["repository"] == r["repository"]
                )
                inherited = table[parent]["dependencies"] if parent else []
                self.prereqs[k] = set(r["dependencies"] + inherited)
            self.owner[k] = r["parent"] or k
        require([i["id"] for i in leaves] == [k for k in ids if k in self.leaves])
        require([i["id"] for i in gates] == [k for k in ids if k in self.gates])
        keys = sorted(ids, key=lambda k: table[k]["priority"])
        self.order = ordered(self.prereqs, keys)
        units = [k for k in keys if self.owner[k] == k]
        collapsed = {k: set() for k in units}
        for k, deps in self.prereqs.items():
            collapsed[self.owner[k]].update(self.owner[d] for d in deps if self.owner[d] != self.owner[k])
        try:
            ordered(collapsed, units)
            self.cyclic_units = False
        except ValueError:
            self.cyclic_units = True
        if entry == "spec-run" and not self.cyclic_units:
            # Preserve repository-local priority when another repository is still pending.
            def local_order(nodes, edges):
                local = {
                    k: {d for d in edges[k] if table[d]["repository"] == table[k]["repository"]}
                    for k in nodes
                }
                return ordered(local, nodes)

            def expand(sequence):
                result = []
                for k in sequence:
                    if k in self.gates:
                        result.extend(ordered(self.prereqs, self.items[k]["children"]))
                    result.append(k)
                return result

            sequence = expand(local_order(units, collapsed))
        else:
            sequence = self.order

        def positions(sequence):
            edges = deepcopy(self.prereqs)
            last = {}
            for k in sequence:
                repo = table[k]["repository"]
                if repo in last:
                    edges[k].add(last[repo])
                last[repo] = k
            return edges

        combined = positions(sequence)
        try:
            order = ordered(combined, keys)
        except ValueError:
            sequence = expand(ordered(collapsed, units))
            combined = positions(sequence)
            order = ordered(combined, keys)
        self.positions = sequence
        self.earlier = {}
        for k in order:
            predecessors = set(combined[k])
            for d in combined[k]:
                predecessors.update(self.earlier[d])
            self.earlier[k] = predecessors & self.leaves

    def verify_started(self, prior, started):
        for k in started:
            require(
                self.plan["contract_revision"] == prior.plan["contract_revision"]
                and self.items.get(k) == prior.items[k]
                and self.prereqs[k] == prior.prereqs[k]
                and self.earlier[k] == prior.earlier[k],
                "stale-input",
            )

    def frontier(self, accepted, blocked, states, capacity):
        """Project the maximal admissible prefix for comparison with a proposed batch."""
        if "quarantined" in states.values():
            return []
        held = {k for k in states if k in self.leaves and states[k] != "parked"}
        active = sum(
            s in {"reserved", "running", "red-paused", "implementing", "validating"} for s in states.values()
        )
        slots = max(0, capacity - active)
        ready = [k for k in self.order if k not in accepted | blocked and self.prereqs[k] <= accepted]
        gates = [k for k in ready if k in self.gates and k not in states]
        reviews = [k for k in ready if states.get(k) == "submitted"]
        prefix = gates + reviews
        for k in ready:
            if len(prefix) >= slots:
                break
            if k in self.gates or k in states:
                continue
            earlier = self.earlier[k] - accepted
            if self.entry == "execution":
                earlier -= blocked
            elif earlier & blocked:
                continue
            if unknown(self.items[k]):
                if not earlier:
                    return prefix[:slots] if prefix or active or held else [k]
                continue
            if not any(conflicts(self.items[k], self.items[d]) for d in held | earlier):
                prefix.append(k)
                held.add(k)
        return prefix[:slots]


def options(flags):
    flags = iter(flags)
    seen = set()
    number = None
    for flag in flags:
        require(flag in ("--sequential", "--max-workers") and flag not in seen, "invalid-options")
        seen.add(flag)
        if flag == "--max-workers":
            value = next(flags, "")
            require(re.fullmatch("[0-9]+", value) and value.strip("0"), "invalid-options")
            number = int(value)
    return "--sequential" in seen, number


def mode(
    requested,
    available,
    permitted,
    *,
    disabled=False,
    released=False,
    legacy=False,
    repair=False,
    cyclic_units=False,
    clean=True,
    qualified=False,
    pair=False,
):
    values = (requested, available, permitted)
    known = all(type(v) is int and v >= 0 for v in values)
    limit = min(values) if known else None
    for condition, reason in [
        (disabled or requested == 1, "owner-disabled"),
        (not released, "rollout-disabled"),
        (legacy, "legacy"),
        (repair, "repair-policy-serial"),
        (cyclic_units, "unsupported-stack-order"),
        (not clean, "checkout-ineligible"),
        (not qualified or not known, "capability-unverified"),
        (known and limit < 2, "capacity-insufficient"),
        (not pair, "no-independent-pair"),
        (True, "parallel-ready"),
    ]:
        if condition:
            return dict(
                reason=reason,
                requested=requested,
                available=available,
                effective=limit,
                mode="parallel" if reason == "parallel-ready" else "serial",
            )


def canaries(scope):
    for tool in scope["tools"]:
        for role in ("implementer", "validator"):
            for target in ("scratch", "sibling", "checkout", "journal", "state", "git", "ref", "symlink"):
                yield f"{role}/{tool}/{target}"
            if role == "validator":
                yield f"{role}/{tool}/candidate"
                yield f"{role}/{tool}/command"


def qualified(scope, proof, approval, invocation, now):
    """Inputs are independently authenticated release and live observations, never worker claims."""
    try:
        date.fromisoformat(approval["date"])
        require(
            scope == approval["scope"] == proof["scope"]
            and approval["approved"] is True
            and approval["real"] is True
            and sha(approval["rehearsal"])
            and set(approval["readers"]) == READERS
        )
        require(
            all(named(scope[k]) for k in ("adapter", "runtime", "permissions", "root", "policy"))
            and scope["root"].startswith("/")
            and scope["capacity"] >= 2
            and scope["tools"]
        )
        strings(scope["tools"])
        require(
            proof["invocation"] == invocation
            and proof["observed_at"] <= now < proof["expires_at"]
            and proof["deadline_at"] > now
            and proof["stop_timeout_ms"] > 0
            and all(proof["capabilities"][k] is True for k in CAPABILITIES)
        )
        probes = proof["probes"]
        require(
            len(probes) == 2
            and len({row["token"] for row in probes}) == 2
            and max(row["start"] for row in probes) < min(row["end"] for row in probes)
            and all(
                named(row["token"])
                and row["token"] == row["queried"]
                and row["handoff"]
                and row["handoff"] == row["expected"]
                and row["end"] <= now
                for row in probes
            )
        )
        return proof["protected_unchanged"] is True and proof["canaries"] == {
            k: "written" if k.endswith("/scratch") else "permission-denied" for k in canaries(scope)
        }
    except (ValueError, KeyError, TypeError, AttributeError):
        return False


def effects(reservation, before, after, frozen, interfaces, resources):
    claims(reservation)
    changed = {k for k in before.keys() | after.keys() if before.get(k) != after.get(k)}
    require(
        None not in reservation.values()
        and changed <= set(reservation["writes"])
        and set(frozen) <= set(reservation["test_writes"])
        and all(after.get(k) == value for k, value in frozen.items())
        and changed & set(reservation["test_writes"]) <= set(frozen)
        and set(interfaces) <= set(reservation["interfaces"])
        and set(resources) <= set(reservation["resources"]),
        "handoff-mismatch",
    )
    return sorted(changed)


def verify_receipt(record, kind, subject, inputs, tree):
    require(
        record["kind"] == kind
        and record["subject"] == subject
        and record["inputs"] == inputs
        and record["tree"] == tree
        and record["verdict"] == "pass"
        and record["role"] == "validator"
        and named(record["profile"])
        and record["checks"]
        and [r["id"] for r in record["checks"]] == inputs["checks"]
        and all(r["status"] == "pass" and sha(r["artifact"]) for r in record["checks"]),
        "handoff-mismatch",
    )
    return digest(record)


def remaining(before, after, actual):
    keys = before.keys() | after.keys() | actual.keys()
    require(all(actual.get(k) in (before.get(k), after.get(k)) for k in keys), "reconciliation-required")
    return sorted(k for k in keys if actual.get(k) != after.get(k))


def remote(kind, old, intended, observed, authorized, gate):
    """Compare normalized exact observations after independent repository and URL checks."""
    require(
        kind in {"push", "draft-pr", "promote-pr", "retarget-pr"}
        and authorized is True
        and gate is True
        and len(observed) <= 1,
        "reconciliation-required",
    )
    if observed == [intended]:
        return "complete"
    require(observed == old, "reconciliation-required")
    return "unchanged"


def history(manifest, receipts, facts, members):
    """Verify a manifest against independent Git facts and ordered unit membership."""
    reason = "branch-evidence-missing"

    def receipt(key, kind, subject, tree=None):
        row = receipts[key]
        require(key == verify_receipt(row, kind, subject, row["inputs"], tree or row["tree"]), reason)
        return row

    require(
        manifest["schema_version"] == 1
        and sha(manifest["plan_revision"])
        and [r["unit_id"] for r in manifest["units"]] == list(members),
        reason,
    )
    prior = {}
    for unit in manifest["units"]:
        key, repo = unit["unit_id"], unit["repository"]
        base, head = unit["base_oid"], unit["head_oid"]
        boundary = (unit["base_branch"], base)
        require(prior.get(repo, boundary) == boundary, reason)
        ids = unit["integrated_receipt_ids"]
        require(len(ids) == len(members[key]) and ids, reason)
        leaf_rows = {rid: receipt(rid, "integrated", leaf) for rid, leaf in zip(ids, members[key])}
        require(len(leaf_rows) == len(ids), reason)
        tree = unit["tree_oid"]
        require(facts[head]["tree"] == tree == leaf_rows[ids[-1]]["tree"], reason)
        if members[key] != [key]:
            gate = receipt(unit["gate_receipt_id"], "composite", key, tree)
            require(
                gate["inputs"]["children"] == ids
                and gate["inputs"]["repository"] == repo
                and gate["inputs"]["commit"] == head
                and gate["inputs"]["tree"] == tree,
                reason,
            )
        else:
            require(unit["gate_receipt_id"] is None, reason)
        merges = unit["merges"]
        if not merges:
            require(
                unit["effect"] == "unchanged"
                and head == base
                and unit["head_branch"] is None
                and unit["pr"] is None
                and not unit["anchors"]
                and all(row["tree"] == tree and row["commit"] == head for row in leaf_rows.values()),
                reason,
            )
            prior[repo] = boundary
            continue
        require(
            unit["effect"] == "changed"
            and named(unit["head_branch"])
            and head != base
            and facts[head]["base"] == base
            and facts[head]["first_parent"] == [m["merge_oid"] for m in merges],
            reason,
        )
        if base in facts:
            require(facts[base]["tree"] != tree, "empty-delivery-delta")
        by_id = {m["integrated_receipt_id"]: m for m in merges}
        require(list(by_id.values()) == merges and list(by_id) == [i for i in ids if i in by_id], reason)
        reachable = set()
        previous = base
        for rid, row in leaf_rows.items():
            if rid not in by_id:
                require(row["commit"] == previous and facts[previous]["tree"] == row["tree"], reason)
                continue
            merge = by_id[rid]
            tip = merge["merge_oid"]
            observed = facts[tip]
            original = merge["original_oids"]
            require(
                merge["first_parent_oid"] == previous
                and merge["leaf_id"] == row["subject"]
                and merge["attempt_id"] == row["attempt"]
                and row["commit"] == tip
                and row["tree"] == observed["tree"]
                and original
                and original == observed["original"]
                and original[-1] == merge["candidate_oid"]
                and observed["parents"] == [previous, original[-1]]
                and (
                    merge["red_oid"] == original[0]
                    or merge["red_oid"] is None
                    and row["inputs"].get("exemption")
                ),
                reason,
            )
            if "pinned_base" in observed:
                require(merge["pinned_base_oid"] == observed["pinned_base"], reason)
            reachable.update([tip, *original])
            previous = tip
        require(previous == head and set(facts[head]["reachable"]) == reachable, reason)
        prior[repo] = (unit["head_branch"], head)
        for anchor in unit["anchors"]:
            target = anchor["new_base_oid"]
            require(
                (anchor["old_base_branch"], anchor["old_base_oid"]) == boundary
                and anchor["old_head_oid"] == head,
                reason,
            )
            tip = anchor["new_head_oid"]
            observed = facts[tip]
            require(
                observed["tree"] == anchor["tree_oid"]
                and observed["anchor_base"] == target
                and observed["delta"] == anchor["delta_digest"]
                and (
                    (head == tip and anchor["merge_oid"] is None)
                    or (anchor["merge_oid"] == tip and observed["parents"] == [head, target])
                ),
                reason,
            )
            proof = receipt(anchor["receipt_id"], "anchor", key, observed["tree"])
            require(proof["commit"] == tip and proof["inputs"]["base"] == target, reason)
            head = tip
            boundary = (anchor["new_base_branch"], target)
        if unit["pr"] is not None:
            require(unit["pr"]["head_oid"] == head and named(unit["pr"]["url"]), reason)
    return digest(manifest)


def metrics(events, start, end):
    """Replay observed lifetimes, ignoring inferred starts or unpaired integration intervals."""
    live, unknowns, integrations, accepted = set(), set(), {}, set()
    peak = retries = paused = elapsed = 0
    pause = previous = None
    complete = True
    for index, event in enumerate(events):
        kind, subject, time = event["kind"], event["subject"], event["time"]
        require(
            event["index"] == index and (time is None or previous is None or time >= previous),
            "reconciliation-required",
        )
        if time is not None:
            previous = time
        if kind == "role-start":
            live.add(subject)
            unknowns.discard(subject)
        if kind in ("role-exit", "role-unknown"):
            live.discard(subject)
            if kind == "role-unknown":
                unknowns.add(subject)
            else:
                unknowns.discard(subject)
        if kind == "run-pause":
            pause = time
            complete &= time is not None
        if kind == "run-resume":
            if pause is not None and time is not None:
                paused += time - pause
            else:
                complete = False
            pause = None
        if kind == "integration-start":
            integrations[subject] = time
        if kind == "integration-end":
            began = integrations.pop(subject, None)
            if began is not None and time is not None:
                elapsed += time - began
            else:
                complete = False
            if event.get("receipt"):
                accepted.add(event["receipt"])
        retries += kind == "retry"
        peak = max(peak, len(live))
    if pause is not None and end is not None:
        paused += end - pause
    total = end - start if start is not None and end is not None else None
    return dict(
        peak=peak,
        unknown=sorted(unknowns),
        elapsed_ms=total,
        paused_ms=paused if complete else None,
        active_ms=total - paused if complete and total is not None else None,
        retries=retries,
        integration_ms=elapsed if complete and not integrations else None,
        integrated=len(accepted),
        usage=None,
        usage_reason="unavailable",
        timing_reason=None if complete and total is not None and not integrations else "unpaired",
    )


def summary(doc):
    result = metrics(doc["observations"], doc["started_at"], doc["ended_at"])
    result.update(
        mode=doc["mode"],
        reason=doc["reason"],
        stop=doc["stop"],
        decisions=[r for r in doc["observations"] if r["kind"] == "mode"],
        repositories={
            name: (row["position"], len(row["units"])) for name, row in doc["repositories"].items()
        },
        quality={key: r["verdict"] for key, r in doc["receipts"].items()},
    )
    return result


def current_gate(rid, receipts, gate, inputs):
    """An unchanged passing tuple alone can satisfy a composite edge."""
    try:
        return rid == verify_receipt(receipts[rid], "composite", gate, inputs, inputs["tree"])
    except (ValueError, KeyError, TypeError):
        return False


def dispatch_observation(op, response):
    code = "reconciliation-required"
    require(
        op["kind"] == "dispatch"
        and response["operation"] == op["id"]
        and response["subject"] == op["subject"]
        and response["role"] == op["target"]
        and response["workspace"] == op["new"],
        code,
    )
    status = response["status"]
    if status == "absent":
        require(response.get("proved_absent") is True, code)
    else:
        require(status in {"running", "exited"} and named(response["token"]), code)
        if status == "exited":
            require(sha(response.get("handoff")) or named(response.get("failure")), code)
    return status


def freeze(reservation, before, paused, mode, observed, artifact, checkpoint, operation):
    """Bind the coordinator's test-only inventory before GREEN authorization."""
    code = "handoff-mismatch"
    allowed = reservation["test_writes"]
    require(allowed is not None, "unverified-test-scope")
    changed = {k: paused.get(k) for k in before.keys() | paused.keys() if before.get(k) != paused.get(k)}
    require(sha(artifact) and changed.keys() <= set(allowed), code)
    if mode == "none":
        require(not allowed and not changed and observed == "manual" and checkpoint is None, code)
    else:
        require(
            changed
            and named(checkpoint)
            and re.fullmatch("(?:[0-9a-f]{40}|[0-9a-f]{64})", checkpoint)
            and (mode, observed) in {("red", "expected-failure"), ("characterization", "pass")},
            code,
        )
    return dict(
        mode=mode,
        observed=observed,
        blobs=changed,
        artifact=artifact,
        checkpoint=checkpoint,
        operation=operation,
    )


def pre_review(manifest, receipts, facts, members, heads, whole_task):
    """Check independently observed local, remote and PR identities for pending units."""
    code = "branch-evidence-missing"
    result = history(manifest, receipts, facts, members)
    require(whole_task is True, code)
    expected = {u["unit_id"] for u in manifest["units"] if u["effect"] == "changed"}
    require(expected == heads.keys(), code)
    for unit in manifest["units"]:
        if unit["unit_id"] not in expected:
            continue
        head, base = unit["head_oid"], unit["base_branch"]
        if unit["anchors"]:
            last = unit["anchors"][-1]
            head, base = last["new_head_oid"], last["new_base_branch"]
        observed = heads[unit["unit_id"]]
        require(
            unit["pr"]
            and observed["local"] == observed["remote"] == observed["pr"] == head
            and observed["url"] == unit["pr"]["url"]
            and observed["base"] == base,
            code,
        )
    return result


def comparison(sequential, parallel):
    require(
        sequential["input"] == parallel["input"]
        and [v[:2] for v in sequential["verdicts"]] == [v[:2] for v in parallel["verdicts"]],
        "incomparable-inputs",
    )
    variants = (sequential, parallel)
    return {
        key: [v["metrics"][key] for v in variants]
        for key in ("peak", "elapsed_ms", "integration_ms", "retries", "usage")
    } | {"quality": [bool(v["verdicts"]) and all(r[2] == "pass" for r in v["verdicts"]) for v in variants]}
