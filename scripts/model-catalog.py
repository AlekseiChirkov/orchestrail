#!/usr/bin/env python3
"""Validate and inspect an optional local Markdown catalog. Ordinary inspection is offline.

CLI: model-catalog.py [--catalog PATH] [--today YYYY-MM-DD]
                     [--initialize] [--refresh CANDIDATE | --select REQUEST.json
                      | --auto-select REQUEST.json [--fallback-config FILE]]
                     [--read-plan PLAN --provider anthropic|openai]
                     [--update-plan PLAN --updates UPDATES.json]
                     [--resolve-plan PLAN --provider PROVIDER --row ID --resolution REQUEST.json]
JSON reports use exit 0 for a usable catalog/successful refresh and 2 otherwise.
--workflow-lookup initializes missing data and checks freshness using UTC.
Add --allow-network only with current permission to fetch registered public sources.
Plan resolution never executes a model. See model_plan.py for its public JSON schema.

Schema version 1 has refreshed/evidence_date dates and exact model entries. A non-null
capability_evidence is an independently source-supported ordinal quality rating 1..5,
never a probability or a price-derived judgment. Uncalibrated/unknown capability is
null. price_snapshot references a separate owner's price evidence; no ledger is kept.
Version 2 adds a provider_source per row, independent of price and quality.
The human tier table is derived from this single structured payload.
"""
from __future__ import annotations

import argparse
from collections.abc import Iterator
from contextlib import contextmanager
import fcntl
from datetime import date, datetime, timezone
import json
import math
import os
from pathlib import Path
import re
import runpy
import sys
import tempfile
from typing import Any

# Any represents heterogeneous JSON values and report dictionaries at this boundary.
# Runtime schema checks reject unexpected fields and types before catalog use.

TIERS = ("light", "standard", "frontier")
TRAITS = ("creative", "heavy-reasoning", "mechanical")
PROVIDERS = ("anthropic", "openai")
# Each exact document URL selects one parser. Catalog rows cannot supply a parser.
PROVIDER_SOURCES = {
    "anthropic": {"url": "https://platform.claude.com/docs/en/release-notes/overview",
                  "parser": "anthropic-release-notes"},
    "openai": {"url": "https://developers.openai.com/api/docs/changelog",
               "parser": "openai-changelog"},
}
AVAILABILITY = ("available", "unavailable", "unknown")
TABLE_HEADER = "| tier | anthropic model id | openai model id | relative cost |"
PAYLOAD_KEYS = {"schema_version", "refreshed", "evidence_date", "models"}
MODEL_KEYS = {"provider", "id", "tier", "availability", "context_window", "tools",
              "traits", "capability_evidence", "price_snapshot"}


class CatalogError(ValueError):
    """The supplied catalog cannot safely support deterministic selection."""


def _object(value: Any, keys: set[str], label: str) -> dict[str, Any]:
    if not isinstance(value, dict) or set(value) != keys:
        raise CatalogError(f"{label}: expected exactly {', '.join(sorted(keys))}")
    return value


def _enum(value: Any, choices: tuple[str, ...], label: str) -> str:
    if not isinstance(value, str) or value not in choices:
        raise CatalogError(f"{label}: expected {' | '.join(choices)}")
    return value


def _date(value: Any, ceiling: date, label: str) -> date:
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        raise CatalogError(f"{label}: expected an ISO YYYY-MM-DD date")
    try:
        parsed = date.fromisoformat(value)
    except ValueError as error:
        raise CatalogError(f"{label}: invalid calendar date") from error
    if parsed > ceiling:
        raise CatalogError(f"{label}: date exceeds {ceiling.isoformat()}")
    return parsed


def _unique_strings(value: Any, label: str) -> list[str]:
    if not isinstance(value, list) or any(
            not isinstance(item, str) or not re.fullmatch(r"[a-z][a-z0-9-]*", item)
            for item in value):
        raise CatalogError(f"{label}: expected capability names as a string array")
    if len(value) != len(set(value)):
        raise CatalogError(f"{label}: duplicate value")
    return value


