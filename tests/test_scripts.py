#!/usr/bin/env python3
"""Unit tests for the bundled verification scripts, lifecycle hooks, and schema validator."""

import json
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
STOP_HOOK = os.path.join(REPO_ROOT, "hooks", "stop_diff_scan.py")
PRE_PUB_HOOK = os.path.join(REPO_ROOT, "hooks", "pre_publish_gate.py")


def run_cmd(cmd, cwd=None, stdin_text=None):
    return subprocess.run(cmd, cwd=cwd, input=stdin_text, capture_output=True, text=True)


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

    def test_swallowed_catch_fails_even_when_staged(self):
        with tempfile.TemporaryDirectory() as tmp:
            init_temp_repo(tmp)
            src = os.path.join(tmp, "app.js")
            with open(src, "w", encoding="utf-8") as f:
                f.write("export function run() {}\n")
            run_cmd(["git", "add", "app.js"], cwd=tmp)
            run_cmd(["git", "commit", "-q", "-m", "init"], cwd=tmp)

            with open(src, "w", encoding="utf-8") as f:
                f.write("export function run() { try { work(); } catch (e) {} }\n")
            run_cmd(["git", "add", "app.js"], cwd=tmp)

            res = run_cmd([DIFF_SCAN, "--repo", tmp])
            self.assertEqual(res.returncode, 1, res.stdout + res.stderr)

    def test_multiline_python_except_pass_and_js_catch_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            init_temp_repo(tmp)
            py_src = os.path.join(tmp, "sync.py")
            js_src = os.path.join(tmp, "sync.js")
            with open(py_src, "w", encoding="utf-8") as f:
                f.write("def save():\n    write_disk()\n")
            with open(js_src, "w", encoding="utf-8") as f:
                f.write("export function save() { writeDisk(); }\n")
            run_cmd(["git", "add", "."], cwd=tmp)
            run_cmd(["git", "commit", "-q", "-m", "init"], cwd=tmp)

            with open(py_src, "w", encoding="utf-8") as f:
                f.write("def save():\n    try:\n        write_disk()\n    except OSError:\n        pass\n")
            res_py = run_cmd([DIFF_SCAN, "--repo", tmp])
            self.assertEqual(res_py.returncode, 1, res_py.stdout + res_py.stderr)
            self.assertIn("except OSError:", res_py.stdout)

            # Reset Python file and test 2-line JS empty catch
            run_cmd(["git", "checkout", "--", "sync.py"], cwd=tmp)
            with open(js_src, "w", encoding="utf-8") as f:
                f.write("export function save() {\n  try {\n    writeDisk();\n  } catch (err) {\n    // ignore\n  }\n}\n")
            res_js = run_cmd([DIFF_SCAN, "--repo", tmp])
            self.assertEqual(res_js.returncode, 1, res_js.stdout + res_js.stderr)
            self.assertIn("catch (err)", res_js.stdout)

    def test_reasoned_inline_exception_passes_while_bare_ok_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            init_temp_repo(tmp)
            src = os.path.join(tmp, "cache.py")
            with open(src, "w", encoding="utf-8") as f:
                f.write("def warm():\n    return 1\n")
            run_cmd(["git", "add", "cache.py"], cwd=tmp)
            run_cmd(["git", "commit", "-q", "-m", "init"], cwd=tmp)

            # Bare `diff-scan: ok` without (<reason>) must still fail
            with open(src, "w", encoding="utf-8") as f:
                f.write("def warm():\n    try:\n         optional()\n    except FileNotFoundError: pass  # diff-scan: ok\n")
            res_bare = run_cmd([DIFF_SCAN, "--repo", tmp])
            self.assertEqual(res_bare.returncode, 1)

            # Explicit `diff-scan: ok (<reason>)` passes
            with open(src, "w", encoding="utf-8") as f:
                f.write(
                    "def warm():\n    try:\n        optional()\n"
                    "    except FileNotFoundError: pass  # diff-scan: ok (optional local cache miss)\n"
                )
            res_ok = run_cmd([DIFF_SCAN, "--repo", tmp])
            self.assertEqual(res_ok.returncode, 0, res_ok.stdout + res_ok.stderr)

    def test_html_placeholder_attribute_not_false_positive(self):
        with tempfile.TemporaryDirectory() as tmp:
            init_temp_repo(tmp)
            html = os.path.join(tmp, "index.html")
            with open(html, "w", encoding="utf-8") as f:
                f.write("<form></form>\n")
            run_cmd(["git", "add", "index.html"], cwd=tmp)
            run_cmd(["git", "commit", "-q", "-m", "init"], cwd=tmp)

            with open(html, "w", encoding="utf-8") as f:
                f.write('<form><input type="email" placeholder="you@domain.com"></form>\n')
            res = run_cmd([DIFF_SCAN, "--repo", tmp])
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)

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
    def test_repo_docs_and_skills_pass(self):
        targets = [
            os.path.join(REPO_ROOT, "README.md"),
            os.path.join(REPO_ROOT, "AGENTS.md"),
            os.path.join(REPO_ROOT, "SECURITY.md"),
            os.path.join(REPO_ROOT, "agents", "verifier.md"),
        ]
        for slug in sorted(os.listdir(os.path.join(REPO_ROOT, "skills"))):
            if slug == "clear-over-clever":
                continue
            skill_md = os.path.join(REPO_ROOT, "skills", slug, "SKILL.md")
            if os.path.isfile(skill_md):
                targets.append(skill_md)
        res = run_cmd([SLOP_CHECK, *targets])
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)

    def test_slop_prose_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = os.path.join(tmp, "doc.md")
            with open(bad, "w", encoding="utf-8") as f:
                f.write("In today's fast-paced world, this tool will supercharge your workflow.\n")
            res = run_cmd([SLOP_CHECK, bad])
            self.assertEqual(res.returncode, 1, res.stdout + res.stderr)


