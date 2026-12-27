# Contributing to Orchestrail

## Change procedure

Start with a spec in the [project knowledge base](../.ai/README.md). Describe
the observable behavior, exclusions and acceptance criteria. Use Discovery
to map the change to its readers and plan tests. During test-first execution,
demonstrate the failure, implement the smallest complete change and rerun the
checks. Request independent validation against the specification before review.

## File shapes

Follow the [coding standards](../.ai/principles/coding.md). Write in English.
Keep the canonical policy in one rule. Give workflows front matter, an invocation,
a guard, ordered steps, explicit stops and a report. Update generated references
from their sources with `python3 -I scripts/gen-docs.py --write`.

## Commits

Use `<type>[(<scope>)]: <imperative summary>` and wrap an optional explanatory
body at 72 columns. Task, subtask and spec numbers are optional. Include no
attribution trailers, internal paths or decision references. Follow
[Git flow](../rules/contract-git-flow.md) and stage explicit files.

## Offline checks

Run these from the checkout root with full Git history, including the original
translations' source blobs. Use disposable homes and projects for tests. The
synthetic license check reads Apache-2.0 text from system common licenses,
pip's bundled dependencies or the bundled `ensurepip` wheel. It downloads nothing.

- `bash scripts/validate-contracts.sh`
- `python3 -I scripts/gen-docs.py --check --root .`
- `python3 -I scripts/check-install.py`
- `python3 -I scripts/check-public-readiness.py`
- `bash scripts/check-spec-draft.sh`
- `python3 -I scripts/check-gen-docs.py`
- `python3 -I scripts/lint-instructions.py`
- `python3 -I scripts/check-lint-instructions.py`
- `python3 -I scripts/check-deploy-skills.py`
- `python3 -I tests/golden-runs.py`
- `bash scripts/validate-contracts.sh --hygiene-only --denylist <file>`

For `--hygiene-only` supply a readable private local pattern file outside the
repository. Keep its contents and matches private. If unavailable, record
`not-verified`. The [release checklist](RELEASE-CHECKLIST.md) explains how to
run these checks against an isolated snapshot.

The [offline workflow](../.github/workflows/offline-checks.yml) runs
`offline-checks` on pull requests and pushes to main. It checks generated
references, installation, readiness, the standalone checks and the offline
golden suite when present. The weekly `full-validator` job runs the contract
validator separately. Run the full checklist for each release candidate.

## Audit method

A reviewer independent of the change follows the [audit runbook](../.ai/context/runbook.md),
records the revision, scope, evidence and limitations in
`docs/audits/YYYY-MM-DD-<slug>.md` and indexes it in [docs/README.md](README.md).
Turn actionable findings into specs with verifiable acceptance criteria.

## Deployment boundary

Never edit deployed copies. Contributors preview with `bash scripts/install.sh --dry-run`.
Maintainers use `bash scripts/sync.sh` for live deployment after validation.
Run installation tests in disposable homes to protect existing harness settings.
