#!/usr/bin/env python3
"""Check text meant for public posting (CV, cover letter, Substack article) with Pangram's AI detector.

Every run spends Pangram credits, so it runs only when the user says yes to a check
(.claude/skills/writing-style/SKILL.md §Pangram check). Never call it unasked.

    python3 .claude/tools/pangram_check.py <file> [<file> ...]    # markdown or plain text
    python3 .claude/tools/pangram_check.py - < draft.txt          # stdin
    python3 .claude/tools/pangram_check.py <file> --json          # raw API result
    python3 .claude/tools/pangram_check.py <file> --all-windows   # list human windows too
    python3 .claude/tools/pangram_check.py <file.md> --annotate <out.md>  # title, url from frontmatter
    python3 .claude/tools/pangram_check.py doctor                 # key, models, balance, month's spend (free)

A markdown file is sent as the text a reader sees: frontmatter, HTML comments, image lines,
link targets, heading marks and emphasis marks are dropped first. The report gives the
verdict, the AI / AI-assisted / human fractions, and every window Pangram flags, with its
score, so the rewrite can target those passages. --annotate writes the full markdown text
unchanged with a callout before and after every flagged span (one file input only).

Key: PANGRAM_API_KEY from the environment, else KEY=value lines in .env (cwd, this checkout,
then the primary checkout when running in a worktree). Standard library only.
API: https://docs.pangram.com/api-reference/ai-detection
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from urllib import error, request

ROOT = Path(__file__).resolve().parents[2]
API = "https://text.external-api.pangram.com"
MODEL = "pangram-4"
POLL_SECONDS = 2
TIMEOUT_SECONDS = 180


def _primary_root():
    try:
        common = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--git-common-dir"],
                                capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None
    common = Path(common)
    if not common.is_absolute():
        common = (ROOT / common).resolve()
    return common.parent


def api_key():
    key = os.environ.get("PANGRAM_API_KEY", "").strip()
    if key:
        return key
    files = [Path.cwd() / ".env", ROOT / ".env"]
    primary = _primary_root()
    if primary:
        files.append(primary / ".env")
    for path in files:
        try:
            for line in path.read_text().splitlines():
                m = re.match(r"^\s*(?:export\s+)?PANGRAM_API_KEY\s*=\s*(.*?)\s*$", line)
                if m and m[1]:
                    return m[1].split(" #")[0].strip().strip("\"'")
        except OSError:
            continue
    raise SystemExit("PANGRAM_API_KEY is not set (environment or the repo's .env).")


def _call(method, path, key, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = request.Request(API + path, data=data, method=method,
                          headers={"x-api-key": key, "Content-Type": "application/json"})
    try:
        with request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read().decode())
    except error.HTTPError as exc:
        detail = exc.read().decode(errors="replace")[:500]
        if exc.code == 402:
            raise SystemExit("Pangram: insufficient credits. Top up at https://www.pangram.com, then rerun.")
        raise SystemExit(f"Pangram {method} {path} failed: HTTP {exc.code} {detail}")


def strip_frontmatter(text):
    text = re.sub(r"\A---\n.*?\n---\n", "", text, flags=re.S)
    return re.sub(r"<!--.*?-->", "", text, flags=re.S).strip()


def reader_text(para):
    """One markdown paragraph as a reader sees it; empty for image lines and rules."""
    p = para.strip()
    if re.fullmatch(r"!\[[^\]]*\]\([^)]*\)|!\[\[[^\]]*\]\]|-{3,}|\*{3,}", p):
        return ""
    p = re.sub(r"^#{1,6}\s+", "", p)
    p = re.sub(r"(?m)^\s*>\s?", "", p)
    p = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", p)
    p = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", p)
    p = p.replace("<br>", "\n").replace("**", "").replace("__", "")
    p = re.sub(r"(?<![\w*])[*_](?!\s)(.+?)(?<!\s)[*_](?![\w*])", r"\1", p)
    return p.strip()


def paragraphs(text):
    return [p for p in re.split(r"\n\s*\n", text) if p.strip()]


def clean(text, is_markdown):
    if not is_markdown:
        return text.strip()
    return "\n\n".join(r for r in (reader_text(p) for p in paragraphs(strip_frontmatter(text))) if r)


def detect(text, key, model):
    task = _call("POST", "/task", key, {"text": text, "model": model})
    deadline = time.time() + TIMEOUT_SECONDS
    while time.time() < deadline:
        result = _call("GET", f"/task/{task['task_id']}", key)
        if result.get("stage") in ("STAGE_SUCCESS", "STAGE_FAILED"):
            return result
        time.sleep(POLL_SECONDS)
    raise SystemExit(f"Pangram task {task['task_id']} did not finish in {TIMEOUT_SECONDS}s.")


def report(name, text, result, all_windows):
    if result.get("stage") == "STAGE_FAILED":
        return f"== {name}\nFAILED: {result.get('headline')}"
    pct = lambda v: f"{round(100 * (v or 0))}%"
    words = len(text.split())
    lines = [
        f"== {name} ({words} words, Pangram {result.get('version')})",
        f"Verdict: {result.get('prediction_short')} — {result.get('prediction')}",
        f"AI {pct(result.get('fraction_ai'))} · AI-assisted {pct(result.get('fraction_ai_assisted'))}"
        f" · human {pct(result.get('fraction_human'))}",
    ]
    windows = result.get("windows") or []
    shown = [w for w in windows if all_windows or w.get("label") != "Human Written"]
    if shown:
        lines.append(f"Windows ({len(shown)} of {len(windows)} shown):")
    for i, w in enumerate(shown, 1):
        flags = f"score {w.get('ai_assistance_score', 0):.2f}, {w.get('confidence')} confidence"
        if w.get("is_humanized"):
            flags += f", humanizer {w.get('humanizer_score', 0):.2f}"
        snippet = " ".join((w.get("text") or "").split())
        if len(snippet) > 240:
            snippet = snippet[:120] + " … " + snippet[-100:]
        lines.append(f"  {i}. [{w.get('label')}] ({flags})\n     \"{snippet}\"")
    if not shown and windows:
        lines.append("No window flagged.")
    return "\n".join(lines)


FLAGGED = ("AI-Generated", "AI-Assisted")


def span_summary(items):
    """items: (label, score, confidence, humanizer or None) per window -> one readable line."""
    labels = sorted({i[0] for i in items})
    scores = [i[1] for i in items]
    conf = {c: sum(1 for i in items if i[2] == c) for c in ("High", "Medium", "Low")}
    rng = f"{min(scores):.2f}" if len(scores) == 1 else f"{min(scores):.2f}–{max(scores):.2f}, mean {sum(scores) / len(scores):.2f}"
    line = (f"{' + '.join(labels)}, {len(items)} window{'s' if len(items) > 1 else ''}, score {rng}; "
            f"confidence {' / '.join(f'{n} {c}' for c, n in conf.items() if n)}")
    hum = [i[3] for i in items if i[3] is not None]
    if hum:
        line += f"; humanizer flagged in {len(hum)} (max {max(hum):.2f})"
    return line


def _squash(s):
    return re.sub(r"\W+", "", s.lower())


def annotate(markdown, result, title="", source=""):
    """The full markdown, unchanged, with a callout before and after every flagged span."""
    paras = paragraphs(strip_frontmatter(markdown))
    plain = [_squash(reader_text(p)) for p in paras]
    starts, pos = [], 0
    for sq in plain:
        starts.append(pos)
        pos += len(sq)
    joined = "".join(plain)

    def para_at(offset):
        hit = 0
        for i, s in enumerate(starts):
            if plain[i] and s <= offset:
                hit = i
        return hit

    # Place each window in the paragraph sequence by searching its squashed text in order.
    placed, cursor = [], 0
    for w in result.get("windows") or []:
        sq = _squash(w.get("text") or "")
        at = joined.find(sq, cursor) if sq else -1
        if at < 0 and sq:
            at = joined.find(sq[:60], cursor)
        if at < 0:
            at = cursor
        end = at + max(len(sq), 1) - 1
        cursor = at + len(sq)
        placed.append((w, para_at(at), para_at(end)))

    # Merge consecutive flagged windows into spans.
    spans = []
    for k, (w, a, b) in enumerate(placed):
        if w.get("label") not in FLAGGED:
            continue
        if spans and spans[-1]["last"] == k - 1:
            spans[-1]["windows"].append(w)
            spans[-1]["end"], spans[-1]["last"] = b, k
        else:
            spans.append({"windows": [w], "start": a, "end": b, "last": k})

    def words(s, n, tail=False):
        ws = " ".join((s or "").split()).split(" ")
        return ("…" + " ".join(ws[-n:])) if tail else (" ".join(ws[:n]) + "…")

    before, after = {}, {}
    for n, sp in enumerate(spans, 1):
        ws = sp["windows"]
        detail = span_summary([(w.get("label"), w.get("ai_assistance_score", 0), w.get("confidence"),
                                 w.get("humanizer_score", 0) if w.get("is_humanized") else None) for w in ws])
        before.setdefault(sp["start"], []).append(
            f"> **▶ Pangram flag {n}/{len(spans)}:** {detail}. Starts at \"{words(ws[0].get('text'), 8)}\"")
        after.setdefault(sp["end"], []).append(
            f"> **◀ End of flag {n}:** ends at \"{words(ws[-1].get('text'), 8, tail=True)}\"")

    pct = lambda v: f"{round(100 * (v or 0))}%"
    head = ["---", f"purpose: Pangram AI-detection result for {source or 'this text'}: the full text unchanged, with a "
            "callout before and after every span Pangram flags. Written by pangram_check.py --annotate on the user's go; "
            "read when revising the text or judging how it reads to detectors.", "---", "",
            f"# Pangram analysis: {title}" if title else "# Pangram analysis", ""]
    if source:
        head += [f"Source: {source}", ""]
    head += [f"Checked {time.strftime('%Y-%m-%d')} with Pangram {result.get('version')}. "
             f"Verdict: **{result.get('prediction_short')}** ({result.get('headline')}). "
             f"AI {pct(result.get('fraction_ai'))}, AI-assisted {pct(result.get('fraction_ai_assisted'))}, "
             f"human {pct(result.get('fraction_human'))}. "
             f"{len(spans)} flagged span(s) across {sum(len(s['windows']) for s in spans)} of "
             f"{len(result.get('windows') or [])} windows. A score is the window's AI-assistance score "
             f"(0 human, 1 fully AI).", "", "---", ""]
    body = []
    for i, p in enumerate(paras):
        body += [c + "\n" for c in before.get(i, [])]
        body.append(p + "\n")
        body += [c + "\n" for c in after.get(i, [])]
    return "\n".join(head) + "\n" + "\n".join(body)


def doctor():
    key = api_key()
    print(f"PANGRAM_API_KEY found ({len(key)} chars).")
    print("Models for this key:", ", ".join(_call("GET", "/models", key).get("models", [])))
    bal, use = _call("GET", "/balance", key), _call("GET", "/usage", key)
    print(f"Balance: ${float(bal.get('available_balance_usd', 0)):.2f}. "
          f"This month ({use.get('month')}): {use.get('total_requests')} checks, ${float(use.get('total_cost_usd', 0)):.2f}.")


def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]
    if argv[:1] == ["doctor"]:
        return doctor()
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("files", nargs="+", help="text or markdown files, or - for stdin")
    parser.add_argument("--json", action="store_true", help="print the raw API result")
    parser.add_argument("--all-windows", action="store_true", help="also list human-written windows")
    parser.add_argument("--model", default=MODEL, help=f"model selector (default {MODEL})")
    parser.add_argument("--annotate", metavar="OUT", help="write the annotated full text to OUT")
    parser.add_argument("--title", default="", help="title for the annotated file")
    parser.add_argument("--source", default="", help="source line for the annotated file (URL, path)")
    args = parser.parse_args(argv)
    if args.annotate and (len(args.files) != 1 or args.files[0] == "-"):
        parser.error("--annotate takes exactly one markdown file")
    key = api_key()
    out = []
    for name in args.files:
        if name == "-":
            raw, is_md = sys.stdin.read(), False
        else:
            path = Path(name)
            raw, is_md = path.read_text(), path.suffix.lower() in (".md", ".markdown")
        text = clean(raw, is_md)
        if not text:
            out.append(f"== {name}\nEmpty after cleaning; nothing sent.")
            continue
        result = detect(text, key, args.model)
        if args.annotate:
            meta = dict(re.findall(r"(?m)^(title|url):\s*\"?(.*?)\"?\s*$", raw.split("\n---\n")[0])) \
                if raw.startswith("---\n") else {}
            Path(args.annotate).write_text(annotate(raw, result, args.title or meta.get("title", ""),
                                                    args.source or meta.get("url") or name))
        out.append(json.dumps(result, indent=2) if args.json else report(name, text, result, args.all_windows))
    print("\n\n".join(out))


if __name__ == "__main__":
    main()
