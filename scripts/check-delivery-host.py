#!/usr/bin/env python3
"""Exercise protected delivery operations using a controlled provider."""

from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "harness/claude/delivery"))

from delivery_host import Authority, ChildIntent, Facts, Operation, Refused, Transient, Uncertain
from github_delivery import Access, GitHub
from launcher import HostEvidence, REQUIRED_ROUTES, validate_host
from native_delivery import NativeTool


class ControlledProvider:
    def __init__(self, facts: Facts) -> None:
        self.facts = facts
        self.calls = []
        self.held = False
        self.timeout_after_apply = False
        self.timeout_without_apply = False
        self.limit_once = False

    @contextmanager
    def exclusive(self, operation: Operation):
        self.held = True
        try:
            yield self
        finally:
            self.held = False

    def observe(self, operation: Operation) -> Facts:
        assert self.held
        return self.facts

    def publish(self, operation: Operation) -> None:
        assert self.held
        self.calls.append(operation)
        if self.limit_once:
            self.limit_once = False
            raise Transient("rate limit", 30)
        if self.timeout_without_apply:
            raise Uncertain("timeout")
        if operation.action == "retarget":
            self.facts = replace(self.facts, base=operation.target)
        if self.timeout_after_apply:
            raise Uncertain("timeout")


class HostTests(unittest.TestCase):
    def setUp(self) -> None:
        self.provider = ControlledProvider(Facts(
            repository="example/repo", number=12, head="f" * 40, branch="feature/second",
            base="feature/first", target_tip="e" * 40, state="open", exclusive=True,
            compatible=True,
        ))
        self.operation = Operation(
            stage="integration", action="retarget", repository="example/repo", number=12,
            branch="feature/second", original_base="feature/first", target="dev",
            head="f" * 40, tip="e" * 40,
        )
        self.results = []
        self.authority = Authority(
            repository="example/repo", target="dev", session="authenticated-session",
            provider=self.provider, accept=self.results.append, expected=lambda: self.operation,
        )

    def test_native_one_time_approval_and_reconciliation(self) -> None:
        tool = self.authority.tool
        request = {"action": "retarget"}
        token = self.authority.approve("authenticated-session", "tool-1", request)
        self.provider.timeout_after_apply = True
        self.assertEqual(tool(token, request).base, "dev")
        self.assertEqual(len(self.provider.calls), 1)

        self.assertEqual(len(self.results), 1)
        with self.assertRaises(Refused):
            tool(token, request)

    def test_synthetic_or_scope_changed_input_never_reaches_provider(self) -> None:
        with self.assertRaises(Refused):
            self.authority.approve("forged-session", "tool-1", {"action": "retarget"})
        with self.assertRaises(Refused):
            self.authority.approve("authenticated-session", "tool-1", {"action": "retarget", "base": "main"})
        token = self.authority.approve("authenticated-session", "tool-2", {"action": "retarget"})
        with self.assertRaises(Refused):
            self.authority.tool(token, {"action": "merge"})
        self.assertEqual(self.provider.calls, [])

    def test_revocation_and_competing_writer_block(self) -> None:
        token = self.authority.approve("authenticated-session", "tool-1", {"action": "retarget"})
        self.provider.facts = replace(self.provider.facts, exclusive=False)
        with self.assertRaises(Refused):
            self.authority.tool(token, {"action": "retarget"})
        token = self.authority.approve("authenticated-session", "tool-2", {"action": "retarget"})
        self.authority.close()
        with self.assertRaises(Refused):
            self.authority.tool(token, {"action": "retarget"})
        self.assertEqual(self.provider.calls, [])

    def test_wrong_head_base_tip_and_rules_block(self) -> None:
        starting = self.provider.facts
        for key, value in (("head", "a" * 40), ("base", "other"), ("target_tip", "b" * 40), ("compatible", False)):
            with self.subTest(key=key):
                self.provider.facts = replace(starting, **{key: value})
                token = self.authority.approve("authenticated-session", key, {"action": "retarget"})
                with self.assertRaises(Refused):
                    self.authority.tool(token, {"action": "retarget"})
        self.assertEqual(self.provider.calls, [])

    def test_reconciles_an_already_applied_retarget_without_repeating_it(self) -> None:
        self.provider.facts = replace(self.provider.facts, base="dev")
        token = self.authority.approve("authenticated-session", "tool-1", {"action": "retarget"})
        self.authority.tool(token, {"action": "retarget"})
        self.assertEqual(self.provider.calls, [])
        self.assertEqual(len(self.results), 1)

    def test_native_adapter_rejects_missing_hook_and_nested_agent(self) -> None:
        native = NativeTool(self.authority)
        with self.assertRaises(Refused):
            native.publish({"action": "retarget"})
        event = {
            "hook_event_name": "PreToolUse", "session_id": "authenticated-session",
            "tool_name": "mcp__delivery__publish", "tool_input": {"action": "retarget"},
        }
        with self.assertRaises(Refused):
            native.approve({**event, "agent_id": "worker"}, "tool-1")
        native.approve(event, "tool-2")
        self.assertEqual(native.publish({"action": "retarget"}).base, "dev")
        self.assertEqual(len(self.provider.calls), 1)

    def test_child_route_only_consumes_the_bound_native_action(self) -> None:
        from native_delivery import CHILD_TOOL, ChildTool

        intent = ChildIntent(
            "development", "push", "example/repo", "dev", "feature/child",
            "3" * 40, "4" * 40, "verified child checkpoint",
        )
        actions = []

        def publish(operation: ChildIntent) -> dict[str, str]:
            actions.append(operation)
            return {"repository": operation.repository, "branch": operation.branch, "head": operation.head}

        native = ChildTool(self.authority, lambda: intent, publish)
        event = {
            "hook_event_name": "PreToolUse", "session_id": "authenticated-session",
            "tool_name": CHILD_TOOL, "tool_input": {"action": "push"},
        }
        with self.assertRaises(Refused):
            native.call({"action": "push"})
        native.approve(event, "child-1")
        self.assertEqual(native.call({"action": "push"})["head"], intent.head)
        with self.assertRaises(Refused):
            native.call({"action": "push"})
        self.assertEqual(actions, [intent])

    def test_unknown_status_polls_without_repeating_mutation(self) -> None:
        now = [0.0]
        self.authority.clock = lambda: now[0]

        def wait(delay: float) -> None:
            now[0] += delay

        self.authority.wait = wait
        self.provider.timeout_without_apply = True
        request = {"action": "retarget"}
        for invocation in ("tool-1", "tool-2"):
            token = self.authority.approve("authenticated-session", invocation, request)
            with self.assertRaisesRegex(Uncertain, "reconciliation budget"):
                self.authority.tool(token, request)
        self.assertEqual(len(self.provider.calls), 1)
        self.assertEqual(now[0], 900)

    def test_verified_rate_limit_honors_provider_delay_and_retries(self) -> None:
        now = [0.0]
        self.authority.clock = lambda: now[0]

        def wait(delay: float) -> None:
            now[0] += delay

        self.authority.wait = wait
        self.provider.limit_once = True
        request = {"action": "retarget"}
        token = self.authority.approve("authenticated-session", "tool-1", request)
        self.assertEqual(self.authority.tool(token, request).base, "dev")
        self.assertEqual(len(self.provider.calls), 2)
        self.assertEqual(now[0], 30)


