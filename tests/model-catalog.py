"""Exercise the optional catalog using fictional offline fixtures and disposable roots."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from datetime import date, datetime, timedelta, timezone
from threading import Event
import json
import os
from pathlib import Path
import runpy
import signal
import socket
import subprocess
import sys
import tempfile
import time
from typing import Any, Callable
import unittest
from unittest.mock import patch
import urllib.request

# Any allows fixtures to carry deliberately invalid JSON field types into validation.
# The runpy API namespace also mixes callable exports, exception classes and constants.

ROOT = Path(__file__).resolve().parents[1]
HELPER = ROOT / "scripts/model-catalog.py"
TODAY = date(2032, 6, 15)
TIERS = ("light", "standard", "frontier")


def fixture_payload(age: int = 0) -> dict[str, Any]:
    """Create invented identities and evidence without asserting a real model catalog."""
    refreshed = (TODAY - timedelta(days=age)).isoformat()
    models = []
    for index, tier in enumerate(TIERS):
        for provider in ("anthropic", "openai"):
            models.append({
                "provider": provider,
                "id": f"fixture-{provider}-{tier}-v1",
                "tier": tier,
                "availability": "available",
                "context_window": 32000,
                "tools": ["read", "write", "shell"],
                "traits": ["mechanical", "heavy-reasoning"],
                "capability_evidence": {
                    "reference": f"fixture-evaluation:{provider}-{tier}",
                    "date": refreshed,
                    "quality": index + 2,
                },
                "price_snapshot": None,
            })
    return {"schema_version": 1, "refreshed": refreshed,
            "evidence_date": refreshed, "models": models}


def fixture_markdown(payload: dict[str, Any]) -> str:
    """Render the specified derived table independently of the production helper."""
    lines = ["# Fictional catalog fixture", "", "```json model-catalog",
             json.dumps(payload, indent=2), "```", "",
             "| tier | anthropic model id | openai model id | relative cost |",
             "|---|---|---|---|"]
    for tier in TIERS:
        entries = sorted((model for model in payload.get("models", [])
                          if model.get("tier") == tier), key=lambda model: model.get("id", "<missing>"))
        cells = []
        for provider in ("anthropic", "openai"):
            cells.append(", ".join(model.get("id", "<missing>") for model in entries
                                   if model.get("provider") == provider) or "-")
        costs = []
        for model in entries:
            snapshot = model.get("price_snapshot")
            value = snapshot.get("relative_cost") if isinstance(snapshot, dict) else None
            costs.append(f"{model.get('id', '<missing>')}={format(value, 'g') if isinstance(value, (int, float)) else 'unknown'}")
        lines.append(f"| {tier} | {cells[0]} | {cells[1]} | {'; '.join(costs) or 'unknown'} |")
    return "\n".join(lines) + "\n"


def sourced_payload() -> dict[str, Any]:
    """Bind fictional rows to registered document formats without network access."""
    urls = {"anthropic": "https://platform.claude.com/docs/en/release-notes/overview",
            "openai": "https://developers.openai.com/api/docs/changelog"}
    payload = fixture_payload()
    payload["schema_version"] = 2
    for row in payload["models"]:
        row.update(availability="unknown", capability_evidence=None,
                   provider_source={"url": urls[row["provider"]],
                                    "source_date": payload["evidence_date"],
                                    "model_id": row["id"]})
    return payload


class CandidateTests(unittest.TestCase):
    def setUp(self) -> None:
        self.catalog = runpy.run_path(str(HELPER))
        sources = self.catalog["PROVIDER_SOURCES"]
        self.claude = sources["anthropic"]["url"]
        self.openai = sources["openai"]["url"]
        self.pages = {
            self.claude: (
                "<h3>February 17, 2026</h3><li>We’ve <a>launched Claude Sonnet 4.6</a>, today.</li>"
                "<h3>February 5, 2026</h3><li>We’ve <a>launched Claude Opus 4.6</a>, today.</li>"
                "<h3>October 15, 2025</h3><li>We’ve <a>launched Claude Haiku 4.5</a>, today.</li>"
            ),
            self.openai: (
                '<h3>March, 2026</h3><div data-variant="outline">Mar 17</div>'
                '<p>Released <a href="/api/docs/models/gpt-5.4-mini">GPT-5.4 mini</a>.</p>'
                '<div data-variant="outline">Mar 5</div>'
                '<p>Released <a href="/api/docs/models/gpt-5.4">GPT-5.4</a> and released '
                '<a href="/api/docs/models/gpt-5.4-pro">GPT-5.4 Pro</a>.</p>'
            ),
        }
        self.installed = TODAY - timedelta(days=14)
        path = HELPER.with_name("catalog_sources.py")
        self.assertTrue(path.is_file(), "missing candidate builder")
        self.sources = runpy.run_path(str(path))

    def fetch(self, url: str) -> tuple[str, bytes]:
        return url, self.pages[url].encode()

    def test_complete_candidate(self) -> None:
        result = self.sources["build_candidate"](TODAY, self.installed, fetch=self.fetch)
        parsed = self.catalog["validate_catalog"](result, TODAY)
        seed = (ROOT / "docs/model-catalog-seed.md").read_text(encoding="utf-8")
        expected = self.catalog["validate_catalog"](seed, TODAY)
        expected["refreshed"] = TODAY.isoformat()
        self.assertEqual(parsed, expected)

    def test_invalid_provider(self) -> None:
        claude, openai = self.pages[self.claude], self.pages[self.openai]
        for url, final, body in (
            (self.openai, "https://unregistered.invalid/", openai),
            (self.openai, self.openai, claude),
            (self.openai, self.openai, openai.replace("gpt-5.4-pro", "gpt-5.4-pro-other")),
            (self.openai, self.openai, openai.replace("Mar 17", "Mar 32")),
            (self.claude, self.claude, claude.replace("2026", "2033")),
            (self.claude, self.claude, claude.replace("Sonnet 4.6", "Sonnet 4.60")),
            (self.claude, self.claude, ""),
        ):
            def fetch(source: str) -> tuple[str, bytes]:
                return (final, body.encode()) if source == url else self.fetch(source)

            with self.subTest(url=url, final=final, body=body), self.assertRaisesRegex(ValueError, r"\S"):
                self.sources["build_candidate"](TODAY, self.installed, fetch=fetch)

    def test_release_cannot_inherit_another_date(self) -> None:
        for url, original, replacements in (
            (self.openai, '<div data-variant="outline">Mar 5</div>',
             ("", "<h4>March 5, 2033</h4>", '<div data-variant="date">Mar 32</div>')),
            (self.claude, "<h3>February 5, 2026</h3>",
             ("", "<h4>February 5, 2033</h4>")),
        ):
            page = self.pages[url]
            for replacement in replacements:
                with self.subTest(url=url, replacement=replacement):
                    self.pages[url] = page.replace(original, replacement)
                    with self.assertRaisesRegex(ValueError, r"\S"):
                        self.sources["build_candidate"](TODAY, self.installed, fetch=self.fetch)
            self.pages[url] = page

    def test_failed_quality(self) -> None:
        independent = "https://independent.invalid/scores.json"
        requested = []

        def fetch(url: str) -> tuple[str, bytes]:
            requested.append(url)
            if url == independent:
                raise TimeoutError("outage")
            return self.fetch(url)

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for path in (HELPER, HELPER.with_name("catalog_sources.py")):
                (root / path.name).write_bytes(path.read_bytes())
            registry = json.loads(HELPER.with_name("catalog_sources.json").read_text(encoding="utf-8"))
            registry["quality_url"] = independent
            (root / "catalog_sources.json").write_text(json.dumps(registry), encoding="utf-8")
            sources = runpy.run_path(str(root / "catalog_sources.py"))
            with self.assertRaisesRegex(ValueError, "quality"):
                sources["build_candidate"](TODAY, self.installed, fetch=fetch)
            self.assertIn(independent, requested)

    def test_unregistered_quality_is_never_requested(self) -> None:
        independent = "https://unregistered.invalid/scores.json"
        requested = []

        def fetch(url: str) -> tuple[str, bytes]:
            requested.append(url)
            if url == independent:
                raise TimeoutError("outage")
            return self.fetch(url)

        with self.assertRaisesRegex(ValueError, "quality"):
            self.sources["build_candidate"](TODAY, self.installed, fetch=fetch, quality_url=independent)
        self.assertNotIn(independent, requested)

    def test_temporal_validation(self) -> None:
        validate = self.sources["validate_candidate"]
        candidate = self.sources["build_candidate"](TODAY, self.installed, fetch=self.fetch)
        self.assertEqual(validate(candidate, TODAY, TODAY)["refreshed"], TODAY.isoformat())
        tomorrow = TODAY + timedelta(days=1)
        for today, installed in ((tomorrow, self.installed), (TODAY, tomorrow)):
            with self.subTest(today=today), self.assertRaisesRegex(ValueError, r"\S"):
                validate(candidate, today, installed)


class WorkflowLookupTests(unittest.TestCase):
    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.scripts = self.root / "scripts"
        self.scripts.mkdir()
        self.path = self.root / "catalog.md"
        self.seed = self.root / "docs/model-catalog-seed.md"
        self.seed.parent.mkdir()
        self.today = datetime.now(timezone.utc).date()
        seed = (ROOT / "docs/model-catalog-seed.md").read_text()
        stamp = json.loads(seed.split("```json model-catalog")[1].split("```")[0])["refreshed"]
        self.seed.write_text(seed.replace(f'"refreshed": "{stamp}"',
                                          f'"refreshed": "{self.today - timedelta(days=14)}"'))
        for name in ("model-catalog.py", "catalog_refresh.py", "catalog_sources.py", "catalog_sources.json"):
            source = HELPER.with_name(name)
            if source.exists():
                (self.scripts / name).write_bytes(source.read_bytes())
        fixtures = CandidateTests()
        fixtures.setUp()
        (self.scripts / "pages").write_text(json.dumps(fixtures.pages))
        # Replace only the transport in a private copy, before its default argument binds.
        source = self.scripts / "catalog_sources.py"
        code = source.read_text()
        start = code.index("def _fetch(")
        end = code.index("def _document(")
        source.write_text(code[:start] + """
