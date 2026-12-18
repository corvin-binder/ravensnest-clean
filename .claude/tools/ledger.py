#!/usr/bin/env python3
"""Project ledger: what a project holds to be true, one entry per claim, in files.

A project that opts in keeps a `ledger/` folder: `entries/<id>_<slug>.md` (one claim with its
reason, source and relations), plus two generated files the user reads, `ledger_<slug>.md` (what
holds) and `review_<slug>.md` (what waits on the user's word). An entry the user plainly settled in
their own words is filed as holding (`new --holds`, their quote is the word); what is ambiguous, a
summary across their remarks, possibly outdated or in conflict is proposed and waits for
`ratify --their-word`. Nothing leaves the repo. Skill: /ledger.

    ledger.py init <slug> --dir <project folder> [--root <path>]... [--title T] [--tags a,b]
    ledger.py new <slug> <type> --title T --statement S --reason R [--quote Q --source FILE#HH:MM]
                  [--origin stated|agent] [--area a,b] [--depends-on IDs] [--supersedes IDs]
                  [--contradicts IDs] [--paths globs] [--kernel] [--verify CMD] [--author NAME] [--holds]
    ledger.py rework <slug> <id> [same fields]        only while the entry is proposed
    ledger.py relink <slug> <id> [--depends-on IDs] [--contradicts IDs] [--paths globs] [--area a,b]
    ledger.py rewire <slug> <old id> (--to <new id> | --drop)     move or drop what depends on <old>
    ledger.py ratify <slug> (<id>... | --all) --their-word "<what the user said>"
    ledger.py decline <slug> <id>... --their-word "..."   |   retire <slug> <id> --their-word "..."
    ledger.py show <slug> <id>...  |  list <slug> [--status S] [--type T] [--area A]
    ledger.py find <slug> <words>  |  deps <slug> <id>  |  impact <slug> <id>
    ledger.py answers <slug>       what the user typed into the review file, per entry
    ledger.py validate [<slug>]    |  verify <slug>  |  render <slug>
    ledger.py for-files <path>...  entries that apply to these files (the hook calls this)

Types: decision, constraint, convention, fact, assumption, question.
Statuses: proposed -> active -> superseded | retired; proposed -> declined.
Exit codes: 0 ok, 1 a check failed, 2 wrong usage.
"""

from __future__ import annotations

import argparse
import datetime as dt
import fnmatch
import json
import random
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
REGISTRY = ".claude/ledgers.json"
TYPES = {"decision": "D", "constraint": "C", "convention": "V", "fact": "F", "assumption": "A", "question": "Q"}
STATUSES = ("proposed", "active", "superseded", "retired", "declined")
LISTS = ("areas", "depends_on", "supersedes", "contradicts", "affected_paths")
ORDER = ("id", "n", "type", "title", "status", "origin", "kernel", "areas", "depends_on", "supersedes", "contradicts",
         "affected_paths", "verify", "source", "author", "created", "ratified", "his_word", "superseded_by",
         "closed", "closed_reason")
ALPHABET = "23456789ABCDEFGHJKMNPQRSTVWXYZ"
SENTINEL = "Your call (accept, decline, or what to change):"


class Fail(Exception):
    """A refused operation; the message says what to do instead."""


# ---------------------------------------------------------------- storage

def registry(repo: Path) -> list[dict]:
    try:
        return json.loads((repo / REGISTRY).read_text())["ledgers"]
    except (OSError, ValueError, KeyError):
        return []


def ledger_of(repo: Path, slug: str) -> dict:
    for item in registry(repo):
        if item["slug"] == slug:
            return item
    raise Fail(f"no ledger named {slug!r} in {REGISTRY}; `ledger.py init {slug} --dir <project folder>` makes one")


def one_line(text: str) -> str:
    """Paragraphs stay, each on one line (the repo's markdown rule)."""
    paragraphs = [" ".join(p.split()) for p in re.split(r"\n\s*\n", (text or "").strip())]
    return "\n\n".join(p for p in paragraphs if p)


def parse(text: str) -> dict:
    match = re.match(r"---\n(.*?)\n---\n?(.*)", text, re.S)
    if not match:
        raise Fail("entry file has no frontmatter")
    entry: dict = {}
    for line in match.group(1).splitlines():
        key, _, value = line.partition(":")
        if not key.strip() or not _:
            continue
        try:
            entry[key.strip()] = json.loads(value.strip())
        except ValueError:
            entry[key.strip()] = value.strip()
    body = match.group(2).strip()
    quote = re.search(r"\n\*\*Their words\*\*[^\n]*\n(.*)\Z", "\n" + body, re.S)
    if quote:
        entry["quote"] = one_line(re.sub(r"(?m)^>\s?", "", quote.group(1)))
        body = ("\n" + body)[:quote.start()].strip()
    statement, _, reason = body.partition("**Reason:**")
    entry["statement"], entry["reason"] = statement.strip(), reason.strip()
    for key in LISTS:
        entry.setdefault(key, [])
    return entry