def _evidence(value: Any, ceiling: date, kind: str) -> None:
    if value is None:
        return
    metric = "quality" if kind == "capability_evidence" else "relative_cost"
    evidence = _object(value, {"reference", "date", metric}, kind)
    reference = evidence["reference"]
    if not isinstance(reference, str) or not reference.strip() or any(
            ord(character) < 32 for character in reference):
        raise CatalogError(f"{kind}: expected a nonempty source reference")
    _date(evidence["date"], ceiling, f"{kind}.date")
    number = evidence[metric]
    if metric == "quality":
        if type(number) is not int or not 1 <= number <= 5:
            raise CatalogError("capability_evidence.quality: expected an ordinal integer 1..5")
    elif (type(number) not in (int, float) or number <= 0 or number > sys.float_info.max
          or not math.isfinite(number)):
        raise CatalogError("price_snapshot.relative_cost: expected a finite positive number")


def _provider_source(model: dict[str, Any], ceiling: date) -> None:
    source = _object(model["provider_source"], {"url", "source_date", "model_id"},
                     "provider_source")
    if source["url"] != PROVIDER_SOURCES[model["provider"]]["url"]:
        raise CatalogError("provider_source.url: unregistered document for this provider")
    if source["model_id"] != model["id"]:
        raise CatalogError("provider_source.model_id: does not match model.id")
    _date(source["source_date"], ceiling, "provider_source.source_date")


def _validate_models(value: Any, evidence_date: date, version: int) -> list[dict[str, Any]]:
    if not isinstance(value, list) or not value:
        raise CatalogError("models: expected a nonempty array")
    identities: set[tuple[str, str]] = set()
    seen_tiers: set[str] = set()
    keys = MODEL_KEYS if version == 1 else MODEL_KEYS | {"provider_source"}
    for raw in value:
        model = _object(raw, keys, "model")
        provider = _enum(model["provider"], PROVIDERS, "model.provider")
        identity = model["id"]
        if not isinstance(identity, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:/-]*", identity):
            raise CatalogError("model.id: expected an exact identifier without whitespace")
        if (provider, identity) in identities:
            raise CatalogError("models: duplicate provider/model identity")
        identities.add((provider, identity))
        if version == 2:
            _provider_source(model, evidence_date)
        seen_tiers.add(_enum(model["tier"], TIERS, "model.tier"))
        _enum(model["availability"], AVAILABILITY, "model.availability")
        context = model["context_window"]
        if context is not None and (type(context) is not int or context <= 0):
            raise CatalogError("model.context_window: expected a positive integer or null")
        if model["tools"] is not None:
            _unique_strings(model["tools"], "model.tools")
        for trait in _unique_strings(model["traits"], "model.traits"):
            _enum(trait, TRAITS, "model.traits")
        _evidence(model["capability_evidence"], evidence_date, "capability_evidence")
        _evidence(model["price_snapshot"], evidence_date, "price_snapshot")
    if seen_tiers != set(TIERS):
        raise CatalogError("models: light, standard and frontier cost tiers must all be represented")
    return value


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise CatalogError(f"JSON: duplicate key {key}")
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise CatalogError(f"JSON: non-finite number {value}")


def tier_rows(catalog: dict[str, Any]) -> list[list[str]]:
    """Derive display rows from already validated model entries, never quality bands."""
    rows = []
    for tier in TIERS:
        entries = sorted((model for model in catalog["models"] if model["tier"] == tier),
                         key=lambda model: model["id"])
        provider_ids = [", ".join(model["id"] for model in entries if model["provider"] == provider)
                        or "-" for provider in PROVIDERS]
        costs = []
        for model in entries:
            snapshot = model["price_snapshot"]
            relative_cost = format(snapshot["relative_cost"], "g") if snapshot else "unknown"
            costs.append(f"{model['id']}={relative_cost}")
        rows.append([tier, *provider_ids, "; ".join(costs) or "unknown"])
    return rows


