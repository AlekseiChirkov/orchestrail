# Offline usage normalization

The offline normalizer reads only the ordinary files explicitly listed in a source selection. It never searches for other exports or publishes to the shared usage store. Invoke it with:

```sh
USAGE_TELEMETRY_CONFIG=/absolute/private/config.json \
  python3 scripts/usage-telemetry.py normalize \
  --profile PROFILE_ID --input-manifest /absolute/selection.json | trusted-consumer
```

The configuration is an explicit operator trust decision. It must be a regular file owned by the current user with mode `0600`, accessed without symlinks. Keep it and its parent directories private. It has this structure:

```json
{
  "schema_version": 1,
  "profiles": [{"profile": {}, "sha256": "PROFILE_CANONICAL_SHA256"}],
  "owner_scope": {"owner_kind": "task", "owner_id": "sha256:OPAQUE_OWNER_ID"},
  "project_identifier": "PRIVATE_PROJECT_IDENTIFIER",
  "provider_identifier": "PRIVATE_PROVIDER_IDENTIFIER",
  "run_id": "RUN_ID",
  "key_hex": "PRIVATE_HEX_KEY"
}
```

Replace `profile` with a complete validated source profile and its digest with the lowercase SHA-256 of its canonical JSON bytes. The helper also requires that digest to appear in its built-in reviewed public-profile list. The initial list contains only the public synthetic test format; other formats require an explicit review of every serialized profile field and its semantics before their digest is added. The configured profile ID and version must match the selection; ambiguous IDs and mismatched digests are rejected. The operator must independently establish the profile's provenance and applicability before trusting it: a matching digest establishes consistency, not authenticity. Likewise, matching the configured owner scope authorizes the selection but does not prove attribution. Set `key_hex` to at least 32 randomly generated secret bytes encoded as lowercase hex. Store the key locally and never place it, the configuration, or the input selection in the shared usage store. Reusing the same key gives stable domain-separated opaque identifiers; changing it changes those identifiers.

Set `run_id` to the existing lifecycle run identifier: exactly eight lowercase hexadecimal characters. The helper does not verify that this identifier proves ownership or that the run exists.

The manifest declares source paths, digests, observation time, attribution and all required byte and record limits. The helper verifies the profile, scope and limits before opening source files. Invalid containers produce no bundle; invalid individual records are omitted and recorded as sanitized partial diagnostics. The complete canonical bundle is emitted to standard output only after validation and normalization. Standard output must be a pipe or socket; file and terminal output are rejected. The former `--output FILE` interface is no longer supported. Errors intentionally omit local paths and payloads.

The helper does not create output files. The receiving process is responsible for preserving the bundle and for any atomic installation; it must keep its output outside the shared usage store. Only the logging producer may publish there. This boundary does not prevent a caller or receiving process from independently writing or redirecting data into the store. A shell may create or truncate a redirected file before the helper starts, so do not redirect standard output directly to a file. A broken pipe can leave the receiver with partial bytes; consumers must check the helper's exit status and validate the complete bundle before using it.

## Publishing authorized bundles

Publication requires an independent authority. The bundle author and the local configuration key cannot authorize the bundle themselves. This repository verifies permits but does not supply or deploy the external authority that reviews sources and issues them. Without that authority, publication fails closed and returns no acceptance receipt. The existing lifecycle logger continues to exit successfully when publication is unavailable.

An administrator must install the authority's RSA SubjectPublicKeyInfo public key in PEM format under `/etc/orchestrail/usage-authorities/`, with a filename ending in `.pem`. The file and every directory from `/` must be owned by root and must not be writable by the group or others; symbolic links are rejected. Keep the signing key outside the bundle author's control. A root-owned public key outside this registry is not an authority registration.

Set `USAGE_TELEMETRY_AUTHORITY_KEY` to the registered public-key path before `run-start`. The producer records its fingerprint for that run. The active run's project must match `project_identifier` in the private configuration; the configuration and bundle must name the same run. For a run-scoped owner, `owner_id` is the domain-separated keyed identifier derived from the registered run ID. A different key, run, owner, project, profile or bundle is rejected. Ordinary publication requires an active run. An independently authorized late import can publish after closure.

The independent authority must verify the selected sources and the normalized bundle before it signs a permit. It signs the following canonical JSON object, excluding the `signature` field, prefixed with the bytes `orchestrail:usage-authority:v1` followed by one NUL byte:

