"""Checks for bank parsing, SM-2 scheduling, the drill state machine, logging and paste import."""
import datetime as dt
import importlib.util
import json
from pathlib import Path
import random
import shutil
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
from urllib import error, request

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
SPEC = importlib.util.spec_from_file_location("interview_drill", TOOLS / "interview_drill.py")
drill = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(drill)
FIXTURES = Path(__file__).resolve().parent / "fixtures_interview_drill"


def verdict(score, **extra):
    base = {"score": score, "hit": [], "missed": ["the outcome, with a number"] if score < 3 else [],
            "traps": [], "delivery": [], "feedback": f"Feedback for {score}.", "model_answer": "I did X; result Y."}
    base.update(extra)
    return base


def settle(d):
    deadline = time.monotonic() + 3
    while d.busy and time.monotonic() < deadline:
        time.sleep(.01)
    if d.busy:
        raise AssertionError("grader thread did not finish")


class ParseTests(unittest.TestCase):
    def setUp(self):
        self.info = drill.load_bank(FIXTURES / "drill_bank_sample.md")
        self.cards = {c["id"]: c for c in self.info["cards"]}

    def test_cards_brief_and_title(self):
        self.assertEqual(list(self.cards), ["s-001", "s-002", "s-003", "s-004"])
        self.assertEqual(self.info["title"], "Sample round — drill bank")
        self.assertIn("30-minute hiring-manager", self.info["brief"])
        self.assertNotIn("Card headings", self.info["brief"])

    def test_full_card_fields(self):
        c = self.cards["s-001"]
        self.assertEqual(c["question"], "Why do you want this role?")
        self.assertEqual(c["variants"], ["What draws you to this job?", "Why now, and why here?"])
        self.assertEqual(c["tags"], ["motivation", "opener"])
        self.assertEqual(len(c["ingredients"]), 3)
        self.assertEqual(c["traps"][1], "opening with a disclaimer about the career change")
        self.assertEqual(c["reference"], "notes_sample.md §Motivation")

    def test_tolerant_of_missing_fields_multiline_q_and_other_separators(self):
        self.assertEqual(self.cards["s-002"]["question"],
                         "Tell me about a time you disagreed with a stakeholder and how you resolved it.")
        self.assertEqual(self.cards["s-002"]["tags"], ["behavioural", "conflict"])
        self.assertEqual(self.cards["s-002"]["traps"], ['"we" instead of "I"'])
        minimal = self.cards["s-003"]
        self.assertEqual((minimal["variants"], minimal["ingredients"], minimal["traps"]), ([], [], []))
        dash = self.cards["s-004"]
        self.assertEqual(dash["title"], "Dash separator card")
        self.assertEqual(len(dash["variants"]), 2)
        self.assertEqual(dash["ingredients"], ["the architecture in one sentence"])
        self.assertEqual((dash["priority"], minimal["priority"]), (1, drill.DEFAULT_PRIORITY))

    def test_duplicate_ids_rejected(self):
        with self.assertRaises(ValueError):
            drill.parse_bank("## a-1 · One\n**Q:** x\n## a-1 · Two\n**Q:** y\n")

    def test_reference_section_extracted(self):
        text = drill.reference_text(FIXTURES / "drill_bank_sample.md", self.cards["s-001"], FIXTURES)
        self.assertIn("payment systems", text)
        self.assertNotIn("Unrelated section", text)

    def test_reference_bold_label_section(self):
        text = "# Bank\n\n**Q1. First?**\n\nA: one\n\n**Q12. Twelfth?**\n\nA: twelve\n\n**Q13. Next**\n\n## Later\n"
        self.assertEqual(drill._section(text, "Q12"), "**Q12. Twelfth?**\n\nA: twelve")
        self.assertIn("A: one", drill._section(text, "Q1"))
        self.assertNotIn("twelve", drill._section(text, "Q1"))

    def test_sidecar_names_follow_bank(self):
        state, log, suffix = drill.bank_names(Path("x/drill_bank_hiring_manager.md"))
        self.assertEqual((state.name, log.name, suffix),
                         ("drill_state_hiring_manager.json", "drill_log_hiring_manager.md", "hiring_manager"))
        self.assertEqual(drill.bank_names(Path("questions_other.md"))[0].name, "drill_state_questions_other.json")


