# Release checklist

Use this procedure for each integrated candidate. Preparation grants no
authority to change repository settings, run paid evaluations or publish.

Use a clean checkout with full Git history and Python 3.11 or later. Follow
the [offline prerequisites](CONTRIBUTING.md#offline-checks), then run
`bash scripts/release-check.sh` from the repository root.
It checks a pinned local snapshot and prints an evidence table. Exit 0
requires RC-01 through RC-08 to pass. Exit 1 means incomplete or failing
checks, 2 means invalid invocation and 3 means a missing runtime prerequisite.
After interruption retry with fresh scratch. Complete the manual and owner
items separately. Use only `pass`, `fail`, `not-verified`, `blocked` or
`owner-decision-pending`.

| Item | Subject | Kind |
|---|---|---|
| RC-01 | Record `git rev-parse HEAD^{commit}`. Require unchanged HEAD and successful empty `git status --porcelain=v1 --untracked-files=all` before and after the checks | automated |
| RC-02 | `bash scripts/validate-contracts.sh` | automated |
| RC-03 | `python3 -I scripts/gen-docs.py --check --root .` | automated |
| RC-04 | `python3 -I scripts/check-install.py` | automated |
| RC-05 | `python3 -I scripts/check-public-readiness.py` | automated |
| RC-06 | Run `bash scripts/check-spec-draft.sh`, `python3 -I scripts/check-gen-docs.py`, `python3 -I scripts/lint-instructions.py`, `python3 -I scripts/check-lint-instructions.py` and `python3 -I scripts/check-deploy-skills.py` in order | automated |
| RC-07 | `python3 -I tests/golden-runs.py` offline suite | automated |
| RC-08 | Public hygiene with `bash scripts/validate-contracts.sh --hygiene-only --denylist <file>` | automated |
| RC-09 | Verify one complete onboarding measurement for this candidate | manual |
| RC-10 | Verify a separately authorized successful [release golden run](GOLDEN-RUNS.md) for this candidate | owner |
| RC-11 | Verify at least one approving pull-request review is required on the default branch | manual |
| RC-12 | Verify direct pushes to the default branch are prohibited, including administrator and other bypasses | manual |
| RC-13 | Verify the workflow exists and the default branch requires the `offline-checks` status check | manual |
| RC-14 | Verify Apache-2.0 `LICENSE` and owner-supplied copyright-holder wording for the specific version | owner |
| RC-15 | Verify explicit owner authorization of the specific version and tag | owner |
| RC-16 | Publication requires separate explicit owner authorization for the specific version | owner |

RC-01 fails on any error, dirt or revision change. For RC-02 through RC-08
require exit 0 for every command. Other results fail except that an unavailable
snapshot leaves dependent checks `not-verified`, as does a missing RC-07 suite
or exit 3 for unavailable pytest.

For RC-08 pass `--denylist <file>` to the release checker or set
`ORCHESTRAIL_HYGIENE_DENYLIST`. Otherwise it looks for
`$XDG_CONFIG_HOME/orchestrail/hygiene-patterns.txt`, defaulting to
`~/.config/orchestrail/hygiene-patterns.txt`. An explicitly empty variable
disables fallback. A missing, nonregular or unreadable private file means
`not-verified`. Never publish patterns, their source path, matches or raw output.

RC-10 stays `owner-decision-pending` until separately authorized. After approval
record `not-verified` for missing evidence, `fail` for unsuccessful evaluation
or `pass` for verified success. Offline fixtures alone cannot establish success.

## Default branch verification

For each of RC-11, RC-12 and RC-13 substitute the actual identifiers in both
read-only commands below. Inspect effective protection and active rules in an
authorized session. Record the UTC observation time, branch and relevant
evidence without credentials.

- `gh api 'repos/{owner}/{repo}/branches/{branch}/protection'`
- `gh api 'repos/{owner}/{repo}/rules/branches/{branch}'`

For bypass details use `gh api 'repos/{owner}/{repo}/rulesets/{ruleset_id}'`
or an authorized read-only settings view. Mark each requirement `pass` only
when confirmed. An observed missing requirement or prohibited bypass is
`blocked`. An unreadable setting, service error or ambiguous result is
`not-verified`. A missing workflow alone makes RC-13 `blocked`. Local results
cannot establish a required remote check.

## Onboarding procedure

Use a fresh HOME and XDG directories, a fresh clone at the candidate commit
and a stopwatch. Follow the [README](../README.md) through the first Discovery
command. Stop when ready to issue it. Do not start a live model run for timing.
Measure wall-clock minutes, distinguishing prerequisite preparation and waits
from the ready-environment target. Record actual versions and all fields below
in a two-column table in `docs/audits/YYYY-MM-DD-onboarding-measurement.md`.

| Field | What to record |
|---|---|
| Candidate commit | Full lowercase 40-character commit hash |
| Recorded on | UTC date in YYYY-MM-DD format |
| Operating system | Name and version |
| Shell | Name and version |
| Python | Interpreter version |
| Git | Git version |
| Harness and version | Selected assistant and version |
| Environment | Fresh `HOME` and XDG directories, fresh clone |
| Prerequisites ready (minutes) | Time to prepare tools |
| Install (minutes) | Preview and installation |
| Project setup (minutes) | Initialize the project and prepare the spec |
| Waiting for external access (minutes) | Actual waiting time |
| Total to first Discovery command (minutes) | Stopwatch elapsed time from the ready environment |
| Blocking dependencies | List or `none` |
| Target 15 minutes | `met` or `not met` with the cause of a miss |

Enter times as nonnegative numbers in minutes without unit suffixes. Use
`met` for a total of 15 minutes or less. For longer runs, write `not met` and
the cause in the same cell. Commit the measurement alongside the report.
RC-09 passes with one complete measurement even if the target was missed.
Record `not-verified` if measurement is unavailable. Leave no empty fields.

## Release sequence

1. Check the integrated candidate C on the first-parent history of
   `refs/remotes/origin/main` (use `refs/heads/main` only if the remote ref
   is absent). Record the evidence below in a separate audit-only commit R
   on main. Missing main provenance blocks verification.
2. RC-14, RC-15 and RC-16 each remain `owner-decision-pending` until the
   owner explicitly authorizes that action for the specific version. The
   owner must confirm no employer or third party holds rights and supply
   the exact holder line before preparing the license. Keep drafts and
   placeholders outside committed trees.
3. After authorization, the owner controls a new release-preparation commit.
   Update `VERSION`, `LICENSE`, the post-release tag in [USAGE section 4](USAGE.md#4-initial-setup-new-machine--standalone-project)
   and the prior release expectations in `scripts/validate-contracts.sh`
   and `scripts/release_public.py` together. Update the version, license and
   tag checks for the authorized candidate. Register changed expressions
   and renew affected validator pins. Repeat all checks and
   evidence collection on this new candidate C. Require RC-01 through RC-15
   to pass. RC-16 stays `owner-decision-pending` in the pre-publication report.
4. Verify R differs from C only under `docs/audits/`. Before tagging, check
   out the exact R hash and rerun `bash scripts/release-check.sh`. Retain
   the result outside the tagged tree. Missing or failed checks block tagging.
   Carry manual and owner evidence forward only across that verified audit-only
   change. The owner controls tagging R and subsequent publication.

### Candidate report

Use `docs/audits/YYYY-MM-DD-release-candidate-<version>.md`. For either report
or measurement, match the date to `Recorded on`. If another candidate occupies
the path, append `-<candidate hash>` before `.md`. Measurement names collide
across versions on the same date. Never overwrite, rename or duplicate records.

Start with `Candidate commit: <40 lowercase hex>`, `Intended version: <major.minor.patch>`
and `Recorded on: <YYYY-MM-DD>` on separate lines. Follow with
`| Item | Status | Evidence |`, the separator `|---|---|---|` and all sixteen
rows in order. Supply one status and nonempty evidence per item. Keep each
row on a single line without additional pipe characters. End with `Verdict: ready` only if RC-01 through
RC-15 all pass, otherwise `Verdict: not ready`. Follow with `Blocking items: `
and every nonpassing item through RC-15 in ascending comma-separated order,
or `none`. Publication follows the verdict.

For passing RC-14 and RC-15 evidence, use one single-line JSON object per
cell with exactly the string fields `decision_ref`, `date` and `version`,
plus `holder_line` for RC-14 only. An authorized maintainer verifies the
separately retained approvals at those references. Require valid UTC dates,
matching intended and candidate versions, and the corresponding artifacts.

Check the [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0.txt)
from the title through `END OF TERMS AND CONDITIONS`. Collapse ASCII whitespace
runs to single spaces and trim the ends. Require SHA-256
`59d8f0ba87ad9a2f1a431123c8d16646e5b89ba53653e818f16d136d77263c99`.
Only the exact approved non-placeholder holder line may follow as nonblank text.
