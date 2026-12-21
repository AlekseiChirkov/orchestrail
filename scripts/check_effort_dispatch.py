"""Offline dispatch contract fixtures for check-effort-policy.py."""
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SELECTION = "rules/contract-model-selection.md"
REASONING = "rules/contract-model-reasoning.md"
LEAF = r"T-[0-9]{2,}[a-z]?(-fix-[a-z0-9]+(-[a-z0-9]+)*)?"
MODEL = r"(anthropic|openai)/[^\s|;]{1,256}|session-default"
TOKEN = r"[A-Za-z0-9][A-Za-z0-9._-]{0,31}"
LEVEL = rf"(?!(?:none|unknown|not-configurable|harness-default|session-default)(?= |$)){TOKEN}"
ID = r"[a-z0-9][a-z0-9-]{0,63}"
KEY = rf"- (?P<key>({LEAF}|task)\.(arbiter|implementer|validator)\.[1-9][0-9]*) \| "
PREFIX = KEY + rf"(claude|codex) \| (arbiter/context|implementer/execution|validator/validation) \| model ({MODEL}) \| "
REJECTION = re.compile(KEY + "rejected-by-harness")
UNAVAILABLE = re.compile(PREFIX + rf"outcome (requested|not-requested) \| requested ({LEVEL}|unknown) "
                         rf"\| resolved ({LEVEL}|none) \| source none \| policy none "
                         r"\| reasons ([a-z-]+,)*resolver-unavailable(,[a-z-]+)*")
DECISION = re.compile(PREFIX + rf"outcome (requested|not-requested|stop) \| requested ({LEVEL}|harness-default) "
                      rf"\| resolved ({LEVEL}|none) \| source (baseline|recommendation|policy-target|policy-minimum|escalation) "
                      rf"\| policy ({ID}@[0-9]+(\.[0-9]+){{0,3}}|none) \| reasons [a-z-]+(,[a-z-]+)*"
                      rf"( \| audit (([0-9a-f]{{64}}|none) ){{3}}({ID}(,{ID})*) ({LEVEL}|none))?$")
INPUT = (rf"^effort-input: ({LEAF}) floor [1-5] hard (none|[a-z-]+(,[a-z-]+)*) "
         rf"recommended ({TOKEN}|not-configurable|none) for ({MODEL})$")


def mandatory(path):
    header = (ROOT / path).read_text().split("---\n", 2)[1]
    body = header.partition("  mandatory:\n")[2].partition("  conditional:")[0]
    return re.findall(r"^    - path: (\S+)$", body, re.M)


def require(*phrases):
    paths, pending = set(), [REASONING]
    while pending:
        path = pending.pop()
        if path not in paths:
            paths.add(path)
            pending.extend(mandatory(path))
    content = " ".join((ROOT / path).read_text() for path in sorted(paths))
    flat = " ".join(content.replace(chr(96), "").split())
    missing = [phrase for phrase in phrases if phrase not in flat]
    assert not missing, missing


def decision(d, n=1):
    role = d["dispatch"]
    key = f"{role['scope']}.{role['role']}.{n}"
    p = d["policy"]
    policy = f"{p['policy_id']}@{p['policy_version']}" if p else "none"
    assert sorted(set(d["rules"])) == d["rules"] and "none" not in d["rules"]
    audit = [p and p["sha256"], d["capability"]["sha256"], d["session_runtime_sha256"],
             ",".join(d["rules"]), d["baseline_resolved"]]
    row = (f"- {key} | {d['harness']} | {role['role']}/{role['stage']} | model {d['model']} "
           f"| outcome {d['outcome']} | requested {d['requested']} | resolved {d['resolved'] or 'none'} "
           f"| source {d['source']} | policy {policy} | reasons {','.join(d['reasons']) or 'none'} "
           "| audit " + " ".join(v or "none" for v in audit))
    assert DECISION.fullmatch(row), row
    return row