class RestRouteTests(unittest.TestCase):
    def setUp(self) -> None:
        self.calls = []
        self.repository_id = 123
        self.head = "a" * 40
        self.target = "b" * 40
        self.active = False
        self.compatible = True
        self.private = True
        self.operation = Operation(
            stage="integration", action="merge", repository="example/repo", number=9,
            branch="feature/branch", original_base="feature/first", target="dev",
            head=self.head, tip=self.target, tree="c" * 40,
        )

    @contextmanager
    def access(self, operation: Operation):
        self.active = True
        try:
            yield Access(self.repository_id, True, True, self.compatible)
        finally:
            self.active = False

    def request(self, method: str, path: str, data=None):
        self.assertTrue(self.active)
        self.calls.append((method, path, data))
        if method != "GET":
            return {}
        if path == "/repos/example/repo":
            return {"id": self.repository_id, "full_name": "example/repo", "private": self.private,
                    "archived": False, "allow_merge_commit": True, "allow_auto_merge": False,
                    "delete_branch_on_merge": False}
        if path.endswith("/git/ref/heads/dev"):
            return {"ref": "refs/heads/dev", "object": {"sha": self.target}}
        return {"number": 9, "draft": False, "state": "open", "merged": False,
                "head": {"repo": {"id": self.repository_id}, "sha": self.head, "ref": "feature/branch"},
                "base": {"repo": {"id": self.repository_id}, "ref": "dev"}}

    def test_sync_merge_sends_the_expected_head(self) -> None:
        provider = GitHub("example/repo", self.repository_id, self, self.access)
        with provider.exclusive(self.operation) as session:
            self.assertEqual(session.observe(self.operation).target_tip, self.target)
            session.publish(self.operation)
        self.assertEqual(self.calls[-1], (
            "PUT", "/repos/example/repo/pulls/9/merge", {"sha": self.head, "merge_method": "merge"},
        ))

    def test_rejects_public_repo_or_unverified_provider_access(self) -> None:
        provider = GitHub("example/repo", self.repository_id, self, self.access)
        self.private = False
        with provider.exclusive(self.operation) as session:
            with self.assertRaises(Refused):
                session.observe(self.operation)
        self.compatible = False
        with self.assertRaises(Refused):
            with provider.exclusive(self.operation):
                self.fail("incompatible rule was accepted")
        self.assertEqual([method for method, _, _ in self.calls], ["GET"])

    def test_launch_refuses_missing_child_routes_before_network_access(self) -> None:
        provider = GitHub("example/repo", self.repository_id, self, self.access)
        project = Path(__file__).resolve().parents[1]
        specification = ".ai/specs/change.md"
        host = SimpleNamespace(evidence=HostEvidence(
            "example/repo", "dev", specification,
            REQUIRED_ROUTES - {"development-push"}, Path(sys.executable),
        ), provider=provider)
        with self.assertRaisesRegex(Refused, "development-push"):
            validate_host(project, specification, "dev", host)
        self.assertEqual(self.calls, [])

if __name__ == "__main__":
    unittest.main()