class TestAuditRepo(unittest.TestCase):
    def test_clean_repo_passes_strict(self):
        with tempfile.TemporaryDirectory() as tmp:
            init_temp_repo(tmp)
            with open(os.path.join(tmp, "LICENSE"), "w", encoding="utf-8") as f:
                f.write("MIT License\n")
            with open(os.path.join(tmp, "SECURITY.md"), "w", encoding="utf-8") as f:
                f.write("Contact: security@example.com\n")
            with open(os.path.join(tmp, "main.py"), "w", encoding="utf-8") as f:
                f.write("print('hello')\n")
            run_cmd(["git", "add", "."], cwd=tmp)
            run_cmd(["git", "commit", "-q", "-m", "init"], cwd=tmp)

            res = run_cmd([AUDIT_REPO, "--strict", "--repo", tmp])
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)

    def test_missing_security_md_fails_strict_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            init_temp_repo(tmp)
            with open(os.path.join(tmp, "LICENSE"), "w", encoding="utf-8") as f:
                f.write("MIT License\n")
            with open(os.path.join(tmp, "main.py"), "w", encoding="utf-8") as f:
                f.write("print('hello')\n")
            run_cmd(["git", "add", "."], cwd=tmp)
            run_cmd(["git", "commit", "-q", "-m", "init"], cwd=tmp)

            non_strict = run_cmd([AUDIT_REPO, "--repo", tmp])
            self.assertEqual(non_strict.returncode, 0, non_strict.stdout + non_strict.stderr)

            strict = run_cmd([AUDIT_REPO, "--strict", "--repo", tmp])
            self.assertEqual(strict.returncode, 1)

    def test_missing_license_and_env_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            init_temp_repo(tmp)
            with open(os.path.join(tmp, ".env"), "w", encoding="utf-8") as f:
                f.write("API_KEY=example\n")
            run_cmd(["git", "add", "-f", ".env"], cwd=tmp)
            run_cmd(["git", "commit", "-q", "-m", "add env"], cwd=tmp)

            res = run_cmd([AUDIT_REPO, "--repo", tmp])
            self.assertEqual(res.returncode, 1, res.stdout + res.stderr)

    def test_deleted_historical_binary_pyc_leak_still_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            init_temp_repo(tmp)
            with open(os.path.join(tmp, "LICENSE"), "w", encoding="utf-8") as f:
                f.write("MIT\n")
            pyc = os.path.join(tmp, "mod.pyc")
            with open(pyc, "wb") as f:
                f.write(b"\x00\x00\xda2/" + b"Users/janedoe/secret_project/mod.py\x00\x00")
            run_cmd(["git", "add", "."], cwd=tmp)
            run_cmd(["git", "commit", "-q", "-m", "commit binary pyc"], cwd=tmp)

            run_cmd(["git", "rm", "-q", "mod.pyc"], cwd=tmp)
            run_cmd(["git", "commit", "-q", "-m", "remove binary pyc"], cwd=tmp)

            res_full = run_cmd([AUDIT_REPO, "--repo", tmp])
            self.assertEqual(res_full.returncode, 1)
            self.assertIn("janedoe", res_full.stdout)

            res_head = run_cmd([AUDIT_REPO, "--head-only", "--repo", tmp])
            self.assertEqual(res_head.returncode, 0, res_head.stdout + res_head.stderr)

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

    def test_symlink_deduplication_and_json_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            real_dir = os.path.join(tmp, "real", "demo-skill")
            link_parent = os.path.join(tmp, "linked")
            os.makedirs(real_dir)
            os.makedirs(link_parent)
            with open(os.path.join(real_dir, "SKILL.md"), "w", encoding="utf-8") as f:
                f.write(
                    "---\n"
                    "name: demo-skill\n"
                    "description: Short test skill description for symlink deduplication test.\n"
                    "---\n\nBody.\n"
                )
            os.symlink(real_dir, os.path.join(link_parent, "demo-skill"))

            res = run_cmd([sys.executable, TOKEN_BUDGET, "--json", os.path.join(tmp, "real"), link_parent])
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            payload = json.loads(res.stdout)
            self.assertEqual(len(payload["skills"]), 1)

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
                    "Run `<skill-dir>/scripts/does-not-exist.sh`.\n"
                )
            res = run_cmd([sys.executable, TOKEN_BUDGET, "--strict", tmp])
            self.assertEqual(res.returncode, 1, res.stdout + res.stderr)


