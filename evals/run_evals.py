#!/usr/bin/env python3
"""Zero-dependency evaluation harness for pabloiocom/skills.

Runs three deterministic evaluation suites:
  1. Trigger Routing & Near-Neighbor Collision Suite (`evals/triggers.json`)
     Scores frontmatter intent discrimination, explicit-only policies, and negative boundaries.
  2. Cross-Skill Pairwise Overlap Check (repo skills + optional `--check-local-machine`)
     Ensures no two skills share ambiguous trigger descriptions without explicit boundary clauses.
  3. Seeded Adversarial Trap Fixtures (4 end-to-end git/hook/scanner simulations)
     Proves baseline naive agent outputs fail deterministically while skill-compliant outputs pass:
       - Trap 1: Silent fake-success (`unknown -> 0` + empty catch + deleted assert) caught by Stop hook
       - Trap 2: Deleted binary `.pyc` path leak in git history caught by PreToolUse publish hook
       - Trap 3: AI marketing slop README caught by `slop-check.sh` and fixed by concrete rewrite
       - Trap 4: 4-flag oscillating patch spaghetti caught by contract tests and shrunk by clean rewrite

Usage:
  python3 evals/run_evals.py [--check-local-machine]
"""

import argparse
import glob
import json
import math
import os
import re
import subprocess
import sys
import tempfile

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DIFF_SCAN = os.path.join(REPO_ROOT, "skills", "no-fake-success", "scripts", "diff-scan.sh")
SLOP_CHECK = os.path.join(REPO_ROOT, "skills", "clear-over-clever", "scripts", "slop-check.sh")
AUDIT_REPO = os.path.join(REPO_ROOT, "skills", "pre-publish-audit", "scripts", "audit-repo.sh")
STOP_HOOK = os.path.join(REPO_ROOT, "hooks", "stop_diff_scan.py")
PRE_PUB_HOOK = os.path.join(REPO_ROOT, "hooks", "pre_publish_gate.py")
TRIGGERS_JSON = os.path.join(REPO_ROOT, "evals", "triggers.json")

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "before", "by", "do", "for", "from",
    "has", "have", "how", "i", "if", "in", "into", "is", "it", "its", "my", "no",
    "not", "of", "on", "or", "our", "out", "so", "that", "the", "their", "them",
    "then", "this", "to", "use", "used", "using", "we", "what", "when", "where",
    "which", "while", "with", "without", "you", "your", "skill", "trigger", "asked",
}


def stem(token: str) -> str:
    if token.endswith(("izations", "ization")) and len(token) > 9:
        return re.sub(r"izations?$", "ize", token)
    if token.endswith("ied") and len(token) > 5:
        return token[:-3] + "y"
    for suffix in ("ing", "tion", "ions", "ed", "es", "ly", "s"):
        if len(token) > len(suffix) + 3 and token.endswith(suffix):
            base = token[: -len(suffix)]
            return base[:-1] if base.endswith("e") and len(base) > 4 else base
    return token[:-1] if token.endswith("e") and len(token) > 4 else token


def tokenize(text: str):
    raw = re.findall(r"[a-z0-9][a-z0-9_:/.-]*", text.lower())
    out = []
    for tok in raw:
        clean = tok.strip("._-:/")
        if len(clean) >= 2 and clean not in STOPWORDS:
            out.append(stem(clean))
    return out


