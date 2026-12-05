# ADR-0037: Native no-replace filesystem operations for macOS

## Status

Accepted

## Date

2026-12-03

## Decision

Use native filesystem operations for each supported host. On Linux, link the
anonymous staging inode into its final name and use `renameat2(RENAME_NOREPLACE)`
for finalization archives. On macOS, create an empty exclusive staging file,
unlink it before writing, and publish the complete bytes with `fclonefileat`.
Use `F_GETPATH` to verify the report directory and `renamex_np(RENAME_EXCL)` to
archive tasks and specifications.

## Consequences

Publication requires a filesystem that supports the native operation. On
macOS, publication uses APFS and owner-controlled destinations without extended
ACLs, which otherwise could grant access to the cloned file. Protect publication
directories against mutation or relocation by other processes using the owner's
UID. A process killed between exclusive creation and unlink can leave an empty
staging entry. The staged data itself has no name before the complete file is
installed. Exact retries preserve existing bytes and no operation replaces an
occupied destination.

ADR-0016 defines the publication authority and ADR-0025 defines the archival
evidence checks. The filesystem operations provide the atomic installation
required by those decisions.
