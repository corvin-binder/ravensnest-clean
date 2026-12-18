#!/usr/bin/env python3
"""Read-only validator for ravensnest's Claude Code and Codex harnesses."""

from __future__ import annotations

import json
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import unquote

try:
    import tomllib
except ModuleNotFoundError:  # pragma: no cover - Python < 3.11
    tomllib = None


ROOT = Path(__file__).resolve().parents[4]
DESCRIPTION_BUDGET = 8_000
# Claude Code reads these; Codex ignores them, so the skill body must work without them.
CLAUDE_ONLY_KEYS = {"argument-hint", "model", "effort", "context", "agent", "background"}
PATH_DOC_NAMES = {"CLAUDE.md", "AGENTS.md", "SKILL.md", "SETUP.md", "_index.md"}
IGNORED_PARTS = {".git", "company-lib", "writing-lib", "node_modules"}
REQUIRED_CLONE_PATHS = (
    ".agents/skills",
    ".codex/skills",
    ".codex/hooks.json",
    ".claude/hooks/protect_neighbor_git.py",
    ".claude/hooks/vps-pull.sh",
    ".claude/hooks/vps-sync.sh",
    ".claude/launchd/com.example.ravensnest.cleanup-google-drive-icons.plist",
    ".claude/tools/transcribe.py",
    ".claude/tools/google_workspace.py",
    ".claude/tools/requirements.txt",
    ".claude/tools/cleanup_google_drive_icon_files.sh",
    ".claude/skills/droplet/SKILL.md",
    ".obsidian/app.json",
    ".obsidian/appearance.json",
    ".obsidian/core-plugins.json",
    ".obsidian/graph.json",
    "content/history/question_bank_life_interview.md",
    "content/career/deep_research/_index.md",
    "content/career/applications/_company_template/CLAUDE.md",
    "content/career/applications/_company_template/company_research.md",
    "content/career/applications/_company_template/application_process.md",
    "content/career/applications/_company_template/role_fit.md",
    "content/career/applications/_company_template/gates_application.md",
    "content/career/applications/_company_template/cv_company.md",
    "content/tasks/calendar_rhythm.md",
    "content/tracking/tracking_schema.md",
    "content/tracking/_index.md",
    ".claude/hooks/check_md_wrap.py",
    "content/career/applications/_company_template/application_review.md",
    "content/career/applications/_company_template/submission_record.md",
    "daily_logs/_index.md",
    "content/phone_audio/_index.md",
)
REQUIRED_ENV_VARS = {
    "ASSEMBLYAI_API_KEY",
    "BRAVE_API_KEY",
    "GOOGLE_OAUTH_CLIENT_ID",
    "GOOGLE_OAUTH_CLIENT_SECRET",
    "USER_GOOGLE_EMAIL",
    "RAVENSNEST_REMOTE_SYNC",
    "RAVENSNEST_REPO",
    "RAVENSNEST_REMOTE_BRANCH",
    "RAVENSNEST_BASE",
}
REQUIRED_SKILLS = {
    "brainstorm",
    "brief",
    "calendar",
    "career-application",
    "cmv",
    "completeness-check",
    "conversation-log",
    "debrief",
    "decide",
    "diagnose",
    "disagreement",
    "droplet",
    "elevate",
    "evening",
    "harness-check",
    "incorporate",
    "inquiry",
    "ledger",
    "morning",
    "morning-deck",
    "napkin",
    "optimize-repo",
    "pattern",
    "prep",
    "prompt",
    "refactor",
    "self-modify",
    "startup",
    "sync",
    "teach",
    "therapy",
    "transcribe",
    "weekly-review",
    "wisdom",
    "write",
    "writing-style",
}


@dataclass(frozen=True)
class Finding:
    level: str
    category: str
    message: str


findings: list[Finding] = []


def add(level: str, category: str, message: str) -> None:
    findings.append(Finding(level, category, message))


