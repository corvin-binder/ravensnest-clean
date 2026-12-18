#!/usr/bin/env python3
"""Find things in the library, and measure how findable they are.

  library_find.py topic <subject> [--all]               everything on one subject: home file, files about it,
                                                        sections, dated log entries, sources, earlier writing
  library_find.py find <terms...> [--scope S] [-n N]    ranked files with the matching headings and lines
  library_find.py find --tag <tag> [terms...]           entry files carrying a tag (vocabulary in _tags.md);
                                                        with --scope logs or all, also the log entries tagged with it
  library_find.py outline <file-or-folder>              headings with line numbers, for reading one section
  library_find.py tags [--scope S] [--check [--since D]]  tag counts; --check lists invalid tags, untagged entry
                                                        files, and log-entry tags outside the vocabulary since D
  library_find.py audit                                 retrieval health: indexes, frontmatter, names, size, dead pointers

A subject for `topic` is a topic from the table in _tags.md or one of its aliases, a domain or
name tag, or any phrase. Scopes: library (default: content/ and now.md, without the neighbours,
archives and research dumps), research (the dumps: background, participants, deep research),
logs (daily_logs/ and _log/), sources (content/zources/), harness (CLAUDE.md, _prompts/, skills),
all. Nothing is cached or written; every run reads the files as they are.
"""
from __future__ import annotations

import argparse
import collections
import datetime
import difflib
import glob
import math
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

# Never searched: other systems, mirrors, checkouts and tool state.
SKIP_DIRS = {".git", ".obsidian", "node_modules", "__pycache__", "worktrees", "hooks-logs",
             "ravensnest-clean", "ravensnest-experimental", "company-lib", "repos", "repositories"}
# Inside content/ but out of the default scope: a neighbouring system, dated design
# history, whole books, finished tasks, parked job search. `--scope all` includes them.
LIBRARY_EXCLUDE = ("writing-lib/", "content/system_design/", "content/books/full_works/",
                   "content/tasks/archive/", "content/zources/", "content/career/zz_")
# Material gathered rather than written: research and background dumps, participant
# profiles, raw transcripts, conflict copies. Its own scope, `--scope research`.
DERIVED = ("/background/", "/participants/", "/raw_data/", "/iterations/", "/intel/", "/research/",
           "/research_claude/", "/research_gpt/", "deep_research", " (1).md")


def derived(p: str) -> bool:
    return any(d in p for d in DERIVED)


SCOPES = {
    "library": lambda p: ((p.startswith("content/") and not p.startswith(LIBRARY_EXCLUDE) and not derived(p))
                          or p == "now.md"),
    "research": lambda p: p.startswith("content/") and not p.startswith("writing-lib/") and derived(p),
    "logs": lambda p: p.startswith(("daily_logs/", "_log/")),
    "sources": lambda p: p.startswith("content/zources/"),
    "harness": lambda p: p.startswith(("_prompts/", ".claude/skills/", ".claude/napkin")) or p.endswith("CLAUDE.md"),
    "all": lambda p: True,
}
EXEMPT_NAMES = {"CLAUDE.md", "SKILL.md", "_index.md", "README.md"}
BARE_NAMES = {"questions", "plan", "overview", "notes", "summary", "progress", "draft", "research",
              "context", "transcript", "feedback", "ideas", "log", "analysis"}
BIG = 40_000  # bytes; past this a file is read by section, not whole
DAY_FILE = re.compile(r"daily_logs/(\d{4}-\d{2}-\d{2})\.md$")


def md_files(scope: str, root: str | None = None) -> list[str]:
    root = root or ROOT
    keep = SCOPES[scope]
    out = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            if name.endswith(".md"):
                rel = os.path.relpath(os.path.join(dirpath, name), root)
                if keep(rel):
                    out.append(rel)
    return sorted(out)


