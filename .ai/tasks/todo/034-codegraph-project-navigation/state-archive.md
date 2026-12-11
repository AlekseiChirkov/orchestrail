# state-archive — 034-codegraph-project-navigation

Archived after discovery: complete.
Read by Validation-phase workflows when full context is needed.
Do not edit manually.

## Archived Task Analysis

### Goal
Make CodeGraph available automatically for applicable project work in Claude Code and Codex. Keep data local and root-specific, enforce the active scope and fall back to direct search when the graph cannot reliably answer.

### Affected Parts
- Verified release provisioning, scope and source projection, cache generation and writer lifetime, and the direct navigation helper.
- Harness instructions and existing managed deployment, including live and staged environments with no project registration.
- Deterministic safety fixtures, real artifact matrix, fresh-session traces and a paired discovery benchmark.

### Codebase Analysis
- `harness/claude/always-on.md` and `harness/codex/always-on.md` ship the existing search instructions. Use their global delivery surface and keep direct tools available.
- `scripts/sync.sh` owns contract preflight, staging and the transition to deployment. `scripts/deploy-skills.py` assembles global instructions and binds installed objects in its ownership plan.
- `scripts/check-deploy-skills.py` is the isolated deployment acceptance entry point. `scripts/validate-contracts.sh` has a frozen check inventory.
- `scripts/delivery-session.py` and `scripts/delivery_state.py` verify readiness and hold the common-directory exclusion lease for a live writer.
- Files read: 8/12 (6 entry-points, 2 deeper).

### Open Questions
None affecting product intent. A live Codex model-selection prerequisite is tracked in Model Selection.

## Archived Solution Design — Variants
- A: Build a private projection from descriptor-verified inputs. Reuse complete cache generations and verify physical root identity and source equality before serving results. Native permission boundaries remain in effect. It makes portable path control and external index placement straightforward. Copying admitted source costs storage and requires careful synchronization.
- B: Confine the provider against each original root with native OS-specific controls and a separate cache-binding layer. It avoids source copies but relies on different runtime controls and needs a supported out-of-root binding beyond the evaluated direct CLI directory override.

## Archived Solution Design — Rejected
- Native per-host confinement needs additional platform-specific dependencies and still leaves external cache binding unresolved for the evaluated CLI.

## Integration replay history

The original staged stack was based on `341b25fe739bd227446ba6cb04fd19b997cba303`. After parallel integration, the reviewed commits were replayed in test-first order onto `62e40e28a460d0a6e46d05ab1c340b660774f241`. The earlier hosted branches and drafts preserve the original review trail. A restarted host removed the first temporary worktree. The unpublished acceptance commits were restored byte for byte from retained writes and verified against the original Git object IDs. Earlier test receipts document historical observations. The recovered local platform and benchmark aggregate matches SHA-256 992a2ec567faff0332876c56b43ee39d005f1a0576e03a6de6a291777fb70f08. Final verification uses the new combined revision.

