"""Offline acceptance checks. Run with python3 -I. Exit nonzero on any failure."""
import builtins
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import runpy
import socket
import subprocess
import sys
import tempfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "scripts/effort-policy.py"
RESERVED = ("none", "unknown", "not-configurable", "harness-default", "session-default")


def request(validator=False):
    model = "anthropic/example"
    return dict(schema_version=1, harness="claude", model=model,
                dispatch=dict(role="validator" if validator else "implementer",
                              stage="validation" if validator else "execution",
                              scope="T-03", leaf_kind="ordinary"),
                complexity=dict(quality_floor=4, hard_constraints=[]),
                recommendation=None if validator else {"value": "medium", "for": model},
                escalation=None, session=dict(parameter="exposed", parameter_name="effort",
                                              values=["low", "medium", "high"], runtime="Fixture 1"))


def rule(name="m1", level="high"):
    return dict(rule_id=name, kind="minimum", enforce=False, levels={"claude": level},
                match=dict(roles=["implementer"], stages=None, quality_floors=None,
                           hard_constraints="any", leaf_kinds=None))


def policy(*rules):
    return dict(schema_version=1, policy_id="example", policy_version="1", rules=list(rules))


class Fixtures:
    def __init__(self, root):
        self.root = root
        self.cap = root / "claude/capabilities.md"
        self.cap.parent.mkdir()
        self.policy = root / "policy.json"
        self.req = root / "request.json"
        self.resolve = ["resolve", "--capabilities", str(self.cap), "--request", str(self.req)]
        self.use = ["--policy", str(self.policy)]
        self.declare()
        self.write_request(request())

    def declare(self, state="yes"):
        positive = state == "yes"
        self.cap.write_text(f"""## Capability records
### sub-agent-effort

name: sub-agent-effort
state: {state}
runtime: Fixture 1
verified: 2026-01-01
evidence: docs/example.md

Limitations: Resolved is not actual.

sub-agent-effort values: {'low, medium, high' if positive else 'none'}
sub-agent-effort order: {'ascending' if positive else 'unknown'}
sub-agent-effort default: unknown
sub-agent-effort parameter: {'effort' if positive else 'unknown'}
""", encoding="utf-8")

    def write_request(self, obj):
        self.req.write_text(json.dumps(obj), encoding="utf-8")

    def write_policy(self, obj):
        self.policy.write_bytes(obj if isinstance(obj, bytes) else json.dumps(obj).encode())


def invoke(args):
    return subprocess.run([sys.executable, "-B", "-I", str(CLI), *args],
                          capture_output=True, timeout=10, check=False)


def document(result, status=0):
    assert result.returncode == status, (result.returncode, result.stderr, result.stdout[:500])
    assert not result.stderr, result.stderr
    data = json.loads(result.stdout)
    assert result.stdout == (json.dumps(data, sort_keys=True, ensure_ascii=False,
                                        separators=(",", ":")) + "\n").encode()
    return data


def in_process(args, version=sys.version_info):
    original = builtins.open

    def read_only(path, mode="r", *rest, **kwargs):
        assert not set(mode).intersection("wax+"), mode
        return original(path, mode, *rest, **kwargs)

    out, err = io.StringIO(), io.StringIO()
    with contextlib.ExitStack() as stack:
        for owner, key in [(socket, "socket"), (subprocess, "Popen"), (os, "system")]:
            stack.enter_context(patch.object(owner, key, side_effect=AssertionError(key)))
        for module in (builtins, io):
            stack.enter_context(patch.object(module, "open", read_only))
        stack.enter_context(patch.object(sys, "argv", [str(CLI), *args]))
        stack.enter_context(patch.object(sys, "version_info", version))
        stack.enter_context(patch.object(sys, "dont_write_bytecode", True))
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                runpy.run_path(str(CLI), run_name="__main__")
            except SystemExit as exc:
                return exc.code, out.getvalue().encode(), err.getvalue()
    return 0, out.getvalue().encode(), err.getvalue()


