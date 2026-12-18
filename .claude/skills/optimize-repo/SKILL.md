---
name: optimize-repo
description: "Audit a repo's Claude Code and Codex setup: instructions, skills, hooks, MCP, portability. Audit only unless asked to change."
---

# Optimize Repo

Audit Claude Code and Codex as separate harnesses over one repository. A feature configured for one is not evidence that the other has it.

## Default authority

This skill is read-only by default. Inspect and recommend. Modify structural files only when the user explicitly asks to implement fixes, and then follow `/self-modify`.

Read `CLAUDE.md`, `.claude/napkin.md`, and `SETUP.md` before judging intended duplicates or machine-specific behavior. The repo must be self-contained: report anything in `~/.claude/` or `~/.codex/` that shapes this repo as a finding to port into the repo and delete globally.

## Audit both harnesses

### Instructions

- Count root and nested `CLAUDE.md` and `AGENTS.md` files; keep root instructions under 200 lines and preferably under 100.
- Determine the actual root-to-working-directory discovery behavior for each harness. Codex loads its instruction chain at session start; do not assume a nested file will load when Codex starts at the repo root.
- Check that workflows which operate below the root explicitly read relevant nested `CLAUDE.md` and `_index.md` files.
- Prefer terse pointers to skills over duplicated workflow narratives.

### Skills

- Inspect `.claude/skills/`, `.agents/skills/`, and legacy `.codex/skills/`; check that `~/.claude/skills/` and `~/.codex/skills/` hold nothing this repo relies on.
- Verify each skill's `name`, trigger-specific `description`, focus, referenced paths, and UI metadata.
- Detect duplicate names and byte drift. Nested skill sets that belong to a mirror or a neighbouring system inside the repository are intended variants, not drift. A personal copy outside the repository is always the finding: the project copy is canonical.
- Flag Claude-only frontmatter or behavior (`model`, `effort`, `allowed-tools`, `$ARGUMENTS`, command injection) when the same skill is meant to work in Codex.
- Confirm `.agents/skills` resolves to the canonical project skill directory.

### Hooks, commands, and automation

- Inspect project and personal Claude settings, project `.codex/hooks.json`, and any hook configuration in Codex config.
- Compare behavior, not filenames: protection, validation, notification, sync, and auto-commit may need harness-specific implementations.
- Inventory `.claude/commands/`; flag important workflows that Codex cannot discover unless exposed as a shared skill.
- Test deterministic hook or command logic before recommending it.

### MCP and configuration

- Validate Claude JSON and Codex TOML.
- Compare `.mcp.json` with `[mcp_servers.*]` entries in Codex config, including required environment variables and transport differences.
- Check tracked versus machine-local configuration and fresh-clone instructions.
- Look for secrets, absolute machine paths, stale comments, unsupported keys, and false parity claims.

### Repository contracts

- Check indexes, moved paths, Markdown links, generated artifacts, and lifecycle files that agent workflows depend on.
- Prefer deterministic validation for contracts that repeatedly drift.

## Process

1. Run `.claude/skills/harness-check/scripts/validate_harness.py` when present.
2. Inspect every warning rather than treating the script as complete coverage.
3. Report findings by severity with evidence, affected harness, cause, and proposed fix.
4. Separate repo changes from manual home-directory changes.
5. If implementation was requested, follow `/self-modify`, rerun the validator, and run `/inquiry`.

Do not quietly broaden an audit into configuration changes.