def _validate_table(markdown: str, catalog: dict[str, Any]) -> None:
    lines = markdown.splitlines()
    headers = [index for index, line in enumerate(lines) if line.strip() == TABLE_HEADER]
    if len(headers) != 1:
        raise CatalogError("tier table: expected one canonical header")
    start = headers[0] + 1
    if start >= len(lines) or not re.fullmatch(r"\|\s*:?-+:?\s*" * 4 + r"\|", lines[start]):
        raise CatalogError("tier table: missing four-column Markdown separator")
    actual = []
    for line in lines[start + 1:]:
        if not line.strip().startswith("|"):
            break
        if not line.strip().endswith("|"):
            raise CatalogError("tier table: malformed row")
        actual.append([cell.strip() for cell in line.strip()[1:-1].split("|")])
    if actual != tier_rows(catalog):
        raise CatalogError("tier table: rows differ from the canonical structured payload")


def validate_catalog(markdown: str, today: date) -> dict[str, Any]:
    """Return the strict canonical payload or raise CatalogError without any I/O."""
    markdown = markdown.replace("\r\n", "\n").replace("\r", "\n")
    blocks = re.findall(r"^```json model-catalog[ \t]*\n(.*?)^```[ \t]*$", markdown,
                        re.MULTILINE | re.DOTALL)
    if len(blocks) != 1:
        raise CatalogError("catalog: expected exactly one fenced json model-catalog payload")
    try:
        decoded = json.loads(blocks[0], object_pairs_hook=_unique_object,
                             parse_constant=_reject_constant)
    except (ValueError, RecursionError) as error:
        raise CatalogError(f"catalog: invalid JSON payload ({error})") from error
    catalog = _object(decoded, PAYLOAD_KEYS, "catalog")
    version = catalog["schema_version"]
    if type(version) is not int or version not in (1, 2):
        raise CatalogError("schema_version: unsupported version; expected integer 1 or 2")
    refreshed = _date(catalog["refreshed"], today, "refreshed")
    evidence_date = _date(catalog["evidence_date"], refreshed, "evidence_date")
    _validate_models(catalog["models"], evidence_date, version)
    _validate_table(markdown, catalog)
    return catalog


def _usable_report(catalog: dict[str, Any], today: date) -> dict[str, Any]:
    age = (today - date.fromisoformat(catalog["refreshed"])).days
    status = "fresh" if age < 14 else "dated" if age <= 30 else "stale"
    prefix = {"fresh": "Fresh catalog", "dated": "Dated catalog notice",
              "stale": "Stale catalog warning"}[status]
    return {"status": status, "age_days": age, "selection_available": True,
            "session_action": "preserve", "catalog": catalog, "errors": [], "refreshed": False,
            "notice": f"{prefix}: refreshed {catalog['refreshed']}, {age} days old; "
                      f"evidence dated {catalog['evidence_date']}."}


def inspect_catalog(path: Path, today: date) -> dict[str, Any]:
    """Read local configuration only; missing or invalid input preserves the session."""
    try:
        catalog = validate_catalog(Path(path).read_text(encoding="utf-8"), today)
    except (OSError, UnicodeError, CatalogError) as error:
        return {"status": "unavailable", "age_days": None, "selection_available": False,
                "session_action": "preserve", "catalog": None, "errors": [str(error)],
                "refreshed": False,
                "notice": "Catalog selection unavailable; preserve the session default."}
    return _usable_report(catalog, today)


@contextmanager
def catalog_lock(path: Path, *, blocking: bool = True) -> Iterator[int]:
    """Serialize publishers on the stable parent directory across inode changes."""
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX | (0 if blocking else fcntl.LOCK_NB))
        yield descriptor
    finally:
        os.close(descriptor)


def _publish_catalog(path: Path, content: bytes, *, replace: bool, errors: list[str],
                     expected: bytes | None = None) -> None:
    temporary: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(mode="wb", prefix=".model-catalog-", suffix=".tmp",
                                         dir=path.parent, delete=False) as staging:
            temporary = Path(staging.name)
            staging.write(content)
            staging.flush()
            os.fsync(staging.fileno())
        if replace:
            if expected is not None and (path.is_symlink() or not path.is_file() or path.read_bytes() != expected):
                raise CatalogError("Catalog changed during refresh")
            os.replace(temporary, path)
            temporary = None
        else:
            os.link(temporary, path)
    finally:
        if temporary is not None:
            try:
                temporary.unlink(missing_ok=True)
            except OSError as error:
                errors.append(f"Temporary catalog cleanup failed: {error}")