def read(rel: str, root: str | None = None) -> str:
    try:
        with open(os.path.join(root or ROOT, rel), encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError:
        return ""


def frontmatter(text: str) -> dict[str, str]:
    m = re.match(r"---\n(.*?)\n---", text, re.S)
    if not m:
        return {}
    fm, key = {}, None
    for line in m.group(1).split("\n"):
        km = re.match(r"([A-Za-z_]+):\s*(.*)", line)
        if km:
            key = km.group(1)
            fm[key] = km.group(2)
        elif key and line.startswith((" ", "-")):
            fm[key] += " " + line.strip()
    return fm


def tags_of(fm: dict[str, str]) -> list[str]:
    raw = fm.get("tags", "")
    return [t.strip().strip("\"'") for t in re.split(r"[,\s]+-?\s*|,", raw.strip("[] ").replace("- ", ",")) if t.strip().strip("\"'[]")]


def slug(s: str) -> str:
    """The form tags are compared in: `decision-theory`, `decision_theory` and `Decision theory` are one tag."""
    return re.sub(r"[\s_-]+", "_", s.strip().strip("`").lower())


def vocabulary(root: str | None = None) -> tuple[set[str], set[str], dict[str, dict]]:
    """(domains, names, topics) from _tags.md, names widened by the ones the library already uses.

    topics: {name: {"aliases": [...], "home": path or "", "section": text after § or ""}}."""
    root = root or ROOT
    text = read("_tags.md", root)

    def block(heading: str) -> str:
        m = re.search(rf"^## {heading}\n(.*?)(?=^## |\Z)", text, re.S | re.M)
        return m.group(1) if m else ""

    def table(heading: str) -> set[str]:
        return set(re.findall(r"^\| `([^`]+)` \|", block(heading), re.M))

    domains, names = table("Domains"), table("Names")
    topics = {}
    for name, also, home in re.findall(r"^\| `([^`]+)` \|([^|\n]*)\|([^|\n]*)\|", block("Topics"), re.M):
        hm = re.match(r"\s*`([^`]+)`\s*(?:§\s*(.+?))?\s*$", home)
        topics[name] = {"aliases": [a.strip().lower() for a in also.split(",") if a.strip()],
                        "home": hm.group(1) if hm else "", "section": (hm.group(2) or "") if hm else ""}

    def dirs(pattern: str) -> set[str]:
        return {os.path.basename(p) for p in glob.glob(os.path.join(root, "content", pattern))
                if os.path.isdir(p) and not os.path.basename(p).startswith("_")}
    for path in glob.glob(os.path.join(root, "content/people/*/*.md")):
        stem = os.path.basename(path)[:-3]
        if not stem.startswith("_"):
            names |= {stem, stem.split("_")[0]}
    names |= dirs("people/*/*")
    # A project folder holds its overview_<slug>.md; a first-level folder without one is a group
    # (an archive such as zz_finished, or any grouping the user keeps), and its subfolders are projects.
    for path in glob.glob(os.path.join(root, "content/projects/*")):
        if not os.path.isdir(path) or os.path.basename(path).startswith("_"):
            continue
        if glob.glob(os.path.join(path, "overview_*.md")):
            names.add(os.path.basename(path))
        else:
            names |= dirs(f"projects/{os.path.basename(path)}/*")
    names |= dirs("career/live_applications/*") | dirs("career/applications/*")
    names |= dirs("career/zz_*/interview_loops/*") | dirs("career/zz_*/applications/*")
    names |= dirs("personal_admin/*") | dirs("personal_admin/*/*")
    return domains, names - domains, topics


def topic_lookup(topics: dict[str, dict]) -> dict[str, str]:
    """Slug of every topic name and alias -> topic name."""
    out = {}
    for name, row in topics.items():
        out[slug(name)] = name
        for a in row["aliases"]:
            out.setdefault(slug(a), name)
    return out


def valid_tags(root: str | None = None) -> set[str]:
    domains, names, topics = vocabulary(root)
    return {slug(t) for t in domains | names} | set(topic_lookup(topics))


def phrase_regex(phrase: str) -> str:
    """A phrase as a pattern: separators interchangeable, a long last word open to its endings."""
    words = [w for w in re.split(r"[\s_-]+", phrase.strip().lower()) if w]
    last, tail = words[-1], r"\b"
    if len(last) >= 5 and last.isalpha():
        for suffix in ("ations", "ation", "ions", "ion", "ings", "ing", "ies", "es", "s", "y", "e"):
            if last.endswith(suffix) and len(last) - len(suffix) >= 4:
                last = last[: -len(suffix)]
                break
        tail = r"\w*"
    elif not last[-1].isalnum():
        tail = ""
    words[-1] = last
    body = r"[\s_-]+".join(re.escape(w) for w in words)
    return (r"\b" if words[0][0].isalnum() else "") + body + tail


def phrases_pattern(phrases: list[str]) -> re.Pattern:
    return re.compile("|".join(phrase_regex(p) for p in phrases if p.strip()), re.I)


def log_entries(rel: str, root: str | None = None, text: str | None = None) -> list[tuple]:
    """Entries of one day file: (date, time, heading, tags, body, line). Empty for anything else."""
    m = DAY_FILE.search(rel)
    if not m:
        return []
    lines = (read(rel, root) if text is None else text).split("\n")
    heads = [i for i, line in enumerate(lines) if line.startswith("## ")]
    out = []
    for k, i in enumerate(heads):
        body = "\n".join(lines[i + 1: heads[k + 1] if k + 1 < len(heads) else len(lines)])
        head = lines[i][3:].strip()
        tm = re.search(r"(?m)^Tags:\s*(.+)$", body)
        tags = [t.strip() for t in tm.group(1).split(",") if t.strip()] if tm else []
        hm = re.match(r"(\d{1,2}:\d{2})", head)
        title = re.sub(r"^\d{1,2}:\d{2}(?:\s*[+-]\d{4})?\s+-\s+\S+\s+-\s+", "", head)
        out.append((m.group(1), hm.group(1) if hm else "", title, tags, body, i + 1))
    return out


REQUIRED = [  # where _tags.md asks for tags: the entry file of a subject
    r"content/(identity|positions|conditions|history|tracking)/[^/]+\.md",
    r"content/books/[^/]+\.md",
    r"content/synthesis/[^/]+\.md", r"content/synthesis/threads/[^/]+\.md",
    r"content/wisdom/[^/]+\.md", r"content/wisdom/(observations|reminders|article_ideas|long_term_vision)/[^/]+\.md",
    r"content/people/[^/]+/[^/]+\.md", r"content/people/[^/]+/[^/]+/_index\.md",
    r"content/projects/.*/overview_[^/]+\.md",  # finished and planned (`zz_`) projects included
    r"content/career/(career_profile|current_situation|interview_prep)/[^/]+\.md",
    r"content/personal_admin/.+\.md",
    r"content/tasks/(calendar_rhythm|recurring_tasks|checklist_[^/]+)\.md",
    r"content/zources/.+\.md",
]


def needs_tags(rel: str) -> bool:
    base = os.path.basename(rel)
    if base.startswith("_template") or base in ("CLAUDE.md", "cv_master.md"):  # cv_master mirrors a Google Doc
        return False
    if base.startswith("queue_"):
        return False  # working queues: a purpose line, no subject of their own
    if base in ("_index.md", "_evolution.md", "_data_view.md", "_reflections.md") and not re.fullmatch(r"content/people/[^/]+/[^/]+/_index\.md", rel):
        return False
    return any(re.fullmatch(pat, rel) for pat in REQUIRED)


def module(rel: str) -> str:
    parts = rel.split("/")
    if parts[0] == "content":
        return "/".join(parts[:2]) if len(parts) > 2 else "content (root)"
    return parts[0] if len(parts) > 1 else "(root)"


def lead_rank(rel: str, homes: set[str]) -> int:
    """Home files first, then overviews and positions, then the rest."""
    base = os.path.basename(rel)
    return 0 if rel in homes else 1 if base.startswith(("overview_", "position_")) else 2


def tag_set(tag: str, lookup: dict[str, str], topics: dict[str, dict]) -> set[str]:
    """A topic name stands for itself and its aliases; any other tag for itself."""
    key = slug(tag)
    if key in lookup and slug(lookup[key]) == key:
        return {slug(lookup[key])} | {slug(a) for a in topics[lookup[key]]["aliases"]}
    return {key}


def cmd_find(args) -> None:
    terms = [t.lower() for t in args.terms]
    if not terms and not args.tag:
        sys.exit("Give search terms, --tag, or both.")
    _, _, topics = vocabulary()
    lookup = topic_lookup(topics)
    wanted = [tag_set(t, lookup, topics) for t in args.tag]
    homes = {topics[lookup[slug(t)]]["home"] for t in args.tag if slug(t) in lookup}  # the named topics' own homes
    results, entries = [], []
    for rel in md_files(args.scope):
        text = read(rel)
        if wanted and DAY_FILE.search(rel):  # daily logs carry tags per entry, on the `Tags:` line
            for date, time, head, tags, body, line in log_entries(rel, text=text):
                have = {slug(t) for t in tags}
                if all(w & have for w in wanted) and all(t in (head + body).lower() for t in terms):
                    entries.append((date, time, rel, line, head))
            continue
        low = text.lower()
        if not all(t in low or t in rel.lower() for t in terms):
            continue
        fm = frontmatter(text)
        if wanted and not all(w & {slug(t) for t in tags_of(fm)} for w in wanted):
            continue
        meta = (fm.get("title", "") + " " + fm.get("tags", "")).lower()
        score, body, hits = 0.0, 0.0, []
        for t in terms:
            score += 6 * (t in rel.lower()) + 4 * (t in meta)
        for no, line in enumerate(text.split("\n"), 1):
            ll = line.lower()
            found = sum(t in ll for t in terms)
            if not found:
                continue
            heading = line.startswith("#")
            if heading:
                score += 3 * found
            else:
                body += found / (1 + len(hits) / 4)
            hits.append((2 * found + heading, no, line.strip()))
        score += body / math.log2(2 + len(text) / 1000)  # a long dump with many mentions does not outrank the file about it
        hits.sort(key=lambda h: (-h[0], h[1]))
        updated = fm.get("last_updated") or fm.get("date") or ""
        results.append((score, rel, len(text), updated, hits, fm.get("purpose", "")))
    if terms:
        results.sort(key=lambda r: -r[0])
    else:  # a tag listing: home, overview and position files first, then the most recently updated
        results.sort(key=lambda r: r[3], reverse=True)
        results.sort(key=lambda r: lead_rank(r[1], homes))
    if not results and not entries:
        print(f"Nothing in scope '{args.scope}' matches {' '.join(terms + ['#' + t for t in args.tag])}. Try fewer terms or --scope all.")
        return
    for score, rel, size, updated, hits, purpose in results[: args.n]:
        print(f"{rel}  ({size // 1024 or 1} KB{', ' + updated if updated else ''}{f', {len(hits)} lines' if terms else ''})")
        if purpose:
            print(f"    — {purpose.strip(chr(34))[:200]}")
        for _, no, line in sorted(hits[:4], key=lambda h: h[1]):
            print(f"    {no}: {line[:150]}")
    if len(results) > args.n:
        print(f"... {len(results) - args.n} more files; raise -n or add a term.")
    if entries:
        entries.sort(reverse=True)
        print(f"\nLog entries ({len(entries)} on {len({e[0] for e in entries})} days, newest first)")
        for date, time, rel, line, head in entries[: args.n]:
            print(f"  {rel}:{line}  {time or '     '}  {head[:110]}")
        if len(entries) > args.n:
            print(f"  ... {len(entries) - args.n} more entries; raise -n or add a term.")


def resolve(words: list[str], root: str | None = None) -> dict:
    """A subject as a topic row, else a domain or name tag, else a plain phrase."""
    domains, names, topics = vocabulary(root)
    raw = " ".join(words).strip()
    lookup = topic_lookup(topics)
    if slug(raw) in lookup:
        name = lookup[slug(raw)]
        row = topics[name]
        phrases = [name] + row["aliases"]
        return {"name": name, "kind": "topic", "aliases": row["aliases"], "tags": {slug(p) for p in phrases},
                "pattern": phrases_pattern(phrases), "home": row["home"], "section": row["section"]}
    kind = ("domain" if slug(raw) in {slug(d) for d in domains}
            else "name" if slug(raw) in {slug(n) for n in names} else "phrase")
    return {"name": raw, "kind": kind, "aliases": [], "tags": {slug(raw)}, "pattern": phrases_pattern([raw]),
            "home": "", "section": ""}


def topic_map(words: list[str], root: str | None = None) -> dict:
    """Everything on one subject, in tiers. Nothing printed; `cmd_topic` prints it."""
    root = root or ROOT
    t = resolve(words, root)
    pat, tags = t["pattern"], t["tags"]
    out = {"topic": t, "home": None, "about": [], "sections": [], "mentions": [], "said": [], "sources": [],
           "glossary": [], "earlier_tagged": 0}
    files = md_files("all", root)
    home = t["home"].rstrip("/")
    if not home and t["kind"] == "name":  # a person or project: its own file is the home
        key = t["name"].lower()
        home = next((f for f in files if os.path.basename(f) in (f"overview_{key}.md", f"overview_{slug(key)}.md")
                     or re.fullmatch(rf"content/people/[^/]+/({re.escape(key)}\.md|{re.escape(key)}/_index\.md)", f)), "")
    if home:
        index = home + "/_index.md" if os.path.isdir(os.path.join(root, home)) else home
        text = read(index, root)
        fm = frontmatter(text)
        line = next((no for no, l in enumerate(text.split("\n"), 1) if t["section"] and l.startswith("#") and t["section"].lower() in l.lower()), 0)
        out["home"] = {"rel": t["home"] or home, "size": len(text), "updated": fm.get("last_updated", ""),
                       "purpose": fm.get("purpose", ""), "section": t["section"], "line": line}
    for rel in files:
        if rel.startswith("writing-lib/"):  # their earlier writing, read-only
            if rel.startswith("writing-lib/author_glossary/") and not rel.endswith("_index.md") \
                    and pat.search(os.path.basename(rel)[:-3].replace("-", " ")):
                out["glossary"].append(rel)
            elif "/history/" not in rel and tags & {slug(x) for x in tags_of(frontmatter(read(rel, root)))}:
                out["earlier_tagged"] += 1
            continue
        if DAY_FILE.search(rel):
            for date, time, head, etags, body, line in log_entries(rel, root):
                if tags & {slug(x) for x in etags} or pat.search(head) or len(pat.findall(body)) >= 2:
                    out["said"].append({"date": date, "time": time, "heading": head, "rel": rel, "line": line})
            continue
        source = SCOPES["sources"](rel)
        if not (SCOPES["library"](rel) or source) or rel == home:
            continue
        text = read(rel, root)
        n = len(pat.findall(text))
        fm = frontmatter(text)
        tagged = bool(tags & {slug(x) for x in tags_of(fm)})
        named = bool(pat.search(os.path.basename(rel)[:-3].replace("_", " ").replace("-", " ")) or pat.search(fm.get("title", "")))
        if not (n or tagged or named):
            continue
        heads = [(no, l.lstrip("# ").strip()) for no, l in enumerate(text.split("\n"), 1) if l.startswith("#") and pat.search(l)]
        dense = n >= 5 and n / max(1, len(text) / 1000) >= 0.5
        tier = "about" if tagged or named else "sections" if heads or dense else "mentions" if n >= 2 else None
        if not tier:
            continue
        item = {"rel": rel, "size": len(text), "updated": fm.get("last_updated") or fm.get("date") or "",
                "purpose": fm.get("purpose", ""), "heads": heads, "hits": n, "tier": tier}
        out["sources" if source and tier != "mentions" else tier].append(item)
    homes = {home}
    out["about"].sort(key=lambda i: i["updated"], reverse=True)
    out["about"].sort(key=lambda i: lead_rank(i["rel"], homes))
    out["sections"].sort(key=lambda i: (-len(i["heads"]), -i["hits"]))
    out["mentions"].sort(key=lambda i: -i["hits"])
    out["said"].sort(key=lambda e: (e["date"], e["time"], e["line"]), reverse=True)
    out["sources"].sort(key=lambda i: os.path.basename(i["rel"]), reverse=True)
    return out


def cmd_topic(args) -> None:
    m = topic_map(args.subject)
    t = m["topic"]
    cap = (lambda n: None) if args.all else (lambda n: n)

    def more(items: list, n: int | None, what: str) -> None:
        if n is not None and len(items) > n:
            print(f"  ... {len(items) - n} more {what}; --all lists them")

    def size(i: dict) -> str:
        return f"{i['size'] // 1024 or 1} KB{', ' + i['updated'] if i['updated'] else ''}"

    also = f" (also: {', '.join(t['aliases'])})" if t["aliases"] else ""
    label = {"topic": "Topic", "domain": "Domain", "name": "Name", "phrase": "Phrase"}[t["kind"]]
    print(f"{label}: {t['name']}{also}"[:200])
    if m["home"]:
        h = m["home"]
        where = f" §{h['section']}" + (f" (line {h['line']})" if h["line"] else "") if h["section"] else ""
        print(f"Home: {h['rel']}{where}  ({size(h)})")
        if h["purpose"]:
            print(f"    — {h['purpose'].strip(chr(34))[:160]}")
    elif t["kind"] == "topic":
        print("Home: not named yet (_tags.md §Topics)")
    if m["about"]:
        print(f"About it ({len(m['about'])})")
        for i in m["about"][: cap(12)]:
            purpose = i["purpose"].strip(chr(34))
            print(f"  {i['rel']}  ({size(i)}){' — ' + purpose[:90] if purpose else ''}")
        more(m["about"], cap(12), "files")
    if m["sections"]:
        print(f"Sections ({len(m['sections'])})")
        for i in m["sections"][: cap(12)]:
            heads = "; ".join(f"{no}: {h[:50]}" for no, h in i["heads"][:3])
            print(f"  {i['rel']}  ({size(i)})  {heads or str(i['hits']) + ' mentions'}")
        more(m["sections"], cap(12), "files")
    if m["mentions"]:
        if args.all:
            print(f"Mentions ({len(m['mentions'])} files name it twice or more)")
            for i in m["mentions"]:
                print(f"  {i['rel']}  ({i['hits']})")
        else:
            print(f"Mentions: {len(m['mentions'])} more files name it twice or more; --all lists them")
    if m["said"]:
        print(f"Said on ({len(m['said'])} log entries on {len({e['date'] for e in m['said']})} days, newest first)")
        for e in m["said"][: cap(15)]:
            print(f"  {e['rel']}:{e['line']}  {e['time'] or '     '}  {e['heading'][:90]}")
        more(m["said"], cap(15), "entries")
    if m["sources"]:
        print(f"Sources ({len(m['sources'])})")
        for i in m["sources"][: cap(6)]:
            print(f"  {i['rel']}  ({size(i)})")
        more(m["sources"], cap(6), "sources")
    if m["glossary"] or m["earlier_tagged"]:
        parts = m["glossary"] + ([f"{m['earlier_tagged']} writing-lib pieces tagged with it"] if m["earlier_tagged"] else [])
        print(f"Earlier writing (read-only): {'; '.join(parts)}")
    if not any(m[k] for k in ("home", "about", "sections", "mentions", "said", "sources", "glossary")):
        print("Nothing found. A topic not in _tags.md §Topics is searched as a phrase; try a shorter one or `find`.")


def cmd_outline(args) -> None:
    target = os.path.relpath(os.path.abspath(args.path), ROOT) if os.path.exists(args.path) else args.path.rstrip("/")
    full = os.path.join(ROOT, target)
    if os.path.isdir(full):
        files = [f for f in md_files("all") if f.startswith(target + "/")]
    elif os.path.isfile(full):
        files = [target]
    else:
        sys.exit(f"Not found: {args.path}")
    for rel in files:
        text = read(rel)
        fm = frontmatter(text)
        print(f"{rel}  ({len(text) // 1024 or 1} KB{', ' + fm['last_updated'] if fm.get('last_updated') else ''})")
        if os.path.isdir(full) and len(files) > 12 and len(text) < BIG:
            continue  # a big folder: list files, expand only the ones too large to read whole
        fence = False
        for no, line in enumerate(text.split("\n"), 1):
            if line.startswith("```"):
                fence = not fence
            m = re.match(r"(#{1,3}) (.+)", line)
            if m and not fence:
                print(f"    {no}: {'  ' * (len(m.group(1)) - 1)}{m.group(2)[:120]}")


def nearest_topic(tag: str, lookup: dict[str, str]) -> str:
    """The topic a stray tag most likely means: one whose name or alias it contains, else the closest spelling."""
    key = slug(tag)
    for alias in sorted(lookup, key=len, reverse=True):
        if len(alias) >= 4 and (alias in key or key in alias):
            return lookup[alias]
    close = difflib.get_close_matches(key, list(lookup), n=1, cutoff=0.8)
    return lookup[close[0]] if close else ""


def log_tags_outside(root: str | None = None, since: str = "") -> list[tuple[str, int, str]]:
    """Tags on daily-log entries dated `since` or later that are outside the vocabulary: (tag, uses, nearest topic)."""
    valid = valid_tags(root)
    lookup = topic_lookup(vocabulary(root)[2])
    counts = collections.Counter()
    for rel in md_files("logs", root):
        m = DAY_FILE.search(rel)
        if not m or m.group(1) < since:
            continue
        for entry in log_entries(rel, root):
            counts.update(t for t in entry[3] if slug(t) not in valid)
    return [(tag, n, nearest_topic(tag, lookup)) for tag, n in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))]


