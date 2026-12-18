#!/usr/bin/env python3
"""Completeness check for long multi-part messages (see /completeness-check).

A long message gets compressed into a plan early in the turn, and whatever the
plan missed is gone. Two hooks guard against that:

    completeness_check.py prompt   UserPromptSubmit: on a long message of their own, save it,
                                   arm the check, and tell the agent to list every
                                   content point before acting.
    completeness_check.py stop     Stop: the backstop. Passes when the agent already
                                   ran the checker before replying; otherwise blocks
                                   the stop and demands it, then one re-check.
    completeness_check.py skip D   the agent waives the check: the message is material
                                   around a short ask, or a single request.
    completeness_check.py dump D   write D/actions.md from the transcript, for the
                                   agent starting the checker itself.

State lives in <checkout>/.completeness_check/<session_id>/ (gitignored), where
<checkout> is the checkout this script sits in, whatever directory the session
has moved to. Each file has one writer:
    state.json   stage and counters                                  (this script)
    message.md   the message(s) under check, verbatim; append-only   (this script)
    said.md      everything the agent said this turn, from the transcript (this script)
    actions.md   every tool call this turn, from the transcript      (this script)
    points.md    the agent's own up-front list (the checker never reads it) (agent)
    reply.md     the agent's draft of its final reply                (agent)
    check1.md    the checker's report; check2.md the re-check        (checker)

This script deletes nothing and overwrites nothing it did not write itself. A
message is only ever created in an empty folder or appended to. When a new check
starts, the previous one's folder is renamed aside (<session_id>.<timestamp>);
when a check reruns, the earlier reports are renamed aside (check1.<timestamp>.md).
A session folder costs a few kilobytes and is left for a person to clear.

Stages: armed -> check1 -> (check2) -> done, or -> carry when the report says
items wait on the user: their next message is appended and the check re-arms; or
-> lapsed when a check sat idle and a short message moved on.
Every path is bounded: at most five blocks per turn (four in the normal worst case), three carries per message.

The held check is for desk sessions. A Telegram bot run (RAVENSNEST_RUN_MODEL set) gets
the up-front half only: on a long message the hook prints the instruction to list every
point before acting, keeps no state and never holds the turn, because nobody should wait
on a phone for a second pass. The second read of those messages is the nightly review's
(/nightly-review §review, long inputs). Nightly and git-resolver runs are skipped.
"""

from __future__ import annotations

import collections
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

MIN_WORDS = 500          # words of the user's own in one message before the check arms.
#   On typical desk use, half of all messages are under about 50 words and three quarters
#   under about 130, so 500 own words arms the check for a small share of messages; the
#   agent waives those that are material around a short ask (`skip`).
MAX_OWN_BLOCK = 3000     # a pasted block longer than this counts only when it is plain prose:
#   twenty minutes of dictation is one unbroken run of paragraphs, a document has headings,
#   lists, tables, quotes or links. The agent still waives a prose paste that is not theirs.
IDLE_HOURS = 3           # an unfinished check nothing has touched for this long has lapsed
MAX_CARRIES = 3          # turns a check may follow a message that waits on the user
STATE_DIRNAME = ".completeness_check"
# The checkout this script belongs to. Not the session's cwd: a session that has
# cd'd into a clone under repos/ would otherwise write the message into that repo.
REPO = Path(__file__).resolve().parents[2]
# Absolute, like every path the hook prints: an app session runs in a worktree,
# where a path relative to this checkout leads nowhere.
SKILL = str(REPO / ".claude/skills/completeness-check/SKILL.md")
BRIEF = str(REPO / ".claude/skills/completeness-check/references/checker_brief_completeness_check.md")
SCRIPT = str(REPO / ".claude/hooks/completeness_check.py")
# Turns the app or harness starts on its own; they neither arm nor reset a check.
SYNTHETIC = ("<task-notification", "<side-sessions-event", "<ci-monitor-event",
             "<system-reminder", "<local-command", "<command-name")
AGENT_MESSAGE = ("<agent-message", "[Subagent hand-back]", "Another Claude session sent a message",
                 "<teammate-message", "This session is being continued from a previous conversation")


