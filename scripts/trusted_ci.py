#!/usr/bin/env python3
"""Validate a completed GitHub Actions run and publish a commit-bound check.

This script is intended to run only from the trusted default-branch
workflow_run workflow. It never checks out or executes the triggering PR.
"""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


POLICY_PATH = Path(".github/trusted-ci-policy.json")
CHECK_NAME = "Trusted CI Verification"
SHA_RE = re.compile(r"^[0-9a-f]{40}$")


class VerificationError(Exception):
    """Raised when a workflow run cannot be trusted as passing evidence."""


def load_policy(path: Path = POLICY_PATH) -> dict[str, Any]:
    with path.open(encoding="utf-8") as handle:
        policy = json.load(handle)
    if policy.get("schema_version") != 1:
        raise VerificationError("Unsupported trusted CI policy schema.")
    if not isinstance(policy.get("workflow_id"), int):
        raise VerificationError("Policy must configure the repository-specific workflow_id.")
    if not policy.get("required_jobs"):
        raise VerificationError("Policy must define at least one required job.")
    return policy


def evaluate_run(
    run: dict[str, Any],
    jobs: list[dict[str, Any]],
    policy: dict[str, Any],
    repository: str,
) -> list[str]:
    """Return all reasons the run is not acceptable; an empty list means pass."""
    problems: list[str] = []

    if run.get("repository", {}).get("full_name") != repository:
        problems.append("Workflow run repository does not match the trusted repository.")
    if run.get("workflow_id") != policy["workflow_id"]:
        problems.append("Workflow ID is not allowlisted.")
    if run.get("name") != policy["workflow_name"]:
        problems.append("Workflow name does not match policy.")
    if run.get("path") != policy["workflow_path"]:
        problems.append("Workflow path does not match policy.")
    if run.get("event") not in policy["allowed_events"]:
        problems.append("Workflow event is not allowed.")
    if run.get("status") != "completed" or run.get("conclusion") != "success":
        problems.append("Workflow run is not completed successfully.")

    head_sha = run.get("head_sha", "")
    if not isinstance(head_sha, str) or not SHA_RE.fullmatch(head_sha):
        problems.append("Workflow run has no valid immutable head SHA.")

    event = run.get("event")
    if event == "push" and run.get("head_branch") != policy["target_branch"]:
        problems.append("Push run is not for the configured target branch.")
    elif event == "pull_request":
        pull_requests = run.get("pull_requests") or []
        if not pull_requests:
            problems.append("Pull-request run has no associated pull request metadata.")
        elif not any(
            pr.get("base", {}).get("ref") == policy["target_branch"]
            for pr in pull_requests
        ):
            problems.append("Pull request does not target the configured branch.")

    run_id = run.get("id")
    run_attempt = run.get("run_attempt")
    if not isinstance(run_id, int) or not isinstance(run_attempt, int):
        problems.append("Workflow run identity or attempt is missing.")

    by_name: dict[str, list[dict[str, Any]]] = {}
    for job in jobs:
        by_name.setdefault(str(job.get("name", "")), []).append(job)

    for job_name, required_steps in policy["required_jobs"].items():
        matches = by_name.get(job_name, [])
        if len(matches) != 1:
            problems.append(f"Required job '{job_name}' is missing or ambiguous.")
            continue

        job = matches[0]
        if job.get("status") != "completed" or job.get("conclusion") != "success":
            problems.append(f"Required job '{job_name}' did not complete successfully.")
        if job.get("head_sha") != head_sha:
            problems.append(f"Required job '{job_name}' is bound to a different SHA.")
        if job.get("run_id") != run_id or job.get("run_attempt") != run_attempt:
            problems.append(f"Required job '{job_name}' belongs to a different run attempt.")

        steps_by_name: dict[str, list[dict[str, Any]]] = {}
        for step in job.get("steps") or []:
            steps_by_name.setdefault(str(step.get("name", "")), []).append(step)

        for step_name in required_steps:
            step_matches = steps_by_name.get(step_name, [])
            if len(step_matches) != 1:
                problems.append(
                    f"Required step '{step_name}' in job '{job_name}' is missing or ambiguous."
                )
                continue
            step = step_matches[0]
            if step.get("status") != "completed" or step.get("conclusion") != "success":
                problems.append(
                    f"Required step '{step_name}' in job '{job_name}' "
                    "did not complete successfully (skipped is not a pass)."
                )

    return problems


