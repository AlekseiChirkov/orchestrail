# Optional features

The state column tracks the owning specification. An archived specification
means `delivered`. An active specification with implementation evidence means
`partial`. A feature without an implementation is `planned`. Check runtime
availability separately before relying on a feature.

| Feature | State | Prerequisites | Enable | Without it | Disable and resume | Evidence |
|---|---|---|---|---|---|---|
| Native logging hooks | delivered | Claude Code and a registered project | Run `bash scripts/install-hooks.sh install` in the checkout | Prompt logging records approximate steps | Disable both owned hooks with `bash scripts/install-hooks.sh uninstall` and resume with `install` | `.ai/specs/completed/004-hook-based-logging.md` `hooks/log-step-hook.sh` |
| Git rails hook | delivered | Claude Code, registered project and readable checkout | Run `bash scripts/install-hooks.sh install` | Apply the Git rules manually | Disable both owned hooks with `bash scripts/install-hooks.sh uninstall` and resume with `install` before relying on enforcement | `.ai/specs/completed/007-harness-git-rails.md` `hooks/git-rails.sh` |
| Model catalog and selection | delivered | Python 3.11+ and trusted `ORCHESTRAIL_HOME` | Use `/discovery-select-model` with a local input | Stay in the current session where allowed. Stop if a required choice cannot be verified | Disable optional refresh by withholding network access and resume through authorized `--refresh` | `.ai/specs/completed/005-model-catalog-cache.md` `scripts/model-catalog.py` |
| Usage telemetry | delivered | Explicitly selected private usage sources | Normalize selected inputs with `scripts/usage-telemetry.py` and analyze the resulting bundle | Leave absent counters unknown | Disable by omitting usage analysis and resume with a new explicit selection | `.ai/specs/completed/006-cost-and-duration-telemetry.md` `scripts/usage-telemetry.py` |
| Exact run timing | delivered | Explicit run files with correlated hook intervals | Run `bash scripts/run-log-timing.sh FILE` | Report approximate or unavailable timing where coverage is missing | Disable by skipping interval analysis and resume by supplying covered files | `.ai/specs/completed/004-hook-based-logging.md` `scripts/run-log-timing.sh` |
| Stack profiles | delivered | A project and a supported profile | In your project run `bash "$ORCHESTRAIL_HOME/scripts/setup-new-project.sh" --profile python-fastapi` | Use the neutral standards | Disable selection for a new project by omitting the flag and resume by rerunning setup with the profile. Omission preserves existing selections | `.ai/specs/completed/022-public-installer-and-profiles.md` `profiles/python-fastapi/profile.json` |
| Generated references | delivered | Python 3.11+ and the source tree | Run `python3 -I scripts/gen-docs.py --write` | Read the workflow and rule sources directly | Disable local regeneration by skipping writes and resume with `--write`. Sync still checks freshness | `.ai/specs/completed/021-generated-reference-docs.md` `docs/reference/manifest.json` |
| Golden runs | delivered | Python, Git and pytest for offline fixtures | Run `python3 -I tests/golden-runs.py` | Record missing evidence. Live model calls need separate authorization | Disable optional comparisons by skipping them and resume with the offline suite | `.ai/specs/completed/012-golden-run-tests.md` `tests/golden-runs.py` |
| State tool | delivered | A task with a structured progress block | Read the current revision with `scripts/state-tool.py get` before editing | Follow the manual fallback in section 11 of USAGE | Disable helper writes by using the manual protocol and resume with a fresh read and validation | `.ai/specs/completed/009-state-tool.md` `scripts/state-tool.py` |

## Cost and usage figures

- `subscription billing` means the actual subscription charge for its billing period.
- `API-equivalent` estimates what the recorded usage would cost at specified API rates.
- `unknown` means the evidence is missing. Never substitute zero.
- `measured` identifies an observed value or savings against a recorded baseline.
- `hypothetical` identifies a projected scenario with explicit assumptions.

## Capability declarations

The [harness matrix](harness-matrix.md) distinguishes declared support,
installation result and checkpoint coverage. A supported hook may be absent.
Even an installed hook may miss a checkpoint. Verify the active session and
use the fallback for each uncovered step.

## Platform support

Linux local filesystems are verified for the release procedure. macOS is a
design target for that procedure and remains unverified for this release.
See [platform prerequisites](USAGE.md#4-initial-setup-new-machine--standalone-project)
for the separate macOS 26 host baseline and the Linux-only test runner.
