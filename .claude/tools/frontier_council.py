#!/usr/bin/env python3
"""The frontier council: send one self-contained question to the outside frontier models and keep every reply.

    frontier_council.py ask QUESTION_FILE --out DIR [--models codex,gemini] [--effort E] [--timeout SECS]
    frontier_council.py models          which council members this machine can reach, and why not

Each model gets the text of QUESTION_FILE and nothing else, one after the other (a small server has
one processor). Every reply is saved raw as `DIR/<model>.md` under a short header (model, CLI version,
effort, time, exit status, duration); a model that fails or is not signed in is reported as missing,
never skipped silently. Subscriptions only: no API keys.

- `codex`: a ChatGPT login on this machine (`codex exec`), run in a fresh empty temp directory with the
  read-only sandbox and without the user config, so it sees nothing of the library and no MCP servers.
- `gemini`: Google's Antigravity CLI (`agy -p`), once the user has signed in with a plan that includes it;
  until then it reports "missing: not signed in". Route and cost: `/frontier-council`.

Only the question file leaves the library. The workflow around it (own answer first, then the comparison)
is the skill `.claude/skills/frontier-council/SKILL.md`.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[2]
PRIVATE_DIRS = ("_steward", "content/people", "content/identity")

# Model, effort and CLI per member. Change here when a newer model is reachable (check with `models`);
# the model names are examples of what each CLI offered when this was written.
MEMBERS = {
    "codex": {"cli": "codex", "model": "gpt-6-astra", "effort": "max"},
    "gemini": {"cli": "agy", "model": "gemini-4-carbon", "effort": "high"},
}


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def cli_version(cli: str) -> str:
    try:
        out = subprocess.run([cli, "--version"], capture_output=True, text=True, timeout=30)
        return (out.stdout or out.stderr).strip().splitlines()[0]
    except (OSError, subprocess.TimeoutExpired, IndexError):
        return "unknown"


def reachable(name: str) -> tuple[bool, str]:
    cli = MEMBERS[name]["cli"]
    if not shutil.which(cli):
        return False, f"{cli} not installed" + (" (Antigravity CLI; needs your sign-in)" if name == "gemini" else "")
    if name == "codex":
        home = Path(os.environ.get("CODEX_HOME", str(Path.home() / ".codex")))
        if not (home / "auth.json").exists():
            return False, "no ChatGPT login (codex login --device-auth)"
    if name == "gemini":
        status = subprocess.run([cli, "login", "--status"], capture_output=True, text=True, timeout=60)
        if status.returncode != 0:
            return False, "not signed in (agy login --no-browser)"
    return True, "ok"


def run_member(name: str, question: str, effort: str | None, timeout: int) -> dict:
    spec = MEMBERS[name]
    effort = effort or spec["effort"]
    ok, why = reachable(name)
    result = {"model": spec["model"], "cli": spec["cli"], "effort": effort, "started": now(),
              "version": cli_version(spec["cli"]) if ok else "-", "status": "missing", "reason": why,
              "seconds": 0, "reply": ""}
    if not ok:
        return result
    with tempfile.TemporaryDirectory(prefix="council_") as work:
        last = Path(work) / "last.md"
        if name == "codex":
            cmd = ["codex", "exec", "-m", spec["model"], "-c", f'model_reasoning_effort="{effort}"',
                   "--sandbox", "read-only", "--skip-git-repo-check", "--ephemeral", "--ignore-user-config",
                   "-C", work, "-o", str(last), "-"]
        else:
            cmd = ["agy", "-p", "-", "--model", spec["model"], "--effort", effort, "--output-format", "text"]
        start = time.time()
        try:
            proc = subprocess.run(cmd, input=question, capture_output=True, text=True, timeout=timeout, cwd=work)
        except subprocess.TimeoutExpired:
            result.update(status="missing", reason=f"timed out after {timeout}s", seconds=round(time.time() - start))
            return result
        result["seconds"] = round(time.time() - start)
        reply = last.read_text() if last.exists() else proc.stdout
        if proc.returncode != 0 or not reply.strip():
            tail = (proc.stderr or proc.stdout).strip().splitlines()[-3:]
            result.update(status="missing", reason=f"exit {proc.returncode}: {' | '.join(tail)[:300]}")
            return result
        result.update(status="ok", reason="ok", reply=reply.strip(), exit=proc.returncode)
    return result


def guard(path: Path) -> None:
    try:
        rel = path.resolve().relative_to(ROOT)
    except ValueError:
        return
    if any(str(rel).startswith(p) for p in PRIVATE_DIRS):
        sys.exit(f"refused: {rel} is private library material; write a self-contained question file instead")


def cmd_ask(args) -> int:
    qfile = Path(args.question_file)
    guard(qfile)
    question = qfile.read_text()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    print(f"Only the text of {qfile} leaves the library. Check it holds nothing private about anyone and no confidential material.")
    names = [m.strip() for m in args.models.split(",") if m.strip()]
    unknown = [n for n in names if n not in MEMBERS]
    if unknown:
        sys.exit(f"unknown model(s): {', '.join(unknown)}; known: {', '.join(MEMBERS)}")
    summary = []
    for name in names:
        r = run_member(name, question, args.effort, args.timeout)
        header = (f"<!-- council reply: {name} | model {r['model']} | {r['cli']} {r['version']} | effort {r['effort']}"
                  f" | {r['started']} | {r['status']} | {r['seconds']}s -->\n")
        body = r["reply"] if r["status"] == "ok" else f"MISSING: {r['reason']}\n"
        (out / f"{name}.md").write_text(header + "\n" + body + "\n")
        summary.append(f"{name}: {r['status']} ({r['model']}, effort {r['effort']}, {r['seconds']}s)"
                       + ("" if r["status"] == "ok" else f" — {r['reason']}"))
    print("\n".join(summary))
    return 0 if any(line.split(": ")[1].startswith("ok") for line in summary) else 1


def cmd_models(_args) -> int:
    for name, spec in MEMBERS.items():
        ok, why = reachable(name)
        print(f"{name}: {spec['model']} via {spec['cli']} — {'reachable' if ok else 'missing: ' + why}")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("ask")
    a.add_argument("question_file")
    a.add_argument("--out", required=True, help="folder for the raw replies")
    a.add_argument("--models", default="codex,gemini")
    a.add_argument("--effort", help="override every member's effort")
    a.add_argument("--timeout", type=int, default=1500,
                   help="seconds per model (Codex at effort max can take about ten minutes)")
    sub.add_parser("models")
    args = p.parse_args()
    return cmd_ask(args) if args.cmd == "ask" else cmd_models(args)


if __name__ == "__main__":
    sys.exit(main())
