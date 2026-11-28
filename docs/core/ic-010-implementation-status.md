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

## Deliberately not solved here

- An agent with write access to the workspace can still edit `feature_list.json` directly. This is a known trust-boundary limitation, not a control this local patch can eliminate.
- The legacy `feature.py gate --sensors ...` command still accepts caller-supplied claims. It is now labelled untrusted, and local orchestration no longer calls it. IC-011 must replace it with independent Gate evaluation.
- The current CI workflow does not yet expose a complete trusted Verification/Evidence contract to the Core.
- Exact commit binding, allowlisted workflow/job identity, rejection of skipped or stale runs, and independent Gate consumption are not implemented.
- Human approval remains represented by a local CLI flag; IC-015 addresses attribution.

## Acceptance status

| IC-010 criterion | Status |
| --- | --- |
| Local record-only command cannot set sensor green | Implemented and regression-tested |
| Local sensor runner cannot write authoritative board state | Implemented and regression-tested |
| Local diagnostic orchestration cannot record a Gate | Implemented; review and CI validation pending |
| Trusted CI execution exposes actual result and immutable commit SHA | Pending |
| Trusted workflow/job identity and policy are validated | Pending |
| Missing, skipped, failed, cancelled, stale or mismatched results cannot pass | Pending independent Gate integration |
| Adversarial tests reject all relevant bypasses | Partial; direct record-only path covered, direct workspace writes remain possible |

IC-010 must remain open until the trusted CI result provider and the full negative test set are implemented. This status document is not a security certification.

## Review sequencing

PR #10 is stacked on the CI-baseline work in PR #8 (`fix/ci-validation-baseline`) so its validation runs against the corrected documentation/link baseline. PR #10 does not merge PR #8 or change `main`.
