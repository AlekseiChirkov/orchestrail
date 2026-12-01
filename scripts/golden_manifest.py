"""Validate experiment manifests, fingerprints, and approvals."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shlex
import stat
import tempfile
from collections.abc import Callable, Iterable, Iterator, Mapping
from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path, PurePosixPath
from typing import BinaryIO, TypeAlias, cast
from uuid import uuid4

from golden_cases import (
    CASE_CATALOG_PATH, IGNORED_DIRECTORIES, CaseInputError, EnvironmentUnavailable, JsonValue,
    _project_files, canonical_json, case_digest, load_case, loads_json, run_command,
)

SOURCE = Path(__file__).resolve().parents[1]
ADAPTER_CATALOG_PATH = Path("tests") / "golden" / "adapters"
DEFAULT_ARTIFACT_PATH = Path("output") / "golden"
OVERLAY_PROTECTED_SOURCE = "overlay-protected-source"
ROLE_NAMES = ("orchestrator", "arbiter", "implementer", "validator")
STRATEGY_FIELDS = {
    "A": ("planner_and_reviewer", "same_models_by_role"),
    "B": ("reviewer_cost", "repair_policy", "escalation_limits"),
    "C": ("handover", "shared_plan_scope", "plan_staleness"),
    "D": ("routing_rules", "features", "switch_point"),
    "E": ("level_order", "transition_conditions", "early_stop_risks"),
    "F": ("composition", "frozen_rules"),
}
EFFORT_VALUES = ("low", "medium", "high", "xhigh", "max")
ADAPTER_PLACEHOLDERS = {
    "{prompt}", "{model}", "{effort}", "{permission_mode}", "{allowed_tools}",
    "{disallowed_tools}", "{max_cost_usd_per_attempt}",
}
XDG_PREFIX = "$XDG_CONFIG_HOME/"
OWNER_POLICY_ENTRIES = (
    f"{XDG_PREFIX}orchestrail/effort-policy.json",
    f"{XDG_PREFIX}orchestrail/repair-policy.json",
)
REVISION_PATTERN = r"[0-9a-f]{40}"
DIGEST_PATTERN = r"[0-9a-f]{64}"
DECIMAL_PATTERN = r"(?:0|[1-9][0-9]*)(?:\.[0-9]+)?"
VARIANT_ID_PATTERN = r"[A-F][a-z0-9-]{0,15}"
JSON_SHORTHAND = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


class ManifestError(CaseInputError):
    """A validation failure at a JSON path or a literal instruction entry."""

    def __init__(self, path: str, message: str, *, reason: str = "invalid-manifest") -> None:
        # Diagnostics can include filesystem bytes or names from a referenced document.
        self.path = path.encode("utf-8", errors="backslashreplace").decode("utf-8")
        self.message = message.encode("utf-8", errors="backslashreplace").decode("utf-8")
        super().__init__(reason, f"{reason}: {self.path}: {self.message}")

    def as_json(self) -> dict[str, JsonValue]:
        return {"path": self.path, "reason": self.reason, "message": self.message}


class AuthorizationError(CaseInputError):
    """The experiment has no authorization to proceed."""


@dataclass(frozen=True)
class _JsonPairs:
    pairs: list[tuple[str, object]]


@dataclass(frozen=True)
class _InvalidNumber:
    token: str


def _key(path: str, name: str) -> str:
    if JSON_SHORTHAND.fullmatch(name):
        return f"{path}.{name}"
    return f"{path}[{json.dumps(name)}]"


def _decode_value(value: object, path: str) -> JsonValue:
    # Keep duplicate keys and forbidden number tokens until their parent path is known.
    if isinstance(value, _JsonPairs):
        document: dict[str, JsonValue] = {}
        for name, item in value.pairs:
            location = _key(path, name)
            if name in document:
                raise ManifestError(location, "duplicate JSON key")
            _decode_value(name, location)
            document[name] = _decode_value(item, location)
        return document
    if isinstance(value, list):
        return [_decode_value(item, f"{path}[{index}]") for index, item in enumerate(value)]
    if isinstance(value, _InvalidNumber):
        raise ManifestError(path, f"invalid JSON number {value.token!r}")
    if isinstance(value, str):
        try:
            value.encode("utf-8")
        except UnicodeEncodeError as error:
            raise ManifestError(path, "unpaired Unicode surrogate") from error
    return cast(JsonValue, value)


def _open_file(path: Path) -> BinaryIO:
    # A path referring to a pipe must fail validation without blocking.
    descriptor = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
    try:
        if not stat.S_ISREG(os.fstat(descriptor).st_mode):
            raise ValueError("expected a regular file")
        return os.fdopen(descriptor, "rb")
    except (OSError, ValueError):
        os.close(descriptor)
        raise


def _read_object_bytes(path: Path) -> tuple[dict[str, JsonValue], bytes]:
    try:
        with _open_file(path) as stream:
            contents = stream.read()
        decoded = json.loads(
            contents.decode("utf-8"), object_pairs_hook=_JsonPairs,
            parse_float=_InvalidNumber, parse_constant=_InvalidNumber,
        )
        return _as_object(_decode_value(decoded, "$"), "$"), contents
    except (FileNotFoundError, ManifestError):
        raise
    except (OSError, ValueError, RecursionError) as error:
        raise ManifestError("$", f"cannot read strict JSON from {path}: {error}") from error


def _read_object(path: Path) -> dict[str, JsonValue]:
    return _read_object_bytes(path)[0]


def _as_object(value: JsonValue, path: str) -> dict[str, JsonValue]:
    if not isinstance(value, dict):
        raise ManifestError(path, "expected an object")
    return value


def _as_list(value: JsonValue, path: str) -> list[JsonValue]:
    if not isinstance(value, list):
        raise ManifestError(path, "expected an array")
    return value


Check: TypeAlias = Callable[[JsonValue, str], None]
Schema: TypeAlias = "Check | dict[str, Schema] | _Array | _Nullable"


@dataclass(frozen=True)
class _Array:
    item: Schema


@dataclass(frozen=True)
class _Nullable:
    item: Schema
    required_for_run: bool = True


def _fields(
    document: dict[str, JsonValue], rules: dict[str, Schema], path: str, missing: set[str],
    *, conditional: tuple[str, ...] = (),
) -> None:
    expected = rules.keys() | set(conditional)
    if extra := document.keys() - expected:
        raise ManifestError(_key(path, min(extra)), "unknown field")
    if absent := expected - document.keys():
        raise ManifestError(_key(path, min(absent)), "required field is missing")
    for name, rule in rules.items():
        _validate(document[name], rule, _key(path, name), missing)


def _validate(value: JsonValue, rule: Schema, path: str, missing: set[str]) -> None:
    if isinstance(rule, _Nullable):
        if value is None:
            if rule.required_for_run:
                missing.add(path)
        else:
            _validate(value, rule.item, path, missing)
    elif isinstance(rule, _Array):
        for index, item in enumerate(_as_list(value, path)):
            _validate(item, rule.item, f"{path}[{index}]", missing)
    elif isinstance(rule, dict):
        _fields(_as_object(value, path), rule, path, missing)
    else:
        rule(value, path)


def _matches(pattern: str, description: str) -> Check:
    compiled = re.compile(pattern)

    def check(value: JsonValue, path: str) -> None:
        if not isinstance(value, str) or not compiled.fullmatch(value):
            raise ManifestError(path, f"expected {description}")

    return check


def _choice(*choices: str) -> Check:
    def check(value: JsonValue, path: str) -> None:
        if value not in choices:
            raise ManifestError(path, f"expected one of {', '.join(choices)}")

    return check


def _integer(minimum: int | None = None) -> Check:
    def check(value: JsonValue, path: str) -> None:
        if type(value) is not int or (minimum is not None and value < minimum):
            qualifier = "" if minimum is None else f" of at least {minimum}"
            raise ManifestError(path, f"expected an integer{qualifier}")

    return check


def _version(value: JsonValue, path: str) -> None:
    if type(value) is not int or value != 1:
        raise ManifestError(path, "expected schema version 1")


def _boolean(value: JsonValue, path: str) -> None:
    if type(value) is not bool:
        raise ManifestError(path, "expected a boolean")


def _text(value: JsonValue, path: str) -> None:
    if not isinstance(value, str):
        raise ManifestError(path, "expected text")


def _nonempty(value: JsonValue, path: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ManifestError(path, "expected nonempty text")


def _date(value: JsonValue, path: str) -> None:
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ManifestError(path, "expected YYYY-MM-DD")
    try:
        date.fromisoformat(value)
    except ValueError as error:
        raise ManifestError(path, "expected a valid calendar date") from error


def _timestamp(value: JsonValue, path: str) -> None:
    pattern = r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{3}Z"
    if not isinstance(value, str) or not re.fullmatch(pattern, value):
        raise ManifestError(path, "expected a UTC timestamp with milliseconds")
    try:
        datetime.fromisoformat(value)
    except ValueError as error:
        raise ManifestError(path, "expected a valid timestamp") from error


def _path_text(value: JsonValue, path: str) -> None:
    _nonempty(value, path)
    if "\x00" in cast(str, value):
        raise ManifestError(path, "expected a path without a null byte")


def _relative_path(value: JsonValue, path: str) -> None:
    _path_text(value, path)
    if Path(cast(str, value)).is_absolute():
        raise ManifestError(path, "expected a path relative to the manifest")


def _case_name(value: JsonValue, path: str) -> None:
    _path_text(value, path)
    name = cast(str, value)
    if name in {".", ".."} or "/" in name or "\\" in name:
        raise ManifestError(path, "expected a case directory name")


def _command_argument(value: JsonValue, path: str) -> None:
    _nonempty(value, path)
    if "\x00" in cast(str, value):
        raise ManifestError(path, "expected a command argument without a null byte")


def _network_target(value: JsonValue, path: str) -> None:
    if not isinstance(value, str) or not (match := re.fullmatch(r"(\[[^\s\[\]]+\]|[^:\s]+):([0-9]{1,5})", value)):
        raise ManifestError(path, "expected a host:port probe target")
    if not 1 <= int(match[2]) <= 65535:
        raise ManifestError(path, "probe port must be between 1 and 65535")


def _decimal(*, fraction: bool = False, allow_zero: bool = True) -> Check:
    grammar = _matches(DECIMAL_PATTERN, "a nonnegative decimal string")

    def check(value: JsonValue, path: str) -> None:
        grammar(value, path)
        if fraction:
            number = Decimal(cast(str, value))
            if number >= 1 or (not allow_zero and number == 0):
                interval = "[0, 1)" if allow_zero else "(0, 1)"
                raise ManifestError(path, f"expected a decimal in {interval}")

    return check


def _switch_environment(value: JsonValue, path: str) -> None:
    for name, content in _as_object(value, path).items():
        location = _key(path, name)
        if not re.fullmatch(r"ORCHESTRAIL_[A-Z0-9_]{1,56}", name):
            raise ManifestError(location, "expected an ORCHESTRAIL_ environment variable name")
        if name in {"ORCHESTRAIL_HOME", "ORCHESTRAIL_LOG_ROOT"}:
            raise ManifestError(location, "this environment variable is reserved by the runner")
        _text(content, location)
        if "\x00" in cast(str, content):
            raise ManifestError(location, "expected an environment value without a null byte")


def _switch_prompt_args(value: JsonValue, path: str) -> None:
    arguments = _as_list(value, path)
    for index, argument in enumerate(arguments):
        _text(argument, f"{path}[{index}]")
    # The case prompt is validated separately. Parse the suffix as appended at launch.
    suffix = " ".join(cast(list[str], arguments))
    if "\x00" in suffix:
        raise ManifestError(path, "expected prompt arguments without a null byte")
    try:
        words = shlex.split(suffix)
    except ValueError as error:
        raise ManifestError(path, "malformed workflow prompt arguments") from error
    for word in words:
        option = word.partition("=")[0]
        if option in {"--allow-pr", "--repo", "--parallel"}:
            raise ManifestError(path, f"{option} is forbidden in variant switches")


_LEVEL = _choice("low", "medium", "high")
_SPLIT = _choice("tuning", "holdout")
_VARIANT_ID = _matches(VARIANT_ID_PATTERN, "a variant identifier")
_DIGEST = _matches(DIGEST_PATTERN, "a 64-digit lowercase hexadecimal digest")
_POSITIVE = _integer(1)
_TASK_FIELDS: dict[str, Schema] = {
    "task_id": _Nullable(_matches(r"[a-z0-9][a-z0-9-]{0,31}", "a task identifier")),
    "case": _Nullable(_case_name),
    "workflow": _Nullable(_nonempty),
    "split": _Nullable(_SPLIT),
    "risk": _Nullable(_LEVEL),
    "complexity": _Nullable(_LEVEL),
    "context_size": _Nullable(_LEVEL),
    "observability": _Nullable(_text),
    "provenance": _Nullable(_choice("synthetic", "owner-selected")),
    "cases_root": _Nullable(_path_text, False),
    "anonymization_record": _Nullable(_text, False),
    "case_digest": _Nullable(_DIGEST),
}
_ROLE_FIELDS: dict[str, Schema] = {
    "model": _Nullable(_text, False),
    "effort": _Nullable(_choice(*EFFORT_VALUES, "session-default"), False),
}
_VARIANT_FIELDS: dict[str, Schema] = {
    "variant_id": _Nullable(_VARIANT_ID),
    "strategy": _Nullable(_choice(*STRATEGY_FIELDS)),
    "availability": _Nullable(_choice("executable", "recorded", "manual", "unavailable")),
    "adapter": _Nullable(_choice("claude"), False),
    "roles": {role: _ROLE_FIELDS for role in ROLE_NAMES},
    "permission_mode": _Nullable(_nonempty),
    "allowed_tools": _Nullable(_Array(_nonempty)),
    "disallowed_tools": _Nullable(_Array(_nonempty)),
    "context_preparation": _Nullable(_text),
    "verification": _Nullable(_text),
    "retries": _Nullable(_text),
    "escalation": _Nullable(_text),
    "selection_rationale": _Nullable(_text),
    "switches": {
        "prompt_args": _switch_prompt_args,
        "env": _switch_environment,
        "overlay": _Nullable(_relative_path, False),
        "overlay_digest": _Nullable(_DIGEST, False),
    },
}
_EXPERIMENT_ID = _Nullable(_matches(r"[a-z0-9][a-z0-9-]{0,63}", "an experiment identifier"))
_APPROVAL_SCOPE: dict[str, Schema] = {
    "max_attempts": _POSITIVE,
    "max_cost_usd": _Nullable(_decimal(), False),
}
_APPROVAL_FIELDS: dict[str, Schema] = {
    "schema_version": _version,
    "approval_id": _matches(
        r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-4[0-9a-fA-F]{3}-[89abAB][0-9a-fA-F]{3}-[0-9a-fA-F]{12}",
        "a UUID4",
    ),
    "experiment_id": _nonempty,
    "config_sha256": _DIGEST,
    "approved_by": _nonempty,
    "approved_at": _timestamp,
    "scope": _APPROVAL_SCOPE,
    "confirmation": _matches(r"[0-9a-f]{12}", "a 12-digit lowercase hexadecimal confirmation"),
}
_MANIFEST_FIELDS: dict[str, Schema] = {
    "schema_version": _version,
    "experiment_id": _EXPERIMENT_ID,
    "experiment_family": _EXPERIMENT_ID,
    "created": _Nullable(_date),
    "owner": _Nullable(_nonempty),
    "purpose": _Nullable(_choice("regression", "comparison")),
    "approval": _Nullable(_relative_path, False),
    "execution_enabled": _boolean,
    "sources": {
        "source_revision": _Nullable(_matches(REVISION_PATTERN, "a 40-digit lowercase hexadecimal revision")),
        "instructions_digest": _Nullable(_DIGEST),
    },
    "tasks": _Array(_TASK_FIELDS),
    "exclusion_rules": _Array({"rule_id": _Nullable(_nonempty), "description": _Nullable(_text)}),
    "baseline_variant": _Nullable(_VARIANT_ID, False),
    "order": {
        "repetitions": _Nullable(_POSITIVE),
        "method": _Nullable(_choice("fixed", "seeded-hash")),
        "seed": _Nullable(_integer(), False),
    },
    "cache": {
        "condition": _Nullable(_choice("cold", "warm", "unspecified")),
        "reuse_policy": _Nullable(_text),
    },
    "limits": {
        **dict.fromkeys(
            ("max_attempts", "max_attempts_per_unit", "max_wall_seconds_per_attempt",
             "max_total_wall_seconds", "termination_grace_seconds"), _Nullable(_POSITIVE),
        ),
        "max_cost_usd": _Nullable(_decimal()),
        "max_cost_usd_per_attempt": _Nullable(_decimal()),
        "unknown_cost_policy": _Nullable(_choice("refuse", "count-at-cap")),
        "accept_unverified_cost_cap": _Nullable(_boolean),
    },
    "quality": _Nullable({
        "primary_metric": _Nullable(_choice("independent_acceptance_rate")),
        "delta": _Nullable(_decimal(fraction=True)),
        "followup_window_days": _Nullable(_integer(0)),
    }, False),
    "analysis": _Nullable({
        "method": _Nullable(_choice("paired-cluster-bootstrap")),
        "confidence": _Nullable(_decimal(fraction=True, allow_zero=False)),
        "resamples": _Nullable(_POSITIVE),
        "seed": _Nullable(_integer()),
        "multiplicity": _Nullable(_choice("bonferroni", "holdout")),
        "decision_split": _Nullable(_SPLIT),
        "selected_candidate": _Nullable(_VARIANT_ID, False),
        "denominator": _Nullable(_choice("planned", "completed-with-censoring")),
        "r_max": _Nullable(_decimal(fraction=True, allow_zero=False)),
    }, False),
    "evaluation": dict.fromkeys(("owner", "dispute_resolver"), _Nullable(_text)),
    "environment": {
        "isolation": {
            "mechanism": _Nullable(_choice("none", "command-prefix")),
            "prefix": _Nullable(_Array(_command_argument), False),
            "network_probe_target": _Nullable(_network_target, False),
        },
        "accepted_weaker_isolation": _Nullable({
            "hidden_material": _Nullable(_boolean), "network": _Nullable(_boolean), "reason": _Nullable(_text),
        }, False),
    },
    "data": {
        "artifact_root": _Nullable(_path_text, False),
        "retention_days": _Nullable(_POSITIVE),
        "export_policy": _Nullable(_text),
    },
    "stop": {"resume_allowed": _Nullable(_boolean)},
    "decision": {"rollback": _Nullable(_text)},
}


def _strategy_details(variant: dict[str, JsonValue], path: str, missing: set[str]) -> None:
    strategy = cast(str | None, variant["strategy"])
    details = variant["strategy_details"]
    if details is None:
        missing.add(path)
        return
    document = _as_object(details, path)
    keys = STRATEGY_FIELDS[strategy] if strategy is not None else tuple(document)
    if strategy is None:
        known = {key for fields in STRATEGY_FIELDS.values() for key in fields}
        if extra := document.keys() - known:
            raise ManifestError(_key(path, min(extra)), "unknown strategy field")
    _fields(document, dict.fromkeys(keys, _Nullable(_nonempty)), path, missing)


def _variant_roles(variant: dict[str, JsonValue], path: str, missing: set[str]) -> None:
    availability = variant["availability"]
    if availability in ("manual", "unavailable"):
        return
    executable = availability == "executable"
    if executable and variant["adapter"] is None:
        raise ManifestError(f"{path}.adapter", "an executable variant requires an adapter")

    roles = cast(dict[str, dict[str, JsonValue]], variant["roles"])
    for role in ROLE_NAMES:
        for field, value in roles[role].items():
            location = f"{path}.roles.{role}.{field}"
            if executable and (value is None or value != roles["orchestrator"][field]):
                raise ManifestError(location, f"executable roles require the same non-null {field}")
            if value is None:
                missing.add(location)


def _variant(value: JsonValue, path: str, missing: set[str]) -> None:
    variant = _as_object(value, path)
    try:
        _fields(variant, _VARIANT_FIELDS, path, missing, conditional=("strategy_details",))
        _strategy_details(variant, f"{path}.strategy_details", missing)
        _variant_roles(variant, path, missing)
        if variant["availability"] == "executable":
            if unset := {location for location in missing if location.startswith(f"{path}.")}:
                raise ManifestError(min(unset), "an executable variant requires a value")
    except ManifestError as error:
        label = variant.get("variant_id")
        if isinstance(label, str):
            raise ManifestError(error.path, f"variant {label!r}: {error.message}", reason=error.reason) from error
        raise
    switches = cast(dict[str, JsonValue], variant["switches"])
    if (switches["overlay"] is None) != (switches["overlay_digest"] is None):
        field = "overlay" if switches["overlay"] is None else "overlay_digest"
        missing.add(f"{path}.switches.{field}")


def _identifiers(values: list[dict[str, JsonValue]], collection: str, field: str) -> set[str]:
    seen: set[str] = set()
    for index, row in enumerate(values):
        value = cast(str | None, row[field])
        if value is not None:
            if value in seen:
                raise ManifestError(f"$.{collection}[{index}].{field}", f"duplicate identifier {value!r}")
            seen.add(value)
    return seen


def _check_purpose(document: dict[str, JsonValue], variants: list[dict[str, JsonValue]]) -> None:
    ids = _identifiers(variants, "variants", "variant_id")
    purpose = document["purpose"]
    if purpose == "regression":
        if len(variants) != 1:
            raise ManifestError("$.variants", "a regression requires exactly one variant")
        for field in ("baseline_variant", "analysis", "quality"):
            if document[field] is not None:
                raise ManifestError(f"$.{field}", "a regression requires null")
    elif purpose == "comparison":
        if len(variants) < 2:
            raise ManifestError("$.variants", "a comparison requires at least two variants")
        if document["baseline_variant"] not in ids:
            raise ManifestError("$.baseline_variant", "a comparison requires a declared baseline variant")
        for field in ("analysis", "quality"):
            if document[field] is None:
                raise ManifestError(f"$.{field}", "a comparison requires an object")

    analysis = cast(dict[str, JsonValue] | None, document["analysis"])
    if analysis is None:
        return
    candidate = analysis["selected_candidate"]
    if candidate is not None and (candidate not in ids or candidate == document["baseline_variant"]):
        raise ManifestError("$.analysis.selected_candidate", "expected a declared candidate variant")
    if analysis["multiplicity"] == "holdout":
        if analysis["decision_split"] != "holdout":
            raise ManifestError("$.analysis.decision_split", "holdout multiplicity requires a holdout decision split")
        if candidate is None:
            raise ManifestError("$.analysis.selected_candidate", "holdout multiplicity requires a selected candidate")


def _adapter_argv(value: JsonValue, path: str) -> None:
    for index, argument in enumerate(_as_list(value, path)):
        location = f"{path}[{index}]"
        _nonempty(argument, location)
        token = cast(str, argument)
        if ("{" in token or "}" in token) and token not in ADAPTER_PLACEHOLDERS:
            raise ManifestError(location, "unknown adapter placeholder")


_ADAPTER_FIELDS: dict[str, Schema] = {
    "schema_version": _version,
    "adapter": _choice("claude"),
    "executable": _path_text,
    "verified_cli_version": _nonempty,
    "version_argv": _Array(_nonempty),
    "argv": _adapter_argv,
    "alias_names": _Array(_nonempty),
    "effort_values": _Array(_choice(*EFFORT_VALUES)),
    "per_attempt_cost_cap": _choice("verified", "unverified", "absent"),
    "instruction_paths": _Array(_path_text),
    "env_passthrough": _Array(_matches(JSON_SHORTHAND.pattern, "an environment variable name")),
    "result": {
        "format": _choice("json"),
        **dict.fromkeys(("cost_usd", "model", "calls"), _Nullable(_nonempty, False)),
    },
}


def load_adapter(path: Path) -> dict[str, JsonValue]:
    """Read an adapter declaration without looking up or invoking the executable."""
    document = _read_object(path)
    _fields(document, _ADAPTER_FIELDS, "$", set())
    return document


@dataclass(frozen=True)
class ManifestValidation:
    document: dict[str, JsonValue]
    missing: tuple[str, ...]
    case_roots: dict[str, Path]
    adapters: dict[str, dict[str, JsonValue]]
    original_bytes: bytes
    overlay_protected_roots: tuple[Path, ...]

    @property
    def runnable(self) -> bool:
        return self.document["execution_enabled"] is True and not self.missing


@dataclass(frozen=True)
class RunAuthorization:
    manifest: ManifestValidation
    approval_bytes: bytes


def _cases_root(task: dict[str, JsonValue], parent: Path, source: Path, path: str) -> Path:
    root = cast(str | None, task["cases_root"])
    location = f"{path}.cases_root"
    if root is None:
        if task["provenance"] == "owner-selected":
            raise ManifestError(location, "an owner-selected task requires a case root outside the source checkout")
        return source / CASE_CATALOG_PATH
    try:
        result = (parent / root).resolve()
    except (OSError, RuntimeError) as error:
        raise ManifestError(location, f"cannot resolve the case root: {error}") from error
    if task["provenance"] == "owner-selected" and result.is_relative_to(source):
        raise ManifestError(location, "an owner-selected task requires a case root outside the source checkout")
    return result


def _case_reference(
    task: dict[str, JsonValue], root: Path, path: str, missing: set[str],
) -> Path | None:
    if task["provenance"] == "owner-selected":
        _nonempty(task["anonymization_record"], f"{path}.anonymization_record")
    name = cast(str | None, task["case"])
    if name is None:
        return None
    case_path = root / name
    try:
        if not stat.S_ISREG((case_path / "case.json").stat().st_mode):
            raise ValueError("case.json must be a regular file")
        case = load_case(case_path)
    except FileNotFoundError:
        missing.add(f"{path}.case")
        return None
    except CaseInputError as error:
        location = f"{path}.workflow" if error.reason == "parallel-unsupported" else f"{path}.case"
        message = str(error).removeprefix(f"{error.reason}: ")
        raise ManifestError(location, message, reason=error.reason) from error
    except (OSError, ValueError, RecursionError) as error:
        raise ManifestError(f"{path}.case", f"invalid case {name!r}: {error}") from error
    if task["split"] == "holdout" and case["published"]:
        raise ManifestError(f"{path}.split", f"published case {name!r} must stay in tuning", reason="published-case-holdout")
    workflows = cast(dict[str, JsonValue], case["workflows"])
    if task["workflow"] not in workflows:
        missing.add(f"{path}.workflow")
    return case_path


def configured_artifact_root(document: dict[str, JsonValue], parent: Path, source: Path) -> Path:
    configured = cast(str | None, cast(dict[str, JsonValue], document["data"])["artifact_root"])
    return source / DEFAULT_ARTIFACT_PATH if configured is None else parent / configured


def _inode_identity(metadata: os.stat_result) -> tuple[int, int]:
    return metadata.st_dev, metadata.st_ino


@dataclass(frozen=True)
class OverlaySource:
    path: Path
    metadata: os.stat_result

    def matches(self, opened: os.stat_result) -> bool:
        return (
            _inode_identity(opened) == _inode_identity(self.metadata)
            and opened.st_nlink == self.metadata.st_nlink
            and opened.st_ctime_ns == self.metadata.st_ctime_ns
        )


def _find_protected_overlay_link(
    path: Path | str, candidates: Mapping[tuple[int, int], Path], *, directory: int | None = None,
) -> tuple[int, int] | None:
    try:
        metadata = os.stat(path, dir_fd=directory, follow_symlinks=False)
    except FileNotFoundError:
        if directory is None:
            return None
        raise
    identity = _inode_identity(metadata)
    if stat.S_ISREG(metadata.st_mode):
        return identity if identity in candidates else None
    if not stat.S_ISDIR(metadata.st_mode):
        if directory is None:
            raise OSError(f"cannot verify protected source type: {path}")
        return None

    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    child = os.open(path, flags, dir_fd=directory)
    try:
        if _inode_identity(os.fstat(child)) != identity:
            raise OSError(f"protected directory changed during verification: {path}")
        with os.scandir(child) as entries:
            for entry in entries:
                match = _find_protected_overlay_link(entry.name, candidates, directory=child)
                if match is not None:
                    return match
    finally:
        os.close(child)
    return None


def _check_overlay_hard_links(
    sources: Iterable[OverlaySource], protected: set[Path], location: str,
) -> None:
    linked = {_inode_identity(source.metadata): source.path for source in sources if source.metadata.st_nlink > 1}
    if not linked:
        return
    for root in sorted(protected):
        if any(parent in protected for parent in root.parents):
            continue
        try:
            match = _find_protected_overlay_link(root, linked)
        except (OSError, RecursionError) as error:
            raise ManifestError(location, f"cannot verify hard links against protected source {root}: {error}",
                                reason=OVERLAY_PROTECTED_SOURCE) from error
        if match is not None:
            raise ManifestError(location, f"overlay file is hard-linked to evaluator-only material: {linked[match]}",
                                reason=OVERLAY_PROTECTED_SOURCE)


def switch_overlay_files(
    path: Path, cases: Iterable[Path], location: str, protected_roots: Iterable[Path],
) -> dict[str, OverlaySource]:
    """Resolve overlay files before rejecting overlap with protected sources or the seed."""
    protected = {root.resolve() for root in protected_roots}

    def check_source(candidate: Path) -> None:
        resolved = candidate.resolve()
        if any(resolved.is_relative_to(root) or root.is_relative_to(resolved) for root in protected):
            raise ManifestError(location, f"overlay source overlaps evaluator-only material: {candidate}",
                                reason=OVERLAY_PROTECTED_SOURCE)

    root = path.resolve()
    check_source(root)
    files = _project_files(root, check_source=check_source)
    for case in sorted(set(cases)):
        seed = _project_files((case / "project").resolve(strict=True))
        seed_directories = {parent.as_posix() for name in seed for parent in PurePosixPath(name).parents}
        for name in sorted(files):
            if name in seed or name in seed_directories or any(
                parent.as_posix() in seed for parent in PurePosixPath(name).parents
            ):
                raise ManifestError(location, f"{name!r} conflicts with the seed of case {case.name!r}",
                                    reason="overlay-conflict")
    sources = {name: OverlaySource(source, source.lstat()) for name, source in files.items()}
    _check_overlay_hard_links(sources.values(), protected, location)
    return sources


def _check_variant_switches(
    variants: list[dict[str, JsonValue]], parent: Path, cases: Iterable[Path],
    adapters: dict[str, dict[str, JsonValue]], protected_roots: tuple[Path, ...],
) -> None:
    for index, variant in enumerate(variants):
        location = f"$.variants[{index}].switches"
        switches = cast(dict[str, JsonValue], variant["switches"])
        adapter = cast(str | None, variant["adapter"])
        if adapter is not None and adapter in adapters:
            env = cast(dict[str, str], switches["env"])
            passthrough = cast(list[str], adapters[adapter]["env_passthrough"])
            if collisions := sorted(env.keys() & set(passthrough)):
                raise ManifestError(_key(f"{location}.env", collisions[0]),
                                    "this environment variable is reserved by the adapter allowlist")
        overlay = cast(str | None, switches["overlay"])
        if overlay is not None and switches["overlay_digest"] is not None:
            try:
                switch_overlay_files(parent / overlay, cases, f"{location}.overlay", protected_roots)
            except ManifestError:
                raise
            except (OSError, ValueError, RuntimeError):
                # Overlay availability and contents are verified during preflight.
                continue


def validate_manifest(path: Path, *, source: Path = SOURCE) -> ManifestValidation:
    """Validate a manifest and report unset values or unavailable document references."""
    try:
        document, contents = _read_object_bytes(path)
    except FileNotFoundError as error:
        raise ManifestError("$", f"manifest does not exist: {path}") from error

    missing: set[str] = set()
    _fields(document, _MANIFEST_FIELDS, "$", missing, conditional=("variants",))
    variants = _as_list(document["variants"], "$.variants")
    for index, variant in enumerate(variants):
        _variant(variant, f"$.variants[{index}]", missing)
    variant_records = cast(list[dict[str, JsonValue]], variants)
    _check_purpose(document, variant_records)
    order = cast(dict[str, JsonValue], document["order"])
    if order["method"] == "seeded-hash" and order["seed"] is None:
        raise ManifestError("$.order.seed", "seeded-hash order requires a seed")
    environment = cast(dict[str, JsonValue], document["environment"])
    isolation = cast(dict[str, JsonValue], environment["isolation"])
    if isolation["mechanism"] == "command-prefix" and not isolation["prefix"]:
        missing.add("$.environment.isolation.prefix")

    source = source.resolve()
    parent = path.absolute().parent
    tasks = cast(list[dict[str, JsonValue]], document["tasks"])
    _identifiers(tasks, "tasks", "task_id")
    case_roots: dict[str, Path] = {}
    protected = {
        source / CASE_CATALOG_PATH, source / "tests" / "expected", source / DEFAULT_ARTIFACT_PATH,
        configured_artifact_root(document, parent, source),
    }
    for index, task in enumerate(tasks):
        location = f"$.tasks[{index}]"
        cases = _cases_root(task, parent, source, location)
        protected.add(cases)
        root = _case_reference(task, cases, location, missing)
        task_id = cast(str | None, task["task_id"])
        if root is not None:
            protected.add(root)
            if task_id is not None:
                case_roots[task_id] = root

    adapters: dict[str, dict[str, JsonValue]] = {}
    for index, variant in enumerate(variant_records):
        name = cast(str | None, variant["adapter"])
        if name is None or name in adapters:
            continue
        location = f"$.variants[{index}].adapter"
        declaration = source / ADAPTER_CATALOG_PATH / f"{name}.json"
        try:
            adapters[name] = load_adapter(declaration)
        except FileNotFoundError:
            missing.add(location)
        except ManifestError as error:
            raise ManifestError(location, f"{name} declaration at {error.path}: {error.message}") from error
    protected_roots = tuple(sorted(protected))
    _check_variant_switches(variant_records, parent, case_roots.values(), adapters, protected_roots)
    return ManifestValidation(document, tuple(sorted(missing)), case_roots, adapters, contents, protected_roots)


def load_manifest(path: Path, *, source: Path = SOURCE) -> dict[str, JsonValue]:
    """Read the validated manifest with its declared values preserved."""
    return validate_manifest(path, source=source).document


def configuration_hash(document: dict[str, JsonValue]) -> str:
    """Hash the canonical manifest with its approval reference omitted."""
    configuration = {name: value for name, value in document.items() if name != "approval"}
    return hashlib.sha256(canonical_json(configuration)).hexdigest()


def _recorded_without_execution(document: dict[str, JsonValue]) -> bool:
    variants = cast(list[dict[str, JsonValue]], document["variants"])
    availability = {variant["availability"] for variant in variants}
    return "recorded" in availability and "executable" not in availability


def _approval_scope(document: dict[str, JsonValue]) -> dict[str, JsonValue]:
    limits = cast(dict[str, JsonValue], document["limits"])
    return {name: limits[name] for name in _APPROVAL_SCOPE}


def _owner_policy_output(output: Path, destination: Path) -> str | None:
    if not (os.environ.get("XDG_CONFIG_HOME") or os.environ.get("HOME")):
        return None
    for entry in OWNER_POLICY_ENTRIES:
        policy = _resolved_instruction(entry, os.environ)
        if output == Path(os.path.abspath(policy)):
            return entry
        try:
            if destination == policy.resolve():
                return entry
        except (OSError, RuntimeError):
            continue
    return None


def _approval_destination(manifest: Path, output: Path, source: Path) -> Path:
    expected = source / "tests" / "expected"
    lexical_output = Path(os.path.abspath(output))
    try:
        destination = output.resolve()
        protected = expected.resolve()
        input_path = manifest.resolve()
    except RuntimeError as error:
        raise ManifestError("--out", f"cannot resolve approval output: {error}", reason="approval-output-invalid") from error
    if destination.is_relative_to(protected) or lexical_output.is_relative_to(expected):
        raise ManifestError("--out", "put the approval outside the expected-result store", reason="approval-output-invalid")
    if destination == input_path:
        raise ManifestError("--out", "the approval cannot replace the manifest", reason="approval-output-invalid")
    if policy := _owner_policy_output(lexical_output, destination):
        raise ManifestError("--out", f"the approval cannot replace owner policy {policy}", reason="approval-output-invalid")
    try:
        mode = destination.stat().st_mode
    except FileNotFoundError:
        return destination
    if not stat.S_ISREG(mode) or destination.samefile(input_path):
        raise ManifestError(
            "--out", "the approval output must be a regular file distinct from the manifest",
            reason="approval-output-invalid",
        )
    return destination


def _publish_approval(destination: Path, record: dict[str, JsonValue]) -> None:
    staged: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(dir=destination.parent, prefix=".approval-", delete=False) as stream:
            staged = Path(stream.name)
            stream.write(canonical_json(record))
            stream.flush()
            os.fsync(stream.fileno())
        staged.replace(destination)
    finally:
        if staged is not None:
            staged.unlink(missing_ok=True)


def _approval_installed(destination: Path, record: dict[str, JsonValue]) -> bool:
    contents = canonical_json(record)
    try:
        with _open_file(destination) as stream:
            return stream.read(len(contents) + 1) == contents
    except (OSError, ValueError):
        return False


def _confirmed_approval(
    document: dict[str, JsonValue], approved_by: str, confirm: Callable[[str], None],
) -> dict[str, JsonValue]:
    _nonempty(approved_by, "--approved-by")
    _decode_value(approved_by, "--approved-by")
    scope = _approval_scope(document)
    try:
        _nonempty(document["experiment_id"], "$.experiment_id")
        _fields(scope, _APPROVAL_SCOPE, "$.scope", set())
        if not _recorded_without_execution(document):
            _decimal()(scope["max_cost_usd"], "$.scope.max_cost_usd")
    except ManifestError as error:
        raise AuthorizationError("approval-refused", f"approval requires a complete experiment ID and scope: {error}") from error
    digest = configuration_hash(document)
    confirm(digest)
    return {
        "schema_version": 1,
        "approval_id": str(uuid4()),
        "experiment_id": document["experiment_id"],
        "config_sha256": digest,
        "approved_by": approved_by,
        "approved_at": datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
        "scope": scope,
        "confirmation": digest[:12],
    }


def approve_manifest(
    path: Path, output: Path, approved_by: str, confirm: Callable[[str], None], *, source: Path = SOURCE,
) -> dict[str, JsonValue]:
    """Record the manifest configuration after the caller confirms its hash."""
    destination: Path | None = None
    record: dict[str, JsonValue] | None = None
    try:
        record = _confirmed_approval(load_manifest(path, source=source), approved_by, confirm)
        destination = _approval_destination(path, output, source)
        _publish_approval(destination, record)
        return record
    except KeyboardInterrupt as error:
        # An interrupt may arrive after the atomic replacement has installed the complete record.
        if destination is not None and record is not None and _approval_installed(destination, record):
            return record
        raise AuthorizationError("approval-refused", "approval was interrupted") from error


def _validate_approval(manifest: Path, document: dict[str, JsonValue]) -> bytes:
    reference = cast(str | None, document["approval"])
    if reference is None:
        raise AuthorizationError("approval-missing", "the manifest does not reference an approval record")
    path = manifest.absolute().parent / reference
    try:
        record, contents = _read_object_bytes(path)
        _fields(record, _APPROVAL_FIELDS, "$", set())
    except FileNotFoundError as error:
        raise AuthorizationError("approval-missing", f"approval record does not exist: {path}") from error
    except ManifestError as error:
        raise AuthorizationError("approval-invalid", f"invalid approval record {path}: {error}") from error

    digest = configuration_hash(document)
    if record["config_sha256"] != digest:
        raise AuthorizationError("approval-mismatch", "the approval covers a different configuration hash")
    if (
        record["confirmation"] != digest[:12] or record["experiment_id"] != document["experiment_id"]
        or record["scope"] != _approval_scope(document)
    ):
        raise AuthorizationError("approval-invalid", "the approval confirmation, experiment ID, or scope does not match")
    return contents


def authorize_run(path: Path | None, *, source: Path = SOURCE, recorded_import: bool = False) -> RunAuthorization:
    """Validate experiment inputs and require approval before run or import work."""
    if path is None:
        raise AuthorizationError("manifest-required", "run requires --manifest")
    validation = validate_manifest(path, source=source)
    for entry in OWNER_POLICY_ENTRIES:
        _instruction_line(entry, os.environ)
    missing = set(validation.missing)
    if recorded_import and _recorded_without_execution(validation.document):
        missing.difference_update(("$.limits.max_cost_usd", "$.limits.max_cost_usd_per_attempt"))
    elif validation.document["execution_enabled"] is False:
        raise AuthorizationError("execution-disabled", "execution is disabled in this manifest")
    if missing:
        raise AuthorizationError("manifest-not-runnable", f"manifest is missing: {', '.join(sorted(missing))}")
    return RunAuthorization(validation, _validate_approval(path, validation.document))


def _instruction_file_digest(path: Path) -> str:
    with _open_file(path) as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _visible_files(directory: Path, root: Path) -> Iterator[tuple[bytes, Path]]:
    for entry in directory.iterdir():
        if entry.name.startswith("."):
            continue
        mode = entry.lstat().st_mode
        if stat.S_ISDIR(mode):
            if entry.name not in IGNORED_DIRECTORIES:
                yield from _visible_files(entry, root)
            continue
        if stat.S_ISLNK(mode):
            target = entry.resolve(strict=True)
            if not target.is_relative_to(root) or not target.is_file():
                raise ValueError("instruction tree links must resolve to files inside the tree")
        elif stat.S_ISREG(mode):
            target = entry
        else:
            raise ValueError("instruction tree entries must be files or directories")
        yield os.fsencode(entry.relative_to(root).as_posix()), target


def _instruction_tree_digest(path: Path) -> str:
    root = path.resolve(strict=True)
    digest = hashlib.sha256()
    for relative, file in sorted(_visible_files(root, root)):
        digest.update(_instruction_file_digest(file).encode("ascii") + b"  " + relative + b"\n")
    return digest.hexdigest()


def _resolved_instruction(entry: str, environment: Mapping[str, str]) -> Path:
    home = environment.get("HOME")
    if entry.startswith(XDG_PREFIX):
        xdg = environment.get("XDG_CONFIG_HOME")
        if xdg:
            return Path(xdg) / entry.removeprefix(XDG_PREFIX)
        if home:
            return Path(home) / ".config" / entry.removeprefix(XDG_PREFIX)
    elif entry == "~" or entry.startswith("~/"):
        if home:
            return Path(home) / entry[2:]
    else:
        return Path(entry)
    raise ValueError("HOME is required to resolve the instruction entry")


def _instruction_line(entry: str, environment: Mapping[str, str]) -> bytes:
    is_policy = entry.startswith(XDG_PREFIX)
    try:
        path = _resolved_instruction(entry, environment)
        try:
            path.lstat()
        except FileNotFoundError:
            return f"absent  {entry}\n".encode("utf-8")
        mode = path.stat().st_mode
        if is_policy:
            if not stat.S_ISREG(mode):
                raise ValueError("owner policy must be a file")
            with _open_file(path) as stream:
                content = stream.read()
            loads_json(content.decode("utf-8"))
            checksum = hashlib.sha256(content).hexdigest()
        elif stat.S_ISDIR(mode):
            return f"{_instruction_tree_digest(path)}  {entry}/\n".encode("utf-8")
        elif stat.S_ISREG(mode):
            checksum = _instruction_file_digest(path)
        else:
            raise ValueError("expected a file or directory")
    except (OSError, ValueError, RuntimeError) as error:
        if is_policy:
            raise ManifestError(entry, "expected one readable strict JSON file", reason="policy-file-invalid") from error
        raise ManifestError(entry, str(error), reason="instruction-path-invalid") from error
    return f"{checksum}  {entry}\n".encode("utf-8")


def instructions_digest(declaration: dict[str, JsonValue], environment: Mapping[str, str] | None = None) -> str:
    """Hash the literal instruction entries resolved in the runner's environment."""
    actual_environment = os.environ if environment is None else environment
    digest = hashlib.sha256()
    for entry in cast(list[str], declaration["instruction_paths"]):
        digest.update(_instruction_line(entry, actual_environment))
    return digest.hexdigest()