| Original commit | Replayed commit |
| --- | --- |
| `1851edaf3cc570ec9ffbd4ac4656566ad51f7822` | `77dcfb7a2dd83133fbbc67234047f9ea3aa22065` |
| `e4796f34d9b678e54f2935fcfdf9744c43f8b456` | `6ac0cd942fc2ac9e74f127759efea9fef66c0c95` |
| `dd10c91671a30d4748bf341003302fe5cf72189b` | `3f90deaf6497d196af2e6e2b6aa575df756f7b7d` |
| `5281d6d7681ed6c414151294588b55da4e23305f` | `f65eea2f7329029945b79f8c45b8a462103ca802` |
| `3247d9c4a4814bcd741c5fd45c50608f1bbde856` | `6737d62164d9755131d5263965bac7e1a0c65029` |
| `315d9284780a60deae512e5bd88edd6afd345f7f` | `6447293287b519e89d1f3cb0eb2cd76b3ab6e248` |
| `e5d77a06366fc4330b4250fff1f7a373ebe8a6dc` | `5849ade62ec7e6b76fd9902c4e3e7e40202ed8a4` |
| `76b170cd474a749ec7a41a595130d0007664fc8a` | `8c57715c5e84d02d1e6390d73d3ffc1204d62589` |
| `880544adf9ddea55dcc6a9a8618e266b3b68a5e8` | `8247e8d3d131fd88d3ffee90db5887d46379f3fb` |
| `85ea4bd0112c0ac12ad43af256b7633f43c96b4e` | `6979931dbd7654485076d04bb9fe07ae8a4cb9dd` |
| `ca0c9378723712fcb5127ed6a197bc50cc0f9807` | `7572a7bfc179e4e04de15a27b2928822e43330c4` |
| `ac98aacdd7e2b6aa54abaabec87eb9e7bdc57ab6` | `360368c81c00839d4eed9246cef7961a62e42941` |
| `01ac75c15fad9b351f25db9d4affa559bed5cf2a` | `06836c65dbd05e0dadd7a1f133aa7afca6ee7bd4` |
| `8c69be940b049610f3559c15029549c8160dbc22` | `db088ba1ffccf47aa9cb8a06705291c58e4db4b7` |
| `571011d8c7a9c2055bb549f15c548889bad86b89` | `bbdb26ff80a61a69da65f7dc5dd2fcb74d3503c5` |
| `698d0db47146698d72bd211364838d83c69d2ceb` | `32a3294e42fd6b0adfde782981709679f6b45bcf` |
| `c080bbfa2e2d5eb16eeb3333669db30cde1cc49b` | `49666d7784632227c438b7896570cd502ac393e3` |
| `ff534d0d3debff836b0304ec9554dd9a8d83bdcf` | `22dace015fb0c69b3873f3239bf2868e24b75def` |
| `f081410af202ac43a710d53df871aaeba31acd56` | `fe53deb673c84a32f5ded0ce7c5d174edb4e448e` |
| `33c9d2f215bef74944f0d71c2b4576e44d0ce4e2` | `d1fe2c20f59036cf0e020acfb10faace1861109c` |
| `558cd4f276ea0e3e008803662690ba29b9e75d3a` | `ca484fcc4618ca9ab6823a0b9c17d52d96f11e00` |
| `11d232b1da049fd175c526edd0c1f0a41abf0152` | `cede371a348e4100689324a2378ed9e063d85eca` |
| `df98864efee054736604d3a3a29bcdbd6f439039` | `7435f1cb7e755910fc1c7e32d0c7a123e1ba1fab` |
| `14ab2740118ebf2c4d73498e7e8fd2cdc0d1f4c5` | `bbe2d9c0a844d39954f336a1d9c06c8ab03cbfbb` |
| `b3f6b54b471ea58e2ebf1c5bf078833d68370d6c` | `8db69c91e28fb70f33bfb2aeba3a5a16c3adb113` |
| `6784ec0afc7cbeee4dc217cb8da0a2afbb69a958` | `8110c79a2235413c5cafc03c223d023072594869` |
| `d08e600557e8c1c4ea20919b7bdc8b255596d401` | `9db399d68c236d58a09930aedcc64afde9bf34b5` |
| `356c5f39cd36be7351dd97630b8e626c1fdf7803` | `138e8e2e236e8d8d9e9ee668554a036a5215efb5` |
| `9af8544f0a4da7757f3726fc2b4bd25a6d4128fa` | `cbfd99fc7334d7a38b83a89202882e5e5ca5e99b` |
| `caf4b5afdb23c82456b4e4d8b5b5b4990ca84d41` | `f0855e64486ca5bb1a655b57a978c77c8a967800` |
| `55307f08d84d688b219690f30f365b2530b8494f` | `f8556f754e264171501f65abf6144d9f0778062b` |
| `cff1a07fd0c946d357e4819a4948a9ea1ca34e6c` | `d2106cf85611287cf3ba5cb49a490422600ae879` |
| `22e5291fea8e18ff4e24b5afeb506a203ed3f4d5` | `e177fdebb3776ad2c9921327525390342c821a2a` |
| `c4ef25b82f175d5cfef48fcf66e2e9dd6633d91b` | `e3f4860882a516babdb3206e47ef250d99249bfe` |
| `1aeca872a89d35d16590459f44405eac335de224` | `31a08f26c96418021189734c7891af95aa85e10c` |
| `ea87b6dc6e620732d3977c81627c180caa262f61` | `fef00d23d4f8ca76c24e24dfe148d1d33da994e0` |

Earlier hosted review records: #295, #297, #300, #302 and #306.

Acceptance history: `ac8429c4e9f6ff1fa26f564bbbe457305225ec87` → `4f9e41072d147c8be65fceef70d6bf45b36a26fb`.

Acceptance history: `9bc55408dc0035d1744c845054eeae049b3a781d` → `67d0408bdeb7adfc7f14200660f2674931662b7c`.

Acceptance history: `a44c13f260f653dc97ad509172c5fc4dee689c72` → `ce3aad86a9b102df844d50eecd600ffd4f8f8f36`.

Acceptance history: `dcdc4996a45591291d3710ee106b37783951997a` → `d3022803979c9b7cf2df5ac998011f0450c65927`.

Acceptance history: `1e03672e3beeec0a3a6365f49b238b52c22e3c9f` → `2e2ff20598bd12448968b037028969a1c95443fc`.