class ScheduleTests(unittest.TestCase):
    DAY = dt.date(2026, 9, 25)

    def test_sm2_moves(self):
        day = self.DAY
        e = drill.schedule({}, 3, day)
        self.assertEqual((e["interval"], e["due"], e["ease"], e["reps"]), (1, "2026-09-26", 2.5, 1))
        day += dt.timedelta(days=1)
        drill.schedule(e, 3, day)
        self.assertEqual((e["interval"], e["due"]), (3, "2026-09-29"))
        day += dt.timedelta(days=3)
        drill.schedule(e, 3, day)
        self.assertEqual(e["interval"], 8)  # 3 x 2.5
        day += dt.timedelta(days=8)
        drill.schedule(e, 2, day)  # hard: x1.2, ease drops
        self.assertEqual((e["interval"], e["ease"]), (10, 2.35))
        drill.schedule(e, 1, day)  # lapse
        self.assertEqual((e["interval"], e["reps"], e["lapses"], e["due"]), (1, 0, 1, str(day + dt.timedelta(days=1))))
        self.assertEqual(e["ease"], 2.15)
        self.assertEqual(e["attempts"], 5)

    def test_easy_early_late_and_cap(self):
        e = drill.schedule({}, 3, self.DAY, easy=True)
        self.assertEqual((e["interval"], e["ease"]), (3, 2.65))
        mature = {"interval": 20, "reps": 4, "ease": 2.5, "last_seen": "2026-09-20", "due": "2026-10-10"}
        drill.schedule(mature, 3, self.DAY)  # reviewed 5 days in: never shrinks
        self.assertEqual(mature["interval"], 21)
        late = {"interval": 10, "reps": 4, "ease": 2.0, "last_seen": "2026-09-05", "due": "2026-09-15"}
        drill.schedule(late, 3, self.DAY)  # 20 days elapsed: half the extra wait counts
        self.assertEqual(late["interval"], 30)
        big = {"interval": 50, "reps": 6, "ease": 3.0, "last_seen": "2026-08-06"}
        self.assertEqual(drill.schedule(big, 3, self.DAY)["interval"], drill.MAX_INTERVAL)
        legacy = drill.schedule({"box": 4, "due": "2026-09-25", "last_seen": "2026-09-21", "reps": 2}, 3, self.DAY)
        self.assertNotIn("box", legacy)
        self.assertEqual(legacy["interval"], 10)  # old box 4 = 4 days, x2.5

    def test_clean_pass(self):
        self.assertTrue(drill.clean_pass(verdict(3)))
        self.assertFalse(drill.clean_pass(verdict(3, delivery=["too long"])))
        self.assertFalse(drill.clean_pass(verdict(2)))

    def test_queue_order_due_then_new_then_cap(self):
        cards = drill.load_bank(FIXTURES / "drill_bank_sample.md")["cards"]
        state = {"cards": {"s-001": {"interval": 4, "due": "2026-09-20", "last_score": 3},
                           "s-002": {"interval": 1, "due": "2026-09-25", "last_score": 1},
                           "s-003": {"interval": 8, "due": "2026-10-01", "last_score": 3},
                           "gone": {"interval": 1, "due": "2026-09-01"}}, "sessions": []}
        ids = [c["id"] for c in drill.build_queue(cards, state, 10, on=self.DAY)]
        self.assertEqual(ids, ["s-002", "s-001", "s-004"])  # failed first, then overdue, then new
        self.assertEqual([c["id"] for c in drill.build_queue(cards, state, 2, on=self.DAY)], ["s-002", "s-001"])
        crammed = [c["id"] for c in drill.build_queue(cards, state, 10, cram=True, on=self.DAY)]
        self.assertEqual(crammed[-1], "s-003")
        state["cards"]["s-002"]["last_score"] = 3
        state["cards"]["s-002"]["due"] = "2026-09-23"
        ids = [c["id"] for c in drill.build_queue(cards, state, 10, on=self.DAY)]
        self.assertEqual(ids, ["s-002", "s-001", "s-004"])  # 2 days over on a 1-day interval beats 5 over on 4
        fresh = {"cards": {}, "sessions": []}
        self.assertEqual([c["id"] for c in drill.build_queue(cards, fresh, 10, on=self.DAY)],
                         ["s-004", "s-001", "s-002", "s-003"])  # priority 1 first, then bank order
        self.assertEqual([c["id"] for c in drill.build_queue(cards, state, 10, tag="motivation", on=self.DAY)], ["s-001"])

    def test_variant_avoids_last_one(self):
        card = {"question": "a", "variants": ["b"]}
        for seed in range(10):
            self.assertEqual(drill.pick_variant(card, {"last_variant": 0}, random.Random(seed)), (1, "b"))


class DrillTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        folder = self.root / "content" / "round"
        folder.mkdir(parents=True)
        for name in ("drill_bank_sample.md", "notes_sample.md"):
            shutil.copy(FIXTURES / name, folder / name)
        self.bank = folder / "drill_bank_sample.md"
        self.scores = []
        self.calls = []

        def grader(card, asked, answer, info, reference, provider, model, effort, root, previous):
            self.calls.append({"card": card["id"], "asked": asked, "answer": answer, "brief": info["brief"],
                               "reference": reference, "previous": previous})
            return verdict(self.scores.pop(0))
        self.d = drill.Drill(self.root, self.bank, max_cards=3, grader=grader, rng=random.Random(1))

    def tearDown(self):
        self.d.close()
        self.temp.cleanup()

    def answer(self, text, score):
        self.scores.append(score)
        self.d.answer(text)
        settle(self.d)

    def test_weak_answer_retry_requeue_and_log(self):
        first_id = self.d.card["card"]["id"]
        self.answer("We sort of did the thing.", 1)
        self.assertEqual(self.d.phase, "verdict")
        self.assertTrue(self.d.needs_retry())
        with self.assertRaises(ValueError):
            self.d.skip()
        self.answer("I led the migration and cut onboarding from 6 weeks to 2.", 3)
        self.assertEqual(self.d.phase, "retry_verdict")
        self.assertEqual(self.calls[-1]["previous"]["score"], 1)
        self.assertIn("30-minute", self.calls[0]["brief"])
        self.d.next()
        ids = [c["id"] for c in self.d.queue]
        self.assertEqual(ids.count(first_id), 2)  # re-queued once, later in the session
        state = json.loads((self.bank.parent / "drill_state_sample.json").read_text())
        self.assertEqual((state["cards"][first_id]["interval"], state["cards"][first_id]["lapses"]), (1, 1))
        self.assertEqual(state["cards"][first_id]["last_score"], 1)
        log = (self.bank.parent / "drill_log_sample.md").read_text()
        self.assertIn("We sort of did the thing.", log)
        self.assertIn("#### Retry", log)
        self.assertIn("I led the migration and cut onboarding from 6 weeks to 2.", log)
        self.assertIn("**Score: 1/3**", log)
        self.assertIn("new → every 1d, 1 lapse", log)
        self.assertEqual(log.count("## Session "), 1)

    def test_strong_answer_moves_on_without_retry_and_repeat_does_not_reschedule(self):
        self.answer("Strong answer.", 3)
        self.assertFalse(self.d.needs_retry())
        with self.assertRaises(ValueError):
            self.d.answer("another")
        self.d.next()
        self.answer("Weak.", 0)
        self.d.next()  # no retry: allowed, still re-queued
        weak_id = self.d.history[-1]["id"]
        while self.d.card["card"]["id"] != weak_id:
            self.d.skip()
        self.assertTrue(self.d.card["repeat"])
        self.answer("Better now.", 3)
        state = json.loads((self.bank.parent / "drill_state_sample.json").read_text())
        self.assertEqual(state["cards"][weak_id]["reps"], 0)  # repeat attempts do not promote
        self.assertEqual(state["cards"][weak_id]["attempts"], 1)
        self.assertIn("repeat in session", (self.bank.parent / "drill_log_sample.md").read_text())

    def test_pass_needs_no_provider_and_grader_failure_keeps_answer(self):
        self.d.pass_card()
        self.assertEqual(self.calls, [])
        self.assertEqual(self.d.first["verdict"]["score"], 0)
        self.assertTrue(self.d.needs_retry())
        self.d.grader = lambda *a: (_ for _ in ()).throw(ValueError("claude failed (exit 1): overloaded"))
        self.d.answer("My retry.")
        settle(self.d)
        self.assertEqual(self.d.phase, "verdict")
        self.assertIn("overloaded", self.d.error)
        self.assertEqual(self.d.pending_text, "My retry.")

    def test_finish_writes_daily_log_once(self):
        self.answer("Answer.", 2)
        summary = self.d.finish()
        self.d.finish()
        self.assertEqual(summary["attempts"], 1)
        logs = list((self.root / "daily_logs").glob("*.md"))
        self.assertEqual(len(logs), 1)
        self.assertEqual(logs[0].read_text().count("<!-- interview-drill:"), 1)
        status = drill.status(self.bank, self.root)
        self.assertEqual(status["unreviewed_sessions"], [self.d.id])

    def test_second_launcher_on_same_bank_refused(self):
        with self.assertRaises(ValueError):
            drill.Drill(self.root, self.bank, grader=lambda *a: verdict(3))

    def test_http_requires_token(self):
        server, url = drill.make_server(self.d)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        base, token = url.split("#")
        try:
            with self.assertRaises(error.HTTPError) as caught:
                request.urlopen(base + "state", timeout=3)
            self.assertEqual(caught.exception.code, 403)
            with request.urlopen(request.Request(base + "state", headers={"X-Chat-Token": token}), timeout=3) as r:
                state = json.load(r)
            self.assertEqual(state["phase"], "asking")
            self.assertNotIn("ingredients", json.dumps(state["card"]))  # no answer key leaked to the page
            for asset in ("", "drill.js", "drill.css", "base.css"):
                with request.urlopen(base + asset, timeout=3) as r:
                    self.assertEqual(r.status, 200)
        finally:
            server.shutdown()
            server.server_close()


class GraderAndPasteTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        shutil.copy(FIXTURES / "drill_bank_sample.md", self.root / "drill_bank_sample.md")
        self.bank = self.root / "drill_bank_sample.md"

    def tearDown(self):
        self.temp.cleanup()

    def test_grade_uses_shared_provider_and_parses_fenced_json(self):
        card = drill.load_bank(self.bank)["cards"][1]
        raw = "```json\n" + json.dumps(verdict(2, delivery=["we not I"])) + "\n```"
        with patch.object(drill.lc, "complete", return_value=raw) as complete:
            v = drill.grade(card, card["question"], "word " * 400, {"brief": "BRIEF"}, "", "claude", "sonnet", "low", self.root)
        packet, messages = complete.call_args.args[0], complete.call_args.args[1]
        self.assertEqual((packet["provider"], packet["model"]), ("claude", "sonnet"))
        self.assertIn("BRIEF", packet["context"])
        payload = json.loads(messages[0]["content"])
        self.assertEqual(payload["traps"], ['"we" instead of "I"'])
        self.assertEqual(v["score"], 2)
        self.assertIn("too long", v["delivery"])  # added deterministically past the word limit

    def test_bad_verdict_raises(self):
        for raw in ("no json here", '{"score": 7}', '{"feedback": "x"}'):
            with self.assertRaises(ValueError):
                drill.parse_verdict(raw, {})

    def test_export_then_import_round_trip(self):
        prompt = drill.export_prompt(self.bank, self.root, max_cards=2)
        self.assertIn("s-001", prompt)
        self.assertNotIn("s-003", prompt)
        self.assertIn("drill-results", prompt)
        chat = ("Great session.\n```drill-results\n" + json.dumps({"results": [
            {"id": "s-001", "asked": "What draws you to this job?", "answer": "Because payments.", "score": 1,
             "feedback": "Too thin.", "model_answer": "I built...", "retry_answer": "I built payment systems.",
             "retry_score": 3, "retry_feedback": "Fixed."},
            {"id": "s-002", "answer": "I pushed back.", "score": 3},
            {"id": "s-001", "answer": "Again, better.", "score": 3},
            {"id": "nope", "answer": "x", "score": 2}]}) + "\n```\n")
        result = drill.import_results(self.bank, self.root, chat)
        self.assertEqual((result["imported"], result["skipped"]), (3, ["nope"]))
        state = json.loads((self.root / "drill_state_sample.json").read_text())
        self.assertEqual(state["cards"]["s-001"]["lapses"], 1)  # first occurrence schedules, repeat does not
        self.assertEqual(state["cards"]["s-001"]["reps"], 0)
        self.assertEqual(state["cards"]["s-002"]["reps"], 1)
        log = (self.root / "drill_log_sample.md").read_text()
        self.assertIn("Asked (variant 1): What draws you to this job?", log)
        self.assertIn("I built payment systems.", log)
        self.assertIn("Source: import-results", log)


if __name__ == "__main__":
    unittest.main()