def _absent(path: Path) -> bool:
    try:
        path.lstat()
    except FileNotFoundError:
        return True
    return False


def initialize_catalog(path: Path, today: date, *, blocking: bool = True,
                       seed: Path = Path(__file__).resolve().parents[1] / "docs/model-catalog-seed.md") -> dict[str, Any]:
    """Install the validated offline snapshot only when no owner entry exists."""
    errors: list[str] = []
    initialized = False
    try:
        if _absent(path):
            content = seed.read_bytes()
            catalog = validate_catalog(content.decode("utf-8"), today)
            coverage = {(row["provider"], row["tier"]) for row in catalog["models"]}
            if catalog["schema_version"] != 2 or len(coverage) != len(PROVIDERS) * len(TIERS):
                raise CatalogError("Seed requires dated sources for every provider and tier")
            with catalog_lock(path, blocking=blocking):
                if _absent(path):
                    try:
                        _publish_catalog(path, content, replace=False, errors=errors)
                        initialized = True
                    except FileExistsError:
                        if _absent(path):
                            raise
    except (OSError, UnicodeError, CatalogError) as error:
        errors.append(f"Initialization failed: {error}")
    report = inspect_catalog(path, today)
    report["errors"].extend(errors)
    return dict(report, initialized=initialized)


def refresh_catalog(path: Path, candidate: Path, today: date) -> dict[str, Any]:
    """Validate supplied bytes before staging and atomically replacing one local file."""
    path, candidate = Path(path), Path(candidate)
    errors: list[str] = []
    try:
        content = candidate.read_bytes()
        catalog = validate_catalog(content.decode("utf-8"), today)
        with catalog_lock(path):
            _publish_catalog(path, content, replace=True, errors=errors)
        report = _usable_report(catalog, today)
        report["refreshed"] = True
    except (OSError, UnicodeError, CatalogError) as error:
        report = inspect_catalog(path, today)
        report["errors"].append(f"Refresh rejected: {error}")
    report["errors"].extend(errors)
    return report


def default_catalog_path() -> Path:
    """Honor an explicit XDG root; otherwise use ~/.config/orchestrail/model-catalog.md."""
    config = os.environ.get("XDG_CONFIG_HOME")
    root = Path(config) if config else Path.home() / ".config"
    return root / "orchestrail" / "model-catalog.md"


def select_catalog(path: Path, request_path: Path, today: date) -> dict[str, Any]:
    """Read explicit offline selection inputs and return a recommendation, never execute it."""
    inspected = inspect_catalog(path, today)
    unavailable = {"status": "unavailable", "selected": None, "session_action": "preserve",
                   "errors": inspected["errors"], "notice": inspected["notice"]}
    try:
        request = json.loads(Path(request_path).read_text(encoding="utf-8"),
                             object_pairs_hook=_unique_object, parse_constant=_reject_constant)
        selector = runpy.run_path(str(Path(__file__).with_name("model_selection.py")),
                                  run_name="local_model_selection")
        if not inspected["selection_available"] and (not isinstance(request, dict)
                                                     or "recommendation_fallback" not in request):
            return unavailable
        catalog = inspected["catalog"] if inspected["selection_available"] else {"schema_version": 1, "models": []}
        report = selector["select_model"](catalog, request, today)
        if not inspected["selection_available"]:
            report["uncertainty"].extend(inspected["errors"])

    except (OSError, UnicodeError, ValueError, RecursionError) as error:
        unavailable["errors"] = [str(error)]
        return unavailable
    report.update(catalog_status=inspected["status"], notice=inspected["notice"],
                  session_action="preserve", errors=[])
    return report