def replay(lines):
    counts, rejectable = Counter(), set()
    for row in lines:
        rejection = REJECTION.fullmatch(row)
        if rejection:
            if rejection["key"] not in rejectable:
                return None
            rejectable.remove(rejection["key"])
            continue
        match = DECISION.fullmatch(row) or UNAVAILABLE.fullmatch(row)
        if not match:
            return None
        prefix, number = match["key"].rsplit(".", 1)
        scope, role = prefix.split(".")
        counts[prefix] += 1
        if (counts[prefix] != int(number) or (scope == "task") != (role == "arbiter")
                or row.split(" | ")[2].split("/")[0] != role):
            return None
        if " | outcome requested | " in row:
            rejectable.add(match["key"])
    return counts


def prepare(d, admitted=True, drift=None):
    if d["outcome"] == "stop":
        return [decision(d)], "stop"
    if not admitted:
        return [], "declined"
    if drift:
        return ([decision(d)], "recover") if drift == "reserved" else ([], "readmit")
    return [decision(d)], {d["resolved_parameter"]: d["resolved"]} if d["resolved"] else {}


def test_dispatch(f, api):
    api.declare(f, values="low, medium, high, max")
    req = api.recommended("high")
    req["session"].update(parameter_name="reasoning_effort")
    f.write_request(req)
    d = api.document(api.invoke(f.resolve + ["--no-policy"]))
    assert prepare(d)[1] == {"reasoning_effort": "high"}
    assert prepare(d, False) == ([], "declined")
    assert prepare(d, drift="reserved") == ([decision(d)], "recover")
    assert prepare(d, drift="before") == ([], "readmit")
    original = (req["model"], "current", "high")
    for rows, expected in [([original], "high"), ([original, original], None),
                           ([(req["model"], "old", "high")], None),
                           ([("anthropic/other", "current", "high")], None),
                           ([(req["model"], "current", "low,high")], None)]:
        value = None
        if len(rows) == 1 and rows[0][1] == "current" and re.fullmatch(LEVEL, rows[0][2]):
            value = {"for": rows[0][0], "value": rows[0][2]}
        f.write_request(dict(req, recommendation=value))
        assert api.document(api.invoke(f.resolve + ["--no-policy"]))["resolved"] == expected
    req["session"].update(parameter_name="effort", values=["high", "max"])
    f.write_request(req)
    f.write_policy(api.policy(api.rule(level="max")))
    row = decision(api.document(api.invoke(f.resolve + f.use)))
    f.write_policy(f.policy.read_bytes() + b" ")
    other = api.document(api.invoke(f.resolve + f.use))
    assert row.partition(" | audit ")[0] == decision(other).partition(" | audit ")[0]
    assert row.split(" | audit ")[1].split()[0] != other["policy"]["sha256"]
    assert other["resolved"] == "max" and other["baseline_resolved"] == "high"
    reject = row.split(" | ")[0] + " | rejected-by-harness"
    assert REJECTION.fullmatch(reject)
    assert replay([reject]) is replay([decision(other, 2)]) is replay([row, reject, reject]) is None
    assert replay([row, decision(other, 2)])["T-03.implementer"] == 2
    for refusal in ("value", "parameter", "uncertain"):
        ledger = [row]
        if refusal != "uncertain":
            ledger.append(reject)
        assert replay(ledger)["T-03.implementer"] == 1
        if ledger[-1] != reject:
            continue
        req["session"].update(parameter="absent", parameter_name=None, values=None)
        f.write_request(dict(req, retry_floor=row.split()[-1]))
        for default, code in [("medium", 1), ("high", 0)]:
            api.declare(f, default, values="low, medium, high, max")
            retry = api.document(api.invoke(f.resolve + f.use), code)
            assert prepare(retry) == ([decision(retry)], "stop" if code else {})
            assert ("baseline-would-lower" in retry["reasons"]) == bool(code)
            assert replay(ledger + [decision(retry, 2)])
    require("### Reasoning effort resolution", "once per spawn or recreation", "messages to a live worker",
            "quality_floor: null", "hard_constraints: null", "stale", "duplicate", "ambiguous",
            "not-configurable", "session.parameter_name", "role, model, tier", "values: null",
            "before spawning", "append failure stops", "resolved_parameter: resolved", "omit the argument",
            'session.parameter: "absent"', "retry_floor", "baseline_resolved", "value-only refusal",
            "uncertain worker creation", "before reservation", "after reservation", "admission",
            "no replacement", "no reservation", "no key", "first offending line number",
            "policy byte digest", "capability byte digest", "observed runtime digest")


