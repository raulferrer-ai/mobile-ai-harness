# Trusted CI Result Provider — GitHub Actions reference adapter

**Status:** Initial implementation proposal on `fix/ic-010-sensor-authority`; not yet active on the default branch and not a security certification.

## Trust model

The local agent can request CI, but it cannot authoritatively record the result. A separate `workflow_run` workflow executes from the repository's default branch after the ordinary `CI` workflow completes. It checks out only the default branch, reads the triggering run and its jobs through the GitHub Actions API, and publishes a commit-bound check named **Trusted CI Verification**.

The privileged workflow must never:
- check out the triggering pull-request SHA;
- execute scripts, artifacts, caches, or binaries produced by the triggering run;
- interpolate untrusted pull-request fields into shell commands;
- accept a local board status or caller-supplied list of passing checks.

## Validation contract

The initial repository policy is in `.github/trusted-ci-policy.json`. It allowlists the repository-specific CI workflow ID, workflow name and path, accepted events, target branch, required jobs, and required step names.

The provider rejects:
- a repository, workflow ID, name, or path mismatch;
- an unsupported event or a pull request not targeting `main`;
- an incomplete or unsuccessful workflow run;
- a missing, duplicated, failed, skipped, or incomplete required job or step;
- a job whose SHA, run ID, or attempt does not match the triggering run;
- an incomplete job listing from the API.

Optional steps are not required. In particular, Dependency Review remains optional while the repository variable is disabled; it is not evidence that the required secret scan passed.

The provider creates a check run on the exact `head_sha`. Its check name must be configured as a required status check in repository rules/branch protection before it can act as a merge gate.

Control-plane path changes are intentionally not self-certified by the same PR. The initial policy treats such changes as a manual-review boundary; a maintainer must review them separately and use an explicit administrative exception if the required check is later enforced. This avoids pretending that a change to the verifier, workflow, tests, or agent permissions can validate itself.

## Current policy implications

The current CI run `46162087890` is globally successful, but its Android unit-test and iOS build steps were skipped because the corresponding native project/toolchain entry points are not present. Under this policy the run is rejected as incomplete. This is intentional: a missing platform implementation cannot be treated as a passing platform verification.

## Activation sequence

1. Merge the reviewed verifier and policy to the default branch. GitHub only runs a `workflow_run` workflow when its definition exists on the default branch.
2. Confirm the trusted workflow can read Actions runs and create Checks using its narrowly scoped `GITHUB_TOKEN`.
3. Configure **Trusted CI Verification** as a required check for the protected target branch.
4. Configure branch protection/rulesets to require pull requests and the appropriate human review. Protect `.github/workflows/`, `.github/trusted-ci-policy.json`, `scripts/trusted_ci.py`, Gate logic, tests, and adapter permissions.
5. Replace the placeholder CODEOWNERS identities with real reviewers. The current repository file contains `@your-org/*` placeholders.
6. Verify settings independently. The current GitHub integration cannot read branch protection (API returns 403), and the repository ruleset query returned no rulesets. Therefore those controls are **not verified** at this stage.
7. Only after the required check is enforced and the control plane is protected may the result be consumed as trusted Evidence by IC-011.

## Important limitation

A GitHub Actions result proves that a workflow executed and its required steps succeeded. It does not prove that the tests are adequate, that the workflow definition was independently reviewed, or that a repository administrator cannot alter policy. Those guarantees depend on repository governance, protected control-plane paths, review, and the quality of the Engineering Profile's required checks.