```json
{
  "schema_version": 1,
  "kind": "usage_authority_permit",
  "bundle_sha256": "CANONICAL_BUNDLE_SHA256",
  "profile_id": "PROFILE_ID",
  "profile_version": "PROFILE_VERSION",
  "run_id": "RUN_ID",
  "scope": {"owner_kind": "run", "owner_id": "sha256:OPAQUE_OWNER_ID"}
}
```

Sign using RSA PKCS#1 v1.5 and SHA-256, then add the signature as a lowercase hexadecimal `signature` field and save the resulting permit in an explicitly selected, current-user-owned `0600` file. The permit contains no source paths or raw source content. A signature verifies the authority's approval of this exact bundle and scope; it is not a substitute for the authority's independent source verification.

Provide `--provenance-fd N` with an inherited writable pipe or socket descriptor distinct from standard output to receive the canonical provenance object. A trusted consumer must persist both streams in private files only after checking the normalizer's exit status. Either stream can be incomplete on an I/O failure; do not use either unless the command succeeds. The provenance file must be owned by the current user with mode `0600`. Its MAC checks consistency with the local configuration, but cannot by itself establish independent provenance. With the registered key and a separately issued permit, invoke publication as follows:

```sh
ORCHESTRAIL_USAGE_MODE=on \
USAGE_TELEMETRY_CONFIG=/absolute/private/config.json \
USAGE_TELEMETRY_PROVENANCE=/absolute/private/provenance.json \
USAGE_TELEMETRY_AUTHORITY_KEY=/etc/orchestrail/usage-authorities/authority.pem \
USAGE_TELEMETRY_AUTHORITY_PERMIT=/absolute/private/permit.json \
  bash scripts/log-step.sh usage-ingest --manifest /absolute/private/bundle.json
```

On macOS, use an APFS usage store. The final publication directory must be
owned by the publisher, block group and other writes, and have no extended ACL.
The publisher unlinks its empty staging file before writing and clones the open
file into the digest address atomically. The filesystem must support exclusive
installation. Protect the store from other writers using the publisher's UID.

Active publication is authorized when its registered scope is checked. A publication already in progress may finish installing its immutable bundle after the run closes; if closure is detected, it returns no receipt. Closing a run does not wait for an in-progress installation. A new publication started after closure requires an explicitly authorized late import.

RSA verification uses the Python standard library. Ed25519 verification additionally requires the optional `cryptography` package. An unregistered key, invalid permissions, a missing permit or an invalid signature produce no receipt and no publication. Publication does not reread the selected source files or search the run history.



## Disable, resume and recover

Collection is off by default. Set `ORCHESTRAIL_USAGE_MODE=off` or omit it to disable publication; leave the existing usage store and lifecycle files intact. Legacy lifecycle logging remains available without the optional usage dependencies. To resume, set the mode to `on` for an eligible run and use the same private configuration, explicitly selected source and independently authorized permit. Disabling collection does not fill gaps or change earlier evidence.

An absent receipt is not a confirmed rejection: installation may have completed before the response was lost, or the run may have closed while installation was in progress. Retain the exact canonical bundle bytes, provenance, configuration and authority permit. Once the cause is understood, retry publication with those exact bytes and the same authorization; an already installed identical bundle is recognized as a duplicate. Do not regenerate the observation time or invoke a model for recovery. If the run has closed, use the separately authorized late-import path with `--late-certificate` and the registration authority key. A confirmed validation or authorization rejection requires correcting the cause and obtaining any required new authorization; do not treat a missing response as proof of rejection. Never overwrite accepted evidence.

Pricing uses explicitly selected, independently supported price evidence. Preserve the original scenario and inputs when updating rates; use a new scenario for changed prices, and leave unavailable prices unknown. API-rate estimates are distinct from subscription charges. Token and price coverage must be reported separately; a receipt does not establish completeness or pricing accuracy.

## Offline retrospective reports

The `analyze` command takes an explicitly selected corpus manifest, a matching
scenario ID, and an independently signed analysis authority and trusted key.
It emits a deterministic tar archive containing `report.json`, `report.csv`,
and `report.md` to standard output, which must be a pipe or socket. The
analyzer itself does not publish files. A separate publisher invokes the analyzer
and waits for successful completion before installing the complete archive.
A broken pipe or other write failure can leave a partial archive; the caller must
discard it unless the command succeeds and the archive validates.
Inputs are hash checked and bounded by the manifest cutoff; unavailable evidence
remains unavailable in the report.

