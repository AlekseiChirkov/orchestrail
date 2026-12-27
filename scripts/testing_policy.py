"""Resolve testing obligations from a delivery's authoritative Git objects."""

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re

from delivery_state import Binding, Blocked, Lease, git, git_bytes, record_digest, refuse_credentials, upstream_tip


RUNBOOK = ".ai/context/runbook.md"
SOURCE = "docs/testing-methods-v1.md"
HEADER = "## Testing method policy"


def policy_lines(text: str):
    """Ignore fenced examples and HTML comments without nesting one inside the other."""
    fence = None
    comment = False
    for line in text.splitlines():
        if fence:
            if fence.fullmatch(line):
                fence = None
            continue
        if not comment:
            opening = re.match(r"^ {0,3}(`{3,}|~{3,})", line)
            if opening:
                marker = opening[1]
                fence = re.compile(r" {0,3}" + marker + marker[0] + r"*[ \t]*")
                continue
        visible = []
        rest = line
        while rest:
            part, token, rest = rest.partition("-->" if comment else "<!--")
            if not comment:
                visible.append(part)
            if token:
                comment = not comment
        yield "".join(visible), line


def declaration(binding: Binding, tip: str) -> str | None:
    """Return the calibration value for v1, or None for absent/off."""
    entry = git(binding.root, "ls-tree", tip, "--", RUNBOOK)
    if not entry:
        return None
    if not entry.startswith(("100644 blob ", "100755 blob ")):
        raise Blocked("testing runbook is not a tracked regular file")
    try:
        lines = policy_lines(git_bytes(binding.root, "cat-file", "blob", f"{tip}:{RUNBOOK}").decode("utf-8-sig"))
    except UnicodeError as error:
        raise Blocked("testing runbook is not UTF-8") from error
    fields = {}
    found = active = False
    for line, original in lines:
        if re.match(r"^\s*#+\s*testing\s+method\s+policy", line, re.I):
            if found or original != HEADER:
                raise Blocked("duplicate or malformed testing policy heading")
            found = active = True
        elif re.match(r"^#{1,2}\s", line):
            active = False
        elif active and line.strip():
            key, separator, value = line.partition(": ")
            if line != original or not separator or key in fields:
                raise Blocked("duplicate or malformed testing policy field")
            fields[key] = value
    if not found or fields == {"testing-methods": "off"}:
        return None
    if (fields.keys() != {"testing-methods", "calibration"} or fields["testing-methods"] != "v1"
            or fields["calibration"] not in ("yes", "no")):
        raise Blocked("invalid or unsupported testing policy")
    return fields["calibration"]


def resolve(binding: Binding, tip: str, reviewed_digest: str, generation: int = 0) -> dict | None:
    calibration = declaration(binding, tip)
    if calibration is None:
        return None
    return {
        **activation(calibration),
        "origin": binding.origin, "repository_id": binding.repository_id, "generation": generation,
        "base": binding.base, "base_commit": binding.starting_tip, "reviewed_digest": reviewed_digest,
    }


@dataclass(frozen=True)
class AdvisoryBinding:
    root: Path
    common_dir: Path
    identity: dict
    starting_tip: str


def activation(calibration: str) -> dict:
    source = Path(__file__).resolve().parent.parent / SOURCE
    try:
        if source.resolve(strict=True) != source or not source.is_file():
            raise Blocked("invalid shipped testing policy source")
        content = source.read_bytes()
    except (OSError, RuntimeError) as error:
        raise Blocked("unavailable shipped testing policy") from error
    if not content.strip():
        raise Blocked("empty shipped testing policy")
    activation = {
        "runbook": RUNBOOK, "version": "v1", "calibration": calibration,
        "source": SOURCE, "source_digest": hashlib.sha256(content).hexdigest(),
    }
    encoded = json.dumps(activation, sort_keys=True, separators=(",", ":")).encode()
    return {**activation, "digest": hashlib.sha256(encoded).hexdigest()}


def live_policy(binding: Binding, record: dict, target_tip: str | None) -> dict:
    tip = upstream_tip(binding.root, binding.base)
    if target_tip is not None and target_tip != tip:
        raise Blocked("testing policy needs the verified upstream generation")
    drafts = [row["evidence"].get("reviewed_digest") for row in record["receipts"] if row["stage"] == "draft"]
    if len(drafts) != 1 or not drafts[0]:
        raise Blocked("testing policy requires an accepted draft")
    policy = resolve(binding, tip, drafts[0], len(record.get("testing_history", [])))
    if policy is None:
        raise Blocked("testing policy removed or disabled")
    return policy


def verify(binding: Binding, record: dict, target_tip: str | None = None) -> dict | None:
    policy = record.get("testing_policy")
    if policy is None or policy == "off":
        return None
    if isinstance(binding, AdvisoryBinding) and record.get("mode") == "advisory":
        return policy
    if live_policy(binding, record, target_tip) != policy:
        raise Blocked("testing policy changed or incomplete; restore it or obtain owner reconciliation")
    return policy


def proposal(lease: Lease, tip: str) -> tuple[dict, dict, dict]:
    record = lease.read()
    old = record.get("testing_policy")
    if (not isinstance(old, dict) or record["stage"] not in ("development", "integration")
            or record.get("pending_provider_effects")):
        raise Blocked("testing reconciliation requires an enabled delivery with no pending effect")
    new = live_policy(lease.binding, record, tip)
    activation = {"digest", "source_digest", "calibration"}
    if (old.keys() != new.keys() or any(old[k] != new[k] for k in new.keys() - activation)
            or not re.fullmatch("[a-f0-9]{64}", old["digest"]) or old["digest"] == new["digest"]):
        raise Blocked("testing reconciliation requires a changed activation on the same binding")
    new["generation"] += 1
    return record, new, {
        "action": "reconcile-testing-policy", "record": lease.binding.key,
        "record_digest": record_digest(record), "target_tip": tip,
        "old_digest": old["digest"], "new_digest": new["digest"],
    }


def reconcile(lease: Lease, tip: str, request: dict) -> None:
    """Recompute under the live lease and retire every prior review, including RED."""
    record, new, expected = proposal(lease, tip)
    reference = request.get("approval_reference")
    if (set(request) != {"authorization", "approval_reference"} or request["authorization"] != expected
            or not isinstance(reference, str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._/-]{0,127}", reference)):
        raise Blocked("testing reconciliation needs exact live owner approval and a review reference")
    refuse_credentials(reference)
    prior = {key: record.pop(key) for key in list(record) if key.startswith("testing_") and key != "testing_history"}
    record.setdefault("testing_history", []).append({
        **prior, "authorization": expected, "approval_reference": reference,
    })
    record["testing_policy"] = new
    lease.write(record)
