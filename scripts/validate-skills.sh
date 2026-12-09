#!/usr/bin/env bash
# Validate every skill in skills/*/SKILL.md:
#   1. Valid YAML frontmatter with matching `name` and non-empty `description`
#   2. Every skill directory is indexed in README.md
#   3. Zero accidental secret patterns or personal local paths
set -euo pipefail
cd "$(dirname "$0")/.."

errors=0
count=0

for dir in skills/*/; do
    [[ -d "$dir" ]] || continue
    slug="$(basename "$dir")"
    file="${dir}SKILL.md"
    count=$((count + 1))

    if [[ ! -f "$file" ]]; then
        echo "FAIL: Missing $file" >&2
        errors=$((errors + 1))
        continue
    fi

    # Check YAML frontmatter starts with --- and contains name + description
    if [[ "$(head -n 1 "$file")" != "---" ]]; then
        echo "FAIL: $file does not start with YAML frontmatter '---'" >&2
        errors=$((errors + 1))
    fi

    fm="$(awk 'NR==1 && /^---$/ {in_fm=1; next} in_fm && /^---$/ {exit} in_fm {print}' "$file")"
    if [[ -z "$fm" ]]; then
        echo "FAIL: $file has unterminated or empty frontmatter" >&2
        errors=$((errors + 1))
    fi

    fm_name="$(printf '%s\n' "$fm" | sed -n 's/^name:[[:space:]]*//p' | head -n 1 | tr -d '"'\''')"
    fm_desc="$(printf '%s\n' "$fm" | sed -n 's/^description:[[:space:]]*//p' | head -n 1)"

    if [[ "$fm_name" != "$slug" ]]; then
        echo "FAIL: $file frontmatter name '$fm_name' != directory '$slug'" >&2
        errors=$((errors + 1))
    fi

    if [[ ${#fm_desc} -lt 30 ]]; then
        echo "FAIL: $file description is missing or too short (<30 chars)" >&2
        errors=$((errors + 1))
    fi

    if ! grep -q "skills/${slug}/SKILL.md" README.md; then
        echo "FAIL: $slug is not linked in README.md" >&2
        errors=$((errors + 1))
    fi

    echo "OK: $slug"
done

if [[ "$count" -eq 0 ]]; then
    echo "FAIL: No skills found under skills/" >&2
    exit 1
fi

# Secret and private-path hygiene check (excluding deliberate regex patterns in pre-publish-audit)
if grep -rnE '(ghp_[A-Za-z0-9]{20,}|gho_[A-Za-z0-9]{20,}|sk_live_[A-Za-z0-9]{10,}|BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY|/Users/[a-zA-Z0-9._-]+/)' skills/ README.md AGENTS.md tests/; then
    echo "FAIL: Potential secret or hardcoded local user path detected" >&2
    errors=$((errors + 1))
fi

if [[ "$errors" -gt 0 ]]; then
    echo "Validation failed with $errors error(s)." >&2
    exit 1
fi

echo "✓ Validated $count skills cleanly."
