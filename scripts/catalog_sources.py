"""Build an unpublished catalog from public, registered release notes.

The sibling JSON maps exact launch anchor text (Anthropic) or release links
(OpenAI) to reviewed IDs and cost tiers. Dates come from the enclosing release
section. Add mappings with offline fixtures when the supported set changes.
An optional independent HTTPS JSON feed supplies a nonempty list of
{provider, id, date, quality} observations. Unobserved quality stays null.
"""
from __future__ import annotations

from datetime import date
from html.parser import HTMLParser
from http.client import HTTPException
import json
from pathlib import Path
import re
import runpy
from typing import Callable
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

CATALOG = runpy.run_path(str(Path(__file__).with_name("model-catalog.py")))
REGISTRY = Path(__file__).with_suffix(".json")
MAX_BYTES = 5 * 1024 * 1024
Fetch = Callable[[str], tuple[str, bytes]]
MONTHS = "January February March April May June July August September October November December".split()


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args: object, **kwargs: object) -> None:
        return None


def _fetch(url: str) -> tuple[str, bytes]:
    opener = build_opener(ProxyHandler({}), _NoRedirect())
    request = Request(url, headers={"User-Agent": "Orchestrail/1.0 (model catalog refresh)",
                                    "Accept": "text/html, application/json"})
    with opener.open(request, timeout=12) as response:
        if response.status != 200:
            raise ValueError("unexpected HTTP status")
        return response.url, response.read(MAX_BYTES + 1)


def _document(label: str, url: str, fetch: Fetch) -> str:
    parts = urlsplit(url)
    if (parts.scheme != "https" or not parts.hostname or parts.username is not None
            or parts.query or parts.fragment or parts.port not in (None, 443)):
        raise ValueError(f"{label}: expected public HTTPS document")
    try:
        final, body = fetch(url)
        if final != url or not 0 < len(body) <= MAX_BYTES:
            raise ValueError("unexpected URL or document size")
        return body.decode("utf-8")
    except (OSError, HTTPException, ValueError) as error:
        raise ValueError(f"{label}: source unavailable or invalid") from error


class _Releases(HTMLParser):
    """Read visible h3 dates and launch anchors, ignoring script and navigation copies."""

    def __init__(self, parser: str, rules: dict) -> None:
        super().__init__()
        self.claude = parser == "anthropic-release-notes"
        if not self.claude and parser != "openai-changelog":
            raise ValueError("unregistered parser")
        self.rules = rules
        self.dates: dict[str, str] = {}
        self.group = "li" if self.claude else "p"
        self.group_day = ""
        self.month = self.year = self.day = ""
        self.tag = self.text = self.href = self.previous = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self.month = self.year = self.day = self.group_day = ""
        if tag == self.group:
            # Multiple links can share a launch paragraph, never its successor.
            self.group_day, self.day = self.day, ""
        if tag in ("h3", "a") or (tag == "div" and attributes.get("data-variant") == "outline"):
            self.tag, self.text = tag, ""
            self.href = attributes.get("href") or ""
        elif tag in ("li", "p"):
            self.previous = ""

    def handle_data(self, data: str) -> None:
        if self.tag:
            self.text += data
        elif data.strip():
            self.previous = data.strip()

    def handle_endtag(self, tag: str) -> None:
        if tag == self.group:
            self.group_day = ""
        if not self.tag or tag != self.tag:
            return
        self.tag = ""
        text = self.text.strip()
        if tag == "h3":
            pattern = r"([A-Za-z]+) (\d{1,2}), (\d{4})" if self.claude else r"([A-Za-z]+), (\d{4})"
            match = re.fullmatch(pattern, text)
            if match:
                self.month, self.year = match[1], match.groups()[-1]
                self.day = match[2] if self.claude else ""
        elif tag == "div" and not self.claude:
            match = re.fullmatch(r"([A-Za-z]{3}) (\d{1,2})", text)
            self.day = match[2] if match and match[1] == self.month[:3] else ""
        elif tag == "a":
            key = text if self.claude else self.href
            release = self.claude or re.search(r"\breleased$", self.previous, re.I)
            self.previous = ""
            if key in self.rules and release:
                if not self.group_day:
                    raise ValueError("missing date for release group")
                stamp = date(int(self.year), MONTHS.index(self.month) + 1, int(self.group_day)).isoformat()
                if key in self.dates:
                    raise ValueError("ambiguous release")
                self.dates[key] = stamp