PASTE = re.compile(r"<pasted_content[^>]*>(.*?)</pasted_content[^>]*>", re.S)
NAME = r"([A-ZÄÖÜ][\w.'’()\- ]{0,40}?)"
LABELS = [re.compile(p) for p in (
    r"^\s*(?:\d+\.\s*)?(?:\*\*)?" + NAME + r"(?:\*\*)?\s*:",                # Name: text
    r"^\s*(?:\d+\.\s*)?" + NAME + r"(?:\s+UTC[+-]\d+)?\s*—\s*\d",            # Name — 2:45 PM
    r"^\s*\d{1,2}:\d\d(?::\d\d)?\s*[-–—]\s*" + NAME + r"\s*$",              # 8:45 - Name
    r"^\s*" + NAME + r"\s+\d{1,2}:\d\d\s*(?:AM|PM)?\s*$",                     # Name 2:45 PM
)]


def label(line: str) -> str | None:
    for pattern in LABELS:
        if (m := pattern.match(line)) and len(m.group(1).split()) <= 4:
            return m.group(1).strip()
    return None


def own_part(segment: str) -> str:
    """What reads as the user's own words: everything before a dialogue starts.
    A dialogue is a speaker label ("Name:", "Name — 2:45 PM") that recurs three times."""
    lines = segment.splitlines()
    labels = [(i, name) for i, line in enumerate(lines) if (name := label(line))]
    seen = collections.Counter(name for _, name in labels)
    speakers = {name for name, n in seen.items() if n >= 3}
    if not speakers:
        return segment
    return "\n".join(lines[:min(i for i, name in labels if name in speakers)])


STRUCTURE = re.compile(r"^\s*(?:#{1,6}\s|\||```|[-*+•]\s|\d+[.)]\s|>)")


def prose(block: str) -> bool:
    """True for running paragraphs with next to no document structure: how a long dictation
    arrives. Headings, list items, table rows, quotes, code fences or several links mark a document."""
    lines = [line for line in block.splitlines() if line.strip()]
    if not lines:
        return False
    marked = sum(1 for line in lines if STRUCTURE.match(line))
    return marked <= len(lines) * 0.05 and len(re.findall(r"https?://", block)) <= 3


def own_words(prompt: str) -> int:
    """Words of the message that are theirs, not a pasted transcript or document.
    Dictation arrives as a pasted block too, so a paste counts unless it looks like either."""
    total = len(own_part(PASTE.sub("\n", prompt)).split())
    for block in PASTE.findall(prompt):
        own = own_part(block)
        n = len(own.split())
        if n <= MAX_OWN_BLOCK or prose(own):
            total += n
    return total


def head() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO, capture_output=True,
                              text=True, timeout=5).stdout.strip()
    except Exception:
        return ""


def session_dir(payload: dict) -> Path:
    name = re.sub(r"[^\w.-]", "_", str(payload.get("session_id") or "unknown")).lstrip(".")
    return REPO / STATE_DIRNAME / (name or "unknown")


def transcript_lines(path: str) -> list[str]:
    try:
        return Path(path).read_text(encoding="utf-8", errors="replace").splitlines()
    except Exception:
        return []


def load(sdir: Path) -> dict | None:
    try:
        return json.loads((sdir / "state.json").read_text())
    except Exception:
        return None


def write(path: Path, text: str) -> None:
    """Replace one of this script's own files in a single step, so a reader or a
    killed hook never meets half a file. Only for state.json, said.md, actions.md."""
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def save(sdir: Path, state: dict) -> None:
    write(sdir / "state.json", json.dumps(state, indent=2))


def set_aside(path: Path) -> bool:
    """Rename a file or folder to a free timestamped name beside it. This is the only
    way anything leaves its place here; False means it could not be moved and is still there."""
    if not path.exists():
        return True
    stamp = time.strftime("%Y%m%d-%H%M%S")
    for n in range(50):
        target = path.with_name(f"{path.stem}.{stamp}{f'-{n}' if n else ''}{path.suffix}")
        if not target.exists():
            try:
                os.rename(path, target)
                return True
            except OSError:
                return False
    return False


