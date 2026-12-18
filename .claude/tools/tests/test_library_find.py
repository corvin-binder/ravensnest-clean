#!/usr/bin/env python3
"""Tests for library_find: the topic table in _tags.md, alias resolution, daily-log entries,
the topic map's tiers, and the check of log-entry tags against the vocabulary."""
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import library_find as lf  # noqa: E402

TAGS = """---
title: Tag Vocabulary
---

# Tags

## Domains

| Tag | Covers |
|---|---|
| `philosophy` | Ethics as a subject |
| `health` | Body |

## Names

| Tag | Who or what |
|---|---|
| `lesswrong` | LessWrong |

## Topics

Intro sentence.

| Topic | Also matches | Home |
|---|---|---|
| `decision-theory` | fdt, functional decision theory, game_theory, p(doom) | `content/positions/tensions_positions.md` |
| `sleep` | bedtime, slumber | `content/identity/medical.md` §Sleep |
| `delegation` | | |

## Where tags are required

Nothing here.
"""

FILES = {
    "_tags.md": TAGS,
    "content/positions/tensions_positions.md": "---\ntitle: Decisions\npurpose: Their view.\n---\n\n# Decisions\n\nFDT throughout.\n",
    "content/identity/medical.md": "---\ntitle: Medical\n---\n\n# Medical\n\n## Diet\n\nFood.\n\n## Sleep\n\nBedtime at eleven.\n",
    # tier A: tagged with an alias
    "content/projects/misc/garden/overview_garden.md": "---\ntitle: Garden\ntags: [philosophy, game_theory]\nlast_updated: 2026-12-01\n---\n\nNothing else.\n",
    # tier A: named for it
    "content/wisdom/notes_decision_theory.md": "---\ntitle: Notes\n---\n\nShort.\n",
    # tier B: a heading
    "content/identity/psychology.md": "---\ntitle: Psychology\n---\n\n## Functional decision theory as a habit\n\nText.\n",
    # tier C: two mentions, no heading
    "content/history/arc.md": "---\ntitle: Arc\n---\n\n" + "filler line\n" * 400 + "The user read about FDT. Later FDT again.\n",
    # one mention only: not listed
    "content/history/other.md": "---\ntitle: Other\n---\n\nOnce FDT.\n",
    # a research dump: out of the library scope
    "content/projects/misc/garden/background/dump.md": "FDT FDT FDT FDT FDT FDT\n## FDT\n",
    "content/zources/processed/2026-12-08_chat_fdt.md": "---\ntitle: Chat\n---\n\n## FDT\n\nTalk.\n",
    "writing-lib/author_glossary/decision-theory.md": "# Decision Theory\n",
    "writing-lib/other/piece.md": "---\ntags: [decision-theory]\n---\nText.\n",
    "writing-lib/other/history/piece_v1.md": "---\ntags: [decision-theory]\n---\nText.\n",
    "daily_logs/2026-12-10.md": (
        "# 2026-12-10\n\n"
        "## 10:11 +0100 - telegram-brutus - Game theory: repeated play\n\n> text\n\nTags: game_theory, philosophy\n\n"
        "## Morning check-in (desk)\n\nSlept badly, bedtime late.\n\nTags: daily-checkin, sleep, made_up_tag\n\n"
        "## 12:00 +0100 - chat - Lunch\n\nFDT and FDT again.\n"
    ),
    "daily_logs/2026-11-01.md": "# 2026-11-01\n\n## 09:00 +0100 - chat - Old\n\nTags: old_stray_tag\n",
}


class LibraryFindTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        for rel, text in FILES.items():
            path = Path(self.root, rel)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_vocabulary_reads_topics_with_aliases_and_homes(self):
        domains, names, topics = lf.vocabulary(self.root)
        self.assertEqual(domains, {"philosophy", "health"})
        self.assertIn("lesswrong", names)
        self.assertEqual(set(topics), {"decision-theory", "sleep", "delegation"})
        dt = topics["decision-theory"]
        self.assertEqual(dt["aliases"], ["fdt", "functional decision theory", "game_theory", "p(doom)"])
        self.assertEqual(dt["home"], "content/positions/tensions_positions.md")
        self.assertEqual(topics["sleep"]["section"], "Sleep")
        self.assertEqual(topics["delegation"], {"aliases": [], "home": "", "section": ""})

    def test_alias_resolves_to_its_topic(self):
        for words in (["game", "theory"], ["Game_Theory"], ["fdt"], ["decision-theory"], ["decision", "theory"]):
            t = lf.resolve(words, self.root)
            self.assertEqual((t["kind"], t["name"]), ("topic", "decision-theory"), words)
        self.assertEqual(lf.resolve(["philosophy"], self.root)["kind"], "domain")
        self.assertEqual(lf.resolve(["quantum", "foam"], self.root)["kind"], "phrase")

    def test_phrase_pattern(self):
        pat = lf.resolve(["decision", "theory"], self.root)["pattern"]
        for text in ("decision theories", "Decision_Theory", "an FDT agent", "p(doom) is high", "functional-decision theoretic"):
            self.assertTrue(pat.search(text), text)
        for text in ("fdts", "decisions"):
            self.assertFalse(pat.search(text), text)

    def test_log_entries(self):
        entries = lf.log_entries("daily_logs/2026-12-10.md", self.root)
        self.assertEqual(len(entries), 3)
        date, time, head, tags, body, line = entries[0]
        self.assertEqual((date, time, head, line), ("2026-12-10", "10:11", "Game theory: repeated play", 3))
        self.assertEqual(tags, ["game_theory", "philosophy"])
        self.assertEqual(entries[1][1:4], ("", "Morning check-in (desk)", ["daily-checkin", "sleep", "made_up_tag"]))
        self.assertEqual(lf.log_entries("content/identity/medical.md", self.root), [])

    def test_topic_tiers(self):
        m = lf.topic_map(["fdt"], self.root)
        self.assertEqual(m["home"]["rel"], "content/positions/tensions_positions.md")
        self.assertEqual({i["rel"] for i in m["about"]},
                         {"content/projects/misc/garden/overview_garden.md", "content/wisdom/notes_decision_theory.md"})
        self.assertEqual(m["about"][0]["rel"], "content/projects/misc/garden/overview_garden.md")  # overviews lead
        self.assertEqual([i["rel"] for i in m["sections"]], ["content/identity/psychology.md"])
        self.assertEqual(m["sections"][0]["heads"], [(5, "Functional decision theory as a habit")])
        self.assertEqual([i["rel"] for i in m["mentions"]], ["content/history/arc.md"])
        self.assertEqual([i["rel"] for i in m["sources"]], ["content/zources/processed/2026-12-08_chat_fdt.md"])
        self.assertEqual([(e["date"], e["time"]) for e in m["said"]], [("2026-12-10", "12:00"), ("2026-12-10", "10:11")])
        self.assertEqual(m["glossary"], ["writing-lib/author_glossary/decision-theory.md"])
        self.assertEqual(m["earlier_tagged"], 1)  # the history/ copy is not counted
        listed = {i["rel"] for k in ("about", "sections", "mentions", "sources") for i in m[k]}
        self.assertNotIn("content/projects/misc/garden/background/dump.md", listed)

    def test_topic_home_section_line(self):
        m = lf.topic_map(["slumber"], self.root)
        self.assertEqual((m["home"]["section"], m["home"]["line"]), ("Sleep", 11))
        self.assertEqual([e["heading"] for e in m["said"]], ["Morning check-in (desk)"])

    def test_check_lists_log_tags_outside_vocabulary_since_cutoff(self):
        stray = lf.log_tags_outside(self.root, since="2026-12-01")
        self.assertEqual({t for t, _, _ in stray}, {"daily-checkin", "made_up_tag"})
        self.assertNotIn("old_stray_tag", {t for t, _, _ in stray})
        self.assertIn("old_stray_tag", {t for t, _, _ in lf.log_tags_outside(self.root, since="2026-01-01")})
        lookup = lf.topic_lookup(lf.vocabulary(self.root)[2])
        self.assertEqual(lf.nearest_topic("game_theory_v2", lookup), "decision-theory")
        self.assertEqual(lf.nearest_topic("sleeep", lookup), "sleep")
        self.assertEqual(lf.nearest_topic("calendar", lookup), "")

    def test_topics_and_aliases_are_valid_tags(self):
        valid = lf.valid_tags(self.root)
        for tag in ("decision-theory", "decision_theory", "game_theory", "functional-decision-theory", "philosophy", "sleep"):
            self.assertIn(lf.slug(tag), valid)
        self.assertNotIn("made_up_tag", valid)

    def test_needs_tags_covers_finished_project_overviews(self):
        self.assertTrue(lf.needs_tags("content/projects/zz_finished/workshop/overview_workshop.md"))
        self.assertFalse(lf.needs_tags("content/projects/zz_finished/workshop/session_ideas.md"))

    def test_derived_files_leave_the_library_scope(self):
        self.assertFalse(lf.SCOPES["library"]("content/projects/misc/garden/background/dump.md"))
        self.assertTrue(lf.SCOPES["research"]("content/projects/misc/garden/background/dump.md"))
        self.assertTrue(lf.SCOPES["library"]("content/projects/misc/garden/overview_garden.md"))

    def test_dead_pointers(self):
        Path(self.root, "content/positions/position_x.md").write_text(
            "---\nrelated:\n  - tensions_positions.md\n  - ../identity/gone.md\nsources:\n  - zources/processed/2026-12-08_chat_fdt.md\n---\n",
            encoding="utf-8")
        dead = lf.dead_pointers(["content/positions/position_x.md"], self.root)
        self.assertEqual(dead, ["content/positions/position_x.md (related): ../identity/gone.md"])


if __name__ == "__main__":
    unittest.main()