def _models(registry: dict, fetch: Fetch) -> list[dict]:
    models = []
    for provider, source in CATALOG["PROVIDER_SOURCES"].items():
        parser, url = source["parser"], source["url"]
        rules = registry[parser]
        releases = _Releases(parser, rules)
        releases.feed(_document(provider, url, fetch))
        releases.close()
        if not rules or releases.dates.keys() != rules.keys():
            raise ValueError(f"{provider}: missing registered launch")
        for key, (identity, tier) in rules.items():
            if provider == "openai" and key != f"/api/docs/models/{identity}":
                raise ValueError("model identity differs from release link")
            models.append(dict(provider=provider, id=identity, tier=tier, availability="unknown",
                               context_window=None, tools=None, traits=[], price_snapshot=None,
                               capability_evidence=None, provider_source={
                                   "url": url, "model_id": identity, "source_date": releases.dates[key]}))
    return models


def _quality(models: list[dict], url: str, fetch: Fetch) -> None:
    host = (urlsplit(url).hostname or "").rstrip(".")
    if any(host == domain or host.endswith("." + domain)
           for domain in ("openai.com", "anthropic.com", "claude.com")):
        raise ValueError("quality: independent source required")
    scores = json.loads(_document("quality", url, fetch), object_pairs_hook=CATALOG["_unique_object"])
    if not isinstance(scores, list) or not scores:
        raise ValueError("quality: expected observations")
    remaining = {(row["provider"], row["id"]): row for row in models}
    for score in scores:
        if not isinstance(score, dict) or score.keys() != {"provider", "id", "date", "quality"}:
            raise ValueError("quality: malformed observation")
        model = remaining.pop((score["provider"], score["id"]), None)
        if model is None:
            raise ValueError("quality: unknown or repeated identity")
        model["capability_evidence"] = dict(reference=url, date=score["date"], quality=score["quality"])


def validate_candidate(markdown: str, today: date, installed_date: date) -> dict:
    """Recheck the publication date against UTC and the locked installed snapshot."""
    payload = CATALOG["validate_catalog"](markdown, today)
    if payload["refreshed"] != today.isoformat() or today < installed_date:
        raise ValueError("candidate is stale")
    providers = {row["provider"] for row in payload["models"]}
    if payload["schema_version"] != 2 or providers != set(CATALOG["PROVIDERS"]):
        raise ValueError("incomplete provider coverage")
    return payload


def build_candidate(today: date, installed_date: date, *, fetch: Fetch = _fetch,
                    quality_url: str | None = None) -> str:
    """Return validated Markdown. The caller owns network policy, locking and publication."""
    try:
        registry = json.loads(REGISTRY.read_text(encoding="utf-8"), object_pairs_hook=CATALOG["_unique_object"])
        parsers = {source["parser"] for source in CATALOG["PROVIDER_SOURCES"].values()}
        if (registry.keys() != parsers | {"version", "quality_url"}
                or type(registry["version"]) is not int or registry["version"] != 1):
            raise ValueError("unsupported source registry")
        registered = registry["quality_url"]
        if quality_url is not None and quality_url != registered:
            raise ValueError("quality: unregistered source")
        models = _models(registry, fetch)
        if registered is not None:
            _quality(models, registered, fetch)
        dates = [row["provider_source"]["source_date"] for row in models]
        dates.extend(row["capability_evidence"]["date"] for row in models if row["capability_evidence"])
        payload = dict(schema_version=2, refreshed=today.isoformat(), evidence_date=max(dates), models=models)
        lines = ["# Model catalog", "", "```json model-catalog", json.dumps(payload, indent=2),
                 "```", "", CATALOG["TABLE_HEADER"], "|---|---|---|---|"]
        lines.extend("| " + " | ".join(row) + " |" for row in CATALOG["tier_rows"](payload))
        markdown = "\n".join(lines) + "\n"
        validate_candidate(markdown, today, installed_date)
        return markdown
    except (KeyError, TypeError, AttributeError, OSError, RecursionError) as error:
        raise ValueError("invalid source registry or evidence") from error