def verify_pr_workflow_unchanged(
    run: dict[str, Any],
    policy: dict[str, Any],
    blob_sha_for_ref: Any,
) -> list[str]:
    """Reject PRs that modify the workflow whose output is being evaluated."""
    if run.get("event") != "pull_request":
        return []

    problems: list[str] = []
    pull_requests = run.get("pull_requests") or []
    for pr in pull_requests:
        base = pr.get("base") or {}
        base_ref = base.get("ref")
        base_sha = base.get("sha")
        head_sha = (pr.get("head") or {}).get("sha") or run.get("head_sha")
        if base_ref != policy["target_branch"]:
            continue
        if not isinstance(base_sha, str) or not isinstance(head_sha, str):
            problems.append("Pull request is missing base/head SHA metadata for workflow integrity validation.")
            continue
        try:
            base_blob = blob_sha_for_ref(base_sha)
            head_blob = blob_sha_for_ref(head_sha)
        except (KeyError, VerificationError, ValueError) as error:
            problems.append(f"Could not validate CI workflow integrity: {error}")
            continue
        if not base_blob or not head_blob or base_blob != head_blob:
            problems.append(
                "Pull request modifies the CI workflow being evaluated; "
                "that control-plane change requires separate human review."
            )
    return problems


def verify_pr_control_plane_unchanged(
    run: dict[str, Any],
    policy: dict[str, Any],
    changed_files_for_pr: Any,
) -> list[str]:
    """Fail closed when a PR changes paths that define or enforce CI authority."""
    if run.get("event") != "pull_request":
        return []

    problems: list[str] = []
    protected_paths = policy.get("protected_paths") or []
    for pr in run.get("pull_requests") or []:
        if (pr.get("base") or {}).get("ref") != policy["target_branch"]:
            continue
        number = pr.get("number")
        if not isinstance(number, int):
            problems.append("Pull request number is missing; control-plane changes cannot be checked.")
            continue
        try:
            changed_files = changed_files_for_pr(number)
        except (KeyError, VerificationError, ValueError) as error:
            problems.append(f"Could not inspect pull-request files for control-plane changes: {error}")
            continue

        for changed in changed_files:
            candidates = [changed.get("filename"), changed.get("previous_filename")]
            for filename in filter(None, candidates):
                for protected in protected_paths:
                    matches = (
                        filename.startswith(protected)
                        if protected.endswith("/")
                        else filename == protected
                    )
                    if matches:
                        problems.append(
                            f"Pull request changes protected control-plane path '{filename}'; "
                            "this change requires separate human review."
                        )
                        break
    return problems


def api_request(method: str, url: str, token: str, payload: dict[str, Any] | None = None) -> Any:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    request = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": "2022-11-28",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            raw = response.read()
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")
        raise VerificationError(f"GitHub API {method} failed ({error.code}): {detail}") from error
    except urllib.error.URLError as error:
        raise VerificationError(f"GitHub API is unavailable: {error}") from error
    if not raw:
        return {}
    return json.loads(raw.decode("utf-8"))


def publish_check(
    repository: str,
    sha: str,
    run: dict[str, Any],
    problems: list[str],
    token: str,
) -> None:
    api_url = os.environ.get("GITHUB_API_URL", "https://api.github.com").rstrip("/")
    conclusion = "success" if not problems else "failure"
    summary = (
        "All required CI jobs and steps completed successfully for this exact commit."
        if not problems
        else "The CI run is not acceptable as trusted verification.\n\n"
             + "\n".join(f"- {problem}" for problem in problems)
    )
    payload = {
        "name": CHECK_NAME,
        "head_sha": sha,
        "external_id": f"{run.get('id')}:{run.get('run_attempt')}",
        "status": "completed",
        "conclusion": conclusion,
        "started_at": run.get("run_started_at") or run.get("created_at"),
        "completed_at": run.get("updated_at"),
        "output": {
            "title": "Trusted CI verification passed" if not problems else "Trusted CI verification failed",
            "summary": summary,
        },
    }
    api_request(
        "POST",
        f"{api_url}/repos/{repository}/check-runs",
        token,
        payload,
    )