def _arguments(argv: list[str] | None) -> tuple[argparse.ArgumentParser, argparse.Namespace]:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--catalog", type=Path)
    parser.add_argument("--initialize", action="store_true",
                        help="install the offline seed if absent before inspection, selection or resolution")
    parser.add_argument("--today", metavar="YYYY-MM-DD")
    operation = parser.add_mutually_exclusive_group()
    operation.add_argument("--workflow-lookup", action="store_true",
                           help="initialize offline and check UTC refresh eligibility once per workflow")
    parser.add_argument("--allow-network", action="store_true",
                        help="confirm current permission to refresh from public sources for this lookup")
    operation.add_argument("--refresh", type=Path, metavar="CANDIDATE",
                           help="explicitly validate and atomically install this offline candidate")
    operation.add_argument("--select", type=Path, metavar="REQUEST.json",
                           help="recommend from explicit offline task and current harness evidence")
    operation.add_argument("--auto-select", type=Path, metavar="REQUEST.json",
                           help="rank verified, configured and inherited routes for the live provider")
    parser.add_argument("--fallback-config", type=Path, help="read owner configuration for --auto-select")
    operation.add_argument("--read-plan", type=Path, metavar="PLAN", help="read compatible model columns")
    operation.add_argument("--update-plan", type=Path, metavar="PLAN", help="atomically apply explicit bulk updates")
    operation.add_argument("--resolve-plan", type=Path, metavar="PLAN", help="resolve one row without executing a model")
    parser.add_argument("--provider", choices=("anthropic", "openai"))
    parser.add_argument("--updates", type=Path, metavar="UPDATES.json")
    parser.add_argument("--row", metavar="ID")
    parser.add_argument("--resolution", type=Path, metavar="REQUEST.json")
    arguments = parser.parse_args(argv)
    if arguments.fallback_config and not arguments.auto_select:
        parser.error("--fallback-config requires --auto-select")
    if arguments.allow_network and not arguments.workflow_lookup:
        parser.error("--allow-network requires --workflow-lookup")
    if arguments.workflow_lookup and (arguments.initialize or arguments.today is not None):
        parser.error("--workflow-lookup uses current UTC and includes initialization")
    if arguments.initialize and any((arguments.refresh, arguments.read_plan, arguments.update_plan)):
        parser.error("--initialize applies only to inspection, selection and resolution")
    _plan_arguments(parser, arguments)
    return parser, arguments


def _plan_arguments(parser: argparse.ArgumentParser, arguments: argparse.Namespace) -> None:
    supplied = {name for name in ("provider", "updates", "row", "resolution")
                if getattr(arguments, name) is not None}
    required = ({"provider"} if arguments.read_plan is not None else {"updates"}
                if arguments.update_plan is not None else {"provider", "row", "resolution"}
                if arguments.resolve_plan is not None else set())
    if supplied != required:
        parser.error("plan operations require exactly their documented provider/updates/row/resolution flags")
    if ((arguments.read_plan is not None or arguments.update_plan is not None)
            and (arguments.catalog is not None or arguments.today is not None)):
        parser.error("--catalog and --today apply only to catalog selection or plan resolution")


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique_object,
                      parse_constant=_reject_constant)


def _resolve_plan(arguments: argparse.Namespace, engine: dict[str, Any], today: date) -> dict[str, Any]:
    rows = engine["read_plan"](arguments.resolve_plan.read_bytes().decode("utf-8"), arguments.provider)
    selected = next((row for row in rows if row["id"] == arguments.row), None)
    if selected is None:
        raise CatalogError("plan resolution: unknown row ID")
    if selected.get("kind") == "session-default":
        return {"status": "stopped", "requested": None, "resolved": None, "actual": None,
                "reasons": ["session-default requires a verified selection checkpoint"], "errors": []}
    try:
        request = _object(_read_json(arguments.resolution), {"selection", "fallback", "execution"}, "resolution input")
        inspected = inspect_catalog(arguments.catalog or default_catalog_path(), today)
        if not inspected["selection_available"]:
            return {"status": "unavailable", "requested": selected["requested"], "resolved": None,
                    "actual": None, "errors": inspected["errors"], "notice": inspected["notice"]}
        request = dict(request, provider=arguments.provider, requested=selected["requested"])
        report = engine["resolve_model"](inspected["catalog"], request, today)
        report.update(row=arguments.row, source=selected["source"], errors=[],
                      catalog_status=inspected["status"], notice=inspected["notice"])
        return report
    except (OSError, UnicodeError, ValueError, RecursionError) as error:
        return {"status": "unavailable", "requested": selected["requested"], "resolved": None,
                "actual": None, "errors": [str(error)]}



