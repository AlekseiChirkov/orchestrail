"""Bind the protected publisher to one native Claude SDK tool and session."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from dataclasses import asdict
import json
from pathlib import Path
import shlex
from threading import Lock
from typing import Any

from delivery_host import Authority, CHILD_ACTIONS, ChildIntent, Facts, Refused, Uncertain


TOOL = "mcp__delivery__publish"
INSPECT = "mcp__delivery__inspect"
CHILD_TOOL = "mcp__delivery__child_action"


def controller_event(event: dict[str, Any], name: str, session: str, tool_use_id: str | None) -> bool:
    return (event.get("hook_event_name") == "PreToolUse" and event.get("tool_name") == name
            and event.get("session_id") == session and bool(tool_use_id)
            and not event.get("agent_id") and not event.get("agent_type"))


class ChildTool:
    """Use trusted child publication and cleanup routes without giving away their credentials."""

    def __init__(
        self, authority: Authority, expected: Callable[[], ChildIntent],
        execute: Callable[[ChildIntent], dict[str, Any]],
    ) -> None:
        self.authority = authority
        self.expected = expected
        self.execute = execute
        self.pending: ChildIntent | None = None

    def approve(self, event: dict[str, Any], tool_use_id: str | None) -> None:
        if not controller_event(event, CHILD_TOOL, self.authority.session, tool_use_id):
            raise Refused("child publication requires the native controller tool event")
        assert tool_use_id is not None
        with self.authority.mutex:
            if self.authority.closed or self.pending is not None or tool_use_id in self.authority.seen:
                raise Refused("child tool approval is expired, already pending or duplicated")
            self.authority.seen.add(tool_use_id)
            operation = self.expected()
            operation.validate(self.authority.repository, self.authority.target)
            if event.get("tool_input") != {"action": operation.action}:
                raise Refused("child tool action differs from the current verified checkpoint")
            self.pending = operation

    def call(self, request: dict[str, object]) -> dict[str, Any]:
        with self.authority.mutex:
            operation, self.pending = self.pending, None
            if (self.authority.closed or operation is None or operation != self.expected()
                    or request != {"action": operation.action}):
                raise Refused("child operation no longer matches its native approval")
            result = self.execute(operation)
            if (result.get("repository"), result.get("branch"), result.get("head")) != (
                operation.repository, operation.branch, operation.head,
            ):
                raise Uncertain("protected child result differs from its approved identity")
            return result


class NativeTool:
    """Match a host-only PreToolUse approval with the next native MCP call."""

    def __init__(self, authority: Authority, child: ChildTool | None = None) -> None:
        self.authority = authority
        self.child = child
        self.pending: str | None = None
        self.lock = Lock()

    def approve(self, event: dict[str, Any], tool_use_id: str | None) -> None:
        if not controller_event(event, TOOL, self.authority.session, tool_use_id):
            raise Refused("publication requires the native controller tool event")
        assert tool_use_id is not None
        with self.lock:
            if self.pending is not None:
                raise Refused("native publication call is already pending")
            self.pending = self.authority.approve(
                event.get("session_id", ""), tool_use_id, event.get("tool_input", {}),
            )

    def publish(self, request: dict[str, object]) -> Facts:
        with self.lock:
            token, self.pending = self.pending, None
        if token is None:
            raise Refused("publication was not approved by PreToolUse")
        return self.authority.tool(token, request)

    def options(self, project: Path, cli: Path, specification: str) -> Any:
        """Create the in-process SDK hooks. The owner must supply an isolated CLI."""
        try:
            from claude_agent_sdk import ClaudeAgentOptions, HookMatcher, create_sdk_mcp_server, tool
        except ImportError as error:
            raise Refused("verified Claude Agent SDK is unavailable") from error

        async def pre_tool_use(
            event: dict[str, Any], tool_use_id: str | None, context: Any,
        ) -> dict[str, Any]:
            try:
                if event.get("tool_name") == CHILD_TOOL and self.child is not None:
                    self.child.approve(event, tool_use_id)
                else:
                    self.approve(event, tool_use_id)
            except Refused as error:
                return {"hookSpecificOutput": {
                    "hookEventName": "PreToolUse", "permissionDecision": "deny",
                    "permissionDecisionReason": str(error),
                }}
            return {}

        @tool("publish", "Execute the exact protected publication checkpoint.",
              {"type": "object", "properties": {"action": {"enum": ["retarget", "merge"]}},
               "required": ["action"], "additionalProperties": False})
        async def publish(request: dict[str, object]) -> dict[str, Any]:
            try:
                facts = await asyncio.to_thread(self.publish, request)
            except (Refused, Uncertain) as error:
                return {"isError": True, "content": [{"type": "text", "text": str(error)}]}
            return {"content": [{"type": "text", "text": json.dumps(asdict(facts), sort_keys=True)}]}

        @tool("inspect", "Read the native delivery invocation's bound scope.", {})
        async def inspect(_: dict[str, object]) -> dict[str, Any]:
            scope = {"repository": self.authority.repository, "base": self.authority.target,
                     "spec": specification, "active": not self.authority.closed,
                     "child_routes": self.child is not None}
            return {"content": [{"type": "text", "text": json.dumps(scope, sort_keys=True)}]}

        actions = sorted(set().union(*CHILD_ACTIONS.values()))

        @tool("child_action", "Execute the exact protected development or Finalization operation.",
              {"type": "object", "properties": {"action": {"enum": actions}},
               "required": ["action"], "additionalProperties": False})
        async def child_action(request: dict[str, object]) -> dict[str, Any]:
            try:
                if self.child is None:
                    raise Refused("protected child route is unavailable")
                facts = await asyncio.to_thread(self.child.call, request)
            except (Refused, Uncertain) as error:
                return {"isError": True, "content": [{"type": "text", "text": str(error)}]}
            return {"content": [{"type": "text", "text": json.dumps(facts, sort_keys=True)}]}

        return ClaudeAgentOptions(
            cli_path=cli, cwd=project,
            mcp_servers={"delivery": create_sdk_mcp_server(name="delivery", tools=[inspect, publish, child_action])},
            allowed_tools=[INSPECT, TOOL, CHILD_TOOL],
            hooks={"PreToolUse": [HookMatcher(matcher=f"{TOOL}|{CHILD_TOOL}", hooks=[pre_tool_use])]},
            extra_args={"session-id": self.authority.session, "strict-mcp-config": None},
        )


async def run_native_delivery(
    native: NativeTool, project: Path, isolated_cli: Path, specification: str,
) -> str:
    """Run the authenticated owner's exact command with a protected SDK client."""
    try:
        from claude_agent_sdk import ClaudeSDKClient, ResultMessage
    except ImportError as error:
        raise Refused("verified Claude Agent SDK is unavailable") from error
    if not project.is_absolute() or not isolated_cli.is_absolute() or not isolated_cli.is_file():
        raise Refused("isolated Claude binary or physical project is unavailable")
    if not specification.startswith(".ai/specs/") or not specification.endswith(".md"):
        raise Refused("launcher requires the verified project-relative specification")
    options = native.options(project, isolated_cli, specification)
    command = shlex.join(["/deliver-spec", specification, "--base", native.authority.target])
    try:
        async with ClaudeSDKClient(options=options) as client:
            await client.query(command)
            async for message in client.receive_response():
                if isinstance(message, ResultMessage):
                    if message.session_id != native.authority.session or message.is_error or not message.result:
                        raise Refused("native delivery ended without its bound terminal result")
                    return message.result
        raise Refused("native delivery did not return a result")
    finally:
        native.authority.close()
