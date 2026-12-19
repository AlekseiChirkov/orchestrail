# Offline model catalog

These examples group model IDs by tier. Verify availability and execution support in the active session. Quality and prices are unknown.

```json model-catalog
{
  "schema_version": 2,
  "refreshed": "2026-12-19",
  "evidence_date": "2026-03-17",
  "models": [
    {
      "provider": "anthropic",
      "id": "claude-haiku-4-5-20251001",
      "tier": "light",
      "availability": "unknown",
      "context_window": null,
      "tools": null,
      "traits": [],
      "capability_evidence": null,
      "price_snapshot": null,
      "provider_source": {
        "url": "https://platform.claude.com/docs/en/release-notes/overview",
        "model_id": "claude-haiku-4-5-20251001",
        "source_date": "2025-10-15"
      }
    },
    {
      "provider": "anthropic",
      "id": "claude-sonnet-4-6",
      "tier": "standard",
      "availability": "unknown",
      "context_window": null,
      "tools": null,
      "traits": [],
      "capability_evidence": null,
      "price_snapshot": null,
      "provider_source": {
        "url": "https://platform.claude.com/docs/en/release-notes/overview",
        "model_id": "claude-sonnet-4-6",
        "source_date": "2026-02-17"
      }
    },
    {
      "provider": "anthropic",
      "id": "claude-opus-4-6",
      "tier": "frontier",
      "availability": "unknown",
      "context_window": null,
      "tools": null,
      "traits": [],
      "capability_evidence": null,
      "price_snapshot": null,
      "provider_source": {
        "url": "https://platform.claude.com/docs/en/release-notes/overview",
        "model_id": "claude-opus-4-6",
        "source_date": "2026-02-05"
      }
    },
    {
      "provider": "openai",
      "id": "gpt-5.4-mini",
      "tier": "light",
      "availability": "unknown",
      "context_window": null,
      "tools": null,
      "traits": [],
      "capability_evidence": null,
      "price_snapshot": null,
      "provider_source": {
        "url": "https://developers.openai.com/api/docs/changelog",
        "model_id": "gpt-5.4-mini",
        "source_date": "2026-03-17"
      }
    },
    {
      "provider": "openai",
      "id": "gpt-5.4",
      "tier": "standard",
      "availability": "unknown",
      "context_window": null,
      "tools": null,
      "traits": [],
      "capability_evidence": null,
      "price_snapshot": null,
      "provider_source": {
        "url": "https://developers.openai.com/api/docs/changelog",
        "model_id": "gpt-5.4",
        "source_date": "2026-03-05"
      }
    },
    {
      "provider": "openai",
      "id": "gpt-5.4-pro",
      "tier": "frontier",
      "availability": "unknown",
      "context_window": null,
      "tools": null,
      "traits": [],
      "capability_evidence": null,
      "price_snapshot": null,
      "provider_source": {
        "url": "https://developers.openai.com/api/docs/changelog",
        "model_id": "gpt-5.4-pro",
        "source_date": "2026-03-05"
      }
    }
  ]
}
```

| tier | anthropic model id | openai model id | relative cost |
|---|---|---|---|
| light | claude-haiku-4-5-20251001 | gpt-5.4-mini | claude-haiku-4-5-20251001=unknown; gpt-5.4-mini=unknown |
| standard | claude-sonnet-4-6 | gpt-5.4 | claude-sonnet-4-6=unknown; gpt-5.4=unknown |
| frontier | claude-opus-4-6 | gpt-5.4-pro | claude-opus-4-6=unknown; gpt-5.4-pro=unknown |
