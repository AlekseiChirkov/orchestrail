---
description: Bind full Discovery coverage to repository claims and stable task graphs.
load: on-demand
---

## Plan evidence

After ordinary decomposition verification, compare each selected boundary and
at least one rejected merge or split for cohesion, prerequisite edges, interface
ownership, exclusive resources and critical path. Prefer coherent boundaries that
expose independent work. Preserve stable requirement, criterion and invariant
identifiers. Map each to leaf checks and the integration owner or existing approved
exception. Check combined coverage against the plan and design. Include rationale
and examined sources in the evidence. Never infer independence from file names.

Emit task-relative UTF-8 `parallel-plan.json` for a new full plan. Use
`scripts/parallel_evidence.py` Graph or perform its comparisons directly.
Hash exact bytes with lowercase SHA-256. Canonical JSON uses sorted keys, UTF-8,
no extra whitespace or nonfinite numbers. For several inputs frame each with its
decimal byte length and LF, then concatenate in order before hashing.

- Set `schema_version` to 1. Hash ordered table rows for `plan_revision`. Each
  row has id, type (leaf or composite), repository (declared name or dot), parent
  (composite ID or null), dependencies (row IDs), priority (zero-based strategy
  rank then table order). Exclude status. Hash exact task contract then design
  invariants and off-limits for `contract_revision`. Hash `leaves` then `gates`
  as ordered arrays for `evidence_revision`.
- Each record has id, repository, description_digest (exact description bytes),
  criteria, invariants and nonempty ordered checks. Each check is either argv
  with repository-relative cwd, or label with explicit pass_condition. Hash each
  check as its ID. Gates list ordered children. Leaves add parent, dependencies,
  requirements and claims.
- Claims contain nonempty evidence and distinct string lists writes, test_writes
  (subset of writes), interfaces and resources. Use null for unknown and an empty
  list only for examined absence. Use exact case-sensitive UTF-8 relative file
  paths separated by slashes. Reject empty components, dot, traversal, absolute
  paths, Git or shared state. Treat directories, aliases and opaque effects as
  unknown. Reserve both sides of a rename. Encode read dependencies as an edge
  or a common interface key.
- Compare all fields with independent source inputs. On change refresh only
  affected unstarted records and revisions. Preserve started tuples and
  positions. If changed **stop**: "stale-input". Reconcile before reuse.

## Graph

For both entry points verify unique IDs, exact routes and membership, one
repository per composite, resolved edges and acyclicity. Children inherit parent
prerequisites. Each gate requires its children. A composite dependency targets
the gate. On mismatch **stop**: "invalid-plan". Identify offending rows and
repair Discovery before dispatch.

Build a stable topological order with strategy then table tie breaks. For
stack delivery collapse children to one parent unit and project external edges.
Report collapse cycles at the entry gate. Otherwise sort units and order children
internally by their listed order subject to prerequisites. Preserve local stack
positions while a foreign prerequisite waits. If local priorities would cycle,
use global topological unit order projected to each repository. Pin delivery
positions before dispatch. Include adjacent local position edges with prerequisite
and gate edges for transitive ordering checks across all repositories. Recompute
after receipt or plan changes and on resume. An overlap introduced against a held
reservation freezes dispatch until affected roles exit and candidates are parked.