def test_fallback(f):
    for state in ("yes", "unknown"):
        f.declare(state)
        for validator in (False, True):
            f.write_request(request(validator))
            for options, reason in [(f.use, "policy-absent"), (["--no-policy"], "policy-not-used")]:
                args = f.resolve + options
                result = invoke(args)
                data = document(result)
                expected = ("harness-default", None) if validator else ("medium", "medium")
                assert (data["requested"], data["resolved"]) == expected, data
                assert reason in data["reasons"] and data["policy"] is None
                again = invoke(args)
                document(again)
                assert again.stdout == result.stdout
                assert in_process(args) == (0, result.stdout, "")


def test_invalid_policy(f):
    raw = json.dumps(policy()).encode()
    malformed = [b'\xff', b'{"schema_version":1,' + raw[1:], dict(policy(), extra=True),
                 policy(*(rule(f"m{i}") for i in range(257))), raw.ljust(1048577),
                 policy(dict(rule(), kind="target")), policy(dict(rule(), enforce=1)),
                 policy(dict(rule(), levels={"claude": float("nan")})),
                 policy(rule(), rule()), *[policy(rule(level=v)) for v in RESERVED]]
    for obj in malformed + [policy(rule("m2"), rule("m1", "low"))]:
        f.write_policy(obj)
        data = document(invoke(f.resolve + f.use), 1)
        assert data["outcome"] == "stop" and data["resolved"] is None, data
        assert data["baseline"] == "medium"
        if obj in malformed:
            assert "policy-invalid" in data["reasons"] and data["rules"] == [], data
        else:
            assert "policy-conflict" in data["reasons"] and data["rules"] == ["m1", "m2"], data


def test_check_policy(f):
    for obj, code in [(None, "policy-absent"), (policy(rule()), None),
                      (policy(rule("none")), "policy-invalid"),
                      (policy(rule(level="ultra")), "value-not-declared")]:
        if obj is not None:
            f.write_policy(obj)
        args = ["check-policy", *f.use, "--capabilities", str(f.cap)]
        data = document(invoke(args), int(bool(code)))
        assert data["valid"] is (code is None)
        assert data["kind"] == "effort_policy_check" and data["schema_version"] == 1
        if code:
            assert [e["code"] for e in data["errors"]] == [code], data
        else:
            assert data["errors"] == []
            assert data["policy"] == dict(policy_id="example", policy_version="1", rules=1,
                                          sha256=hashlib.sha256(f.policy.read_bytes()).hexdigest())


def test_invalid_request(f):
    marker = "private-marker"
    secret = str(f.root / marker)
    req = request()
    cases = [dict(request(True), recommendation=req["recommendation"]),
             dict(req, dispatch=dict(request(True)["dispatch"], stage="execution")),
             dict(req, dispatch=dict(req["dispatch"], scope="task")),
             dict(req, dispatch=dict(req["dispatch"], leaf_kind="fix")),
             dict(req, session=dict(req["session"], parameter="absent", parameter_name=None)),
             {**req, "\n" + secret: 1}, dict(req, schema_version=True)]
    cases.extend(dict(req, escalation=dict(value=v, reference="reason")) for v in RESERVED)
    args = f.resolve + f.use
    for obj, extra in ([(case, []) for case in cases] +
                       [(req, opt) for opt in [f.use, ["--unknown=" + secret], ["--no-policy"]]]):
        f.write_request(obj)
        result = invoke(args + extra)
        assert result.returncode == 2 and result.stdout == b"", result
        error = result.stderr.decode()
        assert error.startswith("invalid-arguments: " if extra else "invalid-request: "), error
        assert len(error.splitlines()) == 1 and marker not in error and str(f.root) not in error
    assert in_process(args, (3, 10, 0)) == (3, b"", "unavailable: python\n")


CASES = {5: test_fallback, 6: test_invalid_policy, 11: test_check_policy, 15: test_invalid_request}


DEFAULT = "harness-default"


def declare(f, default="medium", order="ascending", values="low, medium, high"):
    f.declare()
    raw = f.cap.read_text().replace("default: unknown", "default: " + default)
    f.cap.write_text(raw.replace("ascending", order).replace("low, medium, high", values))


