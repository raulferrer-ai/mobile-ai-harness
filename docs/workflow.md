# Feature workflow (diagnostics and trusted verification)

The local workflow provides fast feedback. It is **not** the authoritative verification boundary. Local sensor commands run checks but do not write `sensor_green`, Evidence, or Gate state. Authoritative verification is intended to come from trusted CI for an immutable commit; the CI-to-Gate integration is still pending (IC-011 and subsequent tasks).

```mermaid
flowchart TD
  S[spec .feature] --> R[register: feature.py add]
  R --> IP[in_progress: feature.py start]
  IP --> I1[implement platform A]
  I1 --> S1{local diagnostic A}
  S1 -- failed --> I1
  S1 -- passed --> I2[implement platform B]
  I2 --> S2{local diagnostic B}
  S2 -- failed --> I2
  S2 -- passed --> CI[push commit / trusted CI]
  CI --> C{required CI checks}
  C -- failed, skipped or unavailable --> IP
  C -- success for exact commit --> HR[/HUMAN review/]
  HR --> M[/HUMAN: merge/]
```

One platform per agent session remains a coordination convention. Platform order is recorded in `progress/current.md`.

## Nodes

| Node | Meaning | Exit condition |
| --- | --- | --- |
| spec | Gherkin describes behaviour | File has Feature + Scenarios, no template marker |
| register | Add to the board | `python3 scripts/feature.py add <id> "<title>" --spec <path>` |
| in_progress | The one active feature | `feature.py start <id>` (refuses a second one) |
| implement | Smallest change that satisfies the spec, with tests | Compiles; ready for local diagnostics |
| local diagnostics | `make sensor-ios` / `make sensor-android` | Local check exits successfully; **diagnostic only**, no authoritative state is written |
| trusted CI | GitHub Actions executes checks for a commit | Required workflow/job conclusions are successful and bound to the exact commit; Gate integration is not yet implemented |
| human review | Human reviews code, CI and scope | Explicit approval under repository governance |
| merge | Human integrates the change | Human decision |

## Routes

- **Local diagnostic failure -> implement node.** Fix the failure and rerun.
- **Local diagnostic success is not a Gate.** `make gate` runs local diagnostics and exits 3 after success to indicate that authoritative verification remains pending.
- **No local certification:** `feature.py record-sensor` is retained only as a deprecated compatibility command and always rejects. `feature.py gate` still accepts caller-supplied claims and is untrusted; do not use it as authoritative evidence. Independent Gate evaluation is IC-011.
- **Missing/skipped CI checks are not passing.** A skipped or unavailable platform job cannot satisfy the required verification policy.
- **Human approval remains separate.** A local boolean CLI flag is not an authenticated approval mechanism; IC-015 addresses that.
- **Blocked:** `feature.py block <id> --reason "..."`; resume with `start`.

## Session protocol

Start: read `progress/current.md`, `make status`, and the spec. End: update `progress/current.md` (state, next step, handoff notes) and append to `progress/log.md`.

## Human suspend points

| Suspend | Decision |
| --- | --- |
| Code review | Correctness, architecture, security and scope |
| Merge to main | This belongs in the default branch |
| Tag / release | This commit is a named milestone |
| Scope or stack change | Update the spec and write an ADR first |

## Change policy

Changes to this graph must be reviewed together with `AGENTS.md` and the relevant governance documents.