def test_switch(f):
    require("ORCHESTRAIL_EFFORT_POLICY", "other than empty or on", "off", "--no-policy")


def test_inputs(f):
    assert SELECTION in mandatory("workflows/discovery-select-model.md")
    assert REASONING in mandatory(SELECTION)
    require("one line per current leaf", INPUT, "## Effort Inputs", "selection-read",
            "complete ordered leaf set", "description hashes", "HARD_CONSTRAINTS")


def test_report(f):
    require("effort: <key> model <model> requested <requested> resolved <resolved|none> actual unknown (<reasons|none>)",
            "effort: <key> rejected-by-harness")


def launch(provider, selected, proposed, grant, existing=(), durable=True, drift=False):
    if provider != selected["provider"]:
        return "stop"
    expected = {} if selected["id"] == "@session-default" else {"model": selected["id"]}
    if selected["effort"] is not None and expected:
        expected["reasoning_effort"] = selected["effort"]
    if proposed != expected:
        return "stop"
    key = "T-03.implementer.1"
    execution = grant["execution_id"]
    if (not durable or drift or not grant["dispatch"] or grant["overrides"] != expected
            or any(k == key or e == execution for k, e in existing)):
        return "reconcile"
    return (f"grant: {key} execution_id {execution}", expected)


def test_authority(f):
    selected = dict(provider="openai", id="@session-default", effort=None)
    grant = dict(execution_id="one", dispatch=True, overrides={})
    explicit = dict(reasoning_effort="high")
    binding = "grant: T-03.implementer.1 execution_id one"
    assert launch("openai", selected, {}, grant) == (binding, {})
    assert launch("openai", selected, explicit, grant) == "stop"
    assert launch("anthropic", selected, {}, grant) == "stop"
    selected.update(id="session-default")
    named = dict(model="session-default")
    grant.update(overrides=named)
    assert launch("openai", selected, named, grant) == (binding, named)
    pair = dict(named, **explicit)
    assert launch("openai", selected, pair, grant) == "stop"
    selected.update(effort="high")
    assert launch("openai", selected, named, grant) == "stop"
    assert launch("openai", selected, pair, grant) == "reconcile"
    grant.update(overrides=pair)
    assert launch("openai", selected, pair, grant) == (binding, pair)
    for change in (dict(durable=False), dict(drift=True),
                   dict(existing=[("T-03.implementer.1", "two")]),
                   dict(existing=[("T-04.implementer.1", "one")])):
        assert launch("openai", selected, pair, grant, **change) == "reconcile"
    for name in ("spec-run", "execution-execute", "atomic-execution", "discovery-select-model"):
        assert SELECTION in mandatory(f"workflows/{name}.md")
    assert REASONING in mandatory(SELECTION)
    protected = (ROOT / "rules/contract-state-files.md").read_text().split("## Protected Sections Contract\n")[1]
    protected = protected.split("\n## ")[0]
    for name in ("Inputs", "Decisions", "Bindings"):
        assert "## Effort " + name in protected, name
    require("@session-default", "omit both overrides", "exact authorized pair", "including omission",
            "active provider", "preserve other providers", "before selection-dispatch",
            "grant: <decision-key> execution_id <execution_id>", "selection-reconcile",
            "never reuse", "persistence failure", "reconciliation", "Step 1", "4.2", "4.3",
            "execution-execute", "atomic-execution", "composite leaves", "docs/MODEL-CATALOG.md",
            "docs/EFFORT-POLICY.md", "literal provider/session-default")