def cmd_check(args) -> None:
    valid = valid_tags()
    bad, missing, no_purpose = [], [], []
    domains = {slug(d) for d in vocabulary()[0]}
    for rel in md_files("all"):
        if rel.startswith("writing-lib/"):
            continue
        fm = frontmatter(read(rel))
        tags = tags_of(fm)
        if needs_tags(rel) and not fm.get("purpose") and not rel.startswith(("content/people/", "content/zources/")):
            no_purpose.append(f"  {rel}")
        unknown = [t for t in tags if slug(t) not in valid]
        if unknown and (needs_tags(rel) or rel.startswith("content/")):
            bad.append(f"  {rel}: {', '.join(unknown)}")
        if needs_tags(rel) and not any(slug(t) in domains for t in tags):
            missing.append(f"  {rel}")
    print(f"Tags outside the vocabulary ({len(bad)} files)")
    print("\n".join(bad))
    print(f"\nEntry files with no domain tag ({len(missing)})")
    print("\n".join(missing))
    print(f"\nEntry files with no purpose line ({len(no_purpose)})")
    print("\n".join(no_purpose))
    since = args.since or (datetime.date.today() - datetime.timedelta(days=14)).isoformat()
    stray = log_tags_outside(since=since)
    print(f"\nLog-entry tags outside the vocabulary since {since} ({len(stray)} tags, {sum(n for _, n, _ in stray)} uses; → nearest topic)")
    for tag, n, near in stray:
        print(f"  {n:4}  {tag}{'  → ' + near if near else ''}")


