#!/usr/bin/env python3
"""Unit tests for the bundled verification scripts."""

import os
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DIFF_SCAN = os.path.join(REPO_ROOT, "skills", "no-fake-success", "scripts", "diff-scan.sh")
SLOP_CHECK = os.path.join(REPO_ROOT, "skills", "clear-over-clever", "scripts", "slop-check.sh")
AUDIT_REPO = os.path.join(REPO_ROOT, "skills", "pre-publish-audit", "scripts", "audit-repo.sh")
TOKEN_BUDGET = os.path.join(REPO_ROOT, "skills", "audit-skills", "scripts", "token-budget.py")


def run_cmd(cmd, cwd=None):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)


def init_temp_repo(tmpdir):
    run_cmd(["git", "init", "-q"], cwd=tmpdir)
    run_cmd(["git", "config", "user.name", "Test Bot"], cwd=tmpdir)
    run_cmd(["git", "config", "user.email", "test@example.com"], cwd=tmpdir)


class TestDiffScan(unittest.TestCase):
    def test_clean_diff_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            init_temp_repo(tmp)
            src = os.path.join(tmp, "app.py")
            with open(src, "w", encoding="utf-8") as f:
                f.write("def add(a, b):\n    return a + b\n")
            run_cmd(["git", "add", "app.py"], cwd=tmp)
            run_cmd(["git", "commit", "-q", "-m", "init"], cwd=tmp)

            with open(src, "a", encoding="utf-8") as f:
                f.write("\ndef sub(a, b):\n    return a - b\n")

            res = run_cmd([DIFF_SCAN, "--repo", tmp])
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)

    def test_swallowed_catch_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            init_temp_repo(tmp)
            src = os.path.join(tmp, "app.js")
            with open(src, "w", encoding="utf-8") as f:
                f.write("export function run() {}\n")
            run_cmd(["git", "add", "app.js"], cwd=tmp)
            run_cmd(["git", "commit", "-q", "-m", "init"], cwd=tmp)

            with open(src, "w", encoding="utf-8") as f:
                f.write("export function run() { try { work(); } catch (e) {} }\n")

            res = run_cmd([DIFF_SCAN, "--repo", tmp])
            self.assertEqual(res.returncode, 1, res.stdout + res.stderr)

    def test_deleted_assertion_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            init_temp_repo(tmp)
            test_file = os.path.join(tmp, "app_test.py")
            with open(test_file, "w", encoding="utf-8") as f:
                f.write("def test_ok():\n    assert 1 == 1\n")
            run_cmd(["git", "add", "app_test.py"], cwd=tmp)
            run_cmd(["git", "commit", "-q", "-m", "init"], cwd=tmp)

            with open(test_file, "w", encoding="utf-8") as f:
                f.write("def test_ok():\n    pass\n")

            res = run_cmd([DIFF_SCAN, "--repo", tmp])
            self.assertEqual(res.returncode, 1, res.stdout + res.stderr)


class TestSlopCheck(unittest.TestCase):
    def test_repo_docs_pass(self):
        res = run_cmd([
            SLOP_CHECK,
            os.path.join(REPO_ROOT, "README.md"),
            os.path.join(REPO_ROOT, "AGENTS.md"),
        ])
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)

    def test_slop_prose_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = os.path.join(tmp, "doc.md")
            with open(bad, "w", encoding="utf-8") as f:
                f.write("In today's fast-paced world, this tool will supercharge your workflow.\n")
            res = run_cmd([SLOP_CHECK, bad])
            self.assertEqual(res.returncode, 1, res.stdout + res.stderr)


class TestAuditRepo(unittest.TestCase):
    def test_clean_repo_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            init_temp_repo(tmp)
            with open(os.path.join(tmp, "LICENSE"), "w", encoding="utf-8") as f:
                f.write("MIT License\n")
            with open(os.path.join(tmp, "main.py"), "w", encoding="utf-8") as f:
                f.write("print('hello')\n")
            run_cmd(["git", "add", "."], cwd=tmp)
            run_cmd(["git", "commit", "-q", "-m", "init"], cwd=tmp)

            res = run_cmd([AUDIT_REPO, "--repo", tmp])
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)

    def test_missing_license_and_env_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            init_temp_repo(tmp)
            with open(os.path.join(tmp, ".env"), "w", encoding="utf-8") as f:
                f.write("API_KEY=example\n")
            run_cmd(["git", "add", "-f", ".env"], cwd=tmp)
            run_cmd(["git", "commit", "-q", "-m", "add env"], cwd=tmp)

            res = run_cmd([AUDIT_REPO, "--repo", tmp])
            self.assertEqual(res.returncode, 1, res.stdout + res.stderr)

    def test_xss_sink_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            init_temp_repo(tmp)
            with open(os.path.join(tmp, "LICENSE"), "w", encoding="utf-8") as f:
                f.write("MIT\n")
            with open(os.path.join(tmp, "view.js"), "w", encoding="utf-8") as f:
                f.write("el.innerHTML = userInput;\n")
            run_cmd(["git", "add", "."], cwd=tmp)
            run_cmd(["git", "commit", "-q", "-m", "add sink"], cwd=tmp)

            res = run_cmd([AUDIT_REPO, "--repo", tmp])
            self.assertEqual(res.returncode, 1, res.stdout + res.stderr)


class TestTokenBudget(unittest.TestCase):
    def test_repo_skills_pass_strict(self):
        res = run_cmd([sys.executable, TOKEN_BUDGET, "--strict", os.path.join(REPO_ROOT, "skills")])
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)

    def test_missing_script_ref_fails_strict(self):
        with tempfile.TemporaryDirectory() as tmp:
            skill_dir = os.path.join(tmp, "demo-skill")
            os.makedirs(skill_dir)
            with open(os.path.join(skill_dir, "SKILL.md"), "w", encoding="utf-8") as f:
                f.write(
                    "---\n"
                    "name: demo-skill\n"
                    "description: Short test skill description for unit testing.\n"
                    "---\n\n"
                    "Run `scripts/does-not-exist.sh`.\n"
                )
            res = run_cmd([sys.executable, TOKEN_BUDGET, "--strict", tmp])
            self.assertEqual(res.returncode, 1, res.stdout + res.stderr)


if __name__ == "__main__":
    unittest.main()