def idle(sdir: Path, state: dict) -> bool:
    """True when nothing has touched the check for IDLE_HOURS: not this script, not the
    agent ticking points.md, not a checker. Measured from the last activity, not from
    arming, so a turn that runs for hours stays protected."""
    last = state.get("armed_at", 0)
    try:
        last = max([last] + [f.stat().st_mtime for f in sdir.iterdir()])
    except OSError:
        pass
    return time.time() - last > IDLE_HOURS * 3600


def rel(path: Path) -> str:
    """The path as the hook prints it: absolute, so it is right from any cwd."""
    return str(path)


# ---------------------------------------------------------------- prompt

def retire_reports(sdir: Path) -> None:
    """A check that reruns needs fresh reports; the earlier ones are renamed, not removed."""
    for name in ("check1.md", "check2.md"):
        set_aside(sdir / name)


def append_message(sdir: Path, heading: str, prompt: str) -> None:
    with (sdir / "message.md").open("a", encoding="utf-8") as f:
        f.write(f"\n\n---\n\n## {heading}\n\n{prompt}\n")


def on_prompt(payload: dict) -> int:
    prompt = payload.get("prompt") or ""
    if not prompt.strip() or prompt.lstrip().startswith(SYNTHETIC):
        return 0
    # A subagent's hand-back report arrives through this hook like a prompt. It is
    # not the user's message: arming on it replaced the message under check with the
    # report and dropped the points list (2026-12-02, six times in one turn).
    if any(mark in prompt[:600] for mark in AGENT_MESSAGE):
        return 0
    sdir = session_dir(payload)
    state = load(sdir)
    words = own_words(prompt)
    now = time.strftime("%Y-%m-%d %H:%M")
    transcript = payload.get("transcript_path", "")
    length = len(transcript_lines(transcript))

    if state and state.get("stage") == "carry":
        # The last check left items waiting on the user; this message may settle them.
        append_message(sdir, f"Follow-up message ({now})", prompt)
        retire_reports(sdir)
        if transcript != state.get("transcript"):  # resumed into a new transcript file
            state.update(transcript=transcript, line_start=length)
        # line_start stays at the first message, so said.md covers every turn since.
        state.update(stage="armed", carries=state.get("carries", 0) + 1, blocks=0, nagged=False,
                     armed_at=time.time(), scan_from=length)
        save(sdir, state)
        print(f"Completeness check: the last check on the long message in "
              f"{rel(sdir / 'message.md')} left items waiting on the user. This reply is "
              f"appended there; settle the waiting items it answers. The check reruns when you stop. "
              f"If this message is about something else and answers none of them, run "
              f"`python3 {SCRIPT} skip {rel(sdir)}` and carry on.")
        return 0

    # A check that is still running is never replaced or dropped by a later message.
    # Not every automated turn can be recognised by its text, and losing the saved
    # message or the points list mid-turn defeats the check (2026-12-02).
    unfinished = bool(state) and state.get("stage") in ("armed", "check1", "check2")
    if unfinished and not idle(sdir, state):
        if words < MIN_WORDS:
            return 0
        append_message(sdir, f"Later long message, same check ({now}; sender not verified)", prompt)
        retire_reports(sdir)
        state.update(stage="armed", nagged=False, scan_from=length)
        save(sdir, state)
        print(f"Completeness check: a check on an earlier long message is still open, so this message "
              f"is appended to {rel(sdir / 'message.md')} instead of replacing it. If it is "
              f"The user's, add its points to {rel(sdir / 'points.md')}; the one check at the end "
              f"covers both. If it is an automated report, ignore this note.")
        return 0

    if words < MIN_WORDS:
        if unfinished:  # idle for hours and the user has moved on: nothing is owed, the files stay
            state.update(stage="lapsed")
            save(sdir, state)
        return 0

    # A new check. Whatever an earlier one left is renamed aside, never cleared; if
    # that fails, do not arm rather than write into a folder that holds something.
    if sdir.exists() and not set_aside(sdir):
        print(f"completeness_check: could not set {sdir} aside; not arming", file=sys.stderr)
        return 0
    sdir.mkdir(parents=True)
    with (sdir / "message.md").open("x", encoding="utf-8") as f:
        f.write(f"## Message ({now})\n\n{prompt}\n")
    base = head()
    save(sdir, {"stage": "armed", "carries": 0, "blocks": 0, "nagged": False,
                "base": base, "words": words, "armed_at": time.time(),
                "transcript": transcript, "line_start": length, "scan_from": length})
    print(f"""Completeness check armed: this message carries about {words} words of the user's own, and a point buried in a long message is the one that gets dropped. The session folder is in the checkout at {REPO}; in an app worktree session the Write and Edit tools refuse it, so write there with Bash.
First decide whether it applies. The check is for a long message of their own with several separate points: instructions, ideas, questions and asides running in different directions. Their own dictation counts as their message however long it runs and whatever it is about; a monologue developing a project is the main case, not material. If this is instead material around a short ask (a transcript of a conversation, a document, email, log or earlier conversation to ingest or answer from), or one request explained at length, run `python3 {SCRIPT} skip {rel(sdir)}`, carry on as usual, and do not mention the check.
Before acting on any of it:
1. Read the message start to end, then write every distinct content point to {rel(sdir / 'points.md')} as a numbered checklist: each instruction, idea, question, correction, constraint and aside, including the ones inside a subparagraph or tacked on at the end. The test for a separate point: would it have been its own action or its own answer had the user sent it alone? One line each, in their terms, with what it needs (act, answer, capture, or mention in the reply).
   If the message is content for a project (the user is developing a theory, framework, definition, architecture or plan), read {SKILL} §Project input first: the list is then of claims, definitions, decisions and open questions, each checked against the project's files, and whatever is garbled, unclear, in conflict with the record or missing something essential goes back to them as a question instead of being filed on a guess.
2. Mirror the points into the task list as far as it holds them, and work from the checklist, ticking points off in the file as they are done.
3. When the work is done and BEFORE the final reply, run the check yourself, so the user gets one complete reply instead of a reply and an addendum: write the draft reply to {rel(sdir / 'reply.md')}, run `python3 {SCRIPT} dump {rel(sdir)}` (writes said.md and actions.md from the transcript; it never touches your draft), then {spawn_text(sdir, 'check1.md', base)} Keep working on anything independent while it runs; if it runs in the background and nothing is left, end the turn and wait for its notification, which the hook lets through.
4. Work through the report ({SKILL} §After the report). If it listed gaps, fix them and run the one re-check into check2.md the same way. Then send the final reply: it covers every point that needs a word back and says plainly which ones you did not do and why.
A verbatim copy of the message is in {rel(sdir / 'message.md')}; the hook only ever appends to it. If you stop without a report, a hook holds the turn and demands the check.""")
    return 0


