"""A provider for offline tests that counts every request that reaches it.

`FakeReceiver` answers in memory. It opens no connection and changes no Git object, so a test that
needs the merged commit creates it after `submit` applied the effect.

A request is what `begin_publication` returns: an object with `intent` and, for a guarded request,
`operation_key`. Its effect ID is the operation key, or without one the digest of the intent. Two
attempts of one request are counted for the same request, also after a new plan with another tip
or tree.

`submissions` lists every request that arrived and `effects` every one that was applied, each with
`effect_id`, `intent` and `at`. A submission also has its `outcome`: `applied` or `refused`, or
`unapplied` for a request that timed out without an effect. The receiver never drops a repeated
request, so a second effect stays visible.
"""
from __future__ import annotations

from collections.abc import Callable
import copy
import hashlib
import json
from typing import Any

Json = dict[str, Any]

FAULTS = ("lost_reply", "refused", "timeout_applied", "timeout_unapplied", "stop_before")
REQUEST_FIELDS = ("stage", "action", "repository", "number", "branch", "head", "target")


class Refused(Exception):
    """The provider refused the request and applied nothing."""


class NoReply(Exception):
    """No answer arrived. The caller cannot tell whether the request was applied."""


class Stopped(Exception):
    """The caller ended before its request left, so the provider never saw it."""


def _identity(request: Any) -> Json:
    intent = request.get("intent") if isinstance(request, dict) else None
    if not isinstance(intent, dict) or not set(REQUEST_FIELDS) <= intent.keys():
        raise ValueError("expected a request with its publication intent")
    return {name: intent[name] for name in REQUEST_FIELDS}


def _effect_id(request: Json) -> str:
    key = request.get("operation_key")
    if key is None:
        text = json.dumps(request["intent"], ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(text.encode()).hexdigest()
    if not isinstance(key, str) or not key:
        raise ValueError("expected the operation key as text")
    return key


class FakeReceiver:
    """Store each submission and effect with its ID, and fail as the test asks."""

    def __init__(self, clock: Callable[[], Any]) -> None:
        self.clock = clock
        self.submissions: list[Json] = []
        self.effects: list[Json] = []
        self._fault: str | None = None

    def fail_next(self, fault: str) -> None:
        """Let exactly the next request fail in one of the ways of FAULTS."""
        if not isinstance(fault, str) or fault not in FAULTS:
            raise ValueError(f"expected one of {FAULTS}")
        self._fault = fault

    def submit(self, request: Json) -> Json:
        """Receive one request. Without a fault it is applied and answered."""
        _identity(request)
        row = {"effect_id": _effect_id(request), "intent": copy.deepcopy(request["intent"])}
        fault, self._fault = self._fault, None
        if fault == "stop_before":
            raise Stopped("the caller ended before the request")
        row["at"] = self.clock()
        outcome = {"refused": "refused", "timeout_unapplied": "unapplied"}.get(fault or "", "applied")
        self.submissions.append({**copy.deepcopy(row), "outcome": outcome})
        if outcome == "applied":
            self.effects.append(row)
        if fault == "refused":
            raise Refused("the provider refused the request without an effect")
        if fault is not None:
            raise NoReply("no reply arrived")
        return {"effect_id": row["effect_id"], "outcome": outcome}

    def observe(self, request: Json) -> Json:
        """Read the state of a request without a change. Every attempt and plan of it counts."""
        wanted = _identity(request)
        found = [row["effect_id"] for row in self.effects if _identity(row) == wanted]
        return {"state": "applied" if found else "absent", "effects": found, "observed_at": self.clock()}