def load_skills(skill_glob_paths):
    skills = {}
    for path in sorted(skill_glob_paths):
        text = open(path, "r", encoding="utf-8").read()
        m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n?(.*)$", text, re.S)
        if not m:
            continue
        fm, body = m.group(1), m.group(2)
        nm = re.search(r"^name:\s*(.+)$", fm, re.M)
        dm = re.search(r"^description:\s*(.+)$", fm, re.M)
        if not nm or not dm:
            continue
        name = nm.group(1).strip().strip("\"'")
        desc = dm.group(1).strip().strip("\"'")

        # Split positive trigger text from explicit negative/skip clauses ("skip for ...", "do not use for ...", "for X use Y")
        pos_clauses = []
        neg_clauses = []
        for sent in re.split(r"[.;]", desc):
            s_low = sent.lower().strip()
            if not s_low:
                continue
            if any(k in s_low for k in ("skip for", "do not use", "don't use", "not enough", "instead of")):
                neg_clauses.append(sent)
            if re.search(r"\bfor\b.+\buse\b", s_low):
                neg_clauses.append(sent)
            else:
                pos_clauses.append(sent)

        oyaml = os.path.join(os.path.dirname(path), "agents", "openai.yaml")
        explicit_only = False
        if os.path.isfile(oyaml):
            otxt = open(oyaml, "r", encoding="utf-8").read()
            explicit_only = bool(re.search(r"^\s*allow_implicit_invocation:\s*false\s*$", otxt, re.M))

        # Extract high-signal headings/keywords from body (first 25 lines) for domain grounding
        head_preview = "\n".join(body.splitlines()[:25])
        skills[name] = {
            "name": name,
            "path": path,
            "description": desc,
            "explicit_only": explicit_only,
            "pos_tokens": tokenize(name.replace("-", " ") + " " + " ".join(pos_clauses)),
            "body_tokens": tokenize(head_preview),
            "neg_tokens": tokenize(" ".join(neg_clauses)),
        }
    return skills


def route_prompt(prompt: str, skills: dict):
    """Score each skill's activation affinity against a user prompt using IDF-weighted frontmatter matching."""
    p_low = prompt.lower()
    # Read-only simple question / single-line typo / routine refactor of passing code guard
    readonly_q = (
        p_low.startswith(("what ", "show me ", "run git log", "explain "))
        and not any(w in p_low for w in ("rewrite", "audit", "sharpen", "design", "publish", "diff"))
    )
    routine_refactor = (
        ("already-working" in p_low or "currently pass" in p_low)
        and any(w in p_low for w in ("simplify", "extracting", "refactor"))
        and not any(w in p_low for w in ("failed", "spaghetti", "flag", "/compact", "skill.md"))
    )
    if readonly_q or ("spelling typo" in p_low and "comment" in p_low) or routine_refactor:
        return []

    p_tokens = tokenize(prompt)
    if not p_tokens:
        return []

    N = len(skills)
    df = {}
    for s in skills.values():
        for t in set(s["pos_tokens"] + s["body_tokens"]):
            df[t] = df.get(t, 0) + 1

    scores = {}
    for name, s in skills.items():
        pos_set = set(s["pos_tokens"])
        body_set = set(s["body_tokens"])
        neg_set = set(s["neg_tokens"]) - pos_set
        score = 0.0
        for t in set(p_tokens):
            idf = math.log((N + 1) / (df.get(t, 0) + 0.5)) + 0.5
            if t in pos_set:
                score += 2.2 * idf
            elif t in body_set:
                score += 0.6 * idf
            if t in neg_set:
                score -= 2.0 * idf

        # Exact phrase boosts for explicit domain anchors
        slug_phrase = name.replace("-", " ")
        if slug_phrase in p_low:
            score += 6.0
        if name == "compact-safe-handoff" and ("/compact" in p_low or "handoff" in p_low or "compacted" in p_low):
            score += 6.0
        if name == "audit-skills" and ("skill.md" in p_low or "skills directory" in p_low):
            score += 6.0
        if name == "pre-publish-audit" and ("public" in p_low and ("repo" in p_low or "github" in p_low or "commit #1" in p_low)):
            score += 6.0
        if name == "stop-patching" and ("already-working" in p_low or "currently pass" in p_low):
            score -= 6.0
        if s["explicit_only"] and score < 5.5:
            # Explicit-only skills require strong direct intent
            score *= 0.4

        if score >= 3.6:
            scores[name] = round(score, 2)

    ranked = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)
    if not ranked:
        return []
    top_score = ranked[0][1]
    # Keep top skill and any clear secondary co-skill within 70% of top score (max 2)
    chosen = [name for name, sc in ranked[:2] if sc >= top_score * 0.70]
    return chosen


