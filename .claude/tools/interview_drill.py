#!/usr/bin/env python3
"""Interview-answer drill with SM-2 (Anki-style) spaced repetition.

A markdown question bank (one career-wide deck, or one per round) drives a local drill window:
question -> typed or dictated answer -> LLM verdict -> immediate retry -> next card.
State (intervals, ease, due dates) and an append-only attempt log live next to the bank.
Provider calls reuse local_conversation.complete(), so subscription routing,
isolation and error handling stay in one place.

    interview_drill.py doctor
    interview_drill.py start  --bank BANK.md [--max 10] [--tag T] [--cram] [--provider claude --model sonnet]
    interview_drill.py status --bank BANK.md
    interview_drill.py export-prompt --bank BANK.md [--max 10] [--out FILE]
    interview_drill.py import-results --bank BANK.md --file FILE|-
    interview_drill.py mark-reviewed --bank BANK.md --session ID
"""
from __future__ import annotations

import argparse
import datetime as dt
import fcntl
import json
import os
from pathlib import Path
import random
import re
import secrets
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
import local_conversation as lc  # noqa: E402  (shared provider layer, window opener, atomic writes)

ROOT = lc.ROOT
UI = Path(__file__).resolve().parent / "interview_drill_ui"

# SM-2 as Anki runs it. Grader score -> grade: 0-1 again, 2 hard, 3 good; 3 with nothing missed,
# no trap and no delivery flag counts as easy. Intervals in days; a lapse restarts at one day.
EASE_START, EASE_MIN, EASE_MAX = 2.5, 1.3, 3.0
HARD_FACTOR, EASY_BONUS = 1.2, 1.3
MAX_INTERVAL = 60  # a career deck: every card comes back at least every two months
LEGACY_BOX_DAYS = {1: 0, 2: 1, 3: 2, 4: 4, 5: 8}  # state written by the earlier Leitner version
PASS_SCORE = 3
DEFAULT_PRIORITY = 2
WORDS_HIGH = 320  # ~2 minutes spoken; the round wants 150-300 words
WORDS_LOW = 60

SCORE_ANCHORS = """Score on this 0-3 scale, against the card's ingredients and traps, not general quality:
3 strong: every essential ingredient present, no trap fired, a concrete personal action and a
  result, answers the question actually asked; you would move this candidate forward on it.
2 partial: the core is there but an important ingredient is missing, a minor trap fired, or
  delivery (length, hedging, "we") would cost points. Passable, not distinctive.
1 weak: relevant material but most ingredients missing, a major trap fired, or it answers a
  different question.
0 miss: no usable answer, generic filler, or the answer would hurt the candidacy."""

DELIVERY_FLAGS = """Delivery flags (use these exact labels when they apply): "too long" (over ~300 words / 2 min
spoken), "too short", "hedging opener" (throat-clearing, "that's a great question", "so basically",
"I think maybe"), "we not I" (team credit where personal action is asked), "no number or result",
"disclaimer first" (caveats before the answer), "no structure" (rambling, no clear arc),
"buried lead" (the point arrives late)."""

GRADER = f"""You grade one interview-practice answer. You are a blunt, experienced interviewer-coach.
Grade only the answer supplied against this card's ingredients and traps, using the grader brief
and the candidate's reference notes. No praise padding, no hedging, no pep talk.

{SCORE_ANCHORS}

{DELIVERY_FLAGS}

Return ONLY one JSON object, no prose around it, with exactly these keys:
{{"score": 0-3 integer,
  "hit": [ingredients clearly present, copied from the card's list],
  "missed": [ingredients absent or too vague, copied from the card's list],
  "traps": [traps that fired, copied from the card's list],
  "delivery": [delivery flag labels that apply],
  "feedback": "2-4 sentences, very direct: what cost points and exactly what to change",
  "model_answer": "a tightened answer outline in the candidate's own voice, first person, 120-220
    words, built from THEIR material (their answer, the ingredients, the reference notes) - never a
    generic template and never invented facts or numbers; mark any gap the user must fill as [fill: ...]"}}
"""

TEXT_ONLY_NOTE = "Answers may be dictated: ignore transcription typos and missing punctuation."


def today():
    return lc.now().date()


# ---------------------------------------------------------------------------
# Bank parsing

CARD_HEAD = re.compile(r"^##\s+([A-Za-z0-9][\w.-]*)\s+(?:·|—|–|-|\|)\s+(.+?)\s*$")
FIELD = re.compile(r"^\s*\*\*([^*]+?)\s*(?::\*\*|\*\*\s*:)\s*(.*)$")  # **Name:** or **Name**:
BULLET = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+(.*\S)\s*$")
FIELD_NAMES = {
    "q": "question", "question": "question",
    "variants": "variants", "variant": "variants",
    "tags": "tags", "tag": "tags",
    "strong answer contains": "ingredients", "ingredients": "ingredients", "strong answer": "ingredients",
    "traps": "traps", "trap": "traps",
    "reference": "reference", "references": "reference", "ref": "reference",
    "priority": "priority",
}


def bank_names(bank):
    """drill_bank_<x>.md -> drill_state_<x>.json, drill_log_<x>.md (basenames stay unique)."""
    stem = bank.stem
    suffix = stem[len("drill_bank_"):] if stem.startswith("drill_bank_") and len(stem) > 11 else stem
    return bank.with_name(f"drill_state_{suffix}.json"), bank.with_name(f"drill_log_{suffix}.md"), suffix


def _list_items(lines, inline):
    items = [m[1].strip() for m in (BULLET.match(line) for line in lines) if m]
    if not items and inline.strip():
        items = [inline.strip()]
    return items