def cmd_tags(args) -> None:
    if args.check:
        return cmd_check(args)
    per = collections.defaultdict(lambda: [0, 0])
    counts, where = collections.Counter(), collections.defaultdict(collections.Counter)
    for rel in md_files(args.scope):
        text = read(rel)
        tags = tags_of(frontmatter(text))
        # daily-log entries carry their tags on a `Tags:` line under each heading
        for line in re.findall(r"^Tags: (.+)$", text, re.M):
            tags += [t.strip() for t in line.split(",") if t.strip()]
        mod = module(rel)
        per[mod][0] += 1
        per[mod][1] += bool(tags)
        for t in tags:
            counts[t] += 1
            where[t][mod] += 1
    print(f"{'module':34}{'files':>6}{'tagged':>8}")
    for mod, (n, tagged) in sorted(per.items()):
        print(f"{mod:34}{n:6}{tagged:8}")
    singles = sum(1 for c in counts.values() if c == 1)
    print(f"\n{len(counts)} distinct tags, {singles} used once.")
    for tag, c in counts.most_common(args.n):
        print(f"  {c:4}  {tag:32} {', '.join(f'{m} {k}' for m, k in where[tag].most_common(3))}")


def known_files(root: str | None = None) -> tuple[set[str], set[str]]:
    """Every file in the repo, company-lib included: (each path's trailing parts, so `<folder>/<name>.md`
    and `<name>.md` both count, and a name with spaces by its last words; every file name and stem)."""
    root = root or ROOT
    suffixes, stems = set(), set()
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS - {"company-lib"}]
        for name in filenames:
            parts = os.path.relpath(os.path.join(dirpath, name), root).split(os.sep)
            suffixes |= {"/".join(parts[i:]) for i in range(len(parts))}
            words = name.split(" ")
            suffixes |= {" ".join(words[i:]) for i in range(1, len(words))}
            stems |= {name, os.path.splitext(name)[0]}
    return suffixes, stems