def _plan_operation(arguments: argparse.Namespace, today: date) -> dict[str, Any]:
    try:
        engine = runpy.run_path(str(Path(__file__).with_name("model_plan.py")), run_name="local_model_plan")
        if arguments.read_plan is not None:
            rows = engine["read_plan"](arguments.read_plan.read_bytes().decode("utf-8"), arguments.provider)
            return {"status": "read", "provider": arguments.provider, "rows": rows, "errors": []}
        if arguments.update_plan is not None:
            changed = engine["write_plan"](arguments.update_plan, _read_json(arguments.updates))
            return {"status": "updated" if changed else "unchanged", "path": str(arguments.update_plan), "errors": []}
        return _resolve_plan(arguments, engine, today)
    except (OSError, UnicodeError, ValueError, RecursionError) as error:
        return {"status": "unavailable", "requested": None, "resolved": None, "actual": None, "errors": [str(error)]}


def _automatic_selection(path: Path, arguments: argparse.Namespace, today: date) -> dict[str, Any]:
    inspected = inspect_catalog(path, today)
    try:
        request = _read_json(arguments.auto_select)
        if not isinstance(request, dict):
            raise ValueError("automatic request: expected object")
        if arguments.fallback_config:
            if "fallback_config" in request:
                raise ValueError("provide only one fallback configuration")
            try:
                request["fallback_config"] = _read_json(arguments.fallback_config)
            except (OSError, ValueError, RecursionError):
                request["fallback_config"] = None
        selector = runpy.run_path(str(Path(__file__).with_name("model_selection.py")))
        report = selector["select_route"](inspected.get("catalog"), request, today)
    except (OSError, ValueError, RecursionError) as error:
        return {"status": "stopped", "reasons": [str(error)], "model": None, "effort": None}
    report.update(catalog_status=inspected["status"], errors=inspected["errors"], notice=inspected["notice"])
    return report


def _catalog_operation(arguments: argparse.Namespace, today: date) -> tuple[dict[str, Any], bool]:
    path = arguments.catalog or default_catalog_path()
    if arguments.workflow_lookup:
        report = initialize_catalog(path, today, blocking=False)
        try:
            refresh = runpy.run_path(str(Path(__file__).with_name("catalog_refresh.py")))
            refresh["schedule"](path.absolute(), report, arguments.allow_network)
        except (OSError, ImportError, ValueError, SyntaxError):
            report["background_refresh"] = "unavailable"
        return report, report["selection_available"]
    if arguments.auto_select is not None:
        report = _automatic_selection(path, arguments, today)
        return report, report["status"] == "selected"
    if arguments.select is not None:
        report = select_catalog(path, arguments.select, today)
        return report, report["status"] == "selected"
    report = (refresh_catalog(path, arguments.refresh, today) if arguments.refresh is not None
              else inspect_catalog(path, today))
    successful = report["refreshed"] if arguments.refresh is not None else report["selection_available"]
    return report, successful


def main(argv: list[str] | None = None) -> int:
    parser, arguments = _arguments(argv)
    try:
        today_text = arguments.today or datetime.now(timezone.utc).date().isoformat()
        today = date.fromisoformat(today_text)
        _date(today_text, today, "--today")
    except (ValueError, CatalogError):
        parser.error("--today requires an ISO YYYY-MM-DD calendar date")
    initialization = initialize_catalog(arguments.catalog or default_catalog_path(), today) if arguments.initialize else None
    if initialization is not None and not (arguments.select or arguments.auto_select or arguments.resolve_plan):
        report = initialization
        successful = report["selection_available"]
    elif any(getattr(arguments, name) is not None for name in ("read_plan", "update_plan", "resolve_plan")):
        report = _plan_operation(arguments, today)
        successful = report["status"] in ("read", "updated", "unchanged", "resolved", "session-default", "fallback")
    else:
        report, successful = _catalog_operation(arguments, today)
    if initialization is not None and report is not initialization:
        report.update(initialized=initialization["initialized"], initialization_errors=initialization["errors"])
    print(json.dumps(report, sort_keys=True, allow_nan=False))
    return 0 if successful else 2


if __name__ == "__main__":
    if sys.version_info < (3, 11):
        raise SystemExit("model catalog requires Python 3.11 or newer")
    raise SystemExit(main())
