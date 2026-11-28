# Mobile AI Harness (dual-native, v2.1)

A portable engineering harness for coordinating AI-assisted development of a **native iOS + Android** app
(Claude Code, Codex, Cursor, OpenCode, Gemini/Antigravity). Two native codebases, one product, coordinated by
shared specifications, rules, workflow state and human review.

It ships with a **default stack, architecture and conventions per platform** so you can start immediately.
Every default can be changed: see [`docs/customizing.md`](docs/customizing.md).

> Reference implementation: the Leafly case study, <https://github.com/raulferrer-ai/leafly>.

## Why a harness

Agents fail in real mobile codebases for predictable reasons: bloated instructions, tool lock-in, changes nobody
verified, lost session state, and "done" that only means "the agent said so". The harness provides:

| Problem | Mechanism |
| --- | --- |
| Context bloat and rule drift | Lean `AGENTS.md` contracts; skills loaded on demand; details in references |
| Tool lock-in, symlink pain | Plain-text pointers, native `AGENTS.md`, thin adapters, zero symlinks |
| Unverified changes | Local build/test commands and CI provide feedback; their scope and limitations are explicit |
| "Declared done" | Workflow state, validation and human review; these are not a security boundary |
| Lost state between sessions | `progress/current.md`, `feature_list.json` and `make status` |
| Same mistake repeatedly | **Flywheel**: failure -> log -> rule/spec/test |
| Silent decisions | Defaults are explicit; changes need an ADR (`docs/decisions/`) |

## Quick start

```bash
git clone <this repo> my-app && cd my-app
sh init.sh
$EDITOR harness.env
$EDITOR docs/product.md docs/design-system.md
# create the native projects under ios/ and android/
cp features/00-template.feature features/01-my-feature.feature
# edit the spec, then register and start it
python3 scripts/feature.py add my-feature "My feature" --spec features/01-my-feature.feature
python3 scripts/feature.py start my-feature
```

Then open your agent in the repo root and ask it to follow `AGENTS.md`.

## Layout

See the repository tree and [`docs/bootstrap.md`](docs/bootstrap.md) for setup instructions.

## Workflow

The intended workflow is specification -> implementation -> local diagnostics -> review -> CI -> human merge decision.
See [`docs/workflow.md`](docs/workflow.md). **Important:** the current v2.1 implementation does not yet provide
an independently trusted Gate. Do not treat a green board field, local sensor output or a successful CI job as
proof that a feature is complete.

## Default stack

| | iOS | Android |
| --- | --- | --- |
| Language / UI | Swift 6, SwiftUI | Kotlin 2.4.x, Jetpack Compose + Material 3 |
| State | `@Observable` view models | `ViewModel` + `StateFlow`, UDF |
| Persistence | SwiftData | Room 3 (+ DataStore) |
| Async | async/await | Coroutines + Flow |
| DI | Constructor injection, composition root | Manual `AppContainer` |
| Tests | Swift Testing + XCUITest | JUnit + Turbine + Compose tests |

These are defaults, not verified compatibility guarantees. See [`docs/stack.md`](docs/stack.md).

## Commands

`make help` lists available commands. Common commands include `make status`, `make sensor-ios`,
`make sensor-android`, `make validate-harness`, `make test-harness`, `make doctor` and
`make scan-secrets`. Inspect each command's output and exit status; local diagnostics are not trusted evidence.

## Tool support

The repository includes adapters and guidance for Claude Code, Codex, OpenCode, Cursor and Gemini/Antigravity.
Adapter permissions are guardrails and are not equivalent security enforcement across tools.

## Safety model and limitations

Hooks and permission rules help prevent common mistakes. They are **guardrails, not a security boundary**.
An agent or process with write access to the workspace can modify local files and workflow state. The current
board and local CLI must not be treated as tamper-proof evidence or as authorization for completion.

GitHub Actions validates the harness and runs its configured checks. Android and iOS jobs are conditional on
native project entry points being present. In this template those projects are not bundled, so successful CI
does not demonstrate that a real iOS or Android application builds or passes tests.

## Readiness

| Area | Status |
| --- | --- |
| Harness scripts, board, hooks, validator and unit tests | Implemented; see CI and `make test-harness` |
| Real iOS/Android builds and tests | Not demonstrated by this template; validate in a consuming project |
| Independently trusted verification and Gate | Not implemented in the default branch |
| Cross-adapter security parity | Not established; permissions vary by tool |
| Security, privacy and AI governance | Templates/checklists; require project-owner review |
| Release pipeline, environments, feature flags and tracker integration | Out of scope |

See [`docs/stabilization-baseline.md`](docs/stabilization-baseline.md) for the exact baseline and known limitations.
See [`CHANGELOG.md`](CHANGELOG.md) for version history.