def main() -> int:
    token = os.environ.get("GITHUB_TOKEN")
    repository = os.environ.get("GITHUB_REPOSITORY")
    event_path = os.environ.get("GITHUB_EVENT_PATH")
    if not token or not repository or not event_path:
        print("GITHUB_TOKEN, GITHUB_REPOSITORY and GITHUB_EVENT_PATH are required.", file=sys.stderr)
        return 2

    try:
        policy = load_policy()
        with open(event_path, encoding="utf-8") as handle:
            event_payload = json.load(handle)
        event_run = event_payload.get("workflow_run") or {}
        event_repository = (event_payload.get("repository") or {}).get("full_name")
        if event_repository != repository:
            raise VerificationError("Webhook repository does not match GITHUB_REPOSITORY.")
        run_id = event_run.get("id")
        event_sha = event_run.get("head_sha")
        event_attempt = event_run.get("run_attempt")
        if not isinstance(run_id, int) or not isinstance(event_sha, str) or not SHA_RE.fullmatch(event_sha):
            raise VerificationError("Event is missing a valid run ID or head SHA.")

        api_url = os.environ.get("GITHUB_API_URL", "https://api.github.com").rstrip("/")
        run = api_request(
            "GET",
            f"{api_url}/repos/{repository}/actions/runs/{run_id}",
            token,
        )
        if (
            run.get("id") != run_id
            or run.get("head_sha") != event_sha
            or run.get("run_attempt") != event_attempt
        ):
            raise VerificationError("Webhook run identity does not match the canonical Actions API record.")
        sha = run.get("head_sha")

        jobs_response = api_request(
            "GET",
            f"{api_url}/repos/{repository}/actions/runs/{run_id}/jobs?per_page=100&filter=latest",
            token,
        )
        jobs = jobs_response.get("jobs") or []
        if jobs_response.get("total_count") != len(jobs):
            raise VerificationError("Job list is incomplete; refusing to evaluate partial evidence.")

        problems = evaluate_run(run, jobs, policy, repository)

        if run.get("event") == "pull_request":
            def workflow_blob_sha(ref: str) -> str | None:
                result = api_request(
                    "GET",
                    f"{api_url}/repos/{repository}/contents/{policy['workflow_path']}?ref={ref}",
                    token,
                )
                return result.get("sha")

            def changed_files_for_pr(number: int) -> list[dict[str, Any]]:
                collected: list[dict[str, Any]] = []
                for page in range(1, 101):
                    page_files = api_request(
                        "GET",
                        f"{api_url}/repos/{repository}/pulls/{number}/files?per_page=100&page={page}",
                        token,
                    )
                    if not isinstance(page_files, list):
                        raise VerificationError("GitHub returned an invalid pull-request file list.")
                    collected.extend(page_files)
                    if len(page_files) < 100:
                        return collected
                raise VerificationError("Pull request has too many changed-file pages to inspect safely.")

            problems.extend(verify_pr_workflow_unchanged(run, policy, workflow_blob_sha))
            problems.extend(verify_pr_control_plane_unchanged(run, policy, changed_files_for_pr))

        publish_check(repository, sha, run, problems, token)
        if problems:
            print("Trusted CI verification failed:")
            for problem in problems:
                print(f"- {problem}")
            return 1
        print(f"Trusted CI verification passed for {sha}.")
        return 0
    except (OSError, ValueError, VerificationError, KeyError) as error:
        print(f"Trusted CI verification could not complete: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