def serialise(entry: dict) -> str:
    head = [f"{key}: {json.dumps(entry[key], ensure_ascii=False)}" for key in ORDER
            if key in entry and entry[key] not in (None, "", [], False)]
    body = f"{one_line(entry['statement'])}\n\n**Reason:** {one_line(entry['reason'])}\n"
    if entry.get("quote"):
        quoted = "\n>\n".join("> " + p for p in one_line(entry["quote"]).split("\n\n"))
        body += f"\n**Their words** (`{entry.get('source', '')}`):\n\n{quoted}\n"
    return "---\n" + "\n".join(head) + "\n---\n\n" + body


def slugify(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_")[:48].rstrip("_") or "entry"


class Ledger:
    def __init__(self, repo: Path, slug: str):
        self.repo, self.slug, self.meta = repo, slug, ledger_of(repo, slug)
        self.dir = repo / self.meta["dir"]
        self.entries: dict[str, dict] = {}
        self.files: dict[str, Path] = {}
        for path in sorted((self.dir / "entries").glob("*.md")):
            entry = parse(path.read_text(encoding="utf-8"))
            if entry.get("id") in self.entries:
                raise Fail(f"two entry files carry the id {entry['id']}: {path.name} and {self.files[entry['id']].name}")
            self.entries[entry["id"]] = entry
            self.files[entry["id"]] = path

    def get(self, entry_id: str) -> dict:
        key = entry_id.upper()
        if key not in self.entries:
            raise Fail(f"no entry {entry_id} in {self.slug}")
        return self.entries[key]

    def save(self, entry: dict) -> None:
        path = self.files.get(entry["id"]) or self.dir / "entries" / f"{entry['id'].lower()}_{slugify(entry['title'])}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(serialise(entry), encoding="utf-8")
        self.entries[entry["id"]], self.files[entry["id"]] = entry, path

    def next_n(self) -> int:
        """A running number, only for reading order: entries are shown in the order they were filed."""
        return max([int(e.get("n", 0)) for e in self.entries.values()] + [0]) + 1

    def new_id(self, kind: str) -> str:
        while True:
            candidate = f"{TYPES[kind]}-{''.join(random.choice(ALPHABET) for _ in range(4))}"
            if candidate not in self.entries:
                return candidate

    def dependents(self, entry_id: str, statuses=("active", "proposed")) -> list[dict]:
        return [e for e in self.entries.values() if entry_id in e["depends_on"] and e["status"] in statuses]

    def impact(self, entry_id: str) -> list[tuple[int, dict]]:
        seen, queue, out = {entry_id}, [(entry_id, 0)], []
        while queue:
            current, depth = queue.pop(0)
            for entry in self.dependents(current):
                if entry["id"] not in seen:
                    seen.add(entry["id"])
                    out.append((depth + 1, entry))
                    queue.append((entry["id"], depth + 1))
        return out


# ---------------------------------------------------------------- checks

def squash(text: str) -> str:
    return re.sub(r"[^a-z0-9 ]", "", " ".join(re.sub(r"(?m)^\s*>\s?", "", text).split()).lower())


def quote_found(repo: Path, entry: dict) -> str | None:
    """None when every fragment of the quote is in the source file; else what is wrong."""
    source = str(entry.get("source", "")).split("#")[0].strip()
    path = repo / source
    if not source or not path.is_file():
        return f"source {source or '(none)'} is not a file in the repo, so the quote cannot be checked"
    haystack = squash(path.read_text(encoding="utf-8", errors="replace"))
    for fragment in re.split(r"…|\.\.\.|\[[^\]]*\]", entry.get("quote", "")):
        if len(squash(fragment)) >= 12 and squash(fragment) not in haystack:
            return f"not in {source}: \"{fragment.strip()[:90]}\""
    return None


def check(ledger: Ledger) -> tuple[list[str], list[str]]:
    errors, warnings = [], []
    entries = ledger.entries
    for entry in entries.values():
        eid = entry["id"]
        if entry.get("type") not in TYPES or entry.get("status") not in STATUSES:
            errors.append(f"{eid}: unknown type or status")
            continue
        for field in ("title", "statement", "reason"):
            if not entry.get(field):
                errors.append(f"{eid}: no {field}")
        for relation in ("depends_on", "supersedes", "contradicts"):
            for ref in entry[relation]:
                if ref not in entries:
                    errors.append(f"{eid}: {relation} names {ref}, which does not exist")
        if eid in entry["depends_on"] + entry["supersedes"] + entry["contradicts"]:
            errors.append(f"{eid}: an entry cannot relate to itself")
        live = entry["status"] in ("active", "proposed")
        if live:
            for ref in entry["depends_on"]:
                state = entries.get(ref, {}).get("status")
                if state in ("superseded", "retired", "declined"):
                    errors.append(f"{eid} ({entry['status']}) rests on {ref}, which is {state}: "
                                  f"`rewire {ledger.slug} {ref} --to <replacement>` or `--drop`, or supersede {eid}")
                if entry["status"] == "active" and state == "proposed":
                    # After `rewire --to`, dependents already point at the replacement that waits on the user's word.
                    (warnings if entries[ref]["supersedes"] else errors).append(
                        f"{eid} is active but rests on {ref}, which is only proposed")
        if entry["status"] == "active":
            for ref in entry["contradicts"]:
                if entries.get(ref, {}).get("status") == "active":
                    errors.append(f"{eid} and {ref} are both active and marked as contradicting each other")
            for ref in entry["supersedes"]:
                if entries.get(ref, {}).get("status") == "active":
                    errors.append(f"{eid} is active and supersedes {ref}, which is still active")
        if entry.get("origin") == "stated":
            if not entry.get("quote"):
                errors.append(f"{eid}: origin is 'stated' but it carries none of the user's words")
            elif (problem := quote_found(ledger.repo, entry)):
                (errors if "not in " in problem else warnings).append(f"{eid}: quote {problem}")
        if live and entry["type"] == "constraint" and entry["affected_paths"] and not entry.get("verify"):
            warnings.append(f"{eid}: a constraint on files with no verification command")
    # cycles in depends_on
    state: dict[str, int] = {}

    def visit(node: str, trail: list[str]) -> None:
        if state.get(node) == 2 or node not in entries:
            return
        if state.get(node) == 1:
            errors.append("dependency cycle: " + " -> ".join(trail[trail.index(node):] + [node]))
            return
        state[node] = 1
        for ref in entries[node]["depends_on"]:
            visit(ref, trail + [node])
        state[node] = 2

    for eid in entries:
        visit(eid, [])
    return sorted(set(errors)), sorted(set(warnings))


# ---------------------------------------------------------------- rendering

def card(ledger: Ledger, entry: dict, level: str = "###") -> str:
    def named(ids: list[str]) -> str:
        return "; ".join(f"{i} ({ledger.entries[i]['title']})" if i in ledger.entries else i for i in ids)
    lines = [f"{level} {entry['id']} · {entry['title']}", "",
             f"*{entry['type']}{', kernel' if entry.get('kernel') else ''}"
             f"{', the user\'s statement' if entry.get('origin') == 'stated' else ', proposed by an agent' if entry.get('origin') == 'agent' else ''}"
             f" · {entry.get('created', '')}*", "", entry["statement"], "", f"**Why:** {entry['reason']}"]
    if entry.get("quote"):
        lines += ["", f"**Their words** (`{entry.get('source', '')}`):", ""]
        lines += ["\n>\n".join("> " + p for p in entry["quote"].split("\n\n"))]
    for label, key in (("Rests on", "depends_on"), ("Replaces", "supersedes"), ("Contradicts", "contradicts")):
        if entry[key]:
            lines += ["", f"**{label}:** {named(entry[key])}"]
    if entry["affected_paths"]:
        lines += ["", "**Applies to:** " + ", ".join(f"`{p}`" for p in entry["affected_paths"])]
    return "\n".join(lines) + "\n"


def old_answers(path: Path) -> dict[str, str]:
    """What the user typed under each entry of the review file, so a re-render keeps it."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return {}
    answers = {}
    for section in re.split(r"(?m)^(?=#{2,3} [A-Z]-[0-9A-Z]{4} )", text):
        section = re.split(r"(?m)^## ", section)[0] if section.startswith("###") else section
        head = re.match(r"#{2,3} ([A-Z]-[0-9A-Z]{4}) ", section)
        if head and SENTINEL in section:
            typed = section.split(SENTINEL, 1)[1]
            typed = re.sub(r"\A\s*A:[ \t]*", "", typed).strip()
            if typed:
                answers[head.group(1)] = typed
    return answers


def render(ledger: Ledger) -> None:
    meta, entries = ledger.meta, ledger.entries
    title = meta.get("title", ledger.slug)
    tags = json.dumps(meta.get("tags", []))
    today = dt.date.today().isoformat()
    filed = lambda e: (int(e.get("n", 0)), e["id"])  # noqa: E731
    by = lambda status: sorted((e for e in entries.values() if e["status"] == status), key=filed)  # noqa: E731

    def grouped(items: list[dict]) -> dict[str, list[dict]]:
        groups: dict[str, list[dict]] = {}
        for entry in items:                      # areas in the order their first entry was filed
            groups.setdefault((entry["areas"] or ["unsorted"])[0], []).append(entry)
        return groups
    proposed, active = by("proposed"), by("active")
    errors, warnings = check(ledger)

    out = [f"---\ntitle: \"Ledger: {title}\"\npurpose: \"What the {ledger.slug} project holds to be true, entry by entry. "
           f"Generated from ledger/entries/ by .claude/tools/ledger.py after every change; read it, never edit it "
           f"(on a merge conflict, run `python3 .claude/tools/ledger.py render {ledger.slug}`). Skill: /ledger.\"\n"
           f"last_updated: {today}\ntags: {tags}\n---\n", f"# Ledger: {title}\n",
           f"{len(active)} entries hold, {len(proposed)} wait on your word"
           + (f" in [review_{ledger.slug}.md](review_{ledger.slug}.md)" if proposed else "") + ".\n"]
    if errors:
        out += ["## Broken\n", "\n".join(f"- {e}" for e in errors) + "\n"]
    questions = [e for e in active if e["type"] == "question"]
    if questions:
        out += ["## Open questions\n"] + [card(ledger, e) for e in questions]
    kernel = [e for e in active if e.get("kernel") and e["type"] != "question"]
    if kernel:
        out += ["## Kernel\n", "What every session on this project is handed first.\n"] + [card(ledger, e) for e in kernel]
    for area, items in grouped([e for e in active if e["type"] != "question" and not e.get("kernel")]).items():
        out += [f"## {area}\n"] + [card(ledger, e) for e in items]
    gone = by("superseded") + by("retired") + by("declined")
    if gone:
        out += ["## No longer holds\n", "\n".join(
            f"- {e['id']} · {e['title']}: {e['status']}"
            + (f" by {e['superseded_by']}" if e.get("superseded_by") else "")
            + (f" ({e['closed_reason']})" if e.get("closed_reason") else "") for e in gone) + "\n"]
    (ledger.dir / f"ledger_{ledger.slug}.md").write_text("\n".join(out), encoding="utf-8")

    review = ledger.dir / f"review_{ledger.slug}.md"
    kept = old_answers(review)
    out = [f"---\ntitle: \"Review: {title}\"\npurpose: \"Entries agents proposed for the {ledger.slug} ledger that wait on the user's word. "
           f"Generated by .claude/tools/ledger.py; what the user types under an entry is kept across re-renders and read back "
           f"with `ledger.py answers {ledger.slug}`. Skill: /ledger.\"\nlast_updated: {today}\ntags: {tags}\n---\n",
           f"# Review: {title}\n"]
    if not proposed:
        out += ["Nothing waits on you.\n"]
    else:
        out += [f"{len(proposed)} proposed entries, grouped by area in the order they were filed. Under each, write what you decide: "
                "accept, decline, or what has to change; an empty slot means not looked at yet. A whole area or \"accept all\" "
                "in chat works too. Nothing here holds until you say so.\n"]
        special = [e for e in proposed if e["supersedes"] or e["contradicts"]]
        plain = [e for e in proposed if not (e["supersedes"] or e["contradicts"])]
        groups = ({"Replacements and conflicts": special} if special else {}) | grouped(plain)
        out += ["Areas: " + ", ".join(f"{name} ({len(items)})" for name, items in groups.items()) + ".\n"]
        for name, items in groups.items():
          out += [f"## {name}\n"]
          for entry in items:
            section = [card(ledger, entry, "###")]
            for ref in entry["supersedes"]:
                old = entries.get(ref)
                if old:
                    section += [f"**This would replace {ref}**, which says: {old['statement']}\n"]
                    hit = [e for _, e in ledger.impact(ref) if e["id"] != entry["id"]]
                    if hit:
                        section += ["Resting on the replaced entry, to be looked at again: "
                                    + "; ".join(f"{e['id']} ({e['title']})" for e in hit) + ".\n"]
            for ref in entry["contradicts"]:
                other = entries.get(ref)
                if other:
                    section += [f"**Marked as contradicting {ref}** ({other['status']}), which says: {other['statement']} "
                                "Both cannot hold: one replaces the other, or the mark is wrong.\n"]
            section += [f"{SENTINEL}\n", ("A: " + kept.get(entry["id"], "")).rstrip() + "\n"]
            out += section
    review.write_text("\n".join(out), encoding="utf-8")


# ---------------------------------------------------------------- commands

def ids(value: str | None) -> list[str]:
    return [v.strip().upper() for v in re.split(r"[,\s]+", value or "") if v.strip()]


def words(value: str | None) -> list[str]:
    return [v.strip() for v in (value or "").split(",") if v.strip()]


def apply_fields(entry: dict, args: argparse.Namespace) -> None:
    for key in ("title", "statement", "reason", "quote", "source", "origin", "verify", "author"):
        value = getattr(args, key, None)
        if value is not None:
            entry[key] = one_line(value) if key in ("statement", "reason", "quote") else value
    for key, attr, conv in (("areas", "area", words), ("depends_on", "depends_on", ids), ("supersedes", "supersedes", ids),
                            ("contradicts", "contradicts", ids), ("affected_paths", "paths", words)):
        value = getattr(args, attr, None)
        if value is not None:
            entry[key] = conv(value)
    if getattr(args, "kernel", False):
        entry["kernel"] = True


def finish(ledger: Ledger, message: str) -> int:
    render(ledger)
    errors, warnings = check(ledger)
    print(message)
    for line in warnings:
        print(f"  warning: {line}")
    for line in errors:
        print(f"  ERROR: {line}")
    return 1 if errors else 0


def cmd_init(repo: Path, args: argparse.Namespace) -> int:
    path = repo / REGISTRY
    items = registry(repo)
    if any(i["slug"] == args.slug for i in items):
        raise Fail(f"{args.slug} already has a ledger")
    folder = Path(args.dir)
    folder = folder.relative_to(repo) if folder.is_absolute() else folder
    if not (repo / folder).is_dir():
        raise Fail(f"{folder} is not a folder in the repo")
    item = {"slug": args.slug, "title": args.title or args.slug, "dir": str(folder / "ledger"),
            "roots": [str(folder)] + [str(Path(r)) for r in (args.root or [])], "tags": words(args.tags)}
    (repo / item["dir"] / "entries").mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"ledgers": items + [item]}, indent=2) + "\n")
    render(Ledger(repo, args.slug))
    print(f"ledger for {args.slug} at {item['dir']}; applies to files under: {', '.join(item['roots'])}")
    return 0


def cmd_new(ledger: Ledger, args: argparse.Namespace) -> int:
    if args.type not in TYPES:
        raise Fail(f"type is one of: {', '.join(TYPES)}")
    entry = {"id": ledger.new_id(args.type), "n": ledger.next_n(), "type": args.type, "status": "proposed", "origin": "agent",
             "author": "agent", "created": dt.date.today().isoformat(), **{k: [] for k in LISTS},
             "statement": "", "reason": "", "title": ""}
    apply_fields(entry, args)
    if not (entry["title"] and entry["statement"] and entry["reason"]):
        raise Fail("an entry needs --title, --statement and --reason")
    if entry["origin"] == "stated" and not (entry.get("quote") and entry.get("source")):
        raise Fail("an entry with --origin stated carries the user's words: --quote and --source <file>#<time>")
    for relation in ("depends_on", "supersedes", "contradicts"):
        for ref in entry[relation]:
            ledger.get(ref)
    if args.holds and entry["origin"] != "stated":
        raise Fail("--holds is for what the user plainly settled in their own words: --origin stated with --quote and --source")
    ledger.save(entry)
    status = "proposed"
    if args.holds:
        problems = activate(ledger, [entry], entry["quote"])
        if problems:
            print("filed as proposed, not holding:\n  " + "\n  ".join(problems))
        else:
            status = "holds"
    code = finish(ledger, f"{entry['id']} {status}: {entry['title']}")
    for ref in entry["supersedes"]:
        for depth, hit in ledger.impact(ref):
            if hit["id"] != entry["id"]:
                print(f"  rests on {ref} (step {depth}): {hit['id']} {hit['title']}")
    return code


def cmd_rework(ledger: Ledger, args: argparse.Namespace) -> int:
    entry = ledger.get(args.id)
    if entry["status"] != "proposed":
        raise Fail(f"{entry['id']} is {entry['status']}: its statement and reason no longer change. "
                   f"Propose an entry that supersedes it (`new ... --supersedes {entry['id']}`); relations change with `relink`.")
    apply_fields(entry, args)
    ledger.save(entry)
    return finish(ledger, f"{entry['id']} reworked")


def cmd_retype(ledger: Ledger, args: argparse.Namespace) -> int:
    """A proposed entry filed under the wrong type gets the right one; its ID changes letter and every reference follows."""
    entry = ledger.get(args.id)
    if entry["status"] != "proposed":
        raise Fail(f"{entry['id']} is {entry['status']}; only a proposed entry changes type")
    if args.type not in TYPES:
        raise Fail(f"type must be one of {', '.join(TYPES)}")
    old, new = entry["id"], f"{TYPES[args.type]}-{entry['id'][2:]}"
    if new != old and new in ledger.entries:
        new = ledger.new_id(args.type)
    ledger.files.pop(old).unlink()
    del ledger.entries[old]
    entry.update(id=new, type=args.type)
    ledger.save(entry)
    for other in list(ledger.entries.values()):
        changed = False
        for key in ("depends_on", "supersedes", "contradicts"):
            if old in other[key]:
                other[key] = [new if ref == old else ref for ref in other[key]]
                changed = True
        if changed:
            ledger.save(other)
    return finish(ledger, f"{old} is now {new} ({args.type})")


def cmd_withdraw(ledger: Ledger, args: argparse.Namespace) -> int:
    """Take back a proposal that should not have been filed (a duplicate, a misfiling). Not a verdict on a claim:
    a proposal the user should see and reject stays in the review file and is declined on their word."""
    for entry_id in args.ids:
        entry = ledger.get(entry_id)
        if entry["status"] != "proposed":
            raise Fail(f"{entry['id']} is {entry['status']}; only a proposed entry can be withdrawn")
        if left := [e["id"] for e in ledger.entries.values() if entry["id"] in e["depends_on"] + e["supersedes"] + e["contradicts"]]:
            raise Fail(f"{', '.join(left)} refer to {entry['id']}: relink them first")
        if not args.why:
            raise Fail("--why is required: say where the content lives instead")
        ledger.files.pop(entry["id"]).unlink()
        del ledger.entries[entry["id"]]
    return finish(ledger, f"withdrawn: {', '.join(i.upper() for i in args.ids)} ({args.why})")


def cmd_relink(ledger: Ledger, args: argparse.Namespace) -> int:
    entry = ledger.get(args.id)
    for key, attr, conv in (("depends_on", "depends_on", ids), ("contradicts", "contradicts", ids),
                            ("affected_paths", "paths", words), ("areas", "area", words)):
        value = getattr(args, attr, None)
        if value is not None:
            entry[key] = conv(value)
    for ref in entry["depends_on"] + entry["contradicts"]:
        ledger.get(ref)
    ledger.save(entry)
    return finish(ledger, f"{entry['id']} relinked")


def cmd_rewire(ledger: Ledger, args: argparse.Namespace) -> int:
    old = ledger.get(args.id)["id"]
    new = ledger.get(args.to)["id"] if args.to else None
    if not new and not args.drop:
        raise Fail("say where the dependents go: --to <id>, or --drop")
    moved = []
    for entry in ledger.dependents(old):
        if new and entry["id"] == new:
            continue
        entry["depends_on"] = [r for r in entry["depends_on"] if r != old] + ([new] if new and new not in entry["depends_on"] else [])
        ledger.save(entry)
        moved.append(entry["id"])
    return finish(ledger, f"{len(moved)} entries {'moved to ' + new if new else 'no longer rest on ' + old}: {', '.join(moved) or 'none'}")


def their_word(args: argparse.Namespace) -> str:
    if not (args.their_word or "").strip():
        raise Fail("this changes what holds. The user's call settles it: pass --their-word with what the user said "
                   "(quote them). An agent ratifies on its own reading only what the user plainly settled in their own "
                   "words; it never declines or retires without their word.")
    return " ".join(args.their_word.split())


def cmd_ratify(ledger: Ledger, args: argparse.Namespace) -> int:
    word = their_word(args)
    chosen = [e for e in ledger.entries.values() if e["status"] == "proposed"] if args.all else [ledger.get(i) for i in args.ids]
    if not chosen:
        raise Fail("nothing to ratify")
    problems = activate(ledger, chosen, word)
    if problems:
        raise Fail("not ratified:\n  " + "\n  ".join(problems))
    return finish(ledger, f"{len(chosen)} entries now hold: {', '.join(sorted(e['id'] for e in chosen))}")


def activate(ledger: Ledger, chosen: list, word: str) -> list:
    """Make proposed entries hold on `word`; returns the problems instead when any stands in the way."""
    batch = {e["id"] for e in chosen}
    problems = []
    for entry in chosen:
        if entry["status"] != "proposed":
            problems.append(f"{entry['id']} is {entry['status']}, not proposed")
        for ref in entry["depends_on"]:
            state = ledger.entries[ref]["status"]
            if state != "active" and ref not in batch:
                problems.append(f"{entry['id']} rests on {ref}, which is {state}: ratify that with it, or relink")
        for ref in entry["contradicts"]:
            if ledger.entries[ref]["status"] == "active" or ref in batch:
                problems.append(f"{entry['id']} is marked as contradicting {ref}: the user decides which holds "
                                f"(supersede {ref}, decline {entry['id']}, or drop the mark with relink)")
        for ref in entry["supersedes"]:
            if ledger.entries[ref]["status"] != "active":
                problems.append(f"{entry['id']} replaces {ref}, which is {ledger.entries[ref]['status']}: only an entry that holds can be replaced")
            left = [e["id"] for e in ledger.dependents(ref) if e["id"] != entry["id"]]
            if left:
                problems.append(f"{entry['id']} replaces {ref}, on which {', '.join(left)} still rest: read each, then "
                                f"`rewire {ledger.slug} {ref} --to {entry['id']}` or `--drop`")
    if problems:
        return problems
    today = dt.date.today().isoformat()
    for entry in chosen:
        entry.update(status="active", ratified=today, his_word=word)
        ledger.save(entry)
        for ref in entry["supersedes"]:
            old = ledger.entries[ref]
            old.update(status="superseded", superseded_by=entry["id"], closed=today)
            ledger.save(old)
    return []


def cmd_close(ledger: Ledger, args: argparse.Namespace, status: str) -> int:
    word = their_word(args)
    for entry_id in args.ids:
        entry = ledger.get(entry_id)
        wanted = "proposed" if status == "declined" else "active"
        if entry["status"] != wanted:
            raise Fail(f"{entry['id']} is {entry['status']}; only a {wanted} entry can be {status}")
        if status == "retired" and (left := [e["id"] for e in ledger.dependents(entry["id"])]):
            raise Fail(f"{', '.join(left)} rest on {entry['id']}: `rewire {ledger.slug} {entry['id']} --drop` or `--to`, after reading each")
        entry.update(status=status, closed=dt.date.today().isoformat(), closed_reason=word)
        ledger.save(entry)
    return finish(ledger, f"{status}: {', '.join(i.upper() for i in args.ids)}")


def cmd_show(ledger: Ledger, args: argparse.Namespace) -> int:
    for entry_id in args.ids:
        entry = ledger.get(entry_id)
        print(f"[{entry['status']}] " + card(ledger, entry, "#"))
    return 0


def cmd_list(ledger: Ledger, args: argparse.Namespace) -> int:
    for entry in sorted(ledger.entries.values(), key=lambda e: (STATUSES.index(e["status"]), e["id"])):
        if args.status and entry["status"] != args.status or args.type and entry["type"] != args.type \
                or args.area and args.area not in entry["areas"]:
            continue
        print(f"{entry['id']}  {entry['status']:<10} {entry['type']:<10} {entry['title']}")
    return 0


def cmd_find(ledger: Ledger, args: argparse.Namespace) -> int:
    terms = [t.lower() for t in args.words]
    scored = []
    for entry in ledger.entries.values():
        text = " ".join(str(entry.get(k, "")) for k in ("title", "statement", "reason", "quote")).lower()
        score = sum(text.count(t) + 3 * entry["title"].lower().count(t) for t in terms)
        if score:
            scored.append((score, entry))
    for _, entry in sorted(scored, key=lambda pair: -pair[0])[:15]:
        print(f"{entry['id']}  {entry['status']:<10} {entry['title']}\n    {entry['statement'][:200]}")
    return 0


def cmd_tree(ledger: Ledger, args: argparse.Namespace, down: bool) -> int:
    root = ledger.get(args.id)
    print(f"{root['id']} {root['title']}")
    if down:
        for depth, entry in ledger.impact(root["id"]):
            print(f"{'  ' * depth}<- {entry['id']} [{entry['status']}] {entry['title']}")
        return 0

    def walk(entry: dict, depth: int, seen: set) -> None:
        for ref in entry["depends_on"]:
            other = ledger.entries.get(ref)
            if other and ref not in seen:
                print(f"{'  ' * depth}-> {ref} [{other['status']}] {other['title']}")
                walk(other, depth + 1, seen | {ref})
    walk(root, 1, {root["id"]})
    return 0


def cmd_answers(ledger: Ledger, args: argparse.Namespace) -> int:
    answers = old_answers(ledger.dir / f"review_{ledger.slug}.md")
    for entry_id, text in answers.items():
        state = ledger.entries.get(entry_id, {}).get("status", "gone")
        print(f"{entry_id} [{state}] {ledger.entries.get(entry_id, {}).get('title', '')}\n    the user wrote: {text}\n")
    if not answers:
        print("no answers typed in the review file")
    return 0


def cmd_verify(ledger: Ledger, args: argparse.Namespace) -> int:
    failed = 0
    for entry in ledger.entries.values():
        if entry["status"] == "active" and entry.get("verify"):
            done = subprocess.run(entry["verify"], shell=True, cwd=ledger.repo / ledger.meta["roots"][-1],
                                  capture_output=True, text=True, timeout=300)
            print(f"{'ok  ' if done.returncode == 0 else 'FAIL'} {entry['id']} {entry['title']}")
            if done.returncode:
                failed += 1
                print("    " + (done.stdout + done.stderr).strip()[-400:].replace("\n", "\n    "))
    return 1 if failed else 0


def applies(repo: Path, paths: list[str]) -> dict[str, dict]:
    """Per ledger slug: the ledger and the active entries that apply to these files."""
    found: dict[str, dict] = {}
    for item in registry(repo):
        for raw in paths:
            path = Path(raw)
            try:
                rel = str(path.resolve().relative_to(repo.resolve())) if path.is_absolute() else str(path)
            except ValueError:
                continue
            root = next((r for r in item["roots"] if rel == r or rel.startswith(r.rstrip("/") + "/")), None)
            if root is None:
                continue
            ledger = found.setdefault(item["slug"], {"ledger": Ledger(repo, item["slug"]), "hits": {}, "inside": False})
            if rel.startswith(item["dir"].rstrip("/") + "/entries/"):
                ledger["inside"] = True
            inner = rel[len(root.rstrip("/")) + 1:]
            for entry in ledger["ledger"].entries.values():
                if entry["status"] == "active" and any(
                        fnmatch.fnmatch(rel, g) or fnmatch.fnmatch(inner, g) for g in entry["affected_paths"]):
                    ledger["hits"][entry["id"]] = entry
    return found


def cmd_for_files(repo: Path, args: argparse.Namespace) -> int:
    for slug, found in applies(repo, args.paths).items():
        ledger = found["ledger"]
        print(f"# {slug}: {len(found['hits'])} entries apply")
        for entry in found["hits"].values():
            print(card(ledger, entry, "##"))
            for ref in entry["depends_on"]:
                if ref in ledger.entries:
                    print(f"   rests on {ref}: {ledger.entries[ref]['statement'][:200]}")
    return 0


def main(argv: list[str] | None = None, repo: Path = REPO) -> int:
    parser = argparse.ArgumentParser(prog="ledger.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)

    def fields(p):
        for flag in ("--title", "--statement", "--reason", "--quote", "--source", "--origin", "--area", "--depends-on",
                     "--supersedes", "--contradicts", "--paths", "--verify", "--author"):
            p.add_argument(flag)
        p.add_argument("--kernel", action="store_true")

    p = sub.add_parser("init"); p.add_argument("slug"); p.add_argument("--dir", required=True)
    p.add_argument("--root", action="append"); p.add_argument("--title"); p.add_argument("--tags")
    p = sub.add_parser("new"); p.add_argument("slug"); p.add_argument("type"); fields(p); p.add_argument("--holds", action="store_true")
    p = sub.add_parser("rework"); p.add_argument("slug"); p.add_argument("id"); fields(p)
    p = sub.add_parser("retype"); p.add_argument("slug"); p.add_argument("id"); p.add_argument("type")
    p = sub.add_parser("withdraw"); p.add_argument("slug"); p.add_argument("ids", nargs="+"); p.add_argument("--why")
    p = sub.add_parser("relink"); p.add_argument("slug"); p.add_argument("id")
    for flag in ("--depends-on", "--contradicts", "--paths", "--area"):
        p.add_argument(flag)
    p = sub.add_parser("rewire"); p.add_argument("slug"); p.add_argument("id"); p.add_argument("--to"); p.add_argument("--drop", action="store_true")
    p = sub.add_parser("ratify"); p.add_argument("slug"); p.add_argument("ids", nargs="*"); p.add_argument("--all", action="store_true"); p.add_argument("--their-word")
    for name in ("decline", "retire"):
        p = sub.add_parser(name); p.add_argument("slug"); p.add_argument("ids", nargs="+"); p.add_argument("--their-word")
    p = sub.add_parser("show"); p.add_argument("slug"); p.add_argument("ids", nargs="+")
    p = sub.add_parser("list"); p.add_argument("slug"); p.add_argument("--status"); p.add_argument("--type"); p.add_argument("--area")
    p = sub.add_parser("find"); p.add_argument("slug"); p.add_argument("words", nargs="+")
    for name in ("deps", "impact"):
        p = sub.add_parser(name); p.add_argument("slug"); p.add_argument("id")
    for name in ("answers", "verify", "render"):
        p = sub.add_parser(name); p.add_argument("slug")
    p = sub.add_parser("validate"); p.add_argument("slug", nargs="?")
    p = sub.add_parser("for-files"); p.add_argument("paths", nargs="+")
    args = parser.parse_args(argv)

    try:
        if args.cmd == "init":
            return cmd_init(repo, args)
        if args.cmd == "for-files":
            return cmd_for_files(repo, args)
        if args.cmd == "validate":
            code = 0
            for slug in [args.slug] if args.slug else [i["slug"] for i in registry(repo)]:
                errors, warnings = check(Ledger(repo, slug))
                print(f"{slug}: {len(errors)} error(s), {len(warnings)} warning(s)")
                for line in errors:
                    print(f"  ERROR: {line}")
                for line in warnings:
                    print(f"  warning: {line}")
                code = code or (1 if errors else 0)
            return code
        ledger = Ledger(repo, args.slug)
        if args.cmd == "render":
            return finish(ledger, f"rendered {ledger.meta['dir']}/ledger_{ledger.slug}.md and review_{ledger.slug}.md")
        handlers = {"new": cmd_new, "rework": cmd_rework, "retype": cmd_retype, "withdraw": cmd_withdraw, "relink": cmd_relink, "rewire": cmd_rewire, "ratify": cmd_ratify,
                    "show": cmd_show, "list": cmd_list, "find": cmd_find, "answers": cmd_answers, "verify": cmd_verify}
        if args.cmd in handlers:
            return handlers[args.cmd](ledger, args)
        if args.cmd in ("decline", "retire"):
            return cmd_close(ledger, args, "declined" if args.cmd == "decline" else "retired")
        return cmd_tree(ledger, args, down=args.cmd == "impact")
    except Fail as problem:
        print(f"ledger: {problem}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