Cumulative intervals remain separate from response token and cost totals. A
selected interval is evaluated only when independent first-observed timestamps
are supplied for its wrapper and each nested evidence object, all at or before
the corpus cutoff. The existing interval, snapshot, boundary, inventory and
privacy authorizations are also required. Missing or late evidence is excluded.

The separate `usage-report-publish.py` command requires `--directory-fd FD`,
`--name NAME`, `--protected-directory-acknowledged`, and the same corpus,
scenario, authority and authority-key options as `analyze`. It invokes the
analyzer itself; an arbitrary incoming pipe is not accepted. It validates the
entire archive, regenerates all three formats from the JSON, and
refuses truncated or inconsistent input. It writes to an unnamed file and
installs the complete archive atomically at an unused name. Linux uses an
anonymous file and a no-replace link. On macOS, use APFS and the same
owner-controlled, ACL-free destination requirements as usage publication.
An exact retry succeeds. Different existing content is a conflict. A producer
failure prevents publication even if it emitted a complete archive. Exit code 2
indicates invalid or unsupported input. Exit code 3 indicates a read or write
failure. An installation followed by a failure can leave a complete archive.
Retrying the exact bytes resolves that uncertainty. If the filesystem lacks the
required native operation, publication fails.

The acknowledgement enables publication only for a protected deployment; it
does not itself enforce protection. The directory descriptor is an explicit
trust boundary: the operator must supply
a directory outside shared usage storage and prevent all concurrent mutation or
relocation of it and its ancestors, including by processes with the same UID.
The consumer checks the location but cannot make that concurrency guarantee.
The operator must also protect published files against later modification or
deletion; the consumer alone does not provide durable filesystem immutability.

## Current warnings and owner delivery

Status is an offline, read-only proposal based on explicitly selected current-owner evidence. It emits the complete result to standard output, which must be a pipe or socket; regular files and terminals are rejected. A trusted consumer may persist the captured result in a private file only after checking the command succeeds. The authorized orchestrator may apply it with `owner-deliver --state STATE --owner-authority AUTHORITY --proposal STATUS_OUTPUT`; omit `--proposal` to retry pending deliveries. The private authority is a current-user-owned `0600` JSON file with `schema_version: 1`, `kind: "warning_owner_authority"`, `owner_scope`, and `destinations`: a list of `{ "scope": { "owner_kind": ..., "owner_id": ... }, "path": "/absolute/path" }` entries. The owner selects each exact scope and note destination independently of the proposal. The command emits a JSON warning list with scope, metric, delivery state, and the recorded crossing measurement, threshold, and completeness when available; include this list in the final run report, including pending entries. Older warning records without those details remain explicitly unavailable.

Owner delivery also requires standard output to be a pipe or socket before any state or note change. State and note destinations resolving inside shared usage storage are rejected before delivery. The operator must protect each selected state and note directory and every ancestor from mutation or relocation by other processes, including same-user processes; path checks and a declaration of intent cannot enforce that protection. The authorized orchestrator is the sole state owner. All processes acting for that owner and all note writers must cooperate with the delivery advisory locks and protect their directories. Metadata checks detect some external changes, but filesystem replacement is not an atomic compare-and-swap and cannot exclude a same-user writer that ignores those locks. Delivery is best-effort and never changes the collection segment.

## Delivery reports

