import unittest

from scripts.trusted_ci import (
    evaluate_run,
    verify_pr_control_plane_unchanged,
    verify_pr_workflow_unchanged,
)


SHA = "a" * 40
REPOSITORY = "example/mobile-app"
POLICY = {
    "workflow_id": 123,
    "workflow_name": "CI",
    "workflow_path": ".github/workflows/ci.yml",
    "target_branch": "main",
    "allowed_events": ["pull_request", "push"],
    "required_jobs": {
        "Harness integrity": ["Validate", "Unit tests"],
        "Android sensor": ["Android unit tests"],
    },
}


def make_run(**overrides):
    run = {
        "id": 900,
        "run_attempt": 1,
        "workflow_id": 123,
        "name": "CI",
        "path": ".github/workflows/ci.yml",
        "event": "pull_request",
        "status": "completed",
        "conclusion": "success",
        "head_branch": "feature/test",
        "head_sha": SHA,
        "repository": {"full_name": REPOSITORY},
        "pull_requests": [{"base": {"ref": "main"}}],
    }
    run.update(overrides)
    return run


def make_job(name, steps, **overrides):
    job = {
        "name": name,
        "run_id": 900,
        "run_attempt": 1,
        "head_sha": SHA,
        "status": "completed",
        "conclusion": "success",
        "steps": [
            {"name": step, "status": "completed", "conclusion": "success"}
            for step in steps
        ],
    }
    job.update(overrides)
    return job


def passing_jobs():
    return [
        make_job("Harness integrity", ["Validate", "Unit tests"]),
        make_job("Android sensor", ["Android unit tests"]),
    ]


class TrustedCIEvaluationTests(unittest.TestCase):
    def assert_rejected(self, run=None, jobs=None, expected_fragment=None):
        problems = evaluate_run(run or make_run(), jobs if jobs is not None else passing_jobs(), POLICY, REPOSITORY)
        self.assertTrue(problems)
        if expected_fragment:
            self.assertTrue(any(expected_fragment in item for item in problems), problems)

    def test_accepts_all_required_jobs_and_steps_for_exact_sha(self):
        self.assertEqual(evaluate_run(make_run(), passing_jobs(), POLICY, REPOSITORY), [])

    def test_rejects_wrong_workflow_id(self):
        self.assert_rejected(make_run(workflow_id=999), expected_fragment="Workflow ID")

    def test_rejects_failed_run(self):
        self.assert_rejected(make_run(conclusion="failure"), expected_fragment="not completed successfully")

    def test_rejects_wrong_repository(self):
        self.assert_rejected(make_run(repository={"full_name": "attacker/fork"}), expected_fragment="repository")

    def test_rejects_pull_request_to_unexpected_base(self):
        self.assert_rejected(
            make_run(pull_requests=[{"base": {"ref": "develop"}}]),
            expected_fragment="does not target",
        )

    def test_rejects_missing_required_job(self):
        self.assert_rejected(jobs=passing_jobs()[:1], expected_fragment="Android sensor")

    def test_rejects_job_for_different_sha(self):
        jobs = passing_jobs()
        jobs[0]["head_sha"] = "b" * 40
        self.assert_rejected(jobs=jobs, expected_fragment="different SHA")

    def test_rejects_skipped_required_step_even_when_job_is_success(self):
        jobs = passing_jobs()
        jobs[1]["steps"][0]["conclusion"] = "skipped"
        self.assert_rejected(jobs=jobs, expected_fragment="skipped is not a pass")

    def test_rejects_missing_required_step(self):
        jobs = passing_jobs()
        jobs[1]["steps"] = []
        self.assert_rejected(jobs=jobs, expected_fragment="missing or ambiguous")

    def test_rejects_job_from_another_attempt(self):
        jobs = passing_jobs()
        jobs[1]["run_attempt"] = 2
        self.assert_rejected(jobs=jobs, expected_fragment="different run attempt")

    def test_rejects_duplicate_required_job(self):
        jobs = passing_jobs()
        jobs.append(make_job("Android sensor", ["Android unit tests"]))
        self.assert_rejected(jobs=jobs, expected_fragment="missing or ambiguous")

    def test_rejects_incomplete_run(self):
        self.assert_rejected(make_run(status="in_progress"), expected_fragment="not completed successfully")

    def test_rejects_skipped_ios_build_even_when_job_is_success(self):
        jobs = passing_jobs()
        jobs.append(make_job("iOS build", ["Build (no signing)"]))
        jobs[-1]["steps"][0]["conclusion"] = "skipped"
        policy = dict(POLICY)
        policy["required_jobs"] = dict(POLICY["required_jobs"])
        policy["required_jobs"]["iOS build"] = ["Build (no signing)"]
        problems = evaluate_run(make_run(), jobs, policy, REPOSITORY)
        self.assertTrue(any("skipped is not a pass" in item for item in problems), problems)

    def test_rejects_pull_request_that_changes_ci_workflow(self):
        run = make_run(pull_requests=[{
            "base": {"ref": "main", "sha": "1" * 40},
            "head": {"sha": "2" * 40},
        }])
        blobs = {"1" * 40: "base-blob", "2" * 40: "changed-blob"}
        problems = verify_pr_workflow_unchanged(run, POLICY, lambda ref: blobs[ref])
        self.assertTrue(any("modifies the CI workflow" in item for item in problems), problems)

    def test_accepts_pull_request_with_unchanged_ci_workflow(self):
        run = make_run(pull_requests=[{
            "base": {"ref": "main", "sha": "1" * 40},
            "head": {"sha": "2" * 40},
        }])
        problems = verify_pr_workflow_unchanged(run, POLICY, lambda ref: "same-blob")
        self.assertEqual(problems, [])

    def test_rejects_pull_request_that_changes_protected_control_plane(self):
        run = make_run(pull_requests=[{
            "number": 44,
            "base": {"ref": "main"},
        }])
        policy = dict(POLICY)
        policy["protected_paths"] = [".github/workflows/", "scripts/", "Makefile"]
        changed = [
            {"filename": "src/Feature.swift"},
            {"filename": "scripts/feature.py"},
            {"filename": "docs/architecture.md"},
        ]
        problems = verify_pr_control_plane_unchanged(run, policy, lambda number: changed)
        self.assertEqual(len(problems), 1)
        self.assertIn("scripts/feature.py", problems[0])

    def test_rejects_renaming_a_protected_control_plane_file_outside_protected_path(self):
        run = make_run(pull_requests=[{
            "number": 45,
            "base": {"ref": "main"},
        }])
        policy = dict(POLICY)
        policy["protected_paths"] = ["scripts/"]
        changed = [{
            "filename": "tools/feature.py",
            "previous_filename": "scripts/feature.py",
        }]
        problems = verify_pr_control_plane_unchanged(run, policy, lambda number: changed)
        self.assertTrue(any("scripts/feature.py" in item for item in problems), problems)

    def test_accepts_pull_request_without_protected_path_changes(self):
        run = make_run(pull_requests=[{
            "number": 46,
            "base": {"ref": "main"},
        }])
        policy = dict(POLICY)
        policy["protected_paths"] = ["scripts/", "Makefile"]
        changed = [{"filename": "src/Feature.swift"}]
        problems = verify_pr_control_plane_unchanged(run, policy, lambda number: changed)
        self.assertEqual(problems, [])


if __name__ == "__main__":
    unittest.main()