def parse_bank(text):
    """Return {title, brief, cards:[...]}. Tolerant: unknown fields and prose are ignored."""
    title = ""
    front = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if front:
        found = re.search(r"^title:\s*\"?(.*?)\"?\s*$", front[1], re.M)
        title = found[1] if found else ""
        text = text[front.end():]
    lines = text.splitlines()
    brief, cards, section, current = [], [], None, None
    for line in lines:
        if line.startswith("# ") and not title:
            title = line[2:].strip()
        if re.match(r"^#{1,2}\s", line):
            head = CARD_HEAD.match(line)
            if head:
                current = {"id": head[1], "title": head[2].strip(), "raw": []}
                cards.append(current)
                section = "card"
            else:
                current = None
                section = "brief" if re.match(r"^##\s+grader brief\b", line, re.I) else None
            continue
        if section == "card":
            current["raw"].append(line)
        elif section == "brief":
            brief.append(line)
    parsed = [_parse_card(c) for c in cards]
    seen = set()
    for card in parsed:
        if card["id"] in seen:
            raise ValueError(f"Duplicate card id {card['id']} in bank.")
        seen.add(card["id"])
    return {"title": title, "brief": "\n".join(brief).strip(), "cards": parsed}


def _parse_card(raw):
    fields, name, inline, body = {}, None, "", []

    def close():
        if name:
            fields[name] = (inline, body)

    for line in raw["raw"]:
        match = FIELD.match(line)
        key = FIELD_NAMES.get(match[1].strip().lower()) if match else None
        if match:  # any labelled field ends the previous one; unknown labels are ignored
            close()
            name, inline, body = key, match[2], []
        elif name:
            body.append(line)
    close()

    def scalar(key):
        inline_text, rest = fields.get(key, ("", []))
        parts = [inline_text.strip()]
        for line in rest:  # continuation lines until the first blank line
            if re.match(r"^\s*(?:---+|\*\*\*+)\s*$", line):
                break
            if not line.strip():
                if parts[-1]:
                    break
                continue
            parts.append(line.strip())
        return " ".join(p for p in parts if p).strip()

    def items(key, split=None):
        """Bullets under the field win; otherwise the inline text, optionally split."""
        inline_text, rest = fields.get(key, ("", []))
        bullets = _list_items(rest, "")
        if bullets:
            return bullets
        text = scalar(key)
        if split:
            return [part.strip() for part in re.split(split, text) if part.strip()]
        return [text] if text else []

    priority = re.match(r"\d+", scalar("priority"))
    return {"id": raw["id"], "title": raw["title"], "question": scalar("question") or raw["title"],
            "variants": items("variants", r"\s*\|\s*"), "tags": items("tags", r"[,;]"),
            "ingredients": items("ingredients"), "traps": items("traps"), "reference": scalar("reference"),
            "priority": int(priority[0]) if priority else DEFAULT_PRIORITY}


def load_bank(bank):
    return parse_bank(bank.read_text(encoding="utf-8"))


def _section(text, wanted):
    """The heading section whose title starts with `wanted` (then: contains it), down to the next peer heading."""
    lines = text.splitlines()
    heads = [(i, len(m[1]), m[2].strip().lower()) for i, m in
             ((i, re.match(r"^(#+)\s+(.*)", line)) for i, line in enumerate(lines)) if m]
    wanted = wanted.lower()
    hit = next((h for h in heads if re.match(re.escape(wanted) + r"(?!\w)", h[2])), None) \
        or next((h for h in heads if wanted in h[2]), None)
    if not hit:  # a bold label instead of a heading: "**Q16. ...**" runs to the next such label
        label = re.compile(r"^\s*\*\*" + re.escape(wanted) + r"(?!\w)", re.I)
        start = next((i for i, line in enumerate(lines) if label.match(line)), None)
        if start is None:
            return ""
        prefix = re.escape(re.match(r"\D*", wanted)[0])
        peer = re.compile(r"^\s*\*\*" + prefix + r"\d+\b|^#+\s", re.I)
        end = next((i for i in range(start + 1, len(lines)) if peer.match(lines[i])), len(lines))
        return "\n".join(lines[start:end]).strip()
    start, level, _ = hit
    end = next((i for i, lv, _ in heads if i > start and lv <= level), len(lines))
    return "\n".join(lines[start:end]).strip()


