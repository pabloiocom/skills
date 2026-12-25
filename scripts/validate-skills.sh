#!/usr/bin/env bash
# Validate every skill, Codex openai.yaml, plugin/hook/agent manifest, prose file, and self-audit gate.
# Zero third-party dependencies (Bash + Python 3 stdlib).
#
# Usage:
#   ./scripts/validate-skills.sh
set -euo pipefail
cd "$(dirname "$0")/.."

if [[ $# -gt 0 ]]; then
    echo "ERROR: Unknown argument: $1" >&2
    exit 2
fi

echo "==> [1/4] Validating SKILL.md frontmatter (agentskills.io + Codex grammar), openai.yaml, and plugin/hook/agent manifests..."
python3 - <<'PY'
import glob
import json
import os
import re
import sys

ALLOWED_SKILL_KEYS = {"name", "description", "license", "allowed-tools", "metadata"}
ALLOWED_AGY_PLUGIN_KEYS = {
    "name",
    "displayName",
    "version",
    "description",
    "logo",
    "suggestedPrompts",
    "author",
    "homepage",
    "repository",
    "disabled",
}

errors = []


def fail(msg: str):
    errors.append(msg)
    print(f"FAIL: {msg}", file=sys.stderr)


def parse_simple_yaml_frontmatter(text: str, file_label: str):
    """Parse top-level YAML frontmatter supporting plain, quoted, list, and block-scalar (`>-`, `|`) strings."""
    if not text.startswith("---\n") and not text.startswith("---\r\n"):
        fail(f"{file_label}: does not start with YAML frontmatter '---'")
        return None, text
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n?(.*)$", text, re.S)
    if not m:
        fail(f"{file_label}: unterminated or empty YAML frontmatter")
        return None, text

    fm_raw, body = m.group(1), m.group(2)
    lines = fm_raw.splitlines()
    data = {}
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip() or line.lstrip().startswith("#"):
            i += 1
            continue
        km = re.match(r"^([A-Za-z0-9_-]+):[ \t]*(.*)$", line)
        if not km:
            fail(f"{file_label}: unsupported YAML line in frontmatter: {line!r}")
            i += 1
            continue
        key, rest = km.group(1), km.group(2).strip()
        if rest in (">-", ">", "|-", "|"):
            fold = rest.startswith(">")
            block_lines = []
            i += 1
            while i < len(lines) and (not lines[i].strip() or lines[i].startswith((" ", "\t"))):
                block_lines.append(lines[i].strip())
                i += 1
            joiner = " " if fold else "\n"
            val = joiner.join(part for part in block_lines if part).strip()
            data[key] = val
            continue
        elif rest == "":
            # Nested mapping/list block (e.g. metadata:)
            nested = []
            i += 1
            while i < len(lines) and (not lines[i].strip() or lines[i].startswith((" ", "\t"))):
                if lines[i].strip():
                    nested.append(lines[i].strip())
                i += 1
            data[key] = nested
            continue
        else:
            is_quoted = (rest.startswith('"') and rest.endswith('"')) or (
                rest.startswith("'") and rest.endswith("'")
            )
            if not is_quoted and not (rest.startswith("[") and rest.endswith("]")):
                if ": " in rest or rest.endswith(":"):
                    fail(
                        f"{file_label}: unquoted YAML value for '{key}' contains ': ' "
                        "(quote the string or use '>-' so strict YAML 1.2 parsers in Claude Code and PyYAML do not drop frontmatter)"
                    )
            if is_quoted:
                rest = rest[1:-1]
            data[key] = rest
            i += 1
    return data, body


readme = open("README.md", "r", encoding="utf-8").read()
skill_dirs = sorted(d for d in glob.glob("skills/*") if os.path.isdir(d))
if not skill_dirs:
    fail("No skills found under skills/")

for d in skill_dirs:
    slug = os.path.basename(d)
    skill_md = os.path.join(d, "SKILL.md")
    if not os.path.isfile(skill_md):
        fail(f"Missing {skill_md}")
        continue

    content = open(skill_md, "r", encoding="utf-8").read()
    fm, body = parse_simple_yaml_frontmatter(content, skill_md)
    if fm is None:
        continue

    unexpected = set(fm.keys()) - ALLOWED_SKILL_KEYS
    if unexpected:
        fail(f"{skill_md}: unexpected frontmatter keys: {sorted(unexpected)}")

    name = fm.get("name", "")
    desc = fm.get("description", "")
    if not isinstance(name, str) or name != slug:
        fail(f"{skill_md}: frontmatter name {name!r} != directory {slug!r}")
    if not re.match(r"^[a-z0-9]+(-[a-z0-9]+)*$", str(name)) or len(str(name)) > 64:
        fail(f"{skill_md}: invalid hyphen-case skill name {name!r}")

    if not isinstance(desc, str) or len(desc) < 30:
        fail(f"{skill_md}: description missing or < 30 chars")
    elif len(desc) > 1024:
        fail(f"{skill_md}: description exceeds 1024 chars ({len(desc)})")
    if "<" in str(desc) or ">" in str(desc):
        fail(f"{skill_md}: description contains forbidden angle brackets (< or >)")
    if "[TODO:" in str(desc):
        fail(f"{skill_md}: description contains unfinished [TODO:] placeholder")

    # Check for unfinished [TODO:...] lines outside fenced code blocks
    in_fence = False
    for raw_line in body.splitlines():
        if re.match(r"^[ \t]*(`{3,}|~{3,})", raw_line):
            in_fence = not in_fence
            continue
        if not in_fence and re.fullmatch(r"[ ]{0,3}\[TODO:[^\n]*\][ \t]*", raw_line):
            fail(f"{skill_md}: body contains unfinished [TODO:] placeholder")

    if f"skills/{slug}/SKILL.md" not in readme:
        fail(f"{slug}: not indexed in README.md")

    # Validate Codex agents/openai.yaml
    oyaml_path = os.path.join(d, "agents", "openai.yaml")
    if not os.path.isfile(oyaml_path):
        fail(f"{slug}: missing {oyaml_path}")
    else:
        otxt = open(oyaml_path, "r", encoding="utf-8").read()
        dn = re.search(r'^\s*display_name:\s*"([^"]+)"\s*$', otxt, re.M)
        sd = re.search(r'^\s*short_description:\s*"([^"]+)"\s*$', otxt, re.M)
        dp = re.search(r'^\s*default_prompt:\s*"([^"]+)"\s*$', otxt, re.M)
        pol = re.search(r"^\s*allow_implicit_invocation:\s*(true|false)\s*$", otxt, re.M)
        if not dn:
            fail(f"{oyaml_path}: missing quoted interface.display_name")
        if not sd or not (25 <= len(sd.group(1)) <= 64):
            fail(f"{oyaml_path}: interface.short_description must be 25..64 chars")
        if not dp or f"${slug}" not in dp.group(1):
            fail(f"{oyaml_path}: interface.default_prompt must mention ${slug}")
        if not pol:
            fail(f"{oyaml_path}: missing boolean policy.allow_implicit_invocation")

    print(f"OK: {slug}")

# Validate Antigravity plugin.json
if not os.path.isfile("plugin.json"):
    fail("Missing root plugin.json")
else:
    pjson = json.load(open("plugin.json", "r", encoding="utf-8"))
    extra_pkeys = set(pjson.keys()) - ALLOWED_AGY_PLUGIN_KEYS
    if extra_pkeys:
        fail(f"plugin.json: unsupported Antigravity top-level keys {sorted(extra_pkeys)}")
    for req_k in ("name", "description", "version"):
        if not pjson.get(req_k):
            fail(f"plugin.json: missing {req_k}")

# Validate Claude Code .claude-plugin/plugin.json
cplugin_path = os.path.join(".claude-plugin", "plugin.json")
if not os.path.isfile(cplugin_path):
    fail(f"Missing {cplugin_path}")
else:
    cjson = json.load(open(cplugin_path, "r", encoding="utf-8"))
    if str(cjson.get("name", "")).startswith("claude-") or not cjson.get("name"):
        fail(f"{cplugin_path}: invalid plugin name")
    for rel_key in ("skills", "agents", "hooks"):
        rel_val = cjson.get(rel_key, "")
        targets = rel_val if isinstance(rel_val, list) else [rel_val]
        if not targets:
            fail(f"{cplugin_path}: {rel_key} cannot be empty")
        for rel_target in targets:
            if not isinstance(rel_target, str) or not rel_target.startswith("./") or not os.path.exists(rel_target[2:]):
                fail(f"{cplugin_path}: {rel_key} target {rel_target!r} must start with './' and exist")

# Validate hooks.json and hooks/hooks.json
for hpath in ("hooks.json", os.path.join("hooks", "hooks.json")):
    if not os.path.isfile(hpath):
        fail(f"Missing {hpath}")
    else:
        json.load(open(hpath, "r", encoding="utf-8"))

# Validate blind read-only verifier subagent manifests (must never grant write/edit tools)
agy_verifier = os.path.join("agents", "verifier.md")
claude_verifier = os.path.join(".claude-plugin", "agents", "verifier.md")
for vpath, is_agy in ((agy_verifier, True), (claude_verifier, False)):
    if not os.path.isfile(vpath):
        fail(f"Missing {vpath}")
        continue
    vfm, _ = parse_simple_yaml_frontmatter(open(vpath, "r", encoding="utf-8").read(), vpath)
    if not vfm:
        continue
    if vfm.get("name") != "verifier":
        fail(f"{vpath}: name must be 'verifier'")
    tools_str = str(vfm.get("tools", ""))
    if is_agy:
        if vfm.get("subagent") != "true" or vfm.get("mainAgent") != "false":
            fail(f"{vpath}: Antigravity subagent requires subagent: true and mainAgent: false")
        if "edit_file" in tools_str or "write_file" in tools_str:
            fail(f"{vpath}: blind verifier must remain strictly read-only (no edit_file/write_file)")
    else:
        disallowed = str(vfm.get("disallowedTools", ""))
        for forbidden in ("Write", "Edit"):
            if forbidden not in disallowed:
                fail(f"{vpath}: Claude verifier must disallow {forbidden} in disallowedTools")

if errors:
    print(f"Schema validation failed with {len(errors)} error(s).", file=sys.stderr)
    sys.exit(1)
print(f"✓ Validated {len(skill_dirs)} skills, openai.yaml files, plugin manifests, hooks, and verifier agents.")
PY

echo "==> [2/4] Enforcing strict token and local-reference budgets..."
python3 skills/audit-skills/scripts/token-budget.py --strict skills

echo "==> [3/4] Running prose slop-check across repo docs, verifier agents, and non-example skills..."
prose_targets=(README.md AGENTS.md SECURITY.md agents/verifier.md .claude-plugin/agents/verifier.md)
for sfile in skills/*/SKILL.md; do
    [[ "$sfile" == "skills/clear-over-clever/SKILL.md" ]] && continue
    prose_targets+=("$sfile")
done
./skills/clear-over-clever/scripts/slop-check.sh "${prose_targets[@]}"

echo "==> [4/4] Running pre-publish security, PII, sink, and license/SECURITY.md audit (working tree + full git history)..."
./skills/pre-publish-audit/scripts/audit-repo.sh --strict --exclude tests/test_scripts.py --exclude evals --repo .

echo "✓ All repository validation gates passed."