def rel(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def load_json(path: Path) -> dict:
    if not path.exists():
        add("ERROR", "config", f"missing JSON config: {rel(path)}")
        return {}
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        add("ERROR", "config", f"invalid JSON in {rel(path)}: {exc}")
        return {}
    if not isinstance(value, dict):
        add("ERROR", "config", f"expected an object in {rel(path)}")
        return {}
    return value


def load_toml(path: Path) -> dict:
    if not path.exists():
        add("ERROR", "config", f"missing TOML config: {rel(path)}")
        return {}
    if tomllib is None:
        add("ERROR", "config", "Python 3.11+ is required to validate TOML")
        return {}
    try:
        with path.open("rb") as handle:
            value = tomllib.load(handle)
    except (OSError, tomllib.TOMLDecodeError) as exc:
        add("ERROR", "config", f"invalid TOML in {rel(path)}: {exc}")
        return {}
    return value


def frontmatter(path: Path) -> dict[str, str]:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        add("ERROR", "skills", f"cannot read {rel(path)}: {exc}")
        return {}
    if not text.startswith("---\n"):
        add("ERROR", "skills", f"missing YAML frontmatter: {rel(path)}")
        return {}
    closing = text.find("\n---", 4)
    if closing == -1:
        add("ERROR", "skills", f"unterminated YAML frontmatter: {rel(path)}")
        return {}
    values: dict[str, str] = {}
    for line in text[4:closing].splitlines():
        match = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if match:
            values[match.group(1)] = match.group(2).strip().strip("'\"")
    return values


def check_config() -> tuple[dict, dict, dict]:
    claude = load_json(ROOT / ".claude/settings.json")
    mcp = load_json(ROOT / ".mcp.json")
    codex = load_toml(ROOT / ".codex/config.toml")
    codex_hooks = ROOT / ".codex/hooks.json"
    if codex_hooks.exists():
        load_json(codex_hooks)
    return claude, mcp, codex


def markdown_files() -> list[Path]:
    roots = [
        ROOT / "CLAUDE.md",
        ROOT / "AGENTS.md",
        ROOT / "SETUP.md",
        ROOT / ".claude",
        ROOT / ".codex",
        ROOT / "content" / "career",
    ]
    result: set[Path] = set()
    for path in roots:
        if path.is_file() and path.suffix == ".md":
            result.add(path)
        elif path.is_dir():
            for candidate in path.rglob("*.md"):
                if not any(part in IGNORED_PARTS for part in candidate.parts):
                    result.add(candidate)
    return sorted(result)


def skip_reference(raw: str) -> bool:
    return (
        not raw
        or raw.startswith(("#", "http://", "https://", "mailto:", "tel:"))
        or raw in {".claude/settings.local.json", ".codex/hooks.json", "AGENTS.md"}
        or any(token in raw for token in ("${", "$ARGUMENTS", "<", ">", "*", "|", "[", "YYYY"))
    )


def resolve_reference(source: Path, raw: str) -> Path | None:
    target = unquote(raw.strip().strip("<>")).split("#", 1)[0].split("?", 1)[0]
    if skip_reference(target):
        return None
    if target.startswith((".claude/", ".codex/", ".agents/", "content/")):
        return ROOT / target
    return source.parent / target


def check_relative_references() -> None:
    markdown_link = re.compile(r"(?<!!)\[[^\]]*\]\(([^)]+)\)")
    code_span = re.compile(r"`([^`\n]+)`")
    seen: set[tuple[Path, int, str]] = set()
    for path in markdown_files():
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except OSError as exc:
            add("ERROR", "links", f"cannot read {rel(path)}: {exc}")
            continue
        for number, line in enumerate(lines, 1):
            candidates = list(markdown_link.findall(line))
            if path.name in PATH_DOC_NAMES or path.parent.name == "applications":
                for raw in code_span.findall(line):
                    if raw.startswith(("../", "./", ".claude/", ".codex/", ".agents/", "content/")):
                        candidates.append(raw)
            for raw in candidates:
                raw = raw.strip()
                resolved = resolve_reference(path, raw)
                if resolved is None:
                    continue
                key = (path, number, raw)
                if key not in seen and not resolved.exists():
                    add("WARN", "links", f"{rel(path)}:{number}: missing relative target {raw}")
                    seen.add(key)


def check_applications() -> None:
    applications = ROOT / "content/career/applications"
    index = applications / "_index.md"
    if not index.exists():
        add("ERROR", "applications", "missing content/career/applications/_index.md")
        return
    text = index.read_text(encoding="utf-8")
    listed = set(re.findall(r"\*\*([a-z0-9_-]+)/\*\*", text))
    active = {
        path.name
        for path in applications.iterdir()
        if path.is_dir()
        and not path.name.startswith(".")
        and not path.name.startswith("_")
        and path.name != "sent_out"
    }
    for name in sorted(listed - active):
        add("WARN", "applications", f"index lists missing active folder: content/career/applications/{name}/")
    for name in sorted(active - listed):
        add("WARN", "applications", f"active folder is absent from index table: content/career/applications/{name}/")

    sent_out = applications / "sent_out"
    if sent_out.exists():
        for folder in sorted(path for path in sent_out.iterdir() if path.is_dir()):
            if not any(folder.rglob("submission*.md")):
                add("WARN", "applications", f"sent application lacks a submission record: {rel(folder)}/")


def check_global_layer() -> None:
    """The repo must be self-contained: nothing that shapes it may live in the global layer."""
    home = Path.home()
    for path in (home / ".claude/CLAUDE.md", home / ".codex/AGENTS.md"):
        if path.exists():
            add("WARN", "global", f"global instructions outside the repo: {path}")
    for pattern in (".claude/skills/*/SKILL.md", ".codex/skills/*/SKILL.md", ".claude/commands/*.md", ".claude/agents/*.md"):
        for path in sorted(home.glob(pattern)):
            add("WARN", "global", f"global skill, command, or agent outside the repo: {path}")
    settings = home / ".claude/settings.json"
    if settings.exists():
        try:
            hooks = json.loads(settings.read_text()).get("hooks", {})
        except (json.JSONDecodeError, OSError):
            hooks = {}
        for event in sorted(set(hooks) - {"Notification"}):
            add("WARN", "global", f"global {event} hook in {settings}; put guard hooks in the repo")


def check_skills() -> None:
    project_root = ROOT / ".claude/skills"
    agent_link = ROOT / ".agents/skills"
    for link in (agent_link, ROOT / ".codex/skills"):
        if not link.exists():
            add("ERROR", "skills", f"missing {rel(link)} Codex discovery path")
        elif link.resolve() != project_root.resolve():
            add("ERROR", "skills", f"{rel(link)} resolves to {link.resolve()}, not {project_root}")

    project: dict[str, Path] = {}
    total_description_chars = 0
    for skill_file in sorted(project_root.glob("*/SKILL.md")):
        meta = frontmatter(skill_file)
        name = meta.get("name")
        description = meta.get("description")
        if not name or not description:
            add("ERROR", "skills", f"name or description missing in {rel(skill_file)}")
            continue
        if name in project:
            add("ERROR", "skills", f"duplicate project skill name {name}: {rel(project[name])} and {rel(skill_file)}")
        project[name] = skill_file.parent
        total_description_chars += len(description)
        unsupported = sorted(set(meta) - {"name", "description"} - CLAUDE_ONLY_KEYS)
        if unsupported:
            add("WARN", "skills", f"shared skill {name} has harness-specific frontmatter: {', '.join(unsupported)}")
        if meta.get("context") != "fork":
            # An inline pin governs the rest of the turn, not just the skill.
            model, effort = meta.get("model"), meta.get("effort")
            if model and model not in {"opus", "fable"}:
                add("ERROR", "skills", f"inline skill {name} pins model {model} for the rest of the turn; drop it, or fork (context: fork) to run cheaper")
            if effort and effort not in {"high", "xhigh", "max"}:
                add("ERROR", "skills", f"inline skill {name} pins effort {effort}, below high, for the rest of the turn")

    if total_description_chars > DESCRIPTION_BUDGET:
        add(
            "WARN",
            "skills",
            f"project skill descriptions total {total_description_chars:,} characters; budget is {DESCRIPTION_BUDGET:,}",
        )

    for name in sorted(REQUIRED_SKILLS - set(project)):
        add("ERROR", "skills", f"missing bundled skill: {name}")
    check_global_layer()


def check_parity(claude: dict, mcp: dict, codex: dict) -> None:
    claude_servers = set(mcp.get("mcpServers", {})) if isinstance(mcp.get("mcpServers", {}), dict) else set()
    codex_servers = set(codex.get("mcp_servers", {})) if isinstance(codex.get("mcp_servers", {}), dict) else set()
    for name in sorted(claude_servers - codex_servers):
        add("WARN", "mcp", f"Claude MCP server has no Codex equivalent: {name}")
    for name in sorted(codex_servers - claude_servers):
        add("WARN", "mcp", f"Codex MCP server has no Claude equivalent: {name}")

    claude_hooks = claude.get("hooks", {})
    codex_hooks_file = ROOT / ".codex/hooks.json"
    if claude_hooks and not codex_hooks_file.exists():
        add("WARN", "hooks", "Claude project hooks exist, but .codex/hooks.json is absent")
    if codex_hooks_file.exists() and not claude_hooks:
        add("WARN", "hooks", "Codex project hooks exist, but Claude project hooks are absent")


def check_clone_contract(claude: dict, mcp: dict, codex: dict) -> None:
    for raw in REQUIRED_CLONE_PATHS:
        path = ROOT / raw
        if not path.exists():
            add("ERROR", "clone", f"missing fresh-clone component: {raw}")

    for raw in (
        ".claude/hooks/vps-pull.sh",
        ".claude/hooks/vps-sync.sh",
        ".claude/tools/cleanup_google_drive_icon_files.sh",
    ):
        path = ROOT / raw
        if path.exists() and not os.access(path, os.X_OK):
            add("ERROR", "clone", f"script is not executable: {raw}")

    if claude.get("enableAllProjectMcpServers") is not True:
        add("ERROR", "clone", ".claude/settings.json does not enable project MCP servers")
    if not isinstance(claude.get("hooks"), dict) or not claude["hooks"]:
        add("ERROR", "clone", ".claude/settings.json has no project hooks")

    env_example = ROOT / ".env.example"
    if not env_example.exists():
        add("ERROR", "clone", "missing .env.example")
    else:
        names = set(
            re.findall(
                r"^([A-Z][A-Z0-9_]*)=",
                env_example.read_text(encoding="utf-8"),
                flags=re.MULTILINE,
            )
        )
        for name in sorted(REQUIRED_ENV_VARS - names):
            add("ERROR", "clone", f".env.example is missing {name}")

    claude_servers = mcp.get("mcpServers", {})
    codex_servers = codex.get("mcp_servers", {})
    if isinstance(claude_servers, dict) and isinstance(codex_servers, dict):
        for name in sorted(set(claude_servers) & set(codex_servers)):
            codex_server = codex_servers.get(name, {})
            if not isinstance(codex_server, dict) or not codex_server.get("command"):
                add("ERROR", "clone", f"Codex MCP server lacks a command: {name}")


def main() -> int:
    claude, mcp, codex = check_config()
    check_relative_references()
    check_applications()
    check_skills()
    check_parity(claude, mcp, codex)
    check_clone_contract(claude, mcp, codex)

    order = {"ERROR": 0, "WARN": 1}
    for finding in sorted(findings, key=lambda item: (order[item.level], item.category, item.message)):
        print(f"{finding.level:5} [{finding.category}] {finding.message}")

    errors = sum(item.level == "ERROR" for item in findings)
    warnings = sum(item.level == "WARN" for item in findings)
    print(f"\nHarness check: {errors} error(s), {warnings} warning(s). No files changed.")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
