# ADR-001 — Trusted Sensor Execution Boundary

- **Status:** Accepted; local certification path hardened and a GitHub Actions result-provider implementation added on `fix/ic-010-sensor-authority`; activation and governance pending
- **Date:** 2026-11-28
- **Scope:** IC-010 — Remove agent authority to certify sensor outcomes

## Context

The current local workflow runs the sensor and writes its result from the same workspace and operating-system identity:

1. `scripts/sensor.sh` executes a platform command.
2. On success or failure, it invokes `feature.py record-sensor`.
3. `feature.py record-sensor` writes `sensor_green` and sensor metadata to the authoritative `feature_list.json`.

The record-only command is independently invocable. Removing or renaming that command would reduce the obvious attack surface, but would not create a security boundary: an agent that can execute arbitrary Python or shell commands as the same user can invoke another writable helper, modify the board directly, or reproduce the write operation.

A local process cannot establish that its caller is a human or trusted runner merely because it was invoked through a particular script, environment variable, command name, or adapter rule. These are conventions when the agent shares the process identity and workspace permissions.

## Decision

**Local sensor execution is diagnostic; only an independently controlled execution context may produce authoritative verification.**

The initial authoritative execution boundary will be the repository's CI runner, subject to the following constraints:

1. The agent may request verification by pushing or opening/updating a change that triggers the configured workflow.
2. CI checks execute from a specific immutable commit SHA. The verifier records or exposes the actual workflow/job conclusion and the SHA it checked.
3. The Gate evaluator obtains results from the trusted CI/check-run source. It does not accept a caller-supplied list of passing sensors or a local board claim.
4. Only allowlisted workflow ID/name/path, expected event types, job identities, required step identities, and successful conclusions can satisfy the configured profile.
5. A result for another commit, run, or attempt; a skipped required step; a cancelled run; a neutral conclusion; a missing check; or an unavailable check is not a pass.
6. The GitHub Actions reference provider runs from the default branch on `workflow_run`, reads the completed run and job data through the Actions API, and publishes `Trusted CI Verification` against the exact head SHA. It never checks out or executes the triggering PR.
7. A PR that modifies the CI workflow being evaluated is rejected by comparing the workflow file blob at the PR head and base commits. Other control-plane changes remain subject to IC-014 governance and independent human review.
8. Local `sensor.sh` may remain as a developer feedback tool. Its output and any local status it writes must not be treated as authoritative Evidence or used to satisfy a production Gate.

## Consequences

### Positive

- The verifier runs outside the agent's local process and workspace permissions.
- The result has an externally assigned execution identity and an immutable commit association.
- Agents can request verification without being able to manufacture the CI conclusion through the local CLI.
- The design avoids pretending that shell wrappers, hidden commands, environment variables, or prompt instructions provide isolation.

### Trade-offs and limitations

- Uncommitted working-tree changes cannot receive authoritative CI verification until represented by a commit.
- CI availability and platform runner availability become prerequisites for authoritative Gate passage.
- The first implementation depends on GitHub Actions/check-run semantics; the Core must model a generic Verification Provider port rather than embed GitHub concepts in the domain model.
- A public repository's check visibility does not by itself prove governance. Workflow permissions, branch/ruleset protection, trusted workflow definitions, and required reviews must be checked separately.
- A CI job that merely skips because a project or toolchain is missing must remain unavailable/blocked, never green. The provider therefore validates required step conclusions rather than trusting the enclosing job conclusion alone.
- The `workflow_run` provider is not active until merged to the default branch, and its check is not a merge gate until repository branch protection/rulesets require it.
- This decision does not solve direct editing of local `feature_list.json`. IC-011 must stop treating that mutable file as proof of verification; IC-014 must protect the control plane; authoritative Gate state must be derived from the trusted source.

## Rejected alternatives

### Hide or rename `record-sensor`

Rejected as a security fix. A private-looking command or helper remains callable by a process with the same filesystem and interpreter permissions.

### Require an environment variable or local shared secret

Rejected as a trust boundary. If the agent can inspect or invoke the runner script in the same environment, it can generally obtain or reproduce the value. A secret embedded in the workspace is not an independent identity.

### Rely only on adapter deny rules or hooks

Rejected as authoritative enforcement. Adapters differ, shell patterns are bypassable, and a process with workspace access can use alternate write paths. These remain useful guardrails but cannot establish verifier authority.

### Keep local sensor results authoritative

Rejected. The current local threat model does not provide a separate trusted identity or protected state store.

## IC-010 acceptance criteria refinement

IC-010 is complete only when all of the following are demonstrated:

- The record-only local CLI path cannot create authoritative sensor success.
- Local sensor output is explicitly classified as diagnostic/non-authoritative.
- A trusted CI execution exposes its actual job and required-step conclusions.
- The result is associated with the exact commit SHA, workflow ID/path, run ID, and attempt.
- A missing, skipped, failed, cancelled, stale, or mismatched required result cannot be interpreted as passing.
- The privileged `workflow_run` workflow is active on the default branch and its published check is enforced by verified repository protection settings.
- Adversarial tests prove that local CLI calls and board edits cannot satisfy the authoritative sensor requirement.
- The trust assumptions for workflow changes and repository governance are documented and independently reviewed.

This ADR records the architecture decision and a partial implementation. The local record-only command now rejects, local sensor scripts no longer write the feature board, and local diagnostic orchestration no longer records or reports a passing Gate. The GitHub Actions provider implementation validates workflow/job/step identity and conclusions, binds results to the run SHA and attempt, and publishes a check. It remains inactive until merged to the default branch; branch protection and required-check enforcement are not verified; independent Gate consumption remains for IC-011. IC-010 is not complete.
