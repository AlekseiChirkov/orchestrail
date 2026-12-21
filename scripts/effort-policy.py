"""Read bounded local effort inputs and print one canonical decision or policy check."""
import sys

if sys.version_info < (3, 11):
    sys.stderr.write("unavailable: python\n")
    sys.exit(3)

import datetime
import hashlib
import json
import math
import os
import re
import stat
from collections import Counter

LIMIT = 1048576
DEFAULT = "harness-default"
HARNESSES = ("codex", "claude")
ROLES = {"arbiter": "context", "implementer": "execution", "validator": "validation"}
HARD = ("security", "financial", "architecture", "core-invariant", "high-blast-radius")


class Invalid(ValueError):
    pass


def require(condition, path="$"):
    if not condition:
        raise Invalid(path)


def snapshot(path):
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOCTTY)
    except FileNotFoundError:
        # Distinguish an absent entry from a dangling link anywhere in its prefix.
        while path:
            try:
                info = os.lstat(path)
            except FileNotFoundError:
                path = os.path.dirname(path.rstrip("/"))
                continue
            require(not stat.S_ISLNK(info.st_mode) or os.path.isdir(path))
            break
        return None
    try:
        info = os.fstat(fd)
        require(stat.S_ISREG(info.st_mode) and info.st_size <= LIMIT)
        with os.fdopen(fd, "rb", closefd=False) as stream:
            raw = stream.read(LIMIT + 1)
        require(len(raw) <= LIMIT)
        return raw
    finally:
        os.close(fd)


def digest(raw):
    return hashlib.sha256(raw).hexdigest() if raw is not None else None


def parse(raw):
    def unique(pairs):
        obj = dict(pairs)
        require(len(obj) == len(pairs))
        return obj

    def finite(value):
        number = float(value)
        require(math.isfinite(number))
        return number

    require(raw is not None)
    try:
        obj = json.loads(raw.decode("utf-8"), object_pairs_hook=unique,
                         parse_constant=finite, parse_float=finite)
        json.dumps(obj, ensure_ascii=False).encode()
        return obj
    except (ValueError, RecursionError) as exc:
        raise Invalid("$") from exc


def fields(obj, required, path="$", optional=""):
    require(isinstance(obj, dict), path)
    keys = required.split()
    require(obj.keys() <= set(keys + optional.split()), path)
    for key in keys:
        require(key in obj, path + "." + key)


def matches(pattern, value):
    return isinstance(value, str) and re.fullmatch(pattern, value) is not None


def token(value):
    return matches(r"[A-Za-z0-9][A-Za-z0-9._-]{0,31}", value) and value not in (
        DEFAULT, "session-default", "none", "unknown", "not-configurable")


def parameter(value):
    return matches(r"[A-Za-z_][A-Za-z0-9_]{0,63}", value) and value != "unknown"


def runtime(value):
    return matches(r"[ -~]{1,128}", value) and "/" not in value and "\\" not in value


def identity(value):
    return matches(r"(anthropic|openai)/[^\s|;]{1,256}", value)


def floor(value):
    return type(value) is int and 1 <= value <= 5


def array(values, predicate, path, empty=False):
    require(isinstance(values, list) and (empty or values), path)
    seen = set()
    for i, value in enumerate(values):
        require(predicate(value) and value not in seen, f"{path}[{i}]")
        seen.add(value)


def schema(obj):
    require(type(obj["schema_version"]) is int and obj["schema_version"] == 1, "$.schema_version")


