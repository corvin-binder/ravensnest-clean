---
name: self-modify
description: Modify the Claude Code and Codex harness safely; consult before harness changes.
---

# Self-Modification

Use this checklist whenever changing the repository's Claude Code or Codex harness. Treat the two harnesses as separate consumers of shared project knowledge.

## Skill recalibration

For `/self-modify recalibrate <skill>`, "skill inquiry", "skill recalibration", or a substantive redesign of how a skill behaves, read [references/recalibration_self_modify.md](references/recalibration_self_modify.md). This is a substantive inquiry into what the skill should be: inspect its implementation, read the user's writing and positions on the subject it handles, and probe their aims and assumptions through a model-check-style conversation. Reconstruct the intended behavior from that inquiry, then edit. `/refactor` can use this mode for a skill selected from its backlog; `/inquiry` remains the usage and open-question record.

Use it whenever that design work is requested. Ordinary skill execution and mechanical fixes follow their existing workflows; a settled decision does not need to be reopened to implement it. Recalibrating this mode itself is one conversation, not a recursive invocation.

## Before editing

1. Read the existing target files, `CLAUDE.md`, `.claude/napkin.md`, and `SETUP.md`.
2. Identify which harnesses consume the change and how each discovers it.
3. Check `~/.claude/` and `~/.codex/` for anything that shapes this repo (instructions, skills, commands, hooks, memory). The repo must be self-contained: port what matters into the repo, then delete the global copy.
4. Preserve unrelated working-tree changes.
5. Use the skill-creator workflow when creating or substantially redesigning a skill.

## Instructions

- Keep root `CLAUDE.md` or `AGENTS.md` under about 24 KB (one line per paragraph makes a line count meaningless). Use short behavioral rules and pointers to skills.
- Avoid `@filepath` embeds, long templates, duplicated workflow stages, and personality scaffolding.
- Verify actual discovery. Codex builds a root-to-CWD instruction chain at session start; a session launched at the repo root will not later discover nested instructions automatically.
- Make subdirectory workflows explicitly read applicable `CLAUDE.md` and `_index.md` files when both harnesses must behave the same way.

## Skills and commands

- Shared skills belong in the repository's canonical skill directory and must be exposed through `.agents/skills` for Codex.
- Shared skill frontmatter carries `name` and `description`. Claude-only keys (`model`, `effort`, `context`, `agent`, `background`, `argument-hint`) are optional extras Codex ignores, so the body must work without them. Put Codex UI metadata in `agents/openai.yaml`.
- **Model pins.** An inline skill's `model`/`effort` governs the rest of the turn, not only the skill, so one pinned skill inside a multi-part message runs everything after it. Never pin an inline skill below Opus or below `high` effort (`validate_harness.py` errors on it); sessions should run Opus or better, so `model: opus` is only worth writing where a Fable session must be left (`/diagnose`). Mechanical work that should run cheaper becomes `context: fork` with its own `model`: the skill body is then the subagent's whole prompt, it sees none of the conversation, and the caller passes what it needs as arguments (`/transcribe`). Upward pins stay: `fable` on `/elevate` and `/refactor`, and `effort: high` on the conversational modes and on `/weekly-review`, `/morning-deck` and `/prompt`.
- Make descriptions specific enough to trigger on the relevant user language and file types.
- Do not rely on Claude-only `allowed-tools`, argument placeholders, or shell-injection syntax in a shared workflow.
- Keep `.claude/commands/` only for Claude-specific commands. Promote cross-harness workflows to skills.
- Every skill the repo uses lives in the repo. A personal skill with the same name overrides the project copy in Claude Code; remove it.

## Settings, hooks, and MCP

- Merge existing JSON/TOML structures; never overwrite an existing hook or server section wholesale.
- Validate `.claude/settings.json`, `.mcp.json`, `.codex/config.toml`, and `.codex/hooks.json` when present.
- Compare behavior across harnesses. Claude settings and MCP files do not configure Codex, and Codex config does not configure Claude.
- Test hook commands before saving. Keep deterministic enforcement in hooks or validators, with clear blocking versus warning behavior.
- Keep secrets in environment variables and machine-specific permissions in untracked local files.

## Verification

After every structural change:

1. Run `wc -c CLAUDE.md`.
2. Run `.claude/skills/harness-check/scripts/validate_harness.py`.
3. Confirm symlinks resolve, referenced files exist, and no user work was overwritten.
4. Inspect `git diff --check` and the scoped diff.
5. Run `/inquiry`. What changed and why goes in the commit message; the usage file gets an entry only for a new correction pattern or pain point, because a changelog there regrows faster than anyone prunes it.

Warnings about a deliberately unimplemented feature are acceptable only when reported explicitly. Do not claim parity from matching directory names alone.

## Moving or renaming files

- A bare basename cannot be blind-replaced: `<name>.md` also matches inside `<other>_<name>.md`. Every search needs a filename-boundary guard, and a reference is only safely rewritten when the path suffix identifies exactly one file; ambiguous names (`CLAUDE.md`, `_index.md`, `plan.md`) resolve against the referring file's own folder.
- Moving a folder breaks relative pointers in both directions. A depth-only rewrite is not enough: check what a surviving path now points *at*, not just that it resolves (a four-level `../` pointer to CLAUDE.md kept resolving after a move, to the wrong file). Script the check: resolve every backticked path token against the filesystem, index basenames repo-wide, auto-repoint the unique ones, and hand an override map to the ambiguous ones. Leave bare filenames in prose alone; the self-describing-filename rule makes them unambiguous.
- Nested `.claude/skills/` folders (for example inside a neighbouring repo cloned into this one, such as `writing-lib/` or `company-lib/`) are lazy-loaded the first time a file in that folder is read or edited and then stay loaded for the session; there is no supported way to exclude a directory from discovery. Those scoped copies are the neighbouring variants, never the source of how this repo works.

## Outside the repo

Three things live under `~/.claude/` or `~/.codex/` by the tools' own design and stay there: Codex's MCP registration and project trust (`~/.codex/config.toml`), the account-synced skills bucket (`~/.claude/skills/synced/`), and the auto-mode classifier's picture of this repo (`autoMode.environment` in `~/.claude/settings.json`, which Claude Code does not read from a checked-in settings file). Everything else found there is moved into the repo and the global copy deleted. Neighbouring systems carry their own copies of the skills they use.
