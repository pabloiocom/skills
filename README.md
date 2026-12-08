# pabloio Agent Skills

Reusable `SKILL.md` workflows for coding agents (Claude Code, Codex, Antigravity, and Cursor).

Built by [pabloio](https://pabloio.com).

## Install

Using the [skills](https://skills.sh) CLI:

```bash
npx skills add pabloiocom/skills
```

Or copy a skill folder directly into your agent's skills directory:

- **Claude Code:** `.claude/skills/<skill-name>/SKILL.md` (or `~/.claude/skills/`)
- **Codex:** `.codex/skills/<skill-name>/SKILL.md`
- **Antigravity:** `~/.gemini/antigravity/skills/<skill-name>/SKILL.md`
- **Cursor:** `.cursor/skills/<skill-name>/SKILL.md`

## Skills

| Skill | Purpose | File |
|---|---|---|
| **`deepen-task`** | Upgrades a rough prompt before execution by identifying what a top expert would do, the rawest material to start from, concrete methods/tools, and external verification checks. | [`skills/deepen-task/SKILL.md`](skills/deepen-task/SKILL.md) |
| **`boil-the-ocean`** | Execution discipline for shipping complete, tested, end-to-end fixes instead of workarounds or deferred plans, with clear scope and safety boundaries. | [`skills/boil-the-ocean/SKILL.md`](skills/boil-the-ocean/SKILL.md) |

## Used in Practice

Both skills were used to audit, rename, build, verify, and ship **[PasteSlip](https://github.com/pabloiocom/pasteslip)** ([pasteslip.com](https://pasteslip.com)), a native AppKit clipboard history manager for macOS.

## License

MIT. See [`LICENSE`](LICENSE).