def reference_text(bank, card, root, cap=4000):
    """Resolve 'path.md §section[, §section]; other.md' against the bank's folder, then the repo root.

    Returns the cited sections (or the file head when no section matches), capped. Unresolvable
    references (prose like 'call transcript') are skipped silently."""
    chunks = []
    for part in re.split(r"\s*;\s*", card.get("reference", "")):
        path_part, _, sections = part.partition("§")
        path_part = path_part.strip().strip("`")
        if not path_part:
            continue
        path = next((p for p in ((base / path_part).resolve() for base in (bank.parent, root))
                     if p.is_file() and p.is_relative_to(root.resolve())), None)
        if not path:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        wanted = [w.strip(" ,.`") for w in sections.split("§") if w.strip(" ,.`")]
        found = [x for x in (_section(text, w) for w in wanted) if x]
        chunks.append(f"[{part.strip()}]\n" + ("\n\n".join(found) if found else text.strip()[:cap // 3]))
    joined = "\n\n".join(chunks)
    return joined[:cap] + ("\n[...truncated]" if len(joined) > cap else "")


# ---------------------------------------------------------------------------
# State and scheduling

def load_state(path, bank_name):
    if path.exists():
        data = json.loads(path.read_text(encoding="utf-8"))
        data.setdefault("cards", {})
        data.setdefault("sessions", [])
        return data
    return {"bank": bank_name, "cards": {}, "sessions": []}


def save_state(path, state):
    state["updated"] = lc.now().isoformat(timespec="seconds")
    lc.atomic_write(path, json.dumps(state, ensure_ascii=False, indent=2) + "\n")
    os.chmod(path, 0o644)


def clean_pass(verdict):
    return verdict.get("score") == 3 and not (verdict.get("missed") or verdict.get("traps") or verdict.get("delivery"))


def schedule(entry, score, on=None, easy=False):
    """Apply a session's first attempt, SM-2 style.

    again (0-1): lapse, ease -0.2, back in one day. hard (2): ease -0.15, interval x1.2.
    good (3): 1 day, then 3, then interval x ease (late reviews credit half the extra wait;
    early reviews never shrink the interval). easy: good x1.3, ease +0.15."""
    on = on or today()
    ease = entry.get("ease", EASE_START)
    reps = entry.get("reps", 0)
    prev = entry.get("interval", LEGACY_BOX_DAYS.get(entry.get("box"), 0))
    last = entry.get("last_seen")
    elapsed = (on - dt.date.fromisoformat(last)).days if last else prev
    if score < 2:
        ease, reps, interval = max(EASE_MIN, ease - 0.2), 0, 1
        entry["lapses"] = entry.get("lapses", 0) + 1
    elif score == 2:
        ease = max(EASE_MIN, ease - 0.15)
        interval = 1 if reps == 0 else max(prev + 1, round(max(prev, elapsed) * HARD_FACTOR))
        reps += 1
    else:
        if reps == 0:
            interval = 3 if easy else 1
        elif reps == 1:
            interval = 6 if easy else 3
        else:
            base = prev + (elapsed - prev) / 2 if elapsed > prev else max(elapsed, 1)
            interval = max(prev + 1, round(base * ease * (EASY_BONUS if easy else 1)))
        if easy:
            ease = min(EASE_MAX, ease + 0.15)
        reps += 1
    interval = min(interval, MAX_INTERVAL)
    entry.pop("box", None)
    entry.pop("streak", None)
    entry.update(ease=round(ease, 2), reps=reps, interval=interval, due=str(on + dt.timedelta(days=interval)),
                 last_score=score, last_seen=str(on), attempts=entry.get("attempts", 0) + 1,
                 best_score=max(entry.get("best_score", 0), score))
    return entry


def describe(entry):
    """Short scheduling label for logs and the window."""
    if not entry or "due" not in entry:
        return "new"
    interval = entry.get("interval", LEGACY_BOX_DAYS.get(entry.get("box"), 0))
    return f"every {interval}d" + (f", {entry['lapses']} lapse{'s' * (entry['lapses'] > 1)}" if entry.get("lapses") else "")


def build_queue(cards, state, max_cards=10, tag=None, cram=False, on=None):
    """Due cards first: failed last time, then the most overdue relative to their interval.
    Then new cards by priority (1 first), then bank order. --cram tops up with the soonest-due rest."""
    on = on or today()
    pool = [c for c in cards if not tag or tag in c["tags"]]
    known = state["cards"]

    def overdue(c):
        entry = known[c["id"]]
        interval = max(entry.get("interval", LEGACY_BOX_DAYS.get(entry.get("box"), 0)), 1)
        return (on - dt.date.fromisoformat(entry["due"])).days / interval

    due = [c for c in pool if c["id"] in known and known[c["id"]].get("due", "") <= str(on)]
    due.sort(key=lambda c: (known[c["id"]].get("last_score", 0) >= 2, -overdue(c), c["priority"]))
    fresh = sorted((c for c in pool if c["id"] not in known), key=lambda c: c["priority"])
    queue = (due + fresh)[:max_cards]
    if cram and len(queue) < max_cards:
        later = [c for c in pool if c["id"] in known and c not in queue]
        later.sort(key=lambda c: (known[c["id"]].get("due", ""), c["priority"]))
        queue += later[:max_cards - len(queue)]
    return queue


def pick_variant(card, entry, rng=random):
    options = [card["question"]] + card["variants"]
    index = list(range(len(options)))
    last = entry.get("last_variant")
    if len(index) > 1 and last in index:
        index.remove(last)
    choice = rng.choice(index)
    return choice, options[choice]


# ---------------------------------------------------------------------------
# Grading

def text_stats(answer):
    words = re.findall(r"[\w'’-]+", answer)
    lower = [w.lower() for w in words]
    return {"words": len(words),
            "i_count": sum(w in ("i", "i'm", "i’ve", "i've", "i’d", "i'd", "me", "my") for w in lower),
            "we_count": sum(w in ("we", "we're", "we've", "our", "us") for w in lower),
            "has_number": bool(re.search(r"\d|\b(?:percent|half|double|twice|thousand|million)\b", answer, re.I)),
            "opening": " ".join(words[:12])}


def grader_payload(card, asked, answer, brief, reference, retry_of=None):
    payload = {"card_id": card["id"], "question_asked": asked, "canonical_question": card["question"],
               "ingredients": card["ingredients"], "traps": card["traps"],
               "candidate_answer": answer, "text_stats": text_stats(answer), "note": TEXT_ONLY_NOTE}
    if reference:
        payload["reference_notes"] = reference
    if retry_of:
        payload["this_is_a_retry"] = ("The candidate already got this feedback and is retrying. Grade the "
                                      "retry on its own merits; say plainly whether it fixed the problem.")
        payload["previous_feedback"] = retry_of
    return {"brief": brief, "payload": payload}


def parse_verdict(raw, card):
    text = raw.strip()
    fence = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.S)
    if fence:
        text = fence[1]
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("Grader returned no JSON verdict. Press regrade.")
    try:
        data = json.loads(text[start:end + 1])
        score = int(data["score"])
    except (ValueError, KeyError, TypeError):
        raise ValueError("Grader returned an unreadable verdict. Press regrade.") from None
    if not 0 <= score <= 3:
        raise ValueError("Grader score out of range. Press regrade.")
    as_list = lambda v: [str(x) for x in v] if isinstance(v, list) else ([str(v)] if v else [])
    verdict = {"score": score, "hit": as_list(data.get("hit")), "missed": as_list(data.get("missed")),
               "traps": as_list(data.get("traps")), "delivery": as_list(data.get("delivery")),
               "feedback": str(data.get("feedback", "")).strip(),
               "model_answer": str(data.get("model_answer", "")).strip()}
    return verdict


def grade(card, asked, answer, bank_info, reference, provider, model, effort, root, retry_of=None):
    job = grader_payload(card, asked, answer, bank_info["brief"], reference, retry_of)
    packet = {"title": "Interview drill grader", "provider": provider, "model": model, "effort": effort,
              "instructions": GRADER, "context": "Grader brief (candidate and role):\n" + (job["brief"] or "(none supplied)")}
    raw = lc.complete(packet, [{"role": "user", "author": "main-agent",
                                "content": json.dumps(job["payload"], ensure_ascii=False)}], root)
    verdict = parse_verdict(raw, card)
    words = job["payload"]["text_stats"]["words"]
    if words > WORDS_HIGH and "too long" not in verdict["delivery"]:
        verdict["delivery"].append("too long")
    return verdict


def pass_verdict(card):
    """'I don't know' - no provider call; the ingredients become the outline to retry from."""
    outline = "\n".join("- " + i for i in card["ingredients"]) or "(No ingredients listed on this card.)"
    return {"score": 0, "hit": [], "missed": list(card["ingredients"]), "traps": [], "delivery": [],
            "feedback": "Passed without answering. Build the answer from the ingredients below, then say it.",
            "model_answer": outline, "passed": True}


# ---------------------------------------------------------------------------
# Attempt log (append-only markdown)

def _quote(text):
    return "\n".join("> " + line if line.strip() else ">" for line in text.strip().splitlines()) or "> (empty)"


def _verdict_line(v):
    bits = [f"**Score: {v['score']}/3**"]
    if v.get("hit"):
        bits.append("hit: " + "; ".join(v["hit"]))
    if v.get("missed"):
        bits.append("missed: " + "; ".join(v["missed"]))
    if v.get("traps"):
        bits.append("traps: " + "; ".join(v["traps"]))
    if v.get("delivery"):
        bits.append("delivery: " + ", ".join(v["delivery"]))
    return " · ".join(bits)


def append_log(log_path, text, bank_title, suffix):
    new = not log_path.exists()
    with log_path.open("a", encoding="utf-8") as out:
        fcntl.flock(out, fcntl.LOCK_EX)
        if new:
            out.write(f"---\ntitle: \"Drill log — {bank_title or suffix}\"\ncreated: {today()}\ntype: drill_log\n"
                      f"tags: [interview-drill]\n---\n\n# Drill log — {bank_title or suffix}\n\n"
                      "Append-only record written by `.claude/tools/interview_drill.py`. One entry per attempt: "
                      "the question as asked, the answer verbatim, the grader's verdict and model answer, and any "
                      "retry. Answers are practice, not biographical evidence; grader text is agent-authored.\n")
        out.write(text)
        out.flush()
        os.fsync(out.fileno())


def session_header(session_id, provider, model, queue_len, source="window"):
    stamp = lc.now()
    return (f"\n## Session {stamp:%Y-%m-%d %H:%M} · {session_id}\n\n"
            f"Source: {source} · grader: {provider}/{model} · queued cards: {queue_len}\n")


def attempt_entry(card, asked, variant, answer, verdict, kind, box_change, seconds=None):
    stats = text_stats(answer)
    timing = f"{stats['words']} words" + (f" · {seconds:.0f} s to answer" if seconds is not None else "")
    lines = [f"\n### {card['id']} · {card['title']} — {kind}\n",
             f"- {lc.now():%Y-%m-%d %H:%M} · {box_change} · {timing}",
             f"- Asked (variant {variant}): {asked}\n",
             "**Answer**\n", _quote(answer) + "\n", _verdict_line(verdict) + "\n",
             f"**Feedback.** {verdict['feedback']}\n", "**Model answer.**\n", _quote(verdict["model_answer"]) + "\n"]
    return "\n".join(lines)


def retry_entry(answer, verdict, seconds=None):
    stats = text_stats(answer)
    timing = f"{stats['words']} words" + (f" · {seconds:.0f} s" if seconds is not None else "")
    return "\n".join(["\n#### Retry\n", f"- {timing}\n", _quote(answer) + "\n",
                      _verdict_line(verdict) + "\n", f"**Feedback.** {verdict['feedback']}\n"])


def log_daily(root, session_id, bank_rel, log_rel, title, summary):
    folder = root / "daily_logs"
    folder.mkdir(exist_ok=True)
    stamp = lc.now()
    path = folder / f"{stamp.date()}.md"
    marker = f"<!-- interview-drill:{session_id} -->"
    with path.open("a+", encoding="utf-8") as out:
        fcntl.flock(out, fcntl.LOCK_EX)
        out.seek(0)
        existing = out.read()
        if marker in existing:
            return
        if not existing:
            out.write(f"---\ntitle: Daily Log - {stamp.date()}\ncreated: {stamp.date()}\nlast_updated: {stamp.date()}\n---\n\n# Daily Log - {stamp.date()}\n")
        scores = ", ".join(f"{s['id']} {s['score']}" + (f"→{s['retry_score']}" if s.get("retry_score") is not None else "")
                           for s in summary)
        out.write(f"\n## {stamp:%H:%M %z} - interview-drill - {title}\n\nTags: interview-drill\n"
                  "Routing: pending review (practice record: summarise progress, not biography)\n\n"
                  f"Drill log: `{log_rel}` §Session {session_id}. Bank: `{bank_rel}`. Scores (first→retry): {scores or 'none'}.\n{marker}\n")
        out.flush()
        os.fsync(out.fileno())


def rel(path, root):
    try:
        return str(path.resolve().relative_to(root.resolve()))
    except ValueError:
        return str(path)


# ---------------------------------------------------------------------------
# Drill session (the window's state machine)

class Drill:
    """asking -> grading -> verdict [-> retry answer -> retry_grading -> retry_verdict] -> next card."""

    def __init__(self, root, bank, provider="claude", model="sonnet", effort="medium",
                 max_cards=10, tag=None, cram=False, grader=None, rng=None):
        self.root, self.bank = root, bank.resolve()
        self.state_path, self.log_path, self.suffix = bank_names(self.bank)
        self.info = load_bank(self.bank)
        if not self.info["cards"]:
            raise ValueError("No cards found in the bank. Card headings look like '## id · title'.")
        self.state = load_state(self.state_path, self.bank.name)
        self.provider, self.model, self.effort = provider, model, effort
        self.grader = grader or grade
        self.rng = rng or random.Random()
        self.queue = build_queue(self.info["cards"], self.state, max_cards, tag, cram)
        self.id = lc.now().strftime("%Y%m%d-%H%M%S-") + secrets.token_hex(3)
        self.lock = threading.RLock()
        self.done = threading.Event()
        self.guard = None
        folder = root / ".local_conversations"
        folder.mkdir(exist_ok=True, mode=0o700)
        self.guard = (folder / f"drill_{self.suffix}.lock").open("a")
        try:
            fcntl.flock(self.guard, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            self.guard.close()
            self.guard = None
            raise ValueError("A drill on this bank is already open in another launcher.") from None
        self.pos, self.requeued, self.history = -1, set(), []
        self.busy, self.error, self.pending_text = False, "", ""
        self.phase, self.card, self.first, self.retry = "done", None, None, None
        self.header_written = False
        self.state["sessions"].append({"id": self.id, "started": lc.now().isoformat(timespec="seconds"),
                                       "attempts": 0, "reviewed": False})
        self.advance()

    # -- queue ------------------------------------------------------------
    def advance(self):
        self.pos += 1
        if self.pos >= len(self.queue):
            self.phase, self.card = "done", None
            return
        card = self.queue[self.pos]
        entry = self.state["cards"].get(card["id"], {})
        variant, asked = pick_variant(card, entry, self.rng)
        repeat = card["id"] in {h["id"] for h in self.history}
        self.card = {"card": card, "variant": variant, "asked": asked, "repeat": repeat,
                     "shown": lc.now()}
        self.first, self.retry, self.phase, self.error, self.pending_text = None, None, "asking", "", ""

    def requeue(self):
        cid = self.card["card"]["id"]
        if cid in self.requeued:
            return
        self.requeued.add(cid)
        self.queue.insert(min(self.pos + 4, len(self.queue)), self.card["card"])

    # -- actions ----------------------------------------------------------
    def answer(self, text):
        with self.lock:
            if self.busy or self.phase not in ("asking", "verdict"):
                raise ValueError("Not waiting for an answer right now.")
            if self.phase == "verdict" and not self.needs_retry():
                raise ValueError("This card is finished; press Next.")
            if not isinstance(text, str) or not text.strip() or len(text) > 30_000:
                raise ValueError("Enter an answer between 1 and 30,000 characters.")
            retrying = self.phase == "verdict"
            started = self.first["verdict_at"] if retrying else self.card["shown"]
            seconds = (lc.now() - started).total_seconds()
            self.phase = "retry_grading" if retrying else "grading"
            self.busy, self.error, self.pending_text = True, "", text
            threading.Thread(target=self._grade, args=(text, seconds, retrying), daemon=True).start()

    def pass_card(self):
        with self.lock:
            if self.busy or self.phase != "asking":
                raise ValueError("Pass is only available before answering.")
            self._record_first("(passed — no answer given)", pass_verdict(self.card["card"]), None)

    def regrade(self):
        with self.lock:
            if self.busy or not self.pending_text or not self.error:
                raise ValueError("Nothing to regrade.")
            self.phase = "verdict" if self.first else "asking"
        self.answer(self.pending_text)

    def next(self):
        with self.lock:
            if self.busy or self.phase not in ("verdict", "retry_verdict"):
                raise ValueError("Answer the card first (or Pass / Skip).")
            if self.first and self.first["verdict"]["score"] < PASS_SCORE and not self.card["repeat"]:
                self.requeue()
            self.advance()

    def skip(self):
        with self.lock:
            if self.busy or self.phase != "asking":
                raise ValueError("Skip is only available before answering.")
            self.advance()

    def needs_retry(self):
        return bool(self.first) and self.first["verdict"]["score"] < PASS_SCORE and self.retry is None

    # -- grading and recording -------------------------------------------
    def _grade(self, text, seconds, retrying):
        card = self.card["card"]
        try:
            reference = reference_text(self.bank, card, self.root)
            previous = None
            if retrying:
                v = self.first["verdict"]
                previous = {"feedback": v["feedback"], "model_answer": v["model_answer"], "score": v["score"]}
            verdict = self.grader(card, self.card["asked"], text, self.info, reference,
                                  self.provider, self.model, self.effort, self.root, previous)
            with self.lock:
                if retrying:
                    self._record_retry(text, verdict, seconds)
                else:
                    self._record_first(text, verdict, seconds)
        except Exception as exc:  # surface the reason, keep the answer for regrade
            with self.lock:
                self.error = str(exc) if isinstance(exc, ValueError) else f"Grading failed: {type(exc).__name__}: {exc}"
                self.phase = "verdict" if retrying else "asking"
        finally:
            with self.lock:
                self.busy = False

    def _ensure_header(self):
        if not self.header_written:
            append_log(self.log_path, session_header(self.id, self.provider, self.model, len(self.queue)),
                       self.info["title"], self.suffix)
            self.header_written = True

    def _record_first(self, text, verdict, seconds):
        card = self.card["card"]
        entry = self.state["cards"].setdefault(card["id"], {})
        entry["title"] = card["title"]
        if self.card["repeat"]:
            kind, box_change = "repeat in session", f"{describe(entry)} (unchanged)"
        else:
            before = describe(entry)
            schedule(entry, verdict["score"], easy=clean_pass(verdict))
            kind, box_change = "first attempt", f"{before} → {describe(entry)}, due {entry['due']}"
        entry["last_variant"] = self.card["variant"]
        self._ensure_header()
        append_log(self.log_path, attempt_entry(card, self.card["asked"], self.card["variant"], text, verdict,
                                                kind, box_change, seconds), self.info["title"], self.suffix)
        self.state["sessions"][-1]["attempts"] += 1
        save_state(self.state_path, self.state)
        self.first = {"answer": text, "verdict": verdict, "seconds": seconds, "words": text_stats(text)["words"],
                      "verdict_at": lc.now(), "schedule": describe(entry), "due": entry.get("due")}
        self.history.append({"id": card["id"], "title": card["title"], "score": verdict["score"],
                             "retry_score": None, "repeat": self.card["repeat"]})
        self.phase, self.pending_text = "verdict", ""

    def _record_retry(self, text, verdict, seconds):
        append_log(self.log_path, retry_entry(text, verdict, seconds), self.info["title"], self.suffix)
        self.retry = {"answer": text, "verdict": verdict, "seconds": seconds, "words": text_stats(text)["words"]}
        self.history[-1]["retry_score"] = verdict["score"]
        self.phase, self.pending_text = "retry_verdict", ""

    def finish(self):
        with self.lock:
            if self.busy:
                raise ValueError("Wait for grading to finish before ending.")
            if not self.done.is_set():
                record = self.state["sessions"][-1]
                record["ended"] = lc.now().isoformat(timespec="seconds")
                if record["attempts"]:
                    save_state(self.state_path, self.state)
                    log_daily(self.root, self.id, rel(self.bank, self.root), rel(self.log_path, self.root),
                              self.info["title"] or self.suffix, self.history)
                self.phase = "done"
                self.done.set()
            return self.summary()

    def summary(self):
        return {"session": self.id, "attempts": len(self.history), "cards": self.history,
                "log": rel(self.log_path, self.root), "state": rel(self.state_path, self.root)}

    def public(self):
        with self.lock:
            card = None
            if self.card and self.phase != "done":
                c = self.card["card"]
                entry = self.state["cards"].get(c["id"], {})
                card = {"id": c["id"], "title": c["title"], "tags": c["tags"], "asked": self.card["asked"],
                        "schedule": describe(entry), "repeat": self.card["repeat"]}
            strip = lambda a: a and {k: v for k, v in a.items() if k != "verdict_at"}
            return {"session": self.id, "bank": self.info["title"] or self.suffix, "provider": self.provider,
                    "model": self.model, "position": min(self.pos + 1, len(self.queue)), "total": len(self.queue),
                    "phase": self.phase, "busy": self.busy, "error": self.error, "pending_text": self.pending_text,
                    "card": card, "first": strip(self.first), "retry": strip(self.retry),
                    "needs_retry": self.needs_retry(), "history": self.history,
                    "ended": self.done.is_set(), "words_target": [150, 300]}

    def close(self):
        if self.guard:
            fcntl.flock(self.guard, fcntl.LOCK_UN)
            self.guard.close()
            self.guard = None


# ---------------------------------------------------------------------------
# Local window (same security model as local_conversation: 127.0.0.1, Host/Origin check, token)

def make_server(drill):
    token = secrets.token_urlsafe(32)
    assets = {"/": ("page_interview_drill.html", "text/html"),
              "/drill.js": ("page_interview_drill.js", "application/javascript"),
              "/drill.css": ("page_interview_drill.css", "text/css")}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def respond(self, status, value, mime="application/json"):
            body = value.encode() if isinstance(value, str) else json.dumps(value).encode()
            self.send_response(status)
            self.send_header("Content-Type", mime + "; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self'; frame-ancestors 'none'; base-uri 'none'")
            self.end_headers()
            self.wfile.write(body)

        def allowed(self, auth=True):
            host = f"127.0.0.1:{self.server.server_port}"
            if self.headers.get("Host") != host or self.headers.get("Origin", "http://" + host) != "http://" + host:
                self.respond(403, {"error": "Invalid origin"})
                return False
            if auth and not secrets.compare_digest(self.headers.get("X-Chat-Token", ""), token):
                self.respond(403, {"error": "Invalid session token; reopen the launch URL."})
                return False
            return True

        def do_GET(self):
            path = urlsplit(self.path).path
            if path in assets:
                if self.allowed(auth=False):
                    name, mime = assets[path]
                    self.respond(200, (UI / name).read_text(encoding="utf-8"), mime)
            elif path == "/base.css":
                if self.allowed(auth=False):
                    base = Path(lc.__file__).parent / "local_conversation_ui" / "chat_local_conversation.css"
                    self.respond(200, base.read_text(encoding="utf-8"), "text/css")
            elif self.allowed():
                if path == "/state":
                    self.respond(200, drill.public())
                else:
                    self.respond(404, {"error": "Not found"})

        def do_POST(self):
            if not self.allowed():
                return
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size <= 200_000:
                    raise ValueError("Invalid request size.")
                data = json.loads(self.rfile.read(size))
                if not isinstance(data, dict):
                    raise ValueError("Expected an object.")
                actions = {"/answer": lambda: drill.answer(data.get("text", "")), "/pass": drill.pass_card,
                           "/regrade": drill.regrade, "/next": drill.next, "/skip": drill.skip,
                           "/end": drill.finish}
                if self.path not in actions:
                    self.respond(404, {"error": "Not found"})
                    return
                actions[self.path]()
                self.respond(200, drill.public())
            except (ValueError, UnicodeError) as exc:
                self.respond(400, {"error": str(exc)})
            except OSError:
                self.respond(500, {"error": "Could not save to disk. Keep this window open and retry."})

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    return server, f"http://127.0.0.1:{server.server_port}/#{token}"


def serve(drill, no_open=False):
    server, url = make_server(drill)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    print(json.dumps({"event": "opened", "session": drill.id, "url": url, "queued": len(drill.queue),
                      "log": rel(drill.log_path, drill.root)}), flush=True)
    try:
        if not no_open:
            lc.open_window(url)
        while not drill.done.wait(1):
            pass
        threading.Event().wait(1)
        print(json.dumps({"event": "ended", **drill.summary(), "next": "review"}), flush=True)
    except KeyboardInterrupt:
        with drill.lock:
            if not drill.busy:
                drill.finish()
        print(json.dumps({"event": "interrupted", **drill.summary()}), flush=True)
    finally:
        server.shutdown()
        server.server_close()
        drill.close()


# ---------------------------------------------------------------------------
# Status, export, import

def status(bank, root):
    info = load_bank(bank)
    state_path, log_path, _ = bank_names(bank)
    state = load_state(state_path, bank.name)
    ids = {c["id"] for c in info["cards"]}
    known = {k: v for k, v in state["cards"].items() if k in ids}
    stages = {"new": 0, "learning (<3d)": 0, "young (<21d)": 0, "mature (21d+)": 0}
    for c in info["cards"]:
        entry = known.get(c["id"])
        interval = entry.get("interval", LEGACY_BOX_DAYS.get(entry.get("box"), 0)) if entry else None
        stages["new" if entry is None else "learning (<3d)" if interval < 3 else
               "young (<21d)" if interval < 21 else "mature (21d+)"] += 1
    due = [c["id"] for c in build_queue(info["cards"], state, max_cards=10_000) if c["id"] in known]
    upcoming = {}
    for entry in known.values():
        if entry.get("due", "") > str(today()):
            upcoming[entry["due"]] = upcoming.get(entry["due"], 0) + 1
    weakest = sorted(known.items(), key=lambda kv: (kv[1].get("last_score", 0), -kv[1].get("lapses", 0),
                                                    kv[1].get("ease", EASE_START)))[:5]
    return {"bank": rel(bank, root), "cards": len(info["cards"]), "stages": stages,
            "due_today": due, "new_next": [c["id"] for c in build_queue(info["cards"], state, 10_000)
                                           if c["id"] not in known][:10],
            "new_total": stages["new"], "upcoming": dict(sorted(upcoming.items())[:7]),
            "weakest": [{"id": k, "title": v.get("title", ""), "last_score": v.get("last_score"),
                         "schedule": describe(v)} for k, v in weakest],
            "retired_in_state": sorted(set(state["cards"]) - ids),
            "unreviewed_sessions": [s["id"] for s in state["sessions"] if s.get("attempts") and not s.get("reviewed")],
            "state": rel(state_path, root), "log": rel(log_path, root)}


RESULTS_TAG = "drill-results"


def export_prompt(bank, root, max_cards=10, tag=None, cram=False):
    info = load_bank(bank)
    state = load_state(bank_names(bank)[0], bank.name)
    queue = build_queue(info["cards"], state, max_cards, tag, cram)
    if not queue:
        queue = build_queue(info["cards"], state, max_cards, tag, cram=True)
    cards = []
    for c in queue:
        cards.append({"id": c["id"], "questions": [c["question"]] + c["variants"], "ingredients": c["ingredients"],
                      "traps": c["traps"], "reference_notes": reference_text(bank, c, root, cap=1500)})
    return f"""You are running an interview-answer drill with me. It is a drill, not a chat: no small talk,
no encouragement padding, one card at a time.

## Procedure
For each card below, in order:
1. Ask ONE of the card's question phrasings, picked at random. Only the question - nothing else.
2. Wait for my answer. Do not grade until I have answered. If I say "pass", score 0 and go to step 4.
3. Grade it against that card's ingredients and traps (rules below). Reply with: the score, the
   ingredients I hit and missed, traps that fired, delivery flags, 2-4 sentences of very direct feedback,
   and a tightened model answer built from my own material.
4. If the score is below 3, ask me to retry immediately. Grade the retry the same way, briefly.
   Then put the card back 3-4 cards later in the queue, once, and ask it again with another phrasing.
5. Move on to the next card.

When all cards are done, or when I say "end", output the results block described at the bottom.

## Grading rules
{SCORE_ANCHORS}

{DELIVERY_FLAGS}

Model answers: first person, 120-220 words, built from my answer, the ingredients and the reference
notes; never invent facts or numbers - mark a gap as [fill: ...]. {TEXT_ONLY_NOTE}

## Grader brief (who I am, what the round is)
{info['brief'] or '(none supplied)'}

## Cards
```json
{json.dumps(cards, ensure_ascii=False, indent=1)}
```

## Results block
At the end, output exactly one fenced block tagged `{RESULTS_TAG}` containing JSON, one entry per
attempt in the order they happened (a re-asked card appears again). Copy my answers VERBATIM, in full.

```{RESULTS_TAG}
{{"results": [
  {{"id": "card id", "asked": "the phrasing you used", "answer": "my full answer, verbatim",
   "score": 0, "hit": [], "missed": [], "traps": [], "delivery": [],
   "feedback": "your feedback", "model_answer": "your model answer",
   "retry_answer": "my retry verbatim, or null", "retry_score": null, "retry_feedback": "or null"}}
]}}
```

Start now with the first card's question.
"""


def parse_results(text):
    blocks = re.findall(r"```\s*(?:" + RESULTS_TAG + r"|json)?\s*\n(.*?)```", text, re.S)
    for block in reversed(blocks or [text]):
        try:
            data = json.loads(block)
        except ValueError:
            continue
        results = data.get("results") if isinstance(data, dict) else data
        if isinstance(results, list):
            return results
    raise ValueError(f"No {RESULTS_TAG} JSON block with a 'results' list found.")


def import_results(bank, root, text):
    info = load_bank(bank)
    state_path, log_path, suffix = bank_names(bank)
    state = load_state(state_path, bank.name)
    cards = {c["id"]: c for c in info["cards"]}
    session_id = lc.now().strftime("%Y%m%d-%H%M%S-") + "import"
    results, skipped, seen, summary = parse_results(text), [], set(), []
    body = session_header(session_id, "pasted chat", "external", len(results), source="import-results")
    for r in results:
        card = cards.get(str(r.get("id", "")))
        try:
            score = int(r.get("score"))
            assert 0 <= score <= 3 and isinstance(r.get("answer"), str)
        except (TypeError, ValueError, AssertionError):
            skipped.append(str(r.get("id")))
            continue
        if not card:
            skipped.append(str(r.get("id")))
            continue
        verdict = {"score": score, "hit": r.get("hit") or [], "missed": r.get("missed") or [],
                   "traps": r.get("traps") or [], "delivery": r.get("delivery") or [],
                   "feedback": str(r.get("feedback") or ""), "model_answer": str(r.get("model_answer") or "")}
        entry = state["cards"].setdefault(card["id"], {})
        entry["title"] = card["title"]
        asked = str(r.get("asked") or card["question"])
        options = [card["question"]] + card["variants"]
        variant = options.index(asked) if asked in options else "?"
        if card["id"] in seen:
            kind, change = "repeat in session", f"{describe(entry)} (unchanged)"
        else:
            before = describe(entry)
            schedule(entry, score, easy=clean_pass(verdict))
            kind, change = "first attempt", f"{before} → {describe(entry)}, due {entry['due']}"
            seen.add(card["id"])
        body += attempt_entry(card, asked, variant, r["answer"], verdict, kind, change)
        item = {"id": card["id"], "title": card["title"], "score": score, "retry_score": None}
        if r.get("retry_answer"):
            try:
                rscore = int(r.get("retry_score"))
            except (TypeError, ValueError):
                rscore = None
            rv = {"score": rscore if rscore is not None else "?", "feedback": str(r.get("retry_feedback") or "")}
            body += retry_entry(str(r["retry_answer"]), rv)
            item["retry_score"] = rscore
        summary.append(item)
    if summary:
        append_log(log_path, body, info["title"], suffix)
        state["sessions"].append({"id": session_id, "started": lc.now().isoformat(timespec="seconds"),
                                  "attempts": len(summary), "reviewed": False, "source": "import-results"})
        save_state(state_path, state)
        log_daily(root, session_id, rel(bank, root), rel(log_path, root), info["title"] or suffix, summary)
    return {"session": session_id, "imported": len(summary), "skipped": skipped, "log": rel(log_path, root)}


# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, default=ROOT, help="Repository root (tests use a temporary one)")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("doctor")

    def bank_arg(p):
        p.add_argument("--bank", required=True, type=Path)
        return p

    def queue_args(p):
        p.add_argument("--max", type=int, default=10, dest="max_cards")
        p.add_argument("--tag", help="Only cards carrying this tag")
        p.add_argument("--cram", action="store_true", help="Top up with not-yet-due cards")

    start = bank_arg(sub.add_parser("start"))
    queue_args(start)
    start.add_argument("--provider", default="claude", choices=["claude", "codex", "openrouter"])
    start.add_argument("--model", default="sonnet")
    start.add_argument("--effort", default="medium")
    start.add_argument("--no-open", action="store_true")
    bank_arg(sub.add_parser("status"))
    export = bank_arg(sub.add_parser("export-prompt"))
    queue_args(export)
    export.add_argument("--out", type=Path)
    imp = bank_arg(sub.add_parser("import-results"))
    imp.add_argument("--file", required=True, help="File holding the pasted chat output, or - for stdin")
    mark = bank_arg(sub.add_parser("mark-reviewed"))
    mark.add_argument("--session", required=True)
    args = parser.parse_args()
    root = args.root.resolve()
    try:
        if args.command == "doctor":
            print(json.dumps(lc.doctor(root), indent=2))
            return
        bank = args.bank if args.bank.is_absolute() else (Path.cwd() / args.bank)
        if not bank.is_file():
            bank = root / args.bank
        if not bank.is_file():
            raise ValueError(f"Bank not found: {args.bank}")
        bank = bank.resolve()
        if args.command == "status":
            print(json.dumps(status(bank, root), indent=2, ensure_ascii=False))
        elif args.command == "export-prompt":
            prompt = export_prompt(bank, root, args.max_cards, args.tag, args.cram)
            if args.out:
                args.out.write_text(prompt, encoding="utf-8")
                print(json.dumps({"written": str(args.out), "chars": len(prompt)}))
            else:
                print(prompt)
        elif args.command == "import-results":
            text = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8")
            print(json.dumps(import_results(bank, root, text), indent=2, ensure_ascii=False))
        elif args.command == "mark-reviewed":
            state_path = bank_names(bank)[0]
            state = load_state(state_path, bank.name)
            match = [s for s in state["sessions"] if s["id"] == args.session]
            if not match:
                raise ValueError("No such session in this bank's state.")
            match[0]["reviewed"] = lc.now().isoformat(timespec="seconds")
            save_state(state_path, state)
        elif args.command == "start":
            if args.provider in ("codex", "claude") and not lc.probe(args.provider)["available"]:
                raise ValueError("Subscription login not detected. Run doctor; log in or pick another --provider.")
            if args.provider == "openrouter" and not lc.router_key(root):
                raise ValueError("Set OPENROUTER_API_KEY before using OpenRouter.")
            drill = Drill(root, bank, args.provider, args.model, args.effort, args.max_cards, args.tag, args.cram)
            if not drill.queue:  # any time is drill time: fall back to the soonest-due cards
                drill.queue = build_queue(drill.info["cards"], drill.state, args.max_cards, args.tag, cram=True)
                drill.pos = -1
                drill.advance()
                print(json.dumps({"event": "nothing-due", "note": "drilling the soonest-due cards early"}), flush=True)
            if not drill.queue:
                drill.close()
                raise ValueError("No cards match.")
            serve(drill, args.no_open)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"interview-drill: {exc}\n")


if __name__ == "__main__":
    main()