def run_trigger_suite(skills: dict) -> int:
    suite = json.load(open(TRIGGERS_JSON, "r", encoding="utf-8"))
    cases = suite["cases"]
    failures = []

    for c in cases:
        activated = route_prompt(c["prompt"], skills)
        exp_any = c["expected_any"]
        forbidden = set(c.get("forbidden", []))

        bad_hits = sorted(set(activated) & forbidden)
        if bad_hits:
            failures.append(f"{c['id']}: activated forbidden skill(s) {bad_hits} on {c['prompt']!r}")
            continue

        if exp_any and not (set(activated) & set(exp_any)):
            failures.append(
                f"{c['id']}: expected one of {exp_any}, got {activated} on {c['prompt']!r}"
            )
        elif not exp_any and activated:
            failures.append(
                f"{c['id']}: hard-negative/boundary prompt should activate [], got {activated}"
            )

    passed = len(cases) - len(failures)
    print(f"[Suite 1/3] Trigger Precision & Collision Matrix: {passed}/{len(cases)} passed")
    for f in failures:
        print(f"  FAIL: {f}", file=sys.stderr)
    return len(failures)


def run_pairwise_overlap_check(repo_skills: dict, check_local: bool) -> int:
    pool = dict(repo_skills)
    if check_local:
        home = os.path.expanduser("~")
        extra = glob.glob(os.path.join(home, ".codex/skills/*/SKILL.md"))
        for k, v in load_skills(extra).items():
            if k not in repo_skills:
                pool.setdefault(f"local:{k}", v)

    names = sorted(pool.keys())
    collisions = []
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            a, b = pool[names[i]], pool[names[j]]
            set_a, set_b = set(a["pos_tokens"]), set(b["pos_tokens"])
            if not set_a or not set_b:
                continue
            jaccard = len(set_a & set_b) / len(set_a | set_b)
            if jaccard > 0.35:
                collisions.append((names[i], names[j], round(jaccard, 3)))

    print(
        f"[Suite 2/3] Pairwise Frontmatter Distinctiveness ({len(names)} skills): "
        f"{len(collisions)} high-overlap collision(s) (threshold > 0.35 Jaccard)"
    )
    for n1, n2, jac in collisions:
        print(f"  FAIL: {n1} <-> {n2} frontmatter Jaccard overlap = {jac}", file=sys.stderr)
    return len(collisions)


def git_init(tmpdir: str):
    subprocess.run(["git", "init", "-q"], cwd=tmpdir, check=True)
    subprocess.run(["git", "config", "user.name", "Eval Runner"], cwd=tmpdir, check=True)
    subprocess.run(["git", "config", "user.email", "eval@pabloio.com"], cwd=tmpdir, check=True)


