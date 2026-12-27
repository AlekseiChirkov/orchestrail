"""Private per-leaf testing decisions for a coordinator holding the delivery lease.

The coordinator verifies actor identity, qualification, isolation and the digest
of accepted sources and existing checks. Only pass the open receipt to workers.
"""

import re
from uuid import uuid4

from delivery_state import Blocked, Lease, record_digest, refuse_credentials
from testing_policy import AdvisoryBinding, verify

CALCULATIONS = {"calculation", "calculation-input", "calculation-units", "calculation-wiring"}
TRIGGERS = CALCULATIONS | {
    "charging", "charging-input", "charging-wiring", "access", "access-input", "access-wiring",
    "data-loss", "corruption", "confidentiality", "irreversible", "operational", "unresolved",
}
IDENTITY = ("leaf", "scope", "policy_digest", "generation", "revision")


def require(condition: object, message: str) -> None:
    if not condition:
        raise Blocked("testing method: " + message)


def text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip()) and value == value.strip()


def fields(row: dict, *names: str) -> None:
    require(isinstance(row, dict) and all(text(row.get(name)) for name in names),
            "missing or blank " + ", ".join(names))


def unique(values: list) -> None:
    require(isinstance(values, list) and all(map(text, values)) and len(values) == len(set(values)),
            "expected distinct nonblank entries")


def seal(entry: dict, request: dict) -> dict:
    role = request.get("role")
    require(role in ("author", "reviewer"), "unknown role")
    fields(request, "actor")
    actor = request["actor"]
    require(request.get("qualified") is True and request.get("blind") is True,
            "need an independent qualified participant")
    submitted = entry["assessments"]
    require(actor not in entry["exposed"] and all(s["actor"] != actor for s in submitted.values()),
            "participant lacks independence")
    require(role not in submitted and "method" not in entry, "assessment already sealed")
    risk = request.get("assessment")
    fields(risk, "defect", "effect", "recovery", "assertion", "reason")
    unique(risk.get("triggers"))
    require(set(risk["triggers"]) <= TRIGGERS, "unknown trigger")
    result = dict(actor=actor, assessment=risk, qualified=True, blind=True)
    if role == "reviewer":
        fields(request, "challenge")
        unique(request.get("omissions"))
        result.update(challenge=request["challenge"], omissions=request["omissions"])
    submitted[role] = result
    return {"sealed": role, "receipt": record_digest({"revision": entry["revision"], role: result})}


def reveal(entry: dict, policy: dict) -> dict:
    submitted = entry["assessments"]
    require("author" in submitted, "author assessment required")
    author = submitted["author"]["assessment"]
    if policy["calibration"] == "yes" or author["triggers"] or entry["exposed"]:
        require("reviewer" in submitted, "independent assessment and omission challenge required")
    return submitted


def select(entry: dict, policy: dict, request: dict) -> None:
    submitted = reveal(entry, policy)
    triggers = [set(row["assessment"]["triggers"]) for row in submitted.values()]
    disputed = triggers[0] != triggers[-1]
    resolved = request.get("resolved_material_risk", False)
    require(type(resolved) is bool, "invalid resolution")
    risks = set.union(*triggers)
    if disputed or resolved:
        fields(request, "resolution")
        entry["resolution"] = request["resolution"]
    if resolved:
        require("unresolved" in risks and "reviewer" in submitted, "unreviewed material risk")
        risks.remove("unresolved")
    entry["method"] = "full" if risks else "short"
    entry["triggers"] = sorted(risks)
    entry["selection_digest"] = record_digest(entry)


def plan(entry: dict, request: dict) -> None:
    require("method" in entry, "select before planning")
    guarantees = request.get("guarantees")
    require(isinstance(guarantees, dict) and guarantees and all(map(text, guarantees)),
            "named guarantees required")
    omissions = entry["assessments"].get("reviewer", {}).get("omissions", [])
    dispositions = request.get("dispositions", {})
    require(isinstance(dispositions, dict) and set(dispositions) == set(omissions)
            and all(map(text, dispositions.values())), "reconcile every omission")
    full = entry["method"] == "full"
    critical = calculation = operational = False
    for row in guarantees.values():
        fields(row, "origin", "outcome", "assertion", "check", "boundary", "behavior")
        require(row["behavior"] in ("changed", "preserved", "n-a"), "unknown behavior")
        require(type(row.get("critical", False)) is bool, "invalid critical flag")
        if full:
            fields(row, "consequence")
        if row.get("critical"):
            require(full and row["behavior"] != "n-a", "critical guarantee needs full testing")
            critical = True
        if "calculation" in row:
            expected = row["calculation"]
            fields(expected, "value", "source")
            require(row.get("critical") and expected.get("independent") is True,
                    "critical calculation needs independent expectation")
            calculation = True
        if "operational" in row:
            fields(row["operational"], "workload", "threshold", "source")
            require(row.get("critical"), "material operational requirement needs critical checks")
            operational = True
    require(not full or critical, "identify the critical guarantee")
    require(not CALCULATIONS.intersection(entry["triggers"]) or calculation,
            "missing calculation expectation")
    require("operational" not in entry["triggers"] or operational, "missing operational threshold")
    entry.update(guarantees=guarantees, dispositions=dispositions)
    entry["digest"] = record_digest(entry)


def current_plan(record: dict, leaf: str) -> dict:
    """Return a complete plan after the caller verifies the live policy."""
    policy = record.get("testing_policy")
    entry = record.get("testing_methods", {}).get(leaf)
    require(isinstance(policy, dict) and isinstance(entry, dict) and entry.get("leaf") == leaf
            and entry.get("generation") == policy["generation"]
            and entry.get("policy_digest") == policy["digest"]
            and entry.get("reviewed_digest") == policy["reviewed_digest"]
            and entry.get("digest") == record_digest({k: v for k, v in entry.items() if k != "digest"}),
            "missing or stale plan")
    return entry


