# Orchestrail project instructions

Start at [.ai/README.md](.ai/README.md) and follow its loading order.
Apply every required workflow load and phase stop. The source repository tracks
its own knowledge. Consumer templates live under `templates/`.

Write project artifacts in English. Before editing, read the relevant
[standards](.ai/principles/coding.md), applicable decisions and current sources.
Respect the writer lease, existing changes and one writer per shared file.
For rule or workflow changes start from a specification and Discovery.
Follow [Changing a contract](.ai/principles/coding.md#changing-a-contract).
Observe a failing smoke check first, including for always-on rules and status
formats. Keep the check in the same change. Preserve the frozen validator
inventory and use the designated standalone suites where required.
Update the definition, readers, writers, compatibility and applicable ADR.
Task numbers are optional in Git metadata. Omit internal paths and tool attribution.
Use the [runbook](.ai/context/runbook.md#commands) for checks and deployment.
Never edit installed copies directly. A build here deploys unless staged.