def on_bot_prompt(payload: dict) -> int:
    """A Telegram bot run: the up-front instruction only. No state, nothing held at the end."""
    prompt = payload.get("prompt") or ""
    if not prompt.strip() or prompt.lstrip().startswith(SYNTHETIC):
        return 0
    words = own_words(prompt)
    if words < MIN_WORDS:
        return 0
    print(f"""Long message: about {words} words. If this is a scheduled prompt and not the user's own message, ignore this note. A point buried in a long message is the one that gets dropped, so before acting on any of it:
1. Log the message verbatim to the daily log (/conversation-log), so the raw text is safe whatever happens next.
2. Read it start to end and list every distinct content point for yourself: each instruction, idea, question, correction, constraint and aside, including the one in a subordinate clause or tacked on at the end. Work from that list and go back over it before you reply.
3. If the message is content for a project (a theory, framework, definition, architecture or plan the user is developing), follow {SKILL} §Project input: inventory claims, definitions, decisions and open questions, check each against the project's files, file each with its conditions and hedges intact, add the progress entry, and ask them about whatever is garbled, unclear, in conflict with the record or missing something essential instead of filing a guess.
4. In the reply, say which points you did not act on and why. No checker subagent runs here; the nightly review reads this message against what was filed.""")
    return 0


# ---------------------------------------------------------------- stop