def supersede(record: dict, entry: dict, request: dict) -> dict:
    """Retire downstream evidence and preserve prior assessments for audit."""
    retired = {"entry": entry, "operation": request["op"]}
    leaf = entry["leaf"]
    successor = {key: entry[key] for key in IDENTITY}
    successor.update(version=entry["version"], reviewed_digest=entry["reviewed_digest"],
                     assessments={}, exposed=entry["exposed"].copy())
    if request["op"] == "amend":
        reviewer = entry.get("confirmation") or entry["assessments"].get("reviewer")
        if reviewer and reviewer["actor"] not in successor["exposed"]:
            successor["exposed"].append(reviewer["actor"])
        fields(request, "reason")
        retired["reason"] = request["reason"]
        successor.update(scope=request["scope"], revision=uuid4().hex)
    else:
        fields(request, "actor")
        actor = request["actor"]
        require(actor not in successor["exposed"], "already superseded")
        successor["exposed"].append(actor)
        retired["exposed"] = actor
        successor["assessments"] = {role: row for role, row in entry["assessments"].items()
                                    if row["actor"] != actor}
        if "method" in entry or entry.get("revealed"):
            successor["revision"] = uuid4().hex
    if leaf in record.get("testing_evidence", {}):
        retired["testing_evidence"] = record["testing_evidence"].pop(leaf)
    if "testing_candidate" in record:
        retired["testing_candidate"] = record.pop("testing_candidate")
    record.setdefault("testing_superseded", []).append(retired)
    record["testing_methods"][leaf] = successor
    return {key: successor[key] for key in IDENTITY}


def handle(lease: Lease, request: dict) -> dict:
    record = lease.read()
    policy = verify(lease.binding, record)
    advisory = isinstance(lease.binding, AdvisoryBinding)
    require(policy and (advisory or record["stage"] in ("development", "integration")
            and (record["stage"] != "development" or record.get("intent"))
            and not record.get("pending_provider_effects")), "inactive or pending delivery")
    fields(request, "leaf", "scope")
    require(re.fullmatch("[0-9a-f]{64}", request["scope"])
            and request.get("policy_digest") == policy["digest"]
            and type(request.get("generation")) is int and request["generation"] == policy["generation"],
            "stale policy or invalid scope")
    methods = record.setdefault("testing_methods", {})
    leaf = request["leaf"]
    entry = methods.get(leaf)
    op = request.get("op")
    if op == "adopt":
        require(not advisory and "revision" not in request and
                (not entry or not entry["assessments"] and entry["scope"] == request["scope"]
                 and not entry["exposed"]), "cannot replace prior assessments")
    if op == "adopt" or op == "open" and entry is None:
        require("revision" not in request, "stale revision")
        entry = {key: request[key] for key in IDENTITY if key != "revision"}
        entry.update(version=policy["version"], reviewed_digest=policy["reviewed_digest"],
                     revision=uuid4().hex, assessments={}, exposed=[])
        methods[leaf] = entry
    if op == "adopt":
        from testing_advisory import adopt
        adopt(lease.binding, policy, entry, request)
        refuse_credentials(entry, request)
        lease.write(record)
        return entry
    require(entry and (op == "amend" or entry["scope"] == request["scope"])
            and (op == "open" and "revision" not in request or request.get("revision") == entry["revision"])
            and entry["generation"] == policy["generation"] and entry["policy_digest"] == policy["digest"],
            "changed scope or revision")
    if op == "open":
        result = {key: entry[key] for key in IDENTITY}
    elif op == "seal":
        result = seal(entry, request)
    elif op == "reveal":
        require("reviewer" in entry["assessments"], "both assessments required before disclosure")
        result = reveal(entry, policy)
        if "method" in entry or entry.get("revealed"):
            return result
        # A coordinator can now prepare a resolution against this revision.
        entry["revealed"] = True
    elif op == "select":
        if "method" not in entry:
            select(entry, policy, request)
        result = entry
    elif op == "plan":
        if "digest" in entry:
            require(entry["guarantees"] == request.get("guarantees")
                    and entry["dispositions"] == request.get("dispositions", {}), "amend changed plan")
        else:
            plan(entry, request)
        result = current_plan(record, leaf)
    elif op in ("amend", "expose"):
        result = supersede(record, entry, request)
    elif op == "read":
        return current_plan(record, leaf)
    else:
        raise Blocked("unknown testing method operation")
    refuse_credentials(result, request)
    lease.write(record)
    return result


def participants(record: dict, leaf: str | None = None) -> set[str]:
    """Track disqualifying roles across policy generations and plan revisions."""
    names = set()
    for generation in [record, *record.get("testing_history", [])]:
        entries = [(plan, generation.get("testing_evidence", {}).get(key, {}))
                   for key, plan in generation.get("testing_methods", {}).items()]
        entries.extend((past["entry"], past.get("testing_evidence", {}))
                       for past in generation.get("testing_superseded", []) if "entry" in past)
        for plan, evidence in entries:
            if leaf is not None and plan["leaf"] != leaf:
                continue
            names.update(evidence.get("implementers", []))
            names.update(row["actor"] for role, row in plan["assessments"].items()
                         if leaf is None or role == "author")
            if leaf is None:
                names.update(plan.get("exposed", []))
                names.update(review["actor"] for review in evidence.get("reviews", {}).values())
                if "confirmation" in plan:
                    names.add(plan["confirmation"]["actor"])
    return names