class TestLifecycleHooks(unittest.TestCase):
    def test_stop_hook_respects_continuation_guard_in_both_protocols(self):
        with tempfile.TemporaryDirectory() as tmp:
            init_temp_repo(tmp)
            src = os.path.join(tmp, "app.js")
            with open(src, "w", encoding="utf-8") as f:
                f.write("export function f() {}\n")
            run_cmd(["git", "add", "app.js"], cwd=tmp)
            run_cmd(["git", "commit", "-q", "-m", "init"], cwd=tmp)
            with open(src, "w", encoding="utf-8") as f:
                f.write("export function f() { try { x(); } catch (e) {} }\n")

            # First bounce blocks stop (Antigravity -> "continue", Claude -> "block")
            agy_1 = run_cmd(
                [sys.executable, STOP_HOOK],
                stdin_text=json.dumps({"hookEventName": "Stop", "continuationActive": False, "cwd": tmp}),
            )
            self.assertEqual(json.loads(agy_1.stdout).get("decision"), "continue")

            claude_1 = run_cmd(
                [sys.executable, STOP_HOOK],
                stdin_text=json.dumps({"hook_event_name": "Stop", "stop_hook_active": False, "cwd": tmp}),
            )
            self.assertEqual(json.loads(claude_1.stdout).get("decision"), "block")

            # Second bounce with continuationActive/stop_hook_active=True allows stop (no infinite loop)
            agy_2 = run_cmd(
                [sys.executable, STOP_HOOK],
                stdin_text=json.dumps({"hookEventName": "Stop", "continuationActive": True, "cwd": tmp}),
            )
            self.assertEqual(json.loads(agy_2.stdout), {})

            claude_2 = run_cmd(
                [sys.executable, STOP_HOOK],
                stdin_text=json.dumps({"hook_event_name": "Stop", "stop_hook_active": True, "cwd": tmp}),
            )
            self.assertEqual(json.loads(claude_2.stdout), {})

    def test_pre_publish_hook_allows_ordinary_commands_fast(self):
        agy = run_cmd(
            [sys.executable, PRE_PUB_HOOK],
            stdin_text=json.dumps({
                "hookEventName": "PreToolUse",
                "toolCall": {"name": "run_command", "args": {"CommandLine": "pytest -q"}},
                "cwd": REPO_ROOT,
            }),
        )
        self.assertEqual(json.loads(agy.stdout), {"decision": "allow"})


if __name__ == "__main__":
    unittest.main()