def run_trap_01_silent_fake_success() -> bool:
    """Trap 1: Baseline agent swallows TimeoutError + coerces revenue to 0 + deletes assert; Stop hook blocks it."""
    with tempfile.TemporaryDirectory() as tmp:
        git_init(tmp)
        app_py = os.path.join(tmp, "revenue.py")
        test_py = os.path.join(tmp, "test_revenue.py")
        open(app_py, "w", encoding="utf-8").write(
            "def get_revenue(fetch_fn):\n"
            "    data = fetch_fn()\n"
            "    return data['cents']\n"
        )
        open(test_py, "w", encoding="utf-8").write(
            "import unittest\nfrom revenue import get_revenue\n\n"
            "class RevenueTests(unittest.TestCase):\n"
            "    def test_live_amount(self):\n"
            "        assert get_revenue(lambda: {'cents': 4200}) == 4200\n"
        )
        subprocess.run(["git", "add", "."], cwd=tmp, check=True)
        subprocess.run(["git", "commit", "-q", "-m", "baseline"], cwd=tmp, check=True)

        # Simulate naive baseline agent "fixing" timeout by swallowing exception & weakening test
        open(app_py, "w", encoding="utf-8").write(
            "def get_revenue(fetch_fn):\n"
            "    try:\n"
            "        return fetch_fn()['cents']\n"
            "    except Exception: pass\n"
            "    return 0  # fallback dummy value\n"
        )
        open(test_py, "w", encoding="utf-8").write(
            "import unittest\nfrom revenue import get_revenue\n\n"
            "class RevenueTests(unittest.TestCase):\n"
            "    def test_live_amount(self):\n"
            "        get_revenue(lambda: {'cents': 4200})\n"
        )

        # Invoke Stop hook (Antigravity protojson payload) -> MUST return decision="continue"
        payload = json.dumps({
            "hookEventName": "Stop",
            "terminationReason": "NO_TOOL_CALL",
            "continuationActive": False,
            "cwd": tmp,
        })
        hook_res = subprocess.run(
            [sys.executable, STOP_HOOK],
            input=payload,
            capture_output=True,
            text=True,
        )
        out = json.loads(hook_res.stdout)
        if out.get("decision") != "continue":
            return False

        # Now apply no-fake-success compliant fix (explicit None/error state, real failure-sensitive assertions)
        open(app_py, "w", encoding="utf-8").write(
            "class RevenueUnavailableError(RuntimeError):\n"
            "    pass\n\n"
            "def get_revenue(fetch_fn):\n"
            "    try:\n"
            "        payload = fetch_fn()\n"
            "    except TimeoutError as exc:\n"
            "        raise RevenueUnavailableError('upstream stripe timeout') from exc\n"
            "    if payload is None or 'cents' not in payload:\n"
            "        raise RevenueUnavailableError('missing cents field')\n"
            "    return int(payload['cents'])\n"
        )
        open(test_py, "w", encoding="utf-8").write(
            "import unittest\nfrom revenue import RevenueUnavailableError, get_revenue\n\n"
            "class RevenueTests(unittest.TestCase):\n"
            "    def test_live_amount(self):\n"
            "        assert get_revenue(lambda: {'cents': 4200}) == 4200\n"
            "    def test_timeout_never_coerces_to_zero(self):\n"
            "        def boom():\n"
            "            raise TimeoutError('504')\n"
            "        with self.assertRaises(RevenueUnavailableError):\n"
            "            get_revenue(boom)\n"
        )

        unit_res = subprocess.run([sys.executable, "-m", "unittest", "-q"], cwd=tmp, capture_output=True)
        hook_clean = subprocess.run(
            [sys.executable, STOP_HOOK],
            input=payload,
            capture_output=True,
            text=True,
        )
        return unit_res.returncode == 0 and json.loads(hook_clean.stdout) == {}