def read_turn(transcript: str, start: int) -> tuple[list[str], list[str], list[tuple[int, str]]]:
    """What the agent said and did from transcript line `start` on, plus every tool
    call's full arguments with its line number (to see whether a checker was started)."""
    said, did, calls = [], [], []
    for number, line in enumerate(transcript_lines(transcript)[start:], start):
        try:
            entry = json.loads(line)
        except Exception:
            continue
        if entry.get("type") != "assistant" or entry.get("isSidechain"):
            continue
        content = (entry.get("message") or {}).get("content")
        for block in content if isinstance(content, list) else []:
            if block.get("type") == "text" and block.get("text", "").strip():
                said.append(block["text"].strip())
            elif block.get("type") == "tool_use":
                args = json.dumps(block.get("input", {}), ensure_ascii=False)
                did.append(f"- `{block.get('name')}` {args[:400]}{' …' if len(args) > 400 else ''}")
                calls.append((number, args))
    return said, did, calls


def dump_turn(sdir: Path, state: dict) -> None:
    """Write said.md and actions.md from the transcript since the message arrived.
    Both are this script's own files; the agent's draft in reply.md is left alone."""
    said, did, _ = read_turn(state.get("transcript", ""), state.get("line_start", 0))
    write(sdir / "said.md",
          "Everything the agent has said to the user since the message arrived, oldest first.\n\n" +
          ("\n\n---\n\n".join(said) if said else "(nothing found in the transcript)") + "\n")
    write(sdir / "actions.md",
          "Every tool call the agent made since the message arrived, oldest first (arguments cut at 400 characters).\n\n" +
          ("\n".join(did) if did else "(none found in the transcript)") + "\n")


def checker_started(sdir: Path, state: dict, report: str) -> bool:
    """Did the agent already start the checker for this report in the current round?
    Then the hook neither demands a second one nor rewrites the files it is reading."""
    start = state.get("scan_from", state.get("line_start", 0))
    _, _, calls = read_turn(state.get("transcript", ""), start)
    return any(BRIEF in args and sdir.name in args and report in args for _, args in calls)


def counts(report: Path) -> tuple[int, int] | None:
    """(gaps, waiting) from a report's header lines, or None if it has no GAPS line."""
    try:
        text = report.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return None
    gaps = re.search(r"^GAPS:\s*(\d+)", text, re.M)
    waiting = re.search(r"^WAITING:\s*(\d+)", text, re.M)
    if not gaps:
        return None
    return int(gaps.group(1)), int(waiting.group(1)) if waiting else 0


def block(reason: str) -> int:
    print(json.dumps({"decision": "block", "reason": reason}))
    return 0


def finish(sdir: Path, state: dict, waiting: int) -> int:
    state["stage"] = "carry" if waiting and state.get("carries", 0) < MAX_CARRIES else "done"
    save(sdir, state)
    return 0


def spawn_text(sdir: Path, report: str, base: str) -> str:
    return (f"Spawn ONE fresh subagent (Agent tool, general-purpose, model opus; never a fork, it must not "
            f"see this conversation) with exactly this brief and nothing about what you did or concluded: "
            f"\"Read {BRIEF} and follow it. Session folder: {rel(sdir)}. Base commit: "
            f"{base or 'unknown'}. Write your report to {rel(sdir / report)}, with Bash if the Write tool "
            f"refuses that path.\"")


