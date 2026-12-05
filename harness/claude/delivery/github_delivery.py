"""Repository-bound GitHub REST transport for the protected delivery host."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager, contextmanager
from dataclasses import dataclass
import json
import re
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import HTTPRedirectHandler, Request, build_opener

from delivery_host import Facts, Operation, Refused, Transient, Uncertain


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Rest:
    """The credential stays in the trusted process; redirects never forward it."""

    def __init__(self, credential: str) -> None:
        if not credential:
            raise Refused("protected GitHub credential unavailable")
        self.credential = credential
        self.opener = build_opener(NoRedirect())

    def request(self, method: str, path: str, data: dict[str, Any] | None = None) -> dict[str, Any]:
        body = json.dumps(data).encode() if data is not None else None
        request = Request("https://api.github.com" + path, method=method, data=body, headers={
            "Authorization": "Bearer " + self.credential,
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
            "User-Agent": "Orchestrail-Delivery",
        })
        try:
            with self.opener.open(request, timeout=15) as response:
                payload = response.read(2_000_001)
        except HTTPError as error:
            if error.code == 429 and method in {"PATCH", "PUT"}:
                delay = error.headers.get("Retry-After", "15")
                if not delay.isascii() or not delay.isdecimal() or len(delay) > 6:
                    raise Uncertain("GitHub retry delay could not be verified") from error
                raise Transient("GitHub rate-limited the operation", int(delay)) from error
            if 500 <= error.code <= 599 or error.code == 429:
                raise Uncertain(f"GitHub response requires reconciliation ({error.code})") from error
            raise Refused(f"GitHub refused the exact operation ({error.code})") from error
        except (OSError, TimeoutError, URLError) as error:
            raise Uncertain("GitHub response unavailable") from error
        if len(payload) > 2_000_000:
            raise Uncertain("GitHub response exceeded the evidence limit")
        try:
            result = json.loads(payload)
        except (UnicodeError, ValueError) as error:
            raise Uncertain("GitHub response is not verified JSON") from error
        if not isinstance(result, dict):
            raise Uncertain("GitHub response has an unexpected shape")
        return result


@dataclass(frozen=True)
class Access:
    """Facts from the protected exclusive-writer verifier, scoped to one operation."""

    repository_id: int
    complete: bool
    exclusive: bool
    rules_compatible: bool


class GitHub:
    def __init__(
        self,
        repository: str,
        repository_id: int,
        rest: Rest,
        access: Callable[[Operation], AbstractContextManager[Access]],
    ) -> None:
        if not re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9_.-]+", repository) or repository_id <= 0:
            raise Refused("GitHub repository identity is invalid")
        self.repository = repository.casefold()
        self.repository_id = repository_id
        self.rest = rest
        self.access = access

    def verify_repository(self) -> None:
        repo = self.rest.request("GET", "/repos/" + self.repository)
        if (
            repo.get("id") != self.repository_id
            or str(repo.get("full_name", "")).casefold() != self.repository
            or repo.get("private") is not True or repo.get("archived") is not False
            or repo.get("allow_merge_commit") is not True or repo.get("allow_auto_merge") is not False
            or repo.get("delete_branch_on_merge") is not False
        ):
            raise Refused("GitHub repository settings or identity are incompatible")

    @contextmanager
    def exclusive(self, operation: Operation) -> Iterator[GitHubSession]:
        if operation.repository != self.repository or operation.number <= 0:
            raise Refused("GitHub operation targets a different repository")
        with self.access(operation) as access:
            if (access.repository_id != self.repository_id or not access.complete
                    or not access.exclusive or not access.rules_compatible):
                raise Refused("exclusive GitHub access or effective rules could not be verified")
            yield GitHubSession(self, operation)


class GitHubSession:
    def __init__(self, provider: GitHub, operation: Operation) -> None:
        self.provider = provider
        self.operation = operation
        self.root = "/repos/" + provider.repository
        self.pr = f"{self.root}/pulls/{operation.number}"

    def observe(self, operation: Operation) -> Facts:
        if operation != self.operation:
            raise Refused("GitHub read is outside the current lease")
        rest = self.provider.rest
        self.provider.verify_repository()
        ref = rest.request("GET", f"{self.root}/git/ref/heads/{quote(operation.target, safe='')}")
        if ref.get("ref") != f"refs/heads/{operation.target}":
            raise Refused("GitHub returned an unexpected target ref")
        pull = rest.request("GET", self.pr)
        head = pull.get("head", {})
        base = pull.get("base", {})
        if (
            pull.get("number") != operation.number or pull.get("draft") is not False
            or (head.get("repo") or {}).get("id") != self.provider.repository_id
            or (base.get("repo") or {}).get("id") != self.provider.repository_id
        ):
            raise Refused("GitHub returned an unexpected PR or a draft")
        target_tip = ref.get("object", {}).get("sha")
        if not isinstance(target_tip, str) or not re.fullmatch(r"[0-9a-f]{40}", target_tip):
            raise Refused("GitHub target SHA is unavailable")
        return Facts(
            repository=operation.repository, number=operation.number, head=head.get("sha"),
            branch=head.get("ref"), base=base.get("ref"), target_tip=target_tip,
            state="merged" if pull.get("merged") is True and pull.get("state") == "closed"
            else pull.get("state"), exclusive=True, compatible=True,
            merge_commit=pull.get("merge_commit_sha"), merged_at=pull.get("merged_at"),
        )

    def publish(self, operation: Operation) -> None:
        if operation != self.operation:
            raise Refused("GitHub write is outside the current lease")
        if operation.action == "retarget":
            self.provider.rest.request("PATCH", self.pr, {"base": operation.target})
        elif operation.action == "merge":
            self.provider.rest.request("PUT", self.pr + "/merge", {"sha": operation.head, "merge_method": "merge"})
        else:
            raise Refused("unsupported GitHub mutation")
