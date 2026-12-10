# docs/core: Engineering Core (design proposal)

**Status: proposal, not implemented.** These documents describe a future, tool-agnostic control layer
(the "Engineering Core"). No contract or skill points agents here, so they are not read during normal work.
The one accepted decision is `decisions/ADR-001-trusted-sensor-execution.md`: local sensor results are
diagnostic only, and authoritative verification must come from an independent runner such as CI.

This is NOT the architecture of the app you build with the harness. That one is `docs/architecture.md`.

| Document | What it defines |
| --- | --- |
| [architecture.md](architecture.md) | Logical architecture of the Core |
| [domain-model.md](domain-model.md) | Concepts and invariants (feature, evidence, gate...) |
| [agent-contract.md](agent-contract.md) | Authority boundaries between agent, system and human |
| [implementation-roadmap.md](implementation-roadmap.md) | Incremental plan and task status |
| [state-path-inventory.md](state-path-inventory.md) | Static inventory of the paths that can change board state |