def target(role="validator", level="high", **options):
    item = rule("t1", level)
    del item["enforce"]
    item["match"]["roles"] = [role]
    return dict(item, kind="target", **options)


def recommended(value):
    req = request()
    req["recommendation"]["value"] = value
    return req


def expect(f, req, rules, value, source, reasons="", ids="", outcome="requested"):
    f.write_request(req)
    if rules:
        f.write_policy(policy(*rules))
    data = document(invoke(f.resolve + (f.use if rules else ["--no-policy"])), int(outcome == "stop"))
    expected = dict(requested=value, source=source, rules=ids.split(), outcome=outcome,
                    reasons=([] if rules else ["policy-not-used"]) + reasons.split(),
                    resolved=value if outcome == "requested" else None, actual="unknown",
                    resolved_parameter=req["session"].get("parameter_name") if outcome == "requested" else None)
    for key, want in expected.items():
        assert data[key] == want, (key, data[key], want, reasons)
    runtime = req["session"].get("runtime")
    assert data["session_runtime_sha256"] == (hashlib.sha256(runtime.encode()).hexdigest() if runtime else None)
    assert data["capability"]["sha256"] == hashlib.sha256(f.cap.read_bytes()).hexdigest()
    return data


def test_precedence(f):
    declare(f)
    validator = request(True)
    expect(f, recommended("low"), [target("implementer")], "low", "recommendation",
           "recommendation-precedes-target")
    expect(f, validator, [target()], "high", "policy-target", ids="t1")
    declare(f, "unknown")
    expect(f, validator, [target()], DEFAULT, "baseline", "rule-unqualified harness-default", "", "not-requested")
    expect(f, validator, [target(owner_raise=True)], "high", "policy-target", "owner-raise", "t1")
    expect(f, validator, [target(level="medium", owner_raise=True)], DEFAULT, "baseline",
           "rule-unqualified harness-default", "", "not-requested")
    minimum = rule(level="medium")
    expect(f, recommended("low"), [minimum], "medium", "policy-minimum", "minimum-raised", "m1")
    minimum["match"]["roles"] = ["validator"]
    expect(f, validator, [minimum], DEFAULT, "baseline", "minimum-unverifiable harness-default", "", "not-requested")
    declare(f)
    arbiter = dict(validator, dispatch=dict(role="arbiter", stage="context", scope="task", leaf_kind=None),
                   complexity=dict(quality_floor=None, hard_constraints=None))
    scoped = target("arbiter")
    scoped["match"]["quality_floors"] = [4]
    expect(f, arbiter, [scoped], DEFAULT, "baseline", "harness-default", "", "not-requested")
    hard = rule()
    hard["match"].update(quality_floors=[5], hard_constraints="present")
    req = dict(request(), complexity=dict(quality_floor=5, hard_constraints=["security"]))
    expect(f, req, [hard], "high", "policy-minimum", "minimum-raised", "m1")
    validator["dispatch"].update(scope="T-04-fix-x", leaf_kind="fix")
    ordinary = target()
    ordinary["match"]["leaf_kinds"] = ["ordinary"]
    expect(f, validator, [ordinary], DEFAULT, "baseline", "harness-default", "", "not-requested")
    declare(f, order="unknown")
    expect(f, validator, [target(level="medium")], "medium", "policy-target", ids="t1")


