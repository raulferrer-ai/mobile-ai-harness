# Feature workflow (current implementation)

This document describes the intended development loop and distinguishes local feedback from authoritative
acceptance. The current v2.1 implementation does **not** provide a trusted, tamper-resistant Gate.

```mermaid
flowchart TD
  S[spec .feature] --> R[register: feature.py add]
  R --> IP[in_progress: feature.py start]
  IP --> I1[implement platform A]
  I1 --> D1[local diagnostics]
  D1 -- fail --> I1
  D1 -- pass --> I2[implement platform B]
  I2 --> D2[local diagnostics]
  D2 -- fail --> I2
  D2 -- pass --> H[human review and dual checklist]
  H --> C[CI on proposed commit]
  C --> M[human merge decision]
```

## Nodes

| Node | Meaning | Exit condition |
| --- | --- | --- |
| spec | Gherkin describes behaviour | File has Feature + Scenarios and no template marker |
| register | Add to the board | `python3 scripts/feature.py add <id> "<title>" --spec <path>` |
| in_progress | The one active feature | `feature.py start <id>` |
| implement | Smallest change that satisfies the spec, with tests | Ready for local diagnostics |
| local diagnostics | `make sensor-ios` / `make sensor-android` | Local command succeeds; feedback only |
| human review | Compare behaviour and acceptance intent on both platforms | Human accepts the change |
| CI | Repository checks on the proposed commit | Required configured jobs pass; skipped jobs are not proof of platform validation |
| merge | Integrate the change | Human decision |

## Important limitations

- Local sensor output is feedback, not independently trusted evidence.
- The current board and CLI are mutable by any process with workspace write access.
- The legacy Gate command accepts caller-supplied claims and is not an authoritative verifier.
- A green board field or local command must not be used as proof that a feature is complete.
- CI jobs that are skipped because a native project is absent do not demonstrate that platform's build or tests.
- CI results are not currently consumed by an independently trusted Gate.
- Hooks and agent permissions are guardrails; they are not a security boundary.

## Session protocol

Start by reading `progress/current.md`, running `make status` and reading the active specification. End by
updating `progress/current.md` with the actual state, next step and handoff notes, then append to
`progress/log.md`.

## Human decisions

Human review is required for acceptance, scope or stack changes, and merging to the default branch. The local
`--human-checklist-ok` flag is a workflow convention, not authenticated proof of human identity.

## Change policy

When changing this workflow, update this document and `AGENTS.md` in the same change set.
