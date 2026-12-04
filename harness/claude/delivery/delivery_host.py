"""One-use request authorization inside a trusted Claude host process."""

from __future__ import annotations

from collections.abc import Callable
from contextlib import AbstractContextManager
from dataclasses import dataclass
import re
import secrets
from threading import Event, RLock
import time
from typing import Protocol


class Refused(Exception):
    """Authority or an external prerequisite failed."""


class Uncertain(Exception):
    """A response did not establish whether the operation took effect."""


class Transient(Exception):
    """The provider confirmed a transient failure without applying the effect."""

    def __init__(self, message: str, retry_after: float) -> None:
        super().__init__(message)
        self.retry_after = retry_after


@dataclass(frozen=True)
class Operation:
    stage: str
    action: str
    repository: str
    number: int
    branch: str
    original_base: str
    target: str
    head: str
    tip: str
    tree: str | None = None


CHILD_ACTIONS = {
    "development": frozenset({"push", "draft-pr", "promote-pr"}),
    "finalization": frozenset({"checkout", "refresh", "remote-delete", "local-delete"}),
    "closure": frozenset({"push", "draft-pr", "promote-pr"}),
}


@dataclass(frozen=True)
class ChildIntent:
    stage: str
    action: str
    repository: str
    target: str
    branch: str
    head: str
    expected_tip: str
    receipt: str

    def validate(self, repository: str, target: str) -> None:
        if (self.repository != repository or self.target != target
                or self.action not in CHILD_ACTIONS.get(self.stage, ())
                or not self.receipt or not self.branch
                or not all(re.fullmatch(r"[0-9a-f]{40}", value) for value in (self.head, self.expected_tip))):
            raise Refused("child operation lacks its exact verified checkpoint")
        protected = self.branch in {target, "main", "master"} or self.branch.startswith("release/")
        if protected and self.action not in {"checkout", "refresh"}:
            raise Refused("child operation would write a protected ref")
        if self.action in {"checkout", "refresh"} and self.branch != target:
            raise Refused("Finalization must use the bound integration checkout")


@dataclass(frozen=True)
class Facts:
    repository: str
    number: int
    head: str
    branch: str
    base: str
    target_tip: str
    state: str
    exclusive: bool
    compatible: bool
    merge_commit: str | None = None
    merged_at: str | None = None


class ProviderSession(Protocol):
    def observe(self, operation: Operation) -> Facts: ...
    def publish(self, operation: Operation) -> None: ...


class Provider(Protocol):
    def exclusive(self, operation: Operation) -> AbstractContextManager[ProviderSession]: ...


def check_operation(operation: Operation, repository: str, target: str) -> None:
    if (
        operation.repository != repository or operation.target != target
        or operation.branch == target or operation.number <= 0
        or operation.stage not in {"integration", "closure"}
        or operation.action not in {"retarget", "merge"}
    ):
        raise Refused("operation is outside the verified publication boundary")
    values = (operation.head, operation.tip)
    if operation.action == "merge":
        values += (operation.tree or "",)
    if not all(re.fullmatch(r"[0-9a-f]{40}", value) for value in values):
        raise Refused("operation lacks full verified Git object identities")


def check_facts(operation: Operation, facts: Facts) -> None:
    if not facts.exclusive or not facts.compatible:
        raise Refused("exclusive writer access or provider rules are unverified")
    if (facts.repository, facts.number, facts.head, facts.branch) != (
        operation.repository, operation.number, operation.head, operation.branch
    ):
        raise Refused("provider PR identity differs from approval")


def applied(operation: Operation, facts: Facts) -> bool:
    if facts.base != operation.target:
        return False
    if operation.action == "retarget":
        return facts.state == "open" and facts.target_tip == operation.tip
    return facts.state == "merged" and bool(facts.merge_commit and facts.merged_at)