def dead_pointers(files: list[str], root: str | None = None, known: tuple | None = None) -> list[str]:
    """Paths in `related:` and `sources:` frontmatter that name no existing file. A path with a folder must
    resolve beside the file, under content/, from the root, or as the tail of a real path."""
    root = root or ROOT
    suffixes, _ = known or known_files(root)
    out = []
    for rel in files:
        fm = frontmatter(read(rel, root))
        for key in ("related", "sources"):
            for p in re.findall(r"[\w./-]+\.md\b", fm.get(key, "")):
                p = p[2:] if p.startswith("./") else p
                tries = [os.path.normpath(os.path.join(os.path.dirname(rel), p)), os.path.join("content", p), p]
                if not any(os.path.exists(os.path.join(root, x)) for x in tries) and p.lstrip("./") not in suffixes:
                    out.append(f"{rel} ({key}): {p}")
    return out


def unresolved_markers(files: list[str], root: str | None = None, known: tuple | None = None) -> tuple[int, list[str]]:
    """`[src: ...]` markers naming no existing file, file stem or logged day. Returns (markers seen, the unresolved)."""
    root = root or ROOT
    suffixes, stems = known or known_files(root)

    def resolves(part: str) -> bool:
        date = re.search(r"\d{4}-\d{2}-\d{2}", part)
        for token in re.findall(r"[\w./()'-]+", part.replace("`", " ")):
            token = token.strip(".,'()")
            if not token:
                continue
            if "/" in token and (token in suffixes or any(os.path.exists(os.path.join(root, x, token)) for x in ("", "content"))):
                return True
            if ("_" in token or "." in token) and (os.path.basename(token) in stems or (date and f"{date.group()}_{token}" in stems)):
                return True
            d = re.fullmatch(r"(?:daily_logs/)?(\d{4}-\d{2}-\d{2})(?:\.md)?", token)
            if d and os.path.exists(os.path.join(root, "daily_logs", d.group(1) + ".md")):
                return True
        return False

    seen, bad = 0, []
    for rel in files:
        for no, line in enumerate(read(rel, root).split("\n"), 1):
            for marker in re.findall(r"\[src:\s*([^\]]*)\]", line):
                seen += 1
                if not any(resolves(p) for p in marker.split(";")):
                    bad.append(f"{rel}:{no}  [src: {marker[:80]}]")
    return seen, bad