def _fetch(url):
    import os, signal, threading
    root = Path(__file__).parent
    with (root / 'calls').open('a') as stream:
        print(os.getpid(), os.getenv('TEST_CREDENTIAL', 'clean'), file=stream)
    mode = (root / 'mode').read_text()
    if mode == 'interrupt':
        os.kill(os.getpid(), signal.SIGKILL)
    if mode == 'timeout':
        signal.raise_signal(signal.SIGALRM)
    if mode == 'broken':
        raise OSError('private-token')
    if mode == 'replace':
        def reject(*args):
            raise OSError('private-token')
        os.replace = reject
    if mode == 'wait' and not (root / 'release').exists():
        for _ in range(500):
            if (root / 'release').exists():
                break
            threading.Event().wait(.02)
        else:
            raise TimeoutError()
    page = json.loads((root / 'pages').read_text())[url]
    return url, page.replace('March, 2026', 'March, 9999' if mode == 'future' else 'March, 2026').encode()


""" + code[end:])
        self.calls = self.scripts / "calls"
        self.mode = self.scripts / "mode"
        self.mode.write_text("wait")
        self.release = self.scripts / "release"
        self.addCleanup(self.release.touch)

    def lookup(self, allow: bool = True, status: int = 0) -> dict:
        command = [sys.executable, "-IB", str(self.scripts / HELPER.name),
                   "--catalog", str(self.path), "--workflow-lookup"]
        result = subprocess.run(command + (["--allow-network"] if allow else []),
                                env={"TEST_CREDENTIAL": "private-token", "HOME": str(self.root)},
                                capture_output=True, text=True, timeout=4)
        self.assertEqual(result.returncode, status, result.stderr)
        self.assertNotIn("private-token", result.stdout + result.stderr)
        self.assertIn("background_refresh", result.stdout, result.stderr)
        return json.loads(result.stdout)

    def eventually(self, predicate: Callable[[], bool]) -> None:
        for _ in range(150):
            if predicate():
                return
            Event().wait(.02)
        self.fail("worker did not reach the expected state")

    def test_due_lookup(self) -> None:
        self.path.write_text(self.seed.read_text().replace(str(self.today - timedelta(days=14)),
                                                         str(self.today - timedelta(days=13))))
        self.assertEqual(self.lookup()["background_refresh"], "fresh")
        self.path.unlink()
        self.assertEqual(self.lookup(False)["background_refresh"], "offline")
        self.assertFalse(self.calls.exists())
        self.path.unlink()
        result = self.lookup()
        self.assertTrue(result["initialized"])
        self.assertEqual(result["background_refresh"], "scheduled")
        self.eventually(self.calls.exists)
        self.assertEqual(self.path.read_bytes(), self.seed.read_bytes())
        self.assertEqual(self.lookup()["background_refresh"], "busy")
        self.release.touch()
        self.eventually(lambda: self.path.read_bytes() != self.seed.read_bytes())
        self.assertEqual(self.lookup()["catalog"]["refreshed"], self.today.isoformat())
        self.assertEqual(len(self.calls.read_text().splitlines()), 2)
        self.assertEqual(len(set(self.calls.read_text().splitlines())), 1)
        self.assertIn("clean", self.calls.read_text())

    def test_failed_worker_retry(self) -> None:
        for mode in ("timeout", "broken", "future", "interrupt", "replace"):
            self.mode.write_text(mode)
            self.assertEqual(self.lookup()["background_refresh"], "scheduled")
            self.eventually(self.calls.exists)
            self.eventually(lambda: bool(self.lookup(False).get("previous_refresh_error")))
            self.assertEqual(self.path.read_bytes(), self.seed.read_bytes())
            self.calls.unlink()
        self.mode.write_text("success")
        self.assertEqual(self.lookup()["background_refresh"], "scheduled")
        self.eventually(lambda: self.path.read_bytes() != self.seed.read_bytes())
        self.assertEqual(self.lookup()["background_refresh"], "fresh")

    def test_interrupted_marker_allows_retry(self) -> None:
        self.path.write_bytes(self.seed.read_bytes())
        # Interrupt the first attempted write to a regular file in the lookup.
        limited = """
