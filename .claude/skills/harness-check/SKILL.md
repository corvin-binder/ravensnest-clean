---
name: harness-check
description: Run a read-only audit of this repository's Claude Code and Codex infrastructure. Use to validate harness configuration, detect instruction and skill drift, check application lifecycle contracts, or verify structural changes.
---

# Harness Check

Run the repository's deterministic dual-harness validator:

```bash
python3 .claude/skills/harness-check/scripts/validate_harness.py
```

The script does not modify files. It checks:

- Claude JSON and Codex TOML syntax
- relative Markdown links and path references in governing documents
- career application index drift and missing submission records
- a global instruction layer (`~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md`, personal skills, commands, agents, or hooks) that makes the repo less than self-contained
- shared-skill frontmatter and total description budget
- `.agents/skills` discovery
- Claude/Codex MCP and hook parity

Treat errors as broken contracts. Treat warnings as evidence to inspect, not automatic authorization to change configuration. Explain which harness is affected and port anything a global-layer warning names into the repo before deleting the global copy.

After structural edits, also run `.claude/skills/harness-check/scripts/validate_harness.py` and inspect `git diff --check`.