`/retro --delivery` reports the known cost and the independently accepted results of one closed delivery. The mode is optional. It reads only the inputs that you name, collects nothing and never changes a run log. [The workflow](../workflows/retro.md#delivery-report) holds the route: `check` verifies the arguments, the binding, the authority, the evidence and the store, then the retrospective loader selects the exact runs, then `publish` verifies everything again and saves the report. Filters by date, pipeline or number are rejected before any file is opened.

### Prepare the private inputs

The route needs Bash 5.1 or later, `jq`, Python 3.11 or later and the other [required tools](USAGE.md#4-initial-setup-new-machine--standalone-project). Prepare one binding, one to 64 evidence files and one authority. The command applies these rules:

- Every input is a regular file of the current user with mode `0600`, exactly one name and at most 1 MiB. Name it by its absolute physical path: a symbolic link anywhere in the path is rejected, `/tmp` on macOS included.
- Keep the inputs outside every log store. The default store `logs/` of the checkout and the store in `ORCHESTRAIL_LOG_ROOT` are always protected, and so is the directory that a linked `runs` leads to. Put nothing beside that directory either.
- The report directory belongs to the current user, has mode `0700` and lies outside every store. It needs the same file system support as [usage publication](#publishing-authorized-bundles).
- The dataset of the loader may have at most 32 MiB and a report at most 64 MiB.

The binding freezes the delivery and its lists before anybody looks at the result:

```json
{
  "schema_version": 1,
  "kind": "delivery_binding",
  "project_id": "project-a",
  "task_id": "task-a",
  "generation": 1,
  "source_revision": "FULL_COMMIT_ID",
  "delivery_revision": "FULL_COMMIT_ID",
  "cutoff": "2026-01-02T00:00:00Z",
  "observation_end": "2026-01-02T00:00:00Z",
  "assignments": [{
    "result_id": "result-1",
    "required_obligation_ids": ["technical"],
    "contract": "contract-a",
    "planned": {
      "arm": {"value": null, "reason": "not_planned"},
      "phase": {"value": "coding", "reason": null},
      "class": {"value": null, "reason": "not_planned"},
      "model": {"value": "model-a", "reason": null}
    }
  }],
  "expected_attempts": [
    {"attempt_id": "attempt-1", "result_id": "result-1", "parent_attempt_id": null}
  ],
  "inapplicable_flags": ["follow_up"],
  "spec": "spec-a",
  "mode": "full",
  "closure_reference": "closure-1",
  "workflow_revision": "FULL_COMMIT_ID",
  "project_root": "/absolute/project",
  "runs": [{"project": "/absolute/project", "run_id": "00000001"}],
  "evidence": [{"path": "/absolute/private/evidence.json", "sha256": "EVIDENCE_FILE_SHA256"}],
  "report": {"revision": 1, "predecessor_sha256": null}
}
```

- `project_root` must equal `--project`. `runs` names the exact project and run ID of every run, also of runs in other projects. A task number selects nothing.
- `generation` rises when a closed delivery is reopened and closed again. `result_id` stays the same.
- Set `observation_end` to the cutoff. An earlier end proves no claim up to the cutoff, and a later end is a named gap.
- `inapplicable_flags` may name only `exposure` and `follow_up`.

The evidence files hold the itemized expenses, the decisions and the coverage claims. An unknown value is `null` with a reason, never zero:

```json
{
  "schema_version": 1,
  "kind": "delivery_evidence",
  "observed_attempts": [{
    "attempt_id": "attempt-1", "result_id": "result-1", "parent_attempt_id": null,
    "run_id": "00000001", "role": "implementer", "phase": "coding",
    "status": {"value": "completed", "reason": null},
    "model": {"value": "model-a", "reason": null}
  }],
  "responses": [{
    "provider": "provider-a", "provider_scope": "account-a", "response_id": "response-1",
    "attempt_id": "attempt-1",
    "usage": {"input_tokens": {"value": 1200, "reason": null}},
    "costs": [{"basis": "billed", "unit": "USD", "value": "0.25", "reason": null}]
  }],
  "subtotals": [],
  "shared_expenses": [],
  "waits": [],
  "quality_revisions": [{
    "result_id": "result-1", "delivery_revision": "FULL_COMMIT_ID", "contract": "contract-a",
    "obligation_id": "technical", "sequence": 1, "reviewer": "reviewer-a",
    "decision": "accepted", "authority": "assignment-7",
    "evidence_digest": "REVIEW_EVIDENCE_SHA256", "observed_at": "2026-01-02T00:00:00Z"
  }],
  "coverage_evidence": [
    {"subject": "inventory", "state": "complete", "reason": null, "authority": "auditor-a",
     "evidence_digest": "INVENTORY_EVIDENCE_SHA256", "observed_at": "2026-01-02T00:00:00Z"},
    {"subject": "usage", "state": "complete", "reason": null, "authority": "auditor-a",
     "evidence_digest": "USAGE_EVIDENCE_SHA256", "observed_at": "2026-01-02T00:00:00Z"},
    {"subject": "exposure", "state": "complete", "reason": null, "authority": "auditor-a",
     "evidence_digest": "EXPOSURE_EVIDENCE_SHA256", "observed_at": "2026-01-02T00:00:00Z"}
  ]
}
```

The authority needs one attestation for every different record in `quality_revisions` and `coverage_evidence`, and none for anything else:

- `record_sha256` is the SHA-256 of the canonical record: UTF-8 JSON with sorted keys, no spaces and unescaped characters.
- `workers` names everyone who worked on the result of that record. Name the workers of every result with work, because an empty list proves nobody independent: such a result is not accepted. Nobody can accept their own work. Any other decision that is not proven independent stops the command with `evidence_rejected`.
- `covers_until` tells how far a claim reaches. A complete claim counts only if it reaches the cutoff and is not older than the run records that it covers. Use `null` for a decision.

This prints the digests of one evidence file:

```sh
python3 -I - /absolute/private/evidence.json <<'PY'
import hashlib, json, sys
with open(sys.argv[1], encoding="utf-8") as file:
    evidence = json.load(file)
for name in ("quality_revisions", "coverage_evidence"):
    for record in evidence.get(name, []):
        text = json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        print(hashlib.sha256(text.encode("utf-8")).hexdigest(), name, record.get("result_id"))
PY
```

### Authority and revocation

The independent authority reviews the binding and the evidence, then signs this object:

```json
{
  "schema_version": 1,
  "kind": "delivery_authority",
  "operations": ["check", "publish"],
  "binding_sha256": "BINDING_FILE_SHA256",
  "evidence_sha256": ["EVIDENCE_FILE_SHA256"],
  "project_id": "project-a",
  "store": {"scope": "isolated", "path": "/absolute/corpus"},
  "attestations": [
    {"record_sha256": "DECISION_SHA256", "workers": ["worker-1"], "covers_until": null},
    {"record_sha256": "INVENTORY_CLAIM_SHA256", "workers": ["worker-1"], "covers_until": "2026-01-02T00:00:00Z"},
    {"record_sha256": "USAGE_CLAIM_SHA256", "workers": ["worker-1"], "covers_until": "2026-01-02T00:00:00Z"},
    {"record_sha256": "EXPOSURE_CLAIM_SHA256", "workers": ["worker-1"], "covers_until": "2026-01-02T00:00:00Z"}
  ],
  "signature": "LOWERCASE_HEX_SIGNATURE"
}
```

Sign the canonical JSON without `signature`, prefixed with the bytes `orchestrail:delivery-authority:v1` and one NUL byte, using RSA PKCS#1 v1.5 and SHA-256 with a key of 2048, 3072 or 4096 bits. The public key belongs in the [registry of usage authorities](#publishing-authorized-bundles), and `--authority-key` names it. A digest alone grants nothing, and an analysis authority is not accepted here.

- Scope `full` permits a check of the whole named store. The loader and its linter read every run in it.
- With authority for only a part of a shared store, use scope `isolated`: copy the permitted run files into the `runs` directory of a separate corpus outside every shared store. The corpus and `runs` must belong to the current user, block group and other writes and hold only regular files with one name.
- `--store` must be exactly the signed path.

An authority has no expiry. The registered key is read at every call, and to revoke an authority the administrator removes or replaces that key. This revokes every authority that was signed with it. After a replacement the command answers `authority_rejected` with exit code 2, after a removal `input_unavailable` with exit code 3. Saved reports stay.

### Publish and recover

`check` writes the authorized project and run pairs to standard output. `publish` reads the dataset of the loader from standard input and answers with the status, the digest and the file names of the report. A refusal writes one fixed reason code to standard error and never a private value. The route passes on the exit code of `check`, of `publish` and of an interruption. Any failure of the loader ends with 3:

| Exit code | Meaning | Next step |
|---|---|---|
| 0 | Success. `published` is a new report. `existing` means that the same report was saved before. | Read the report. |
| 2 | Input was rejected and no new report was saved. | Correct the input, or have a new authority signed. If the message asks for another `TMPDIR`, change only that. |
| 3 | A read, a write or the answer failed. The outcome is unknown. A message that starts with `delivery route:` means that a tool is missing or that a run could not be read, copied or checked, and that this attempt saved nothing. | Remove a named cause first. Repeat the same route once with the same inputs. A run file or `runs` directory that nobody can read stops the route every time, also a file of another project in a store with scope `full`. If it answers `input_unavailable` again, an input or the registered key is missing or unreadable. |
| 130 | The command was interrupted. The outcome is unknown. | As for 3. |

Treat every other nonzero exit code like 3. An interruption by another signal has a code above 128, such as 143.

`dataset_rejected` means that the run files do not fit the binding. Typical causes are two files for one run, a second start record that names another project, and a record with another run ID. The command never repairs a run file.

A repeated route with the same dataset finds a saved report and adds no second one. The dataset differs if a selected run was changed in the meantime, or if the store changed during only one of the attempts. The repetition then ends with `revision_conflict` and the saved report stays valid. In a store with scope `full`, other work can add records at any time. Nothing locks an isolated corpus either, so leave it unchanged until the route has succeeded.

The JSON report is the commit point, and the text summary next to it follows. File names contain a digest instead of the project and task.

### Correct a report

Every correction is a new revision that is linked to the previous one:

1. Raise `report.revision` by one and set `predecessor_sha256` to the digest of the previous report. The summary shows it as `Report digest`.
2. Keep every earlier decision and add the new ones with a higher `sequence`. Never edit, relabel or drop a published decision, otherwise the command answers `predecessor_rejected`.
3. A decision that settles a published withdrawal, conflict or rejection must be made after the published cutoff. An older one that is found late is refused and needs a new decision.
4. Move the cutoff only forward and keep or raise `generation`. Within one generation, keep every result and obligation of the earlier reports.
5. Have a new authority signed and run the route.

Never delete, move, rename or edit an earlier report file. Each correction and each retry of a correction reads the whole chain down to the first revision. If one file is missing or changed, no further correction can be published.

### Read a report

- `status` is `complete` only without any named gap, otherwise `provisional`. The report is `comparable` only if it is complete and shows every price.
- `gaps` names what is missing, with the IDs concerned. `lint_unknown` includes excluded records, a missing run, a run without an attempt and a run that was still open at the cutoff. Only a `run-end` at or before the cutoff closes a run. `lint_unstable` means that the store really changed while the loader read it. Such a report is provisional and uses up its revision, so start the route while nobody writes to the store.
- The known amount includes failed, stopped and rejected work. The price per accepted result is `null` when evidence is missing or nothing was accepted, and the reasons stand beside it. Each basis, such as billed or estimated, has its own row.
- With fewer than five selected runs, label every finding as weak evidence. `runs.selected_count` in the JSON report shows the number.
- `savings_claims_allowed` belongs to the projection of phase signals. It only means that no gap was found there. It proves no saving and no acceptance.

### Known limits

- Frozen lists may shrink between revisions. A missing attempt or an undecided obligation that a later binding leaves out is not reported, and a withheld price can appear. Compare a correction with its predecessor before you rely on a price that it newly shows.
- A run whose outcome contradicts the status of its attempt is not reported, nor is a record after the end of its run.
- A run without a start record cannot be selected and is reported as missing.
- The task and specification named in run records are not compared with the binding.
- A run that is linked into a store under another file name is not recognized as a run of that store. A report directory that is moved into a store later is not detected.

### Phase signals

The adapter for assignments and phase signals in `scripts/usage_telemetry_outcomes.py` is optional and disabled by default. No workflow calls it.

- It captures only while a consent function, supplied by the caller, returns exactly `"on"`. It asks at every submission and before every delivery, so the function must answer at once. After a withdrawal, waiting records are discarded at the next delivery.
- Capture never waits or retries. Records are lost when the queue is full or in use, when a record is invalid or when the receiver fails. The adapter counts these losses.
- Signals are never acceptance evidence. They can show known spend before closure, with zero accepted results.
- Identifiers are checked for form only. Use identifiers without meaning: no names, paths or text from prompts.

### Retention and rollback

Keep the binding, evidence, authority and originals through the agreed dispute period, and keep the whole chain of reports together. In Bash 5.1 or later the route removes its temporary extract on success, on failure and after the signals INT, TERM and HUP. There is no such promise for other shells, a forced kill or a power loss. If it remains, delete the private directory `delivery.*` in the temporary directory yourself. Delete an isolated corpus after the review unless it is needed for a retry.

To roll back, stop using `--delivery` and supply no consent for signals. The ordinary retrospective mode needs no change and gives the same output as before. Leave stored reports where they are: rollback neither reads nor changes them.
