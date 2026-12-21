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