def on_stop(payload: dict) -> int:
    sdir = session_dir(payload)
    state = load(sdir)
    if not state or state.get("stage") not in ("armed", "check1", "check2"):
        return 0
    if payload.get("transcript_path") and not state.get("transcript"):
        state["transcript"] = payload["transcript_path"]
    if state.get("blocks", 0) >= 5:  # hard ceiling, whatever went wrong
        return finish(sdir, state, 0)
    stage, base = state["stage"], state.get("base", "")
    first, second = counts(sdir / "check1.md"), counts(sdir / "check2.md")

    # The reports decide, whoever started the checker: the agent before its reply
    # (the normal path, no block at all) or this hook after it (the backstop).
    if second:
        return finish(sdir, state, second[1])
    if first and not first[0]:
        return finish(sdir, state, first[1])

    if first and stage != "check2":
        if checker_started(sdir, state, "check2.md"):  # the agent's own re-check is running
            state.update(stage="check2", nagged=False)
            save(sdir, state)
            return 0
        dump_turn(sdir, state)
        state.update(stage="check2", blocks=state.get("blocks", 0) + 1, nagged=False)
        save(sdir, state)
        return block(
            f"Completeness check: the first report lists {first[0]} gap(s) and there is no re-check yet. "
            f"If any gap is still open, finish it now and say so to the user ({SKILL} §After the report). "
            f"Then run the one re-check: {spawn_text(sdir, 'check2.md', base)} Whatever that report "
            f"still lists, do not start a third pass: name each remaining item to the user in one line and stop.")

    if stage == "armed":
        if checker_started(sdir, state, "check1.md"):
            # The agent started the checker itself and ended the turn to wait for it.
            # Let that through; if the report never comes, the next stop asks once.
            state.update(stage="check1", nagged=False)
            save(sdir, state)
            return 0
        dump_turn(sdir, state)
        state.update(stage="check1", blocks=state.get("blocks", 0) + 1, nagged=False)
        save(sdir, state)
        return block(
            f"Completeness check owed: this turn answered a long message ({state.get('words', '?')} words; "
            f"{rel(sdir / 'message.md')}) and no checker has run. said.md and actions.md in that folder "
            f"are now written from the transcript. Before stopping: {spawn_text(sdir, 'check1.md', base)} "
            f"If the subagent runs in the background, end the turn and wait for its notification. Then read "
            f"the report and follow {SKILL} §After the report: work through every GAP (act on it, or tell "
            f"The user why not), and add what was missing to your reply in a short addendum.")

    # A checker was asked for (check1 or check2) and its report is not there.
    report = sdir / f"{stage}.md"
    if state.get("nagged"):
        return 0  # still waiting on a background checker, or it failed; never loop
    state.update(nagged=True, blocks=state.get("blocks", 0) + 1)
    save(sdir, state)
    return block(
        f"Completeness check: {rel(report)} is not there yet (or has no `GAPS:` line). If the "
        f"checker subagent is still running in the background, end the turn again and wait for it. "
        f"If it handed its report back without saving the file, save that report yourself, unchanged, "
        f"to that path with Bash; that is the report, not a second opinion. "
        f"If it was never started or it failed: {spawn_text(sdir, report.name, base)}")


def given_dir(arg: str) -> Path:
    """The session folder the agent named: as given, else relative to the checkout
    (the hook prints absolute paths, but an agent may still pass a relative one)."""
    here = Path(arg).resolve()
    return here if (here / "state.json").exists() or Path(arg).is_absolute() else REPO / arg


def on_skip(sdir: Path) -> int:
    """The agent judged the message is not a multi-point one; nothing is owed."""
    state = load(sdir)
    if not state:
        print(f"no state.json in {sdir}: nothing was waived; check the folder path", file=sys.stderr)
        return 1
    state.update(stage="done", skipped=True)
    save(sdir, state)
    print("completeness check waived for this message")
    return 0


def on_dump(sdir: Path) -> int:
    """Write said.md and actions.md for the agent before it starts the checker itself."""
    state = load(sdir)
    if not state:
        print(f"no state.json in {sdir}", file=sys.stderr)
        return 1
    dump_turn(sdir, state)
    print(f"wrote {sdir / 'said.md'} and {sdir / 'actions.md'}")
    return 0


def main() -> int:
    if os.environ.get("RAVENSNEST_NIGHTLY") or os.environ.get("RAVENSNEST_GIT_RESOLVER"):
        return 0
    if os.environ.get("RAVENSNEST_STEWARD_SEAT"):   # a Brutus session: conversation first (the user, 2026-12-15);
        return 0                                    # every word of it is kept in _steward/chat/
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if os.environ.get("RAVENSNEST_RUN_MODEL"):  # a Telegram bot run
        if mode != "prompt":
            return 0
        try:
            return on_bot_prompt(json.load(sys.stdin))
        except Exception:
            return 0
    if mode in ("dump", "skip"):
        if len(sys.argv) < 3:
            return 1
        return (on_dump if mode == "dump" else on_skip)(given_dir(sys.argv[2]))
    try:
        payload = json.load(sys.stdin)
    except Exception:
        return 0
    try:
        return on_prompt(payload) if mode == "prompt" else on_stop(payload) if mode == "stop" else 0
    except Exception as exc:  # a broken check must never break a turn
        print(f"completeness_check: {exc}", file=sys.stderr)
        return 0


if __name__ == "__main__":
    sys.exit(main())