import resource, runpy, signal, sys
signal.signal(signal.SIGXFSZ, signal.SIG_DFL)
resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
"""
        result = subprocess.run([sys.executable, "-IB", "-c", limited, str(self.scripts / HELPER.name),
                                 "--catalog", str(self.path), "--workflow-lookup", "--allow-network"],
                                capture_output=True, text=True, timeout=4)
        self.assertEqual(result.returncode, -signal.SIGXFSZ, result.stderr)
        self.assertEqual(self.path.read_bytes(), self.seed.read_bytes())
        self.mode.write_text("success")
        self.assertEqual(self.lookup()["background_refresh"], "scheduled")
        self.eventually(lambda: self.path.read_bytes() != self.seed.read_bytes())

    def test_owner_update(self) -> None:
        self.assertEqual(self.lookup()["background_refresh"], "scheduled")
        self.eventually(self.calls.exists)
        self.path.write_bytes(b"owner changes")
        self.release.touch()
        self.eventually(lambda: bool(self.lookup(False, 2).get("previous_refresh_error")))
        self.assertEqual(self.path.read_bytes(), b"owner changes")

    def test_unusable_lookup(self) -> None:
        self.seed.unlink()
        self.assertTrue(self.lookup(status=2)["errors"])
        self.assertFalse(self.path.exists())
        self.path.write_bytes(b"broken")
        self.assertEqual(self.lookup(status=2)["background_refresh"], "unavailable")
        self.assertEqual(self.path.read_bytes(), b"broken")
        self.assertFalse(self.calls.exists())


class CatalogContractTests(unittest.TestCase):
    def api(self) -> dict[str, Any]:
        self.assertTrue(HELPER.is_file(),
                        "catalog command contract unavailable: expected scripts/model-catalog.py")
        return runpy.run_path(str(HELPER), run_name="catalog_contract_fixture")

    def invoke(self, *args: str, isolated_root: Path) -> subprocess.CompletedProcess[str]:
        self.assertTrue(HELPER.is_file(),
                        "catalog command contract unavailable: expected scripts/model-catalog.py")
        environment = dict(os.environ, HOME=str(isolated_root / "home"),
                           XDG_CONFIG_HOME=str(isolated_root / "config"),
                           PYTHONDONTWRITEBYTECODE="1")
        return subprocess.run([sys.executable, str(HELPER), *args], text=True,
                              capture_output=True, env=environment, timeout=10)

    def test_seed_concurrent_first_use(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "config/orchestrail/model-catalog.md"
            with ThreadPoolExecutor(max_workers=2) as pool:
                runs = [pool.submit(self.invoke, "--initialize", "--today", TODAY.isoformat(),
                                    isolated_root=root) for _ in range(2)]
            reports = []
            for run in runs:
                result = run.result()
                self.assertEqual(result.returncode, 0, result.stderr)
                reports.append(json.loads(result.stdout))
            self.assertCountEqual([report["initialized"] for report in reports], [True, False])
            self.assertEqual(target.read_bytes(), (ROOT / "docs/model-catalog-seed.md").read_bytes())
            payload = self.api()["validate_catalog"](target.read_text(), TODAY)
            self.assertEqual(payload["schema_version"], 2)
            self.assertEqual({(row["provider"], row["tier"]) for row in payload["models"]},
                             {(p, tier) for p in ("anthropic", "openai") for tier in TIERS})
            for row in payload["models"]:
                self.assertEqual(row["availability"], "unknown")
                self.assertIsNone(row["capability_evidence"])
            for report in reports:
                self.assertEqual(report["catalog"], payload)
                self.assertGreaterEqual(report["age_days"], 14)
                self.assertEqual(report["session_action"], "preserve")

    def test_seed_racing_owner(self) -> None:
        initialize = self.api().get("initialize_catalog")
        self.assertTrue(callable(initialize), "missing initialize_catalog")
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "catalog.md"
            owner = fixture_markdown(fixture_payload()).encode()
            link = os.link

            def owner_first(source: Path, destination: Path) -> None:
                target.write_bytes(owner)
                link(source, destination)

            with patch.object(os, "link", side_effect=owner_first):
                report = initialize(target, TODAY)
            self.assertFalse(report["initialized"])
            self.assertEqual(report["catalog"], fixture_payload())
            self.assertEqual(target.read_bytes(), owner)
            self.assertFalse(list(target.parent.glob("*.tmp")))

    def test_seed_preserves_owner(self) -> None:
        initialize = self.api().get("initialize_catalog")
        self.assertTrue(callable(initialize), "missing initialize_catalog")
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "catalog.md"
            for content, valid in [(fixture_markdown(fixture_payload()).encode(), True),
                                   (b"broken", False), (fixture_markdown(fixture_payload(-1)).encode(), False)]:
                target.write_bytes(content)
                report = initialize(target, TODAY)
                self.assertFalse(report["initialized"])
                self.assertEqual(report["selection_available"], valid)
                self.assertEqual(bool(report["errors"]), not valid)
                self.assertEqual(target.read_bytes(), content)
            with patch.object(Path, "read_text", side_effect=PermissionError("owner denied")):
                report = initialize(target, TODAY)
            self.assertIn("owner denied", str(report["errors"]))
            self.assertEqual(target.read_bytes(), content)

    def test_seed_failures(self) -> None:
        initialize = self.api().get("initialize_catalog")
        self.assertTrue(callable(initialize), "missing initialize_catalog")
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "nested/catalog.md"
            report = initialize(target, TODAY, seed=Path(directory) / "missing.md")
            self.assertFalse(target.parent.exists())
            self.assertIn("missing.md", str(report["errors"]))
            with patch.object(Path, "mkdir", side_effect=PermissionError("directory denied")):
                report = initialize(target, TODAY)
            self.assertIn("directory denied", str(report["errors"]))
            self.assertEqual(report["session_action"], "preserve")
            self.assertFalse(target.exists())
            with patch.object(os, "link", side_effect=PermissionError("publication denied")):
                report = initialize(target, TODAY)
            self.assertIn("publication denied", str(report["errors"]))
            self.assertFalse(target.exists())
            self.assertFalse(list(target.parent.glob("*.tmp")))

    def test_versions_preserve_table_and_evidence(self) -> None:
        api = self.api()
        legacy, current = fixture_payload(), sourced_payload()
        for old, new in zip(legacy["models"], current["models"]):
            new.update(old)
        for payload in (legacy, current):
            markdown = fixture_markdown(payload)
            self.assertEqual(api["validate_catalog"](markdown, TODAY), payload)
            with self.assertRaisesRegex(api["CatalogError"], "tier table"):
                api["validate_catalog"](markdown.replace("=unknown", "=1"), TODAY)
        self.assertEqual(api["tier_rows"](legacy), api["tier_rows"](current))

    def test_refresh_retains_provider_sources_without_quality_or_price(self) -> None:
        api = self.api()
        payload = sourced_payload()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "catalog.md"
            candidate = path.with_name("candidate.md")
            candidate.write_text(fixture_markdown(payload))
            report = api["refresh_catalog"](path, candidate, TODAY)
            self.assertTrue(report["refreshed"], report["errors"])
            self.assertEqual(api["inspect_catalog"](path, TODAY)["catalog"], payload)

    def test_invalid_provider_source_preserves_catalog(self) -> None:
        api = self.api()
        payload = sourced_payload()
        row = payload["models"][-1]
        source = row["provider_source"]
        other = payload["models"][0]["provider_source"]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "catalog.md"
            candidate = path.with_name("candidate.md")
            original = fixture_markdown(fixture_payload(1)).encode()
            path.write_bytes(original)
            for change in (None, {}, {"parser": "unregistered"}, {"url": other["url"]},
                           {"url": source["url"] + "?mirror"}, {"url": []},
                           {"model_id": other["model_id"]}, {"source_date": "invalid"},
                           {"source_date": (TODAY + timedelta(days=1)).isoformat()}):
                with self.subTest(change=change):
                    row["provider_source"] = {**source, **change} if change else change
                    candidate.write_text(fixture_markdown(payload))
                    report = api["refresh_catalog"](path, candidate, TODAY)
                    self.assertFalse(report["refreshed"])
                    self.assertEqual(path.read_bytes(), original)
                    self.assertIn("provider_source", " ".join(report["errors"]))

    def test_catalog_age_boundaries_report_exact_usable_statuses(self) -> None:
        api = self.api()
        with tempfile.TemporaryDirectory() as temporary:
            catalog = Path(temporary) / "catalog.md"
            for age, status in ((13, "fresh"), (14, "dated"), (30, "dated"), (31, "stale")):
                with self.subTest(age=age):
                    catalog.write_text(fixture_markdown(fixture_payload(age)))
                    report = api["inspect_catalog"](catalog, TODAY)
                    self.assertEqual(report["status"], status)
                    self.assertEqual(report["age_days"], age)
                    self.assertTrue(report["selection_available"])
                    self.assertIn(catalog.read_text().split('"refreshed": "')[1][:10], report["notice"])
                    self.assertEqual(report["session_action"], "preserve")
                    self.assertEqual(report["catalog"]["schema_version"], 1)
                    if age >= 14:
                        self.assertIn("dated" if age <= 30 else "stale", report["notice"].lower())

    def test_missing_malformed_future_dates_report_selection_unavailable(self) -> None:
        api = self.api()
        with tempfile.TemporaryDirectory() as temporary:
            catalog = Path(temporary) / "catalog.md"
            for field in ("refreshed", "evidence_date"):
                for value in (None, "", "2032-02-30", "20320615", "2032-6-15",
                              (TODAY + timedelta(days=1)).isoformat()):
                    with self.subTest(field=field, value=value):
                        payload = fixture_payload()
                        if value is None:
                            payload.pop(field)
                        else:
                            payload[field] = value
                        catalog.write_text(fixture_markdown(payload))
                        before = catalog.read_bytes()
                        report = api["inspect_catalog"](catalog, TODAY)
                        self.assertEqual(report["status"], "unavailable")
                        self.assertFalse(report["selection_available"])
                        self.assertEqual(report["session_action"], "preserve")
                        self.assertIsNone(report["catalog"])
                        self.assertTrue(report["errors"])
                        self.assertEqual(catalog.read_bytes(), before)

    def test_missing_catalog_default_path_preserves_absent_configuration(self) -> None:
        api = self.api()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            absent = root / "missing" / "catalog.md"
            report = api["inspect_catalog"](absent, TODAY)
            self.assertEqual(report["status"], "unavailable")
            self.assertEqual(report["session_action"], "preserve")
            self.assertFalse(absent.parent.exists())
            result = self.invoke("--today", TODAY.isoformat(), isolated_root=root)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertEqual(json.loads(result.stdout)["status"], "unavailable")
            self.assertEqual(list(root.iterdir()), [])

    def test_strict_schema_identity_and_vocabulary_reject_invalid_payloads(self) -> None:
        api = self.api()
        cases = []
        for key in ("schema_version", "models"):
            payload = fixture_payload()
            payload.pop(key)
            cases.append((f"missing {key}", payload))
        for version in (True, 0, 2, "1"):
            payload = fixture_payload()
            payload["schema_version"] = version
            cases.append((f"version {version}", payload))
        for key, value in (("provider", "fictional-provider"), ("id", ""),
                           ("id", "alias with spaces"), ("tier", "cheap"),
                           ("availability", True), ("availability", "maybe"),
                           ("traits", ["long-context"]), ("traits", ["creative", "creative"]),
                           ("tools", ["read", "read"]), ("tools", "shell"),
                           ("context_window", True), ("context_window", 0)):
            payload = fixture_payload()
            payload["models"][0][key] = value
            cases.append((f"invalid {key}: {value}", payload))
        for key in ("provider", "id", "tier", "availability", "context_window", "tools",
                    "traits", "capability_evidence", "price_snapshot"):
            payload = fixture_payload()
            payload["models"][0].pop(key)
            cases.append((f"missing model {key}", payload))
        payload = fixture_payload()
        payload["surprise"] = True
        cases.append(("unknown payload field", payload))
        payload = fixture_payload()
        payload["models"][0]["actual_model"] = "fictional-execution"
        cases.append(("unknown execution field", payload))
        payload = fixture_payload()
        payload["models"].append(deepcopy(payload["models"][0]))
        cases.append(("duplicate exact identity", payload))
        for models in ([], [model for model in fixture_payload()["models"] if model["tier"] != "light"]):
            payload = fixture_payload()
            payload["models"] = models
            cases.append(("missing tier", payload))
        for label, payload in cases:
            with self.subTest(case=label):
                with self.assertRaises(api["CatalogError"], msg=label):
                    api["validate_catalog"](fixture_markdown(payload), TODAY)

    def test_markdown_payload_and_derived_tier_table_drift_are_rejected(self) -> None:
        api = self.api()
        valid = fixture_markdown(fixture_payload())
        table_row = next(line for line in valid.splitlines() if line.startswith("| light |"))
        invalid_documents = ("", "# No structured catalog\n", "```json model-catalog\n{}\n```\n",
                             valid.replace('"schema_version": 1,', '"schema_version": 1, "schema_version": 1,'),
                             valid + valid, valid.replace("| tier |", "| quality |", 1),
                             valid.replace(table_row + "\n", ""),
                             valid + table_row + "\n",
                             valid.replace(table_row, table_row.replace("unknown", "0", 1)),
                             valid.replace(table_row, table_row.replace("fixture-anthropic-light-v1", "invented-alias", 1)),
                             valid.replace("```json model-catalog", "```json"))
        for index, document in enumerate(invalid_documents):
            with self.subTest(document=index):
                with self.assertRaises(api["CatalogError"]):
                    api["validate_catalog"](document, TODAY)

    def test_capability_and_price_evidence_validate_dates_types_and_references(self) -> None:
        api = self.api()
        for evidence, field, values in (
                ("capability_evidence", "quality", (True, 0, 6, "5")),
                ("price_snapshot", "relative_cost", (True, 0, -1, "0.5", float("nan"), float("inf"))),
                ("capability_evidence", "reference", ("", None)),
                ("price_snapshot", "reference", ("", None)),
                ("capability_evidence", "date", ("bad-date", "2032-06-16")),
                ("price_snapshot", "date", ("bad-date", "2032-06-16"))):
            for value in values:
                with self.subTest(evidence=evidence, field=field, value=value):
                    payload = fixture_payload()
                    if evidence == "price_snapshot":
                        payload["models"][0][evidence] = {
                            "reference": "fixture-prices:light", "date": TODAY.isoformat(), "relative_cost": 1.0}
                    payload["models"][0][evidence][field] = value
                    with self.assertRaises(api["CatalogError"]):
                        api["validate_catalog"](fixture_markdown(payload), TODAY)
        for evidence in ("capability_evidence", "price_snapshot"):
            payload = fixture_payload()
            payload["models"][0][evidence] = {}
            with self.subTest(incomplete=evidence):
                with self.assertRaises(api["CatalogError"]):
                    api["validate_catalog"](fixture_markdown(payload), TODAY)
        payload = fixture_payload()
        payload["models"][0]["capability_evidence"]["date"] = "2032-06-14"
        payload["evidence_date"] = "2032-06-13"
        with self.assertRaises(api["CatalogError"]):
            api["validate_catalog"](fixture_markdown(payload), TODAY)

    def test_unknown_price_availability_and_capability_remain_unknown(self) -> None:
        api = self.api()
        payload = fixture_payload()
        model = payload["models"][0]
        model.update(availability="unknown", context_window=None, tools=None, capability_evidence=None)
        validated = api["validate_catalog"](fixture_markdown(payload), TODAY)
        self.assertEqual(validated, payload)
        self.assertIsNone(validated["models"][0]["price_snapshot"])
        self.assertIsNone(validated["models"][0]["capability_evidence"])
        self.assertEqual(validated["models"][0]["availability"], "unknown")

    def test_oversized_price_reports_unavailable_and_preserves_failed_refresh(self) -> None:
        api = self.api()
        payload = fixture_payload()
        payload["models"][0]["price_snapshot"] = {
            "reference": "fixture-prices:oversized", "date": TODAY.isoformat(), "relative_cost": 1}
        document = fixture_markdown(payload).replace('"relative_cost": 1', '"relative_cost": ' + "1" + "0" * 400)
        with self.assertRaises(api["CatalogError"]):
            api["validate_catalog"](document, TODAY)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            catalog, candidate = root / "catalog.md", root / "candidate.md"
            catalog.write_text(fixture_markdown(fixture_payload()))
            candidate.write_text(document)
            before = catalog.read_bytes()
            self.assertEqual(api["inspect_catalog"](candidate, TODAY)["status"], "unavailable")
            report = api["refresh_catalog"](catalog, candidate, TODAY)
            self.assertFalse(report["refreshed"])
            self.assertTrue(report["errors"])
            self.assertEqual(catalog.read_bytes(), before)

    def test_equal_relative_cost_preserves_independently_evidenced_quality(self) -> None:
        api = self.api()
        payload = fixture_payload()
        for model in payload["models"]:
            model["price_snapshot"] = {"reference": "fixture-prices:shared-cost",
                                       "date": TODAY.isoformat(), "relative_cost": 1.0}
        validated = api["validate_catalog"](fixture_markdown(payload), TODAY)
        self.assertEqual([model["capability_evidence"]["quality"] for model in validated["models"]],
                         [2, 2, 3, 3, 4, 4])
        self.assertEqual([model["price_snapshot"]["relative_cost"] for model in validated["models"]],
                         [1.0] * 6)

    def test_inspection_is_offline_readonly_and_repeatable(self) -> None:
        api = self.api()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            catalog = root / "catalog.md"
            catalog.write_text(fixture_markdown(fixture_payload(31)))
            before = catalog.read_bytes()
            metadata = catalog.stat()
            with patch.object(socket, "socket", side_effect=AssertionError("network forbidden")), \
                    patch.object(socket, "create_connection", side_effect=AssertionError("network forbidden")), \
                    patch.object(urllib.request, "urlopen", side_effect=AssertionError("network forbidden")), \
                    patch.object(subprocess, "Popen", side_effect=AssertionError("model spawning forbidden")), \
                    patch.object(Path, "write_text", side_effect=AssertionError("inspection write forbidden")), \
                    patch.object(Path, "write_bytes", side_effect=AssertionError("inspection write forbidden")), \
                    patch.object(os, "replace", side_effect=AssertionError("inspection replacement forbidden")):
                first = api["inspect_catalog"](catalog, TODAY)
                second = api["inspect_catalog"](catalog, TODAY)
            self.assertEqual(first, second)
            self.assertEqual(first["status"], "stale")
            self.assertEqual(catalog.read_bytes(), before)
            self.assertEqual(catalog.stat().st_mtime_ns, metadata.st_mtime_ns)
            self.assertEqual(list(root.iterdir()), [catalog])

    def test_valid_refresh_installs_validated_candidate_with_same_directory_replacement(self) -> None:
        api = self.api()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            catalog, candidate = root / "catalog.md", root / "candidate.md"
            catalog.write_text(fixture_markdown(fixture_payload(31)))
            candidate.write_text(fixture_markdown(fixture_payload()))
            before = catalog.read_bytes()
            replacement = os.replace
            observed = []

            def observe_replace(source: str | Path, destination: str | Path) -> None:
                source_path, destination_path = Path(source), Path(destination)
                self.assertEqual(source_path.parent, catalog.parent)
                self.assertEqual(destination_path, catalog)
                self.assertEqual(catalog.read_bytes(), before)
                self.assertEqual(source_path.read_bytes(), candidate.read_bytes())
                api["validate_catalog"](source_path.read_text(), TODAY)
                observed.append((source_path, destination_path))
                replacement(source, destination)

            with patch.object(os, "replace", side_effect=observe_replace):
                report = api["refresh_catalog"](catalog, candidate, TODAY)
            self.assertEqual(report["status"], "fresh")
            self.assertTrue(report["refreshed"])
            self.assertEqual(len(observed), 1)
            self.assertEqual(catalog.read_bytes(), candidate.read_bytes())
            self.assertEqual(set(root.iterdir()), {catalog, candidate})

    def test_invalid_or_missing_refresh_candidate_preserves_previous_bytes(self) -> None:
        api = self.api()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            catalog, candidate = root / "catalog.md", root / "candidate.md"
            catalog.write_text(fixture_markdown(fixture_payload(14)))
            before = catalog.read_bytes()
            for document in (None, "", "invalid", fixture_markdown(fixture_payload(-1))):
                with self.subTest(document=document):
                    if document is not None:
                        candidate.write_text(document)
                    report = api["refresh_catalog"](catalog, candidate, TODAY)
                    self.assertFalse(report["refreshed"])
                    self.assertEqual(report["status"], "dated")
                    self.assertTrue(report["errors"])
                    self.assertEqual(catalog.read_bytes(), before)
                    self.assertEqual(set(root.iterdir()), {catalog} if document is None else {catalog, candidate})

    def test_failed_replacement_preserves_catalog_and_cleans_temporary_file(self) -> None:
        api = self.api()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            catalog, candidate = root / "catalog.md", root / "candidate.md"
            catalog.write_text(fixture_markdown(fixture_payload(30)))
            candidate.write_text(fixture_markdown(fixture_payload()))
            before = catalog.read_bytes()
            with patch.object(os, "replace", side_effect=OSError("fixture replacement denied")):
                report = api["refresh_catalog"](catalog, candidate, TODAY)
            self.assertFalse(report["refreshed"])
            self.assertEqual(report["status"], "dated")
            self.assertTrue(report["errors"])
            self.assertEqual(catalog.read_bytes(), before)
            self.assertEqual(set(root.iterdir()), {catalog, candidate})

    def test_windows_newline_candidate_is_inspected_and_installed_consistently(self) -> None:
        api = self.api()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            catalog, candidate = root / "catalog.md", root / "candidate.md"
            document = fixture_markdown(fixture_payload()).replace("\n", "\r\n").encode()
            candidate.write_bytes(document)
            self.assertEqual(api["validate_catalog"](document.decode(), TODAY), fixture_payload())
            self.assertEqual(api["inspect_catalog"](candidate, TODAY)["status"], "fresh")
            report = api["refresh_catalog"](catalog, candidate, TODAY)
            self.assertTrue(report["refreshed"])
            self.assertEqual(catalog.read_bytes(), document)

    def test_failed_temporary_cleanup_reports_error_and_preserves_previous_catalog(self) -> None:
        api = self.api()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            catalog, candidate = root / "catalog.md", root / "candidate.md"
            catalog.write_text(fixture_markdown(fixture_payload(30)))
            candidate.write_text(fixture_markdown(fixture_payload()))
            before = catalog.read_bytes()
            with patch.object(os, "replace", side_effect=PermissionError("fixture replacement denied")), \
                    patch.object(Path, "unlink", side_effect=PermissionError("fixture cleanup denied")):
                report = api["refresh_catalog"](catalog, candidate, TODAY)
            self.assertFalse(report["refreshed"])
            self.assertEqual(report["status"], "dated")
            self.assertEqual(catalog.read_bytes(), before)
            self.assertTrue(any("cleanup" in error.lower() for error in report["errors"]))

    def test_refresh_creates_missing_directory_only_after_candidate_validation(self) -> None:
        api = self.api()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            catalog, candidate = root / "configuration" / "catalog.md", root / "candidate.md"
            candidate.write_text("invalid")
            report = api["refresh_catalog"](catalog, candidate, TODAY)
            self.assertFalse(report["refreshed"])
            self.assertFalse(catalog.parent.exists())
            candidate.write_text(fixture_markdown(fixture_payload()))
            report = api["refresh_catalog"](catalog, candidate, TODAY)
            self.assertTrue(report["refreshed"])
            self.assertEqual(catalog.read_bytes(), candidate.read_bytes())

    def test_cli_inspection_and_explicit_refresh_report_json_and_exit_status(self) -> None:
        self.api()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            catalog, candidate = root / "catalog.md", root / "candidate.md"
            catalog.write_text(fixture_markdown(fixture_payload(31)))
            candidate.write_text(fixture_markdown(fixture_payload()))
            before = catalog.read_bytes()
            result = self.invoke("--catalog", str(catalog), "--today", TODAY.isoformat(), isolated_root=root)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)["status"], "stale")
            self.assertEqual(catalog.read_bytes(), before)
            result = self.invoke("--catalog", str(catalog), "--today", TODAY.isoformat(),
                                 "--refresh", str(candidate), isolated_root=root)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(json.loads(result.stdout)["refreshed"])
            self.assertEqual(catalog.read_bytes(), candidate.read_bytes())
            candidate.write_text("invalid")
            before = catalog.read_bytes()
            result = self.invoke("--catalog", str(catalog), "--today", TODAY.isoformat(),
                                 "--refresh", str(candidate), isolated_root=root)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertFalse(json.loads(result.stdout)["refreshed"])
            self.assertEqual(catalog.read_bytes(), before)
            result = self.invoke("--catalog", str(catalog), "--refresh", isolated_root=root)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(catalog.read_bytes(), before)

    def test_repeated_warm_isolated_lookup_measures_less_than_one_second(self) -> None:
        api = self.api()
        with tempfile.TemporaryDirectory() as temporary:
            catalog = Path(temporary) / "catalog.md"
            catalog.write_text(fixture_markdown(fixture_payload()))
            expected = api["inspect_catalog"](catalog, TODAY)
            started = time.perf_counter()
            for _ in range(100):
                self.assertEqual(api["inspect_catalog"](catalog, TODAY), expected)
            elapsed = time.perf_counter() - started
            self.assertLess(elapsed, 1.0, "100 warm isolated lookups must complete below one second")
            print(f"warm isolated catalog fixture: 100 lookups in {elapsed:.6f}s; no live selection timing measured")


if __name__ == "__main__":
    unittest.main()
