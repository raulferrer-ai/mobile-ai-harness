# IC-010 — Implementation Status

**Branch:** `fix/ic-010-sensor-authority`  
**Status:** Partially implemented; not complete  
**Date:** 2026-11-28

## Implemented in this branch

- `feature.py record-sensor` is retained for compatibility but always rejects attempts to write authoritative sensor state.
- `sensor.sh` no longer invokes `record-sensor` or writes sensor outcomes to `feature_list.json`.
- Local iOS and Android sensor runs are explicitly reported as diagnostic-only.
- `verify-feature.sh` no longer invokes `feature.py gate`, records a Gate, or prints an authoritative pass. When all local diagnostics pass, it exits with status 3 to indicate that trusted verification is still pending.
- The Makefile, README, workflow documentation, and agent instructions distinguish local diagnostics from trusted verification.
- Regression tests assert that direct local certification is rejected, the feature board remains unchanged, and the local sensor runner contains no record-only call.
- A GitHub Actions `workflow_run` provider now reads completed CI jobs through the Actions API, checks the repository-specific workflow ID/name/path, event and target branch, run SHA, run ID and attempt, and required job/step conclusions.
- Required steps must be completed successfully; skipped Android/iOS build or test steps are rejected even if the enclosing job conclusion is `success`.
- Pull requests that alter the CI workflow being evaluated are rejected by comparing the workflow blob at the PR head and base commits.
- The provider publishes a `Trusted CI Verification` check run against the exact head SHA. Unit tests cover successful evidence, wrong workflow/repository/base, failed or incomplete runs, missing/duplicate jobs or steps, SHA/attempt mismatch, skipped steps, and CI workflow modification.

## Deliberately not solved here

- An agent with write access to the workspace can still edit `feature_list.json` directly. This is a known trust-boundary limitation, not a control this local patch can eliminate.
- The legacy `feature.py gate --sensors ...` command still accepts caller-supplied claims. It is now labelled untrusted, and local orchestration no longer calls it. IC-011 must replace it with independent Gate evaluation.
- The trusted provider implementation is present in this branch but is not active: GitHub only runs a `workflow_run` workflow after its definition is merged to the default branch.
- The provider creates a commit-bound check, but no branch protection/ruleset currently requires that check. The branch-protection API returned 403 to the connected integration, and the ruleset query returned an empty list; enforcement is therefore unverified.
- The provider checks the CI workflow file is unchanged between PR base and head, but it does not independently prove test quality or replace required human review of control-plane changes.
- Human approval remains represented by a local CLI flag; IC-015 addresses attribution.

## Acceptance status

| IC-010 criterion | Status |
| --- | --- |
| Local record-only command cannot set sensor green | Implemented and regression-tested |
| Local sensor runner cannot write authoritative board state | Implemented and regression-tested |
| Local diagnostic orchestration cannot record a Gate | Implemented; review and CI validation pending |
| Trusted CI execution exposes actual result and immutable commit SHA | Provider implemented; activation and live validation pending |
| Trusted workflow/job identity and policy are validated | Implemented in provider; activation/governance pending |
| Missing, skipped, failed, cancelled, or mismatched required jobs/steps cannot pass | Provider rejects these cases; live check and Gate integration pending |
| Adversarial tests reject all relevant bypasses | Partial; direct record-only path covered, direct workspace writes remain possible |

IC-010 must remain open until the provider is active on the default branch, `Trusted CI Verification` is enforced as a required check, repository governance is independently verified, and the full negative test set is executed in CI. The current successful run #46162087890 would be rejected because Android unit tests and the iOS build step were skipped. This status document is not a security certification.

## Review sequencing

PR #10 is stacked on the CI-baseline work in PR #8 (`fix/ci-validation-baseline`) so its validation runs against the corrected documentation/link baseline. PR #10 does not merge PR #8 or change `main`.