class Authority:
    """Keep the native hook and protected tool's credentials in the host process.

    Only a trusted launcher holding the native SDK session can construct the
    authority. The agent's schema contains an action and never an authorization
    token, repository, head or target. The controller's expected-operation
    callback supplies the independently checked and durable intent.
    """

    def __init__(
        self, *,
        repository: str,
        target: str,
        session: str,
        provider: Provider,
        expected: Callable[[], Operation],
        accept: Callable[[Facts], None],
        verify_merge: Callable[[Operation, Facts], None] | None = None,
        verify_candidate: Callable[[Operation, Facts], None] | None = None,
        pending: Callable[[Operation], bool] | None = None,
        mark_pending: Callable[[Operation, bool], None] | None = None,
    ) -> None:
        if not session or not repository or not target:
            raise Refused("authenticated session identity is unavailable")
        self.repository = repository
        self.target = target
        self.session = session
        self.provider = provider
        self.expected = expected
        self.accept = accept
        self.verify_merge = verify_merge
        self.verify_candidate = verify_candidate
        self.mutex = RLock()
        self.revoked = Event()
        self.proofs: dict[str, tuple[str, Operation]] = {}
        self.seen: set[str] = set()
        self.in_flight: set[Operation] = set()
        self.pending = pending or self.in_flight.__contains__
        self.persist_pending = mark_pending or self.mark_pending
        self.deadlines: dict[Operation, float] = {}
        self.attempts: dict[Operation, int] = {}
        self.clock = time.monotonic
        self.wait = time.sleep

    @property
    def closed(self) -> bool:
        return self.revoked.is_set()

    def approve(self, session: str, invocation: str, request: dict[str, object]) -> str:
        """Bind one actual PreToolUse call; keep the result inside the host."""
        with self.mutex:
            if self.closed or session != self.session or not invocation or invocation in self.seen:
                raise Refused("approval is not from the active native invocation")
            self.seen.add(invocation)
            operation = self.expected()
            check_operation(operation, self.repository, self.target)
            if request != {"action": operation.action}:
                raise Refused("request differs from the independently approved operation")
            if operation.action == "merge" and (self.verify_merge is None or self.verify_candidate is None):
                raise Refused("independent candidate or merge receipt verifier is unavailable")
            token = secrets.token_urlsafe()
            self.proofs[token] = (invocation, operation)
            return token

    def tool(self, token: str, request: dict[str, object]) -> Facts:
        with self.mutex:
            proof = self.proofs.pop(token, None)
            if self.closed or proof is None:
                raise Refused("native one-use approval is missing or expired")
            _, operation = proof
            if operation != self.expected() or request != {"action": operation.action}:
                raise Refused("approved operation changed before execution")
            with self.provider.exclusive(operation) as provider:
                return self.execute(operation, provider)

    def mark_pending(self, operation: Operation, pending: bool) -> None:
        if pending:
            self.in_flight.add(operation)
        else:
            self.in_flight.discard(operation)

    def execute(self, operation: Operation, provider: ProviderSession) -> Facts:
        deadline = self.deadlines.setdefault(operation, self.clock() + 900)
        expected_base = operation.original_base if operation.action == "retarget" else operation.target
        while True:
            try:
                facts = provider.observe(operation)
            except Uncertain:
                self.wait_for_provider(deadline)
                continue
            check_facts(operation, facts)
            if applied(operation, facts):
                result = self.accept_result(operation, facts)
                self.persist_pending(operation, False)
                return result
            if facts.base != expected_base or facts.target_tip != operation.tip or facts.state != "open":
                raise Refused("live PR base, state or target generation differs")
            if self.pending(operation):
                self.wait_for_provider(deadline)
                continue
            if self.closed:
                raise Refused("delivery grant was revoked before publication")
            attempts = self.attempts.get(operation, 0)
            if attempts == 3:
                raise Uncertain("provider attempt limit exhausted without a mutation")
            if self.verify_candidate is not None:
                self.verify_candidate(operation, facts)
            attempts += 1
            self.attempts[operation] = attempts
            self.persist_pending(operation, True)
            try:
                provider.publish(operation)
            except Transient as error:
                self.persist_pending(operation, False)
                if attempts == 3:
                    raise Uncertain("provider attempt limit exhausted without a mutation") from error
                self.wait_for_provider(deadline, error.retry_after)
            except Uncertain:
                # The next authoritative observation may prove an effect. It
                # cannot by itself prove that a timed-out request will never apply.
                continue
            except Refused:
                self.persist_pending(operation, False)
                raise

    def wait_for_provider(self, deadline: float, retry_after: float = 0) -> None:
        delay = max(15, retry_after)
        if self.clock() + delay > deadline:
            raise Uncertain("provider reconciliation budget exhausted")
        self.wait(delay)

    def accept_result(self, operation: Operation, facts: Facts) -> Facts:
        if operation.action == "merge":
            if self.verify_merge is None:
                raise Refused("merge receipt verifier is unavailable")
            self.verify_merge(operation, facts)
        self.accept(facts)
        return facts

    def close(self) -> None:
        self.revoked.set()
        with self.mutex:
            self.proofs.clear()
