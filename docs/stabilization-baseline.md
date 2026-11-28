# Stabilization baseline — Milestone 1

**Baseline branch:** `main`  
**Baseline commit:** `37b00fceb542e9d65a000b552629defe58dbc235`  
**Baseline version:** README identifies v2.1; CHANGELOG records v2.1.0  
**Purpose:** freeze scope, make claims accurate, and move validation to real projects.

## What this milestone establishes

- PR #8 is integrated into `main`.
- The repository remains public and retains its Git history.
- The v2.1 harness is a usable starting point for agent-assisted dual-native mobile development.
- Harness validation and unit tests run in GitHub Actions.
- Documentation distinguishes local feedback, CI checks and human decisions.
- No claim is made that the harness is secure against an agent or process with workspace write access.

## Known limitations — accepted for this baseline

1. **Mutable local state:** `feature_list.json` and local scripts are writable by processes in the workspace. The board is workflow state, not trusted evidence.
2. **Legacy Gate:** the current Gate path can accept caller-supplied sensor claims. It must not be treated as authoritative.
3. **No trusted CI-to-Gate integration:** CI results are not independently consumed to authorize completion.
4. **No native project bundled:** the template does not include complete Xcode or Gradle projects. Conditional CI jobs may skip platform build/test steps.
5. **No real end-to-end proof:** the sample slice has not been demonstrated by a complete build and test run on both native toolchains.
6. **Adapter parity:** permissions and hooks differ by agent tool; they are guardrails, not a common security boundary.
7. **No repository license:** the repository has no `LICENSE` file. Public visibility does not grant reuse rights. Choose and add a license separately before inviting reuse.
8. **Repository governance:** branch protection, required checks and independent review settings have not been verified.

## Explicitly deferred

- Trusted CI provider hardening and activation.
- Independent Gate evaluation and authenticated human approval.
- Strong isolation against malicious or compromised agents.
- Server, database, GUI and multi-agent orchestration.
- General-purpose Core extraction and non-mobile profiles.

These items are not release blockers for the next validation milestone. They remain limitations and must not be represented as implemented.

## Next milestone

**Milestone 2 — validate the existing harness in Leafly.**

Use one real feature to assess:
- whether an agent can understand and follow the workflow;
- whether specifications, handoffs and state survive across sessions;
- whether local diagnostics and CI give useful, reproducible feedback;
- how much manual intervention the process requires;
- what measurable improvement the harness provides over an unstructured workflow.

Do not add architecture or security layers unless the Leafly experiment exposes a concrete failure that warrants them.

## Work parked

PR #10 (`fix/ic-010-sensor-authority`) contains useful local-sensor hardening work but also a larger, unfinished Trusted CI provider. It is not part of this baseline and must not be merged as-is. Its branch is retained for reference; individual changes may be reconsidered only when a real validation need justifies them.