def unavailable(role, level, reasons):
    value = "requested" if level else "not-requested"
    stage = "execution" if role == "implementer" else "validation"
    row = (f"- T-03.{role}.1 | claude | {role}/{stage} | model anthropic/example "
           f"| outcome {value} | requested {level or 'unknown'} | resolved {level or 'none'} "
           f"| source none | policy none | reasons {reasons}")
    assert UNAVAILABLE.fullmatch(row), row
    return row


def test_unusable(f):
    assert replay([unavailable("implementer", None, "resolver-unavailable")])
    require("exit 0", "exit 1", "all other results", "resolver-missing", "resolver-python",
            "resolver-failed", "malformed", "enabled policy", "without fallback or record")


def fallback(f, api, cause="missing", role="implementer", mismatch=False, values=("high",),
             capability="unknown", policy=None, disabled=False, required=False, floor=None):
    if required:
        return None, None, "resolver-unusable"
    if floor or (policy is not None and not disabled):
        return None, None, "stop"
    f.declare(capability)
    req = api.request(True) if role == "validator" else api.recommended("high")
    if mismatch:
        req["recommendation"]["for"] = "anthropic/other"
    req["session"]["values"] = list(values) if values else None
    if not values:
        req["session"].update(parameter="absent", parameter_name=None)
    f.write_request(req)
    # Cross-check today's rule with the isolated baseline gate on the same observation.
    data = api.document(api.invoke(f.resolve + ["--no-policy"]))
    reasons = [r for r in data["reasons"] if r != "policy-not-used"]
    codes = ",".join(reasons + ["resolver-unavailable", "resolver-" + cause])
    return data["resolved"], unavailable(role, data["resolved"], codes), codes


def test_fallback_routes(f, api):
    session = "capability-unknown,session-only-recommendation,"
    missing = "resolver-unavailable,resolver-missing"
    failed = "resolver-unavailable,resolver-failed"
    for options, sent, expected in [
            ({}, "high", session + missing),
            (dict(values=None, cause="python"), None, session + "session-parameter-absent,resolver-unavailable,resolver-python"),
            (dict(role="validator", cause="failed"), None, "harness-default," + failed),
            (dict(mismatch=True, cause="failed"), None, "recommendation-model-mismatch,harness-default," + failed),
            (dict(values=["low", "medium"]), None, session + "session-value-absent," + missing),
            (dict(policy=b"{}", disabled=True), "high", session + missing),
            (dict(capability="no"), None, "capability-unsupported," + missing)]:
        actual, row, codes = fallback(f, api, **options)
        assert (actual, codes) == (sent, expected), (actual, codes)
        assert ("outcome requested | requested high | resolved high" if sent else
                "outcome not-requested | requested unknown | resolved none") in row
        assert row.endswith("reasons " + expected)
    for options in (dict(policy=api.policy()), dict(policy=api.policy(), cause="failed"),
                    dict(policy=b"\xff"), dict(floor="high")):
        assert fallback(f, api, **options) == (None, None, "stop")
    assert fallback(f, api, required=True) == (None, None, "resolver-unusable")
    f.write_policy(b"\xff")
    assert "outcome stop" in decision(api.document(api.invoke(f.resolve + f.use), 1))
    require("resolver-unusable", "resolver-unavailable", "state: no", "session-only-recommendation",
            "recommendation-model-mismatch", "session-value-absent", "session-parameter-absent",
            "requested unknown", "resolved none", "unrecorded", "no policy or escalation")


def cases(api):
    def bind(test):
        def run(f):
            test(f, api)
        run.__name__ = test.__name__
        return run

    def extend(test, previous):
        def run(f):
            previous(f)
            test(f)
        run.__name__ = test.__name__
        return run

    return {3: bind(test_dispatch), 5: extend(test_switch, api.CASES[5]), 8: test_unusable,
            9: extend(test_inputs, api.CASES[9]), 12: test_authority, 17: test_report,
            18: bind(test_fallback_routes)}