def validate_request(obj, harness):
    fields(obj, "schema_version harness model dispatch complexity recommendation escalation session",
           optional="default_model retry_floor")
    schema(obj)
    require(obj["harness"] == harness and harness in HARNESSES, "$.harness")
    default = obj["model"] == "session-default"
    require(default or identity(obj["model"]), "$.model")
    if "default_model" in obj:
        require(default and identity(obj["default_model"]), "$.default_model")
    d = obj["dispatch"]
    fields(d, "role stage scope leaf_kind", "$.dispatch")
    role = d["role"]
    require(isinstance(role, str) and role in ROLES, "$.dispatch.role")
    require(d["stage"] == ROLES[role], "$.dispatch.stage")
    arbiter = role == "arbiter"
    scope = d["scope"]
    require(scope == "task" if arbiter else matches(
        r"T-[0-9]{2,}[a-z]?(-fix-[a-z0-9]+(-[a-z0-9]+)*)?", scope), "$.dispatch.scope")
    kind = None if arbiter else ("fix" if "-fix-" in scope else "ordinary")
    require(d["leaf_kind"] == kind, "$.dispatch.leaf_kind")
    c = obj["complexity"]
    fields(c, "quality_floor hard_constraints", "$.complexity")
    if c["quality_floor"] is not None:
        require(not arbiter and floor(c["quality_floor"]), "$.complexity.quality_floor")
    if c["hard_constraints"] is not None:
        require(not arbiter, "$.complexity.hard_constraints")
        array(c["hard_constraints"], lambda v: v in HARD, "$.complexity.hard_constraints", True)
    rec = obj["recommendation"]
    if rec is not None:
        require(role == "implementer", "$.recommendation")
        fields(rec, "value for", "$.recommendation")
        require(token(rec["value"]) or rec["value"] == "not-configurable", "$.recommendation.value")
        require(identity(rec["for"]) or rec["for"] == "session-default", "$.recommendation.for")
    esc = obj["escalation"]
    if esc is not None:
        fields(esc, "value reference", "$.escalation")
        require(token(esc["value"]), "$.escalation.value")
        require(matches(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}", esc["reference"]), "$.escalation.reference")
    s = obj["session"]
    fields(s, "parameter values", "$.session", "parameter_name runtime")
    require(s["parameter"] in ("exposed", "absent", "unknown"), "$.session.parameter")
    exposed = s["parameter"] == "exposed"
    if "parameter_name" in s:
        require(parameter(s["parameter_name"]) if exposed else s["parameter_name"] is None,
                "$.session.parameter_name")
    if s["values"] is not None:
        require(exposed, "$.session.values")
        array(s["values"], token, "$.session.values")
    if "runtime" in s:
        require(runtime(s["runtime"]), "$.session.runtime")
    if "retry_floor" in obj:
        require(s["parameter"] == "absent" and token(obj["retry_floor"]), "$.retry_floor")


def qualification(ref, path):
    fields(ref, "report report_sha256 manifest manifest_sha256 candidate baseline", path)
    for key in ("report", "manifest"):
        require(isinstance(ref[key], str) and ref[key].startswith("/") and "\0" not in ref[key], path + "." + key)
        require(matches("[a-f0-9]{64}", ref[key + "_sha256"]), path + "." + key + "_sha256")
    for key in ("candidate", "baseline"):
        require(matches("[A-F][a-z0-9-]{0,15}", ref[key]), path + "." + key)


def validate_policy(obj):
    fields(obj, "schema_version policy_id policy_version rules")
    schema(obj)
    identifier = "[a-z0-9][a-z0-9-]{0,63}"
    require(matches(identifier, obj["policy_id"]), "$.policy_id")
    require(matches(r"[0-9]+(\.[0-9]+){0,3}", obj["policy_version"]), "$.policy_version")
    require(isinstance(obj["rules"], list) and len(obj["rules"]) <= 256, "$.rules")
    seen = set()
    for i, rule in enumerate(obj["rules"]):
        p = f"$.rules[{i}]"
        fields(rule, "rule_id kind match levels", p, "enforce owner_raise qualification")
        name = rule["rule_id"]
        require(matches(identifier, name) and name != "none" and name not in seen, p + ".rule_id")
        seen.add(name)
        require(rule["kind"] in ("minimum", "target"), p + ".kind")
        minimum = rule["kind"] == "minimum"
        require(("enforce" in rule) == minimum and type(rule.get("enforce", False)) is bool, p + ".enforce")
        if "owner_raise" in rule:
            require(not minimum and type(rule["owner_raise"]) is bool, p + ".owner_raise")
        if "qualification" in rule:
            require(not minimum, p + ".qualification")
            qualification(rule["qualification"], p + ".qualification")
        levels = rule["levels"]
        require(isinstance(levels, dict) and levels and levels.keys() <= set(HARNESSES), p + ".levels")
        for key, value in levels.items():
            require(token(value), p + ".levels." + key)
        m = rule["match"]
        fields(m, "roles stages quality_floors hard_constraints leaf_kinds", p + ".match")
        require(m["hard_constraints"] in ("any", "present", "absent"), p + ".match.hard_constraints")
        for key, allowed in (("roles", tuple(ROLES)), ("stages", tuple(ROLES.values())),
                             ("leaf_kinds", ("ordinary", "fix")), ("quality_floors", None)):
            if key == "roles" or m[key] is not None:
                array(m[key], floor if allowed is None else allowed.__contains__, p + ".match." + key)


def load_policy(path):
    if path is None:
        return None, [], "policy-not-used", "$"
    try:
        raw = snapshot(path)
        if raw is None:
            return None, [], "policy-absent", "$"
        obj = parse(raw)
        validate_policy(obj)
    except (OSError, Invalid) as exc:
        return None, [], "policy-invalid", str(exc) if isinstance(exc, Invalid) else "$"
    return dict(policy_id=obj["policy_id"], policy_version=obj["policy_version"],
                sha256=digest(raw)), obj["rules"], None, None


def parse_capability(raw):
    lines = raw.decode("utf-8").splitlines()
    heading = "### sub-agent-effort"
    require(lines.count(heading) == 1)
    position = lines.index(heading)
    parent = next((i for i in range(position - 1, -1, -1)
                   if lines[i].startswith(("# ", "## "))), None)
    require(parent is not None and lines[parent] == "## Capability records")
    start = position + 1
    while start < len(lines) and not lines[start]:
        start += 1
    end = next((i for i in range(start, len(lines))
                if lines[i].startswith(("# ", "## ", "### "))), len(lines))
    require(end == len(lines) or not lines[end].startswith("### "))
    require(lines.count("name: sub-agent-effort") == 1)
    section = lines[start:end]
    split = section.index("")
    record = {}
    for line in section[:split]:
        key, _, value = line.partition(": ")
        require(key in ("name", "state", "runtime", "verified", "evidence") and value)
        require(key not in record or key == "evidence")
        if key == "evidence":
            require(matches(r"\S+", value))
        record[key] = value
    state = record.get("state")
    require(record.get("name") == "sub-agent-effort" and state in ("yes", "no", "unknown"))
    if state != "unknown":
        require({"runtime", "verified", "evidence"} <= record.keys())
    if "runtime" in record:
        require(runtime(record["runtime"]))
    if "verified" in record:
        require(datetime.date.fromisoformat(record["verified"]).isoformat() == record["verified"])
    require(any(line.startswith("Limitations: ") for line in section[split:]))
    attrs = {}
    for line in section[split:]:
        require(not line.startswith("name: "))
        if line.startswith("sub-agent-effort "):
            key, _, value = line[17:].partition(": ")
            require(key not in attrs)
            attrs[key] = value
    fields(attrs, "values order default parameter")
    values = [] if attrs["values"] == "none" else attrs["values"].split(", ")
    require(bool(values) == (state == "yes"))
    array(values, token, "$", True)
    require(attrs["order"] == "unknown" or attrs["order"] == "ascending" and len(values) >= 2)
    require(attrs["default"] == "unknown" or attrs["default"] in values)
    require(parameter(attrs["parameter"]) if values else attrs["parameter"] == "unknown")
    return dict(state=state, runtime=record.get("runtime"), verified=record.get("verified"),
                sha256=digest(raw)), dict(attrs, values=values)


def capability(path):
    raw = None
    try:
        raw = snapshot(path)
        require(raw is not None)
        return parse_capability(raw)
    except (OSError, ValueError):
        return (dict(state="invalid", runtime=None, verified=None, sha256=digest(raw)),
                dict(values=[], order="unknown", default="unknown", parameter="unknown"))


def check_policy(meta, rules, reason, detail, path):
    errors = []
    if reason:
        errors.append(dict(code=reason, detail=detail, rule_id=None))
    elif path:
        harness = os.path.basename(os.path.dirname(path))
        _, attrs = capability(path)
        for i, rule in enumerate(rules):
            if harness in rule["levels"] and rule["levels"][harness] not in attrs["values"]:
                errors.append(dict(code="value-not-declared", rule_id=rule["rule_id"],
                                   detail=f"$.rules[{i}].levels.{harness}"))
        errors.sort(key=lambda error: error["rule_id"])
    return dict(schema_version=1, kind="effort_policy_check", valid=not errors,
                policy=dict(meta, rules=len(rules)) if meta else None, errors=errors)


def applies(rule, req):
    m, d, c = rule["match"], req["dispatch"], req["complexity"]
    hard = c["hard_constraints"]
    return (req["harness"] in rule["levels"] and d["role"] in m["roles"]
            and (m["stages"] is None or d["stage"] in m["stages"])
            and (m["leaf_kinds"] is None or d["leaf_kind"] in m["leaf_kinds"])
            and (m["quality_floors"] is None or c["quality_floor"] in m["quality_floors"])
            and (m["hard_constraints"] == "any" or hard is not None and
                 bool(hard) == (m["hard_constraints"] == "present")))


def baseline(req, reasons):
    rec = req["recommendation"]
    model = req.get("default_model", req["model"])
    if req["dispatch"]["role"] != "implementer":
        return DEFAULT
    if rec is None:
        reasons.append("recommendation-unavailable")
    elif "session-default" in (model, rec["for"]):
        reasons.append("recommendation-identity-unknown")
    elif model != rec["for"]:
        reasons.append("recommendation-model-mismatch")
    elif rec["value"] == "not-configurable":
        reasons.append("recommendation-not-configurable")
    else:
        return rec["value"]
    return DEFAULT


def gate(value, source, session, cap, attrs, reasons):
    if value == DEFAULT:
        reasons.append("harness-default")
        return None
    if cap["state"] == "no":
        reasons.append("capability-unsupported")
        return None
    name = session.get("parameter_name")
    if cap["state"] != "yes":
        reasons.append("capability-" + cap["state"])
    elif cap["runtime"] != session.get("runtime"):
        reasons.append("session-runtime-unverified")
    elif name and name != attrs["parameter"]:
        reasons.append("session-parameter-mismatch")
    elif value not in attrs["values"]:
        reasons.append("value-not-declared")
        return None
    else:
        return session_gate(value, session, reasons)
    if source == "recommendation":
        reasons.append("session-only-recommendation")
        return session_gate(value, session, reasons)
    return None


def session_gate(value, session, reasons):
    if session["parameter"] == "absent":
        reasons.append("session-parameter-absent")
    elif not session.get("parameter_name") or not session["values"]:
        reasons.append("session-unknown")
    elif value not in session["values"]:
        reasons.append("session-value-absent")
    else:
        return value
    return None


REASON_ORDER = """
policy-absent policy-not-used policy-invalid policy-conflict recommendation-unavailable
recommendation-identity-unknown recommendation-model-mismatch recommendation-not-configurable
recommendation-precedes-target owner-raise rule-qualified rule-unqualified qualification-invalid
minimum-raised minimum-unverifiable minimum-unsatisfied baseline-would-lower escalation-raised
escalation-unverifiable harness-default capability-invalid capability-unknown capability-unsupported
value-not-declared session-only-recommendation session-runtime-unverified session-parameter-mismatch
session-unknown session-parameter-absent session-value-absent
""".split()


def pinned_evidence(ref, key, shared):
    path = ref[key]
    if path not in shared:
        raw = snapshot(path)
    else:
        # Preserve an unsuccessful first read as unavailable for this whole decision.
        if shared[path] is Ellipsis:
            shared[path] = None
            shared[path] = snapshot(path)
        raw = shared[path]
    require(digest(raw) == ref[key + "_sha256"])
    obj = parse(raw)
    require(isinstance(obj, dict) and "schema_version" in obj)
    schema(obj)
    return obj


def unique_entry(entries, **expected):
    require(isinstance(entries, list) and all(isinstance(row, dict) for row in entries))
    found = [row for row in entries if all(row.get(k) == v for k, v in expected.items())]
    require(len(found) == 1)
    return found[0]


def verify_comparison(report, manifest, baseline, candidate):
    experiment = report.get("experiment_id")
    require(isinstance(experiment, str) and experiment and experiment == manifest.get("experiment_id"))
    require(report.get("kind") == "observed" and manifest.get("baseline_variant") == baseline)
    config = {key: value for key, value in manifest.items() if key != "approval"}
    canonical = json.dumps(config, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    require(report.get("config_sha256") == digest(canonical.encode()))
    comparison = unique_entry(report.get("comparisons"), baseline=baseline, candidate=candidate)
    require(comparison.get("verdict") == "promote")
    for name in (baseline, candidate):
        require(unique_entry(report.get("variants"), variant_id=name).get("measured") is True)


def qualified_roles(manifest, name, matched, effort):
    variant = unique_entry(manifest.get("variants"), variant_id=name)
    require(variant.get("availability") in ("executable", "recorded"))
    require(variant.get("adapter") == "claude")
    roles = variant.get("roles")
    require(isinstance(roles, dict) and roles.keys() == set(ROLES) | {"orchestrator"})
    models = {}
    for role in matched:
        worker = roles[role]
        require(isinstance(worker, dict) and worker.get("effort") == effort)
        model = worker.get("model")
        require(isinstance(model, str) and model.strip())
        models[role] = model
    return models


def verifies_qualification(rule, req, shared):
    # Only Claude has a golden-run adapter. A policy pin cannot add another one.
    identity = req.get("default_model", req["model"])
    if req["harness"] != "claude" or not identity.startswith("anthropic/"):
        return False
    ref = rule["qualification"]
    baseline, candidate = ref["baseline"], ref["candidate"]
    try:
        require(baseline != candidate)
        report = pinned_evidence(ref, "report", shared)
        manifest = pinned_evidence(ref, "manifest", shared)
        verify_comparison(report, manifest, baseline, candidate)
        matched = rule["match"]["roles"]
        before = qualified_roles(manifest, baseline, matched, "session-default")
        after = qualified_roles(manifest, candidate, matched, rule["levels"]["claude"])
        return before == after and after[req["dispatch"]["role"]] == identity.split("/", 1)[1]
    except (OSError, Invalid, RecursionError):
        return False


class EffortOrder:
    def __init__(self, session, cap, attrs):
        current = cap["state"] == "yes" and cap["runtime"] == session.get("runtime")
        self.default = attrs["default"] if current else "unknown"
        self.values = attrs["values"] if current and attrs["order"] == "ascending" else []
        self.ranks = {value: index for index, value in enumerate(self.values)}

    def compare(self, left, right):
        """Return -1, 0, 1 or None when the relation cannot be established."""
        left = self.default if left == DEFAULT else left
        right = self.default if right == DEFAULT else right
        if left == right:
            return 0
        if left in self.ranks and right in self.ranks:
            return 1 if self.ranks[left] > self.ranks[right] else -1
        return None


def choose_target(req, targets, order, base, reasons):
    if base != DEFAULT:
        if targets:
            reasons.append("recommendation-precedes-target")
        return base, "recommendation"
    if not targets:
        return base, "baseline"
    value = targets[0]["levels"][req["harness"]]
    if order.compare(value, base) in (0, 1):
        return value, "policy-target"
    if order.values and value == order.values[-1] and any(t.get("owner_raise") for t in targets):
        reasons.append("owner-raise")
        return value, "policy-target"
    references = [t for t in targets if "qualification" in t]
    paths = Counter(t["qualification"][key] for t in references for key in ("report", "manifest"))
    shared = {path: Ellipsis for path, count in paths.items() if count > 1}
    if any(verifies_qualification(t, req, shared) for t in references):
        reasons.append("rule-qualified")
        return value, "policy-target"
    reasons.append("qualification-invalid" if references else "rule-unqualified")
    return base, "baseline"


def resolve(req, cap, attrs, meta, rules, reason):
    harness, session = req["harness"], req["session"]
    matching = [rule for rule in rules if applies(rule, req)]
    targets = [r for r in matching if r["kind"] == "target"]
    minima = [r for r in matching if r["kind"] == "minimum"]
    listed = set()
    for group in (targets, minima):
        if len({rule["levels"][harness] for rule in group}) > 1:
            listed.update(rule["rule_id"] for rule in group)
    if listed:
        reason = "policy-conflict"
        targets, minima = [], []
    stopped = reason in ("policy-invalid", "policy-conflict")
    reasons = [reason] if reason else []
    if cap["state"] == "invalid":
        reasons.append("capability-invalid")
    order = EffortOrder(session, cap, attrs)
    base = baseline(req, reasons)
    baseline_resolved = gate(base, "recommendation", session, cap, attrs, [])
    requested, source = choose_target(req, targets, order, base, reasons)
    if source == "policy-target":
        listed.update(t["rule_id"] for t in targets)
    if minima:
        minimum = minima[0]["levels"][harness]
        comparison = order.compare(requested, minimum)
        if comparison == -1:
            requested, source = minimum, "policy-minimum"
            reasons.append("minimum-raised")
            listed.update(m["rule_id"] for m in minima)
        elif comparison is None:
            reasons.append("minimum-unverifiable")

    escalation = req["escalation"]
    check = None
    if escalation:
        level = escalation["value"]
        comparison = order.compare(requested, level)
        if comparison == -1:
            requested, source = level, "escalation"
            reasons.append("escalation-raised")
        supported = gate(level, "escalation", session, cap, attrs, []) is not None
        if comparison is None or not supported:
            reasons.append("escalation-unverifiable")
        check = dict(declared_supported=supported, resolved_at_least_declared=False)

    resolved = None
    if not stopped:
        resolved = gate(requested, source, session, cap, attrs, reasons)
        for rule in minima:
            if rule["enforce"] and order.compare(resolved or DEFAULT, rule["levels"][harness]) not in (0, 1):
                reasons.append("minimum-unsatisfied")
                listed.add(rule["rule_id"])
                stopped = True
        failed_raise = resolved is None and source in ("policy-minimum", "policy-target", "escalation")
        floors = [req.get("retry_floor"), baseline_resolved if failed_raise else None]
        if any(floor and order.compare(DEFAULT, floor) not in (0, 1) for floor in floors):
            reasons.append("baseline-would-lower")
            stopped = True
    if stopped:
        resolved = None
    if check and resolved:
        check["resolved_at_least_declared"] = order.compare(resolved, escalation["value"]) in (0, 1)
    reasons = sorted(set(reasons), key=REASON_ORDER.index)
    outcome = "stop" if stopped else "requested" if resolved else "not-requested"
    return dict(schema_version=1, kind="effort_decision", harness=harness, model=req["model"],
                dispatch=req["dispatch"], baseline=base, requested=requested, source=source,
                resolved=resolved, resolved_parameter=session.get("parameter_name") if resolved else None,
                baseline_resolved=baseline_resolved, escalation_check=check,
                session_runtime_sha256=digest(session["runtime"].encode()) if "runtime" in session else None,
                actual="unknown", outcome=outcome, reasons=reasons, rules=sorted(listed),
                policy=meta, capability=cap, dimension_source=f"requested:{harness}:{resolved or 'none'}")


def arguments(argv):
    if not argv or argv[0] not in ("resolve", "check-policy"):
        raise Invalid("unsupported-command")
    resolve_mode = argv[0] == "resolve"
    allowed = ("--policy", "--capabilities") + (("--request", "--no-policy") if resolve_mode else ())
    options = {}
    index = 1
    while index < len(argv):
        key = argv[index]
        index += 1
        require(key in allowed, "unknown-option")
        require(key not in options, "duplicate-option")
        if key == "--no-policy":
            options[key] = True
        else:
            require(index < len(argv) and argv[index] and not argv[index].startswith("-"), "missing-option")
            options[key] = argv[index]
            index += 1
    require("--policy" not in options or "--no-policy" not in options, "conflicting-options")
    require("--policy" in options or "--no-policy" in options, "missing-option")
    if resolve_mode:
        require({"--request", "--capabilities"} <= options.keys(), "missing-option")
    return options


def main(argv):
    try:
        options = arguments(argv)
    except Invalid as exc:
        print("invalid-arguments:", exc, file=sys.stderr)
        return 2
    path = options.get("--capabilities")
    if "--request" in options:
        try:
            req = parse(snapshot(options["--request"]))
            validate_request(req, os.path.basename(os.path.dirname(path)))
        except (OSError, Invalid) as exc:
            print("invalid-request:", str(exc) if isinstance(exc, Invalid) else "$", file=sys.stderr)
            return 2
        result = resolve(req, *capability(path), *load_policy(options.get("--policy"))[:3])
        failed = result["outcome"] == "stop"
    else:
        result = check_policy(*load_policy(options["--policy"]), path)
        failed = not result["valid"]
    print(json.dumps(result, sort_keys=True, ensure_ascii=False, separators=(",", ":")))
    return int(failed)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
