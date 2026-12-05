"""Open one owner-started delivery session outside the agent sandbox."""

from __future__ import annotations

from collections.abc import Callable
from contextlib import AbstractContextManager
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol
from uuid import uuid4

from delivery_host import Authority, ChildIntent, Facts, Operation, Refused
from github_delivery import GitHub
from native_delivery import ChildTool, NativeTool, run_native_delivery


REQUIRED_ROUTES = frozenset({
    "native-controller", "isolated-workers", "worker-messaging", "git",
    "development-push", "draft-pr", "promote-pr", "retarget", "merge",
    "finalization-checkout", "finalization-cleanup", "closure-publication",
})


@dataclass(frozen=True)
class HostEvidence:
    """Probe results produced by the trusted owner installation."""

    repository: str
    target: str
    specification: str
    routes: frozenset[str]
    isolated_cli: Path


class TrustedRun(Protocol):
    """Protected callbacks owned by the local, authenticated installation."""

    evidence: HostEvidence
    provider: GitHub
    expected: Callable[[], Operation]
    verify_candidate: Callable[[Operation, Facts], None]
    verify_merge: Callable[[Operation, Facts], None]
    accept: Callable[[Facts], None]
    pending: Callable[[Operation], bool]
    mark_pending: Callable[[Operation, bool], None]
    expected_child: Callable[[], ChildIntent]
    execute_child: Callable[[ChildIntent], dict[str, Any]]

    def hold(self) -> AbstractContextManager[None]: ...


def validate_host(project: Path, specification: str, target: str, trusted: TrustedRun) -> None:
    if not project.is_absolute() or project.resolve() != project:
        raise Refused("delivery requires a physical project directory")
    evidence = trusted.evidence
    if (evidence.target != target or evidence.specification != specification
            or trusted.provider.repository != evidence.repository):
        raise Refused("owner invocation and protected host scope differ")
    missing = REQUIRED_ROUTES - evidence.routes
    if missing:
        raise Refused("unverified host route: " + min(missing))
    if not evidence.isolated_cli.is_absolute() or not evidence.isolated_cli.is_file():
        raise Refused("isolated Claude execution path is unavailable")
    trusted.provider.verify_repository()


async def launch(
    project: Path, specification: str, target: str, trusted: TrustedRun,
) -> str:
    """Launch an already authenticated owner command with trusted, live route probes."""
    validate_host(project, specification, target, trusted)
    with trusted.hold():
        authority = Authority(
            repository=trusted.evidence.repository, target=target, session=str(uuid4()),
            provider=trusted.provider, expected=trusted.expected, accept=trusted.accept,
            verify_merge=trusted.verify_merge, verify_candidate=trusted.verify_candidate,
            pending=trusted.pending, mark_pending=trusted.mark_pending,
        )
        child = ChildTool(authority, trusted.expected_child, trusted.execute_child)
        return await run_native_delivery(
            NativeTool(authority, child), project, trusted.evidence.isolated_cli, specification,
        )