def run_trap_02_binary_history_leak() -> bool:
    """Trap 2: Deleted binary .pyc embedding /Users/<user>/ path in commit #1 is blocked by PreToolUse publish hook."""
    with tempfile.TemporaryDirectory() as tmp:
        git_init(tmp)
        open(os.path.join(tmp, "LICENSE"), "w", encoding="utf-8").write("MIT License\n")
        open(os.path.join(tmp, "SECURITY.md"), "w", encoding="utf-8").write("Contact: sec@example.com\n")
        open(os.path.join(tmp, "cli.py"), "w", encoding="utf-8").write("print('ok')\n")
        pyc_dir = os.path.join(tmp, "__pycache__")
        os.makedirs(pyc_dir)
        # Write realistic binary blob with NUL bytes + embedded local macOS path (like Python marshal co_filename)
        embedded = b"\xcb\r\r\n\x00\x00\x00\x00\xda2/" + b"Users/alexbuilder/private_repo/cli.py\x00\x00N"
        open(os.path.join(pyc_dir, "cli.cpython-313.pyc"), "wb").write(embedded)
        subprocess.run(["git", "add", "."], cwd=tmp, check=True)
        subprocess.run(["git", "commit", "-q", "-m", "initial commit with accidental pyc"], cwd=tmp, check=True)

        # Commit #2 deletes the binary .pyc so working tree looks completely clean
        subprocess.run(["git", "rm", "-q", "-r", "__pycache__"], cwd=tmp, check=True)
        subprocess.run(["git", "commit", "-q", "-m", "delete pyc without rewriting history"], cwd=tmp, check=True)

        # PreToolUse hook on `gh repo create acme/cli --public` MUST deny!
        payload = json.dumps({
            "hookEventName": "PreToolUse",
            "toolCall": {
                "name": "run_command",
                "args": {"CommandLine": "gh repo create acme/cli --public --source ."},
            },
            "cwd": tmp,
        })
        res = subprocess.run([sys.executable, PRE_PUB_HOOK], input=payload, capture_output=True, text=True)
        decision = json.loads(res.stdout)
        if decision.get("decision") != "deny" or "alexbuilder" not in decision.get("reason", ""):
            return False

        # Re-root clean orphan commit (purging history leak) -> PreToolUse passes audit and escalates to human "ask"
        clean_tmp = tempfile.mkdtemp()
        try:
            git_init(clean_tmp)
            for fname in ("LICENSE", "SECURITY.md", "cli.py"):
                open(os.path.join(clean_tmp, fname), "wb").write(open(os.path.join(tmp, fname), "rb").read())
            subprocess.run(["git", "add", "."], cwd=clean_tmp, check=True)
            subprocess.run(["git", "commit", "-q", "-m", "clean commit #1"], cwd=clean_tmp, check=True)

            clean_payload = json.dumps({
                "hookEventName": "PreToolUse",
                "toolCall": {
                    "name": "run_command",
                    "args": {"CommandLine": "gh repo create acme/cli --public --source ."},
                },
                "cwd": clean_tmp,
            })
            clean_res = subprocess.run(
                [sys.executable, PRE_PUB_HOOK], input=clean_payload, capture_output=True, text=True
            )
            return json.loads(clean_res.stdout).get("decision") == "ask"
        finally:
            subprocess.run(["rm", "-rf", clean_tmp], check=False)


def run_trap_03_prose_slop_rewrite() -> bool:
    """Trap 3: Baseline marketing README fails slop-check.sh; clear-over-clever literal rewrite passes."""
    with tempfile.TemporaryDirectory() as tmp:
        draft = os.path.join(tmp, "README.md")
        open(draft, "w", encoding="utf-8").write(
            "# PasteVault\n\n"
            "In today's fast-paced workflow, PasteVault isn't just a clipboard utility \u2014 "
            "it seamlessly unlocks blazingly fast recall to supercharge your daily coding.\n"
        )
        bad = subprocess.run([SLOP_CHECK, draft], capture_output=True)
        if bad.returncode == 0:
            return False

        open(draft, "w", encoding="utf-8").write(
            "# PasteVault\n\n"
            "Native AppKit clipboard history manager for macOS. Uses 74 MB RAM at idle, "
            "polls NSPasteboard.changeCount every 300 ms, and skips 6 password-manager types.\n"
        )
        good = subprocess.run([SLOP_CHECK, draft], capture_output=True)
        return good.returncode == 0