def test_gates(f):
    declare(f)
    for runtime in ("Fixture 2", None):
        req = recommended("high")
        if runtime:
            req["session"]["runtime"] = runtime
        else:
            del req["session"]["runtime"]
        for name in ("effort", "reasoning_effort"):
            req["session"]["parameter_name"] = name
            expect(f, req, [], "high", "recommendation", "session-only-recommendation session-runtime-unverified")
    expect(f, request(True), [target()], "high", "policy-target", ids="t1")
    for change, reason in [
            (dict(values=["low", "medium"]), "session-value-absent"),
            (dict(parameter="absent", values=None, parameter_name=None), "session-parameter-absent"),
            (dict(parameter="unknown", values=None, parameter_name=None), "session-unknown"),
            (dict(values=None), "session-unknown"),
            (dict(parameter_name="reasoning_effort"), "session-parameter-mismatch")]:
        req = request(True)
        req["session"].update(change)
        expect(f, req, [target()], "high", "policy-target", reason, "t1", "not-requested")
    req = recommended("high")
    req["session"]["parameter_name"] = "reasoning_effort"
    expect(f, req, [], "high", "recommendation", "session-only-recommendation session-parameter-mismatch")
    del req["session"]["parameter_name"]
    expect(f, req, [], "high", "recommendation", "session-unknown", "", "not-requested")
    declare(f, values="low, medium")
    expect(f, recommended("high"), [], "high", "recommendation", "value-not-declared", "", "not-requested")
    f.declare("no")
    expect(f, recommended("high"), [], "high", "recommendation", "capability-unsupported", "", "not-requested")
    f.declare("unknown")
    expect(f, recommended("high"), [], "high", "recommendation", "capability-unknown session-only-recommendation")
    declare(f)
    raw = f.cap.read_text()
    for before, after in [
            (raw, ""), ("### sub-agent-effort", "### sub-agent-effort\n### sub-agent-effort"),
            ("name: sub-agent-effort", "name: other"), ("state: yes", "state: yes\nstate: yes"),
            ("runtime: Fixture 1\n", ""), ("Fixture 1", "bad/path"), ("2026-01-01", "2026-02-30"),
            ("docs/example.md", "two words"), ("evidence: docs/example.md\n", ""),
            ("Limitations:", "Note:"), ("low, medium, high", "medium"),
            ("low, medium, high", "low,medium, high"), ("low, medium, high", "medium, medium"),
            ("ascending", "descending"), ("default: medium", "default: other"),
            ("parameter: effort", "parameter: unknown"), ("state: yes", "state: no"),
            ("sub-agent-effort values:", "### Other\nsub-agent-effort values:"),
            ("parameter: effort", "parameter: effort\nsub-agent-effort parameter: effort")]:
        f.cap.write_text(raw.replace(before, after))
        data = expect(f, recommended("high"), [], "high", "recommendation",
                      "capability-invalid session-only-recommendation")
        assert data["capability"]["state"] == "invalid", before
        expect(f, request(True), [], DEFAULT, "baseline", "harness-default capability-invalid", "", "not-requested")
    f.cap.write_text(raw.replace("evidence:", "evidence: other.md\nevidence:") + "## Other\nsub-agent-effort order: unknown\n")
    expect(f, request(True), [target()], "high", "policy-target", ids="t1")
    check_capability_boundaries(f, raw)


def check_capability_boundaries(f, raw):
    f.cap.write_text(raw.replace("name:", "\n" * 50000 + "name:") + "## Examples\n### Extra\n")
    expect(f, request(True), [target()], "high", "policy-target", ids="t1")
    failures = {}
    for label, text in [
            ("wrong parent", raw.replace("## Capability records", "## Examples")),
            ("nonfinal subsection", raw + "\n### Extra\n"),
            ("duplicate record", raw + "\nname: sub-agent-effort\nstate: no\n")]:
        f.cap.write_text(text)
        data = document(invoke(f.resolve + f.use))
        observed = (data["capability"]["state"], data["outcome"], data["resolved"],
                    data["resolved_parameter"], data["reasons"])
        if observed != ("invalid", "not-requested", None, None,
                        ["rule-unqualified", "harness-default", "capability-invalid"]):
            failures[label] = observed
    assert not failures, failures