def cmd_audit(args) -> None:
    files = md_files("all")
    print("Frontmatter by module (files / with frontmatter / with tags / over 40 KB)")
    per = collections.defaultdict(lambda: [0, 0, 0, 0])
    big = []
    for rel in files:
        text = read(rel)
        fm = frontmatter(text)
        row = per[module(rel)]
        row[0] += 1
        row[1] += bool(fm)
        row[2] += bool(tags_of(fm))
        if len(text) > BIG:
            row[3] += 1
            if SCOPES["library"](rel):
                big.append((len(text), rel))
    for mod, row in sorted(per.items()):
        print(f"  {mod:34}{row[0]:6}{row[1]:6}{row[2]:6}{row[3]:6}")

    print("\nIndexes that do not mention something in their folder")
    for rel in files:
        if os.path.basename(rel) != "_index.md" or rel == "_index.md" or rel.startswith(("daily_logs/", "_log/")):
            continue
        folder = os.path.dirname(rel)
        text = read(rel)
        entries = [e for e in sorted(os.listdir(os.path.join(ROOT, folder)))
                   if not e.startswith((".", "_template")) and e not in EXEMPT_NAMES
                   and not re.match(r"\d{4}-\d{2}-\d{2}", e)  # dated series are described, not listed
                   and (e.endswith(".md") or os.path.isdir(os.path.join(ROOT, folder, e)))]
        missing = [e for e in entries if os.path.splitext(e)[0] not in text]
        if missing and len(missing) < len(entries):  # an index that lists nothing is describing the folder, not cataloguing it
            print(f"  {rel}: {', '.join(missing[:8])}{' ...' if len(missing) > 8 else ''}")

    print("\nFolders in the library with 6+ markdown files and no _index.md")
    for dirpath, dirnames, filenames in os.walk(os.path.join(ROOT, "content")):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        rel = os.path.relpath(dirpath, ROOT) + "/"
        n = sum(f.endswith(".md") for f in filenames)
        if n >= 6 and "_index.md" not in filenames and SCOPES["library"](rel + "x.md"):
            print(f"  {rel}  ({n})")

    print("\nBasenames used twice, and bare functional names")
    names = collections.defaultdict(list)
    for rel in files:
        base = os.path.basename(rel)
        if base in EXEMPT_NAMES or re.fullmatch(r"\d{4}(-\d{2}){0,2}\.md|\d{4}-W\d{2}\.md", base) or rel.startswith("writing-lib/"):
            continue
        names[base].append(rel)
        if base[:-3].lower() in BARE_NAMES:
            print(f"  bare: {rel}")
    for base, paths in sorted(names.items()):
        if len(paths) > 1:
            print(f"  twice: {'  |  '.join(paths)}")

    print("\nLibrary files over 40 KB (read by section: `outline` first)")
    live = [(s, r) for s, r in big if "/zz_" not in r and "/research_" not in r and "/deep_research" not in r]
    for size, rel in sorted(live, reverse=True):
        print(f"  {size // 1024:5} KB  {rel}")
    print(f"  plus {len(big) - len(live)} in finished projects and research dumps")

    library = [f for f in files if SCOPES["library"](f) or SCOPES["sources"](f)]
    known = known_files()
    dead = dead_pointers(library, known=known)
    print(f"\nPaths in related:/sources: that do not exist ({len(dead)})")
    for line in dead:
        print(f"  {line}")
    seen, bad = unresolved_markers([f for f in files if SCOPES["library"](f)], known=known)
    print(f"\n[src:] markers in the library that resolve to no file, stem or logged day ({len(bad)} of {seen})")
    for line in bad[:15]:
        print(f"  {line}")
    if len(bad) > 15:
        print(f"  ... {len(bad) - 15} more")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    tp = sub.add_parser("topic")
    tp.add_argument("subject", nargs="+")
    tp.add_argument("--all", action="store_true", help="no caps; list the files that only mention it")
    tp.set_defaults(fn=cmd_topic)
    f = sub.add_parser("find")
    f.add_argument("terms", nargs="*")
    f.add_argument("--tag", action="append", default=[], help="keep only files carrying this tag; repeatable")
    f.add_argument("--scope", choices=SCOPES, default="library")
    f.add_argument("-n", type=int, default=10)
    f.set_defaults(fn=cmd_find)
    o = sub.add_parser("outline")
    o.add_argument("path")
    o.set_defaults(fn=cmd_outline)
    t = sub.add_parser("tags")
    t.add_argument("--scope", choices=SCOPES, default="library")
    t.add_argument("-n", type=int, default=40)
    t.add_argument("--check", action="store_true")
    t.add_argument("--since", default="", help="with --check: log entries from this date (default: the last 14 days)")
    t.set_defaults(fn=cmd_tags)
    a = sub.add_parser("audit")
    a.set_defaults(fn=cmd_audit)
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