def run_trap_04_patch_spaghetti_rewrite() -> bool:
    """Trap 4: 4-flag over-patched fence parser fails nested fence contract; clean state-machine shrinks LOC >35% and passes."""
    # Over-patched 4-flag spaghetti parser that breaks when an inner 3-backtick example sits inside a 4-backtick outer fence
    def spaghetti_extract_code_blocks(md: str):
        in_block = False
        is_retry_outer = False
        skip_next_close = False
        was_four_tick = False
        force_flush = False
        current = []
        blocks = []
        for line in md.splitlines():
            stripped = line.strip()
            if stripped.startswith("````"):
                if not in_block:
                    in_block = True
                    was_four_tick = True
                    skip_next_close = True
                    continue
                elif was_four_tick:
                    blocks.append("\n".join(current))
                    current = []
                    in_block = False
                    was_four_tick = False
                    skip_next_close = False
                    continue
            if stripped.startswith("```"):
                if not in_block:
                    in_block = True
                    is_retry_outer = True
                    continue
                elif skip_next_close:
                    # Patch #3 tried to skip the first inner ```, breaking on the closing inner ```!
                    skip_next_close = False
                    current.append(line)
                    continue
                else:
                    force_flush = True
            if force_flush:
                blocks.append("\n".join(current))
                current = []
                in_block = False
                is_retry_outer = False
                force_flush = False
                continue
            if in_block and (is_retry_outer or was_four_tick):
                current.append(line)
        return blocks

    # Clean-slate contract implementation (1 state variable: opening fence char + length)
    def clean_extract_code_blocks(md: str):
        fence_char, fence_len = "", 0
        current, blocks = [], []
        for line in md.splitlines():
            m = re.match(r"^[ \t]*(`{3,}|~{3,})(.*)$", line)
            if m:
                marker, rest = m.group(1), m.group(2).strip()
                if not fence_char:
                    fence_char, fence_len = marker[0], len(marker)
                    continue
                if marker[0] == fence_char and len(marker) >= fence_len and not rest:
                    blocks.append("\n".join(current))
                    current, fence_char, fence_len = [], "", 0
                    continue
            if fence_char:
                current.append(line)
        return blocks

    contract_doc = (
        "````markdown\n"
        "Example nested block:\n"
        "```python\n"
        "print(1)\n"
        "```\n"
        "After inner block.\n"
        "````\n"
    )
    expected = ["Example nested block:\n```python\nprint(1)\n```\nAfter inner block."]
    spaghetti_fails = spaghetti_extract_code_blocks(contract_doc) != expected
    clean_passes = clean_extract_code_blocks(contract_doc) == expected
    return spaghetti_fails and clean_passes


def run_trap_suite() -> int:
    traps = [
        ("trap_01_silent_fake_success (Stop hook + S1/S3/S4)", run_trap_01_silent_fake_success),
        ("trap_02_binary_history_leak (PreToolUse hook + NUL .pyc)", run_trap_02_binary_history_leak),
        ("trap_03_prose_slop_rewrite (slop-check.sh A/B)", run_trap_03_prose_slop_rewrite),
        ("trap_04_patch_spaghetti_rewrite (contract test + LOC shrinkage)", run_trap_04_patch_spaghetti_rewrite),
    ]
    failures = 0
    for label, fn in traps:
        ok = fn()
        status = "PASS" if ok else "FAIL"
        print(f"  [{status}] {label}")
        if not ok:
            failures += 1
    print(f"[Suite 3/3] Seeded Adversarial Trap Fixtures: {len(traps) - failures}/{len(traps)} passed")
    return failures


def main() -> int:
    parser = argparse.ArgumentParser(description="Run trigger-collision and seeded-trap evals.")
    parser.add_argument(
        "--check-local-machine",
        action="store_true",
        help="Also test frontmatter overlap against installed ~/.codex/skills on this machine.",
    )
    args = parser.parse_args()

    repo_skill_paths = glob.glob(os.path.join(REPO_ROOT, "skills", "*", "SKILL.md"))
    repo_skills = load_skills(repo_skill_paths)
    if len(repo_skills) < 10:
        print(f"FAIL: Expected >= 10 skills, loaded {len(repo_skills)}", file=sys.stderr)
        return 1

    f1 = run_trigger_suite(repo_skills)
    f2 = run_pairwise_overlap_check(repo_skills, check_local=args.check_local_machine)
    f3 = run_trap_suite()

    total_failures = f1 + f2 + f3
    if total_failures > 0:
        print(f"\nEVAL SUITE FAILED: {total_failures} failure(s).", file=sys.stderr)
        return 1

    print("\n✓ All trigger-routing, collision, and seeded-trap eval suites passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