def test_minimum(f):
    minimum = dict(rule(), enforce=True)
    minimum["match"]["roles"] = ["validator"]
    declare(f)
    expect(f, request(True), [minimum], "high", "policy-minimum", "minimum-raised", "m1")
    validator = request(True)
    validator["session"]["values"] = ["low", "medium"]
    expect(f, validator, [minimum], "high", "policy-minimum",
           "minimum-raised minimum-unsatisfied session-value-absent", "m1", "stop")
    for order, default in [("unknown", "medium"), ("ascending", "unknown")]:
        declare(f, default, order)
        expect(f, request(True), [minimum], DEFAULT, "baseline",
               "minimum-unverifiable minimum-unsatisfied harness-default", "m1", "stop")
    for default, outcome in [("medium", "stop"), ("high", "not-requested")]:
        declare(f, default, values="low, medium, high, max")
        for escalation in (False, True):
            req = recommended("high")
            req["session"]["values"] = ["high"]
            if escalation:
                req["escalation"] = dict(value="max", reference="review")
            loss = "baseline-would-lower " if outcome == "stop" else ""
            reasons = loss + "escalation-raised escalation-unverifiable" if escalation else ("minimum-raised " + loss).strip()
            data = expect(f, req, [] if escalation else [rule(level="max")], "max",
                          "escalation" if escalation else "policy-minimum",
                          reasons + " session-value-absent", "" if escalation else "m1", outcome)
            assert data["baseline_resolved"] == "high"
    retry = dict(request(), retry_floor="high")
    retry["session"].update(parameter="absent", parameter_name=None, values=None)
    declare(f)
    expect(f, retry, [], "medium", "recommendation", "baseline-would-lower session-parameter-absent", "", "stop")


def test_unknown_complexity(f):
    declare(f)
    req = dict(request(), complexity=dict(quality_floor=None, hard_constraints=None))
    rules = [rule()]
    for name, match in [("floor", dict(quality_floors=[1])), ("empty", dict(hard_constraints="absent")),
                        ("hard", dict(hard_constraints="present"))]:
        item = rule(name, "low")
        item["match"].update(match)
        rules.append(item)
    expect(f, req, rules, "high", "policy-minimum", "minimum-raised", "m1")


def test_identity(f):
    declare(f)
    model = request()["model"]
    req = dict(request(), model="session-default", default_model=model)
    expect(f, req, [target("implementer")], "medium", "recommendation", "recommendation-precedes-target")
    for observed, identity, value, reason in [
            ("anthropic/other", model, "medium", "model-mismatch"),
            ("anthropic/other", model, "not-configurable", "model-mismatch"),
            (None, "session-default", "high", "identity-unknown"),
            (None, model, "high", "identity-unknown"),
            (model, model, "not-configurable", "not-configurable"),
            (model, model, None, "unavailable")]:
        req = dict(request(), model="session-default", recommendation={"value": value, "for": identity} if value else None)
        if observed:
            req["default_model"] = observed
        data = expect(f, req, [], DEFAULT, "baseline", "recommendation-" + reason + " harness-default", "", "not-requested")
        assert data["baseline"] == DEFAULT and data["baseline_resolved"] is None


def test_escalation(f):
    declare(f)
    for rec, level, resolved, source, reasons, supported, enough in [
            ("low", "high", "high", "escalation", "escalation-raised", True, True),
            ("high", "low", "high", "recommendation", "", True, True),
            ("medium", "zz", "medium", "recommendation", "escalation-unverifiable", False, False),
            (None, "high", "high", "escalation", "escalation-raised", True, True),
            ("high", "medium", "high", "recommendation", "escalation-unverifiable", False, True),
            ("high", "high", "high", "recommendation",
             "escalation-unverifiable capability-unknown session-only-recommendation", False, True)]:
        req = recommended(rec) if rec else request(True)
        req["escalation"] = dict(value=level, reference="review")
        if rec == "high" and level == "medium":
            req["session"]["values"] = ["high"]
        if rec == level:
            f.declare("unknown")
        data = expect(f, req, [], resolved, source, reasons)
        assert data["escalation_check"] == dict(declared_supported=supported, resolved_at_least_declared=enough)
        assert data["baseline_resolved"] == rec


CASES.update({1: test_precedence, 2: test_gates, 7: test_minimum, 9: test_unknown_complexity,
              10: test_identity, 14: test_escalation})


def main():
    failed = False
    for number, test in sorted(CASES.items()):
        try:
            with tempfile.TemporaryDirectory() as tmp:
                test(Fixtures(Path(tmp)))
        except Exception as exc:
            failed = True
            print(f"AC-{number:02} {test.__name__} FAIL {type(exc).__name__} {str(exc)!r}")
        else:
            print(f"AC-{number:02} {test.__name__} PASS")
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