def claude_declaration(validation: ManifestValidation, source: Path) -> dict[str, JsonValue]:
    """Return the declaration used for the experiment's instruction digest."""
    if declaration := validation.adapters.get("claude"):
        return declaration
    try:
        return load_adapter(source / ADAPTER_CATALOG_PATH / "claude.json")
    except FileNotFoundError as error:
        raise ManifestError("$.variants", "Claude adapter declaration is unavailable", reason="adapter-missing") from error


def source_revision(source: Path) -> str:
    """Read the checkout's Git revision."""
    try:
        head = run_command(["git", "rev-parse", "--verify", "HEAD"], cwd=source)
    except FileNotFoundError as error:
        raise EnvironmentUnavailable("Git is required to read the current source revision") from error
    except OSError as error:
        raise ManifestError("$.sources.source_revision", f"cannot read the source revision: {error}") from error
    revision = head.stdout.strip()
    if head.returncode or not re.fullmatch(REVISION_PATTERN, revision):
        raise ManifestError("$.sources.source_revision", "source HEAD is not a 40-digit Git revision")
    return revision


def current_case_digests(validation: ManifestValidation) -> dict[str, JsonValue]:
    """Hash each case at its validated catalog location."""
    digests: dict[str, JsonValue] = {}
    tasks = cast(list[dict[str, JsonValue]], validation.document["tasks"])
    for index, task in enumerate(tasks):
        task_id = cast(str | None, task["task_id"])
        if task_id is not None and (root := validation.case_roots.get(task_id)) is not None:
            try:
                digests[task_id] = case_digest(root)
            except (OSError, ValueError, RuntimeError) as error:
                raise ManifestError(f"$.tasks[{index}].case_digest", f"cannot hash the case: {error}") from error
    return digests


def current_sources(
    validation: ManifestValidation, *, source: Path = SOURCE, environment: Mapping[str, str] | None = None,
) -> dict[str, JsonValue]:
    """Compute current input identities without comparing the manifest's pinned values."""
    digest = instructions_digest(claude_declaration(validation, source), environment)
    return {
        "source_revision": source_revision(source),
        "instructions_digest": digest,
        "case_digests": current_case_digests(validation),
    }
