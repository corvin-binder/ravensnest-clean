"""Behavioral checks for capture, retries, provider isolation, and local HTTP access."""
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
from urllib import error, request

SPEC = importlib.util.spec_from_file_location("local_conversation", Path(__file__).resolve().parents[1] / "local_conversation.py")
chat = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(chat)

PACKET = {"title": "Practice / interview", "provider": "codex", "model": "gpt-5.6-luna",
          "instructions": "Ask one question at a time.", "context": "A synthetic candidate.", "effort": "low"}


def settle(session):
    deadline = time.monotonic() + 3
    while session.busy and time.monotonic() < deadline:
        time.sleep(.01)
    if session.busy:
        raise AssertionError("Reply worker did not finish")


class ConversationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.session = chat.Session(self.root, packet=dict(PACKET))

    def tearDown(self):
        self.session.close()
        self.temp.cleanup()

    def test_retry_preserves_one_user_message_and_full_authorship(self):
        with patch.object(chat, "complete", side_effect=[ValueError("Try again"), "What did you learn?"]):
            self.session.send("A practice answer with <script>markup</script>.")
            settle(self.session)
            self.assertTrue(self.session.data["awaiting_reply"])
            self.assertEqual(self.session.error, "Try again")
            self.session.send(retry=True)
            settle(self.session)
        self.assertEqual([m["role"] for m in self.session.data["messages"]], ["user", "assistant"])
        source = self.session.finish()
        self.assertEqual(self.session.finish(), source)
        transcript = (self.root / source).read_text()
        self.assertIn("A practice answer with <script>markup</script>.", transcript)
        self.assertIn("### User", transcript)
        self.assertIn("### Assistant", transcript)
        self.assertEqual(self.session.data["status"], "ended")
        logs = list((self.root / "daily_logs").glob("*.md"))
        self.assertEqual(len(logs), 1)
        self.assertEqual(logs[0].read_text().count("<!-- local-conversation:"), 1)

    def test_recovery_after_export_before_status_write(self):
        with patch.object(self.session, "log_source", side_effect=OSError("Disk unavailable")):
            with self.assertRaises(OSError):
                self.session.finish()
        source = self.session.data["source"]
        self.assertTrue((self.root / source).exists())
        self.assertFalse(self.session.done.is_set())
        self.session.finish()
        self.assertEqual(len(list((self.root / "content/zources").glob("*.md"))), 1)
        self.assertTrue(self.session.done.is_set())

    def test_busy_cannot_end_and_kickoff_is_not_user_testimony(self):
        wait = threading.Event()
        def completion(*args):
            wait.wait(2)
            return "Tell me about yourself."
        with patch.object(chat, "complete", side_effect=completion):
            self.session.send("Start now", author="main-agent")
            with self.assertRaises(ValueError):
                self.session.finish()
            wait.set()
            settle(self.session)
        self.assertIn("Main-agent kickoff", (self.root / self.session.finish()).read_text())

    def test_only_one_launcher_can_write_a_session(self):
        with self.assertRaises(ValueError):
            chat.Session(self.root, self.session.data["id"])

    def test_reopen_and_ingestion_handoff_after_source_move(self):
        with patch.object(chat, "complete", return_value="Practice feedback"):
            self.session.send("My practice answer")
            settle(self.session)
        session_id = self.session.data["id"]
        self.session.close()
        self.session = chat.Session(self.root, session_id)
        self.assertEqual(self.session.data["messages"][0]["content"], "My practice answer")
        source = self.root / self.session.finish()
        self.session.close()
        final = source.parent / "processed" / source.name
        final.parent.mkdir()
        source.rename(final)
        try:
            with patch.object(sys, "argv", ["local_conversation.py", "--root", str(self.root), "mark-ingested",
                                           "--session", session_id, "--source", str(final.relative_to(self.root))]):
                chat.main()
            with patch.object(sys, "argv", ["local_conversation.py", "--root", str(self.root), "pending"]), patch("sys.stdout", new_callable=io.StringIO) as output:
                chat.main()
                self.assertEqual(json.loads(output.getvalue()), [])
        finally:
            self.session = chat.Session(self.root, session_id)
        self.assertEqual(self.session.data["status"], "ingested")

    def test_context_overflow_refuses_before_any_provider_call(self):
        packet = dict(PACKET, context="x" * chat.LIMIT)
        with patch.object(subprocess, "run") as run:
            with self.assertRaises(ValueError):
                chat.complete(packet, [{"role": "user", "content": "Hello"}], self.root)
            run.assert_not_called()

    def test_codex_uses_subscription_and_preserves_multi_turn_history(self):
        seen = {}
        def run(command, **kwargs):
            seen.update(command=command, **kwargs)
            seen["instructions"] = (kwargs["cwd"] / "instructions_local_conversation.txt").read_text()
            return subprocess.CompletedProcess(command, 0, json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": "Next question"}}), "")
        messages = [{"role": "user", "content": "One"}, {"role": "assistant", "content": "Two"}, {"role": "user", "content": "Three"}]
        with patch.dict(os.environ, {"OPENAI_API_KEY": "do-not-use"}), patch.object(subprocess, "run", side_effect=run):
            answer = chat.complete(PACKET, messages, self.root)
        self.assertEqual(answer, "Next question")
        self.assertNotIn("OPENAI_API_KEY", seen["env"])
        self.assertNotEqual(seen["cwd"], self.root)
        self.assertIn("--ignore-user-config", seen["command"])
        self.assertIn("features.shell_tool=false", seen["command"])
        self.assertIn("read-only", seen["command"])
        self.assertIn(PACKET["context"], seen["instructions"])
        self.assertEqual([m["content"] for m in json.loads(seen["input"])["conversation"]], ["One", "Two", "Three"])

    def test_claude_uses_safe_mode_not_bare_and_no_tools(self):
        with patch.object(subprocess, "run", return_value=subprocess.CompletedProcess([], 0, '{"result":"Hello"}', "")) as run:
            answer = chat.complete(dict(PACKET, provider="claude", model="sonnet"), [{"role": "user", "content": "Hi"}], self.root)
        command = run.call_args.args[0]
        self.assertEqual(answer, "Hello")
        self.assertIn("--safe-mode", command)
        self.assertNotIn("--bare", command)
        self.assertEqual(command[command.index("--tools") + 1], "")

    def test_openrouter_keeps_secret_server_side_and_uses_roles(self):
        seen = {}
        def open_url(req, **kwargs):
            seen["request"] = req
            return io.BytesIO(b'{"choices":[{"message":{"content":"Hello"},"finish_reason":"stop"}]}')
        with patch.dict(os.environ, {"OPENROUTER_API_KEY": "test-secret"}), patch.object(request, "urlopen", side_effect=open_url):
            result = chat.complete(dict(PACKET, provider="openrouter", model="test/model"), [{"role": "user", "author": "main-agent", "content": "Start"}], self.root)
        self.assertEqual(result, "Hello")
        payload = json.loads(seen["request"].data)
        self.assertEqual(payload["messages"][0]["role"], "system")
        self.assertIn("Main-agent kickoff", payload["messages"][1]["content"])
        self.assertNotIn("test-secret", seen["request"].data.decode())
        self.assertEqual(seen["request"].headers["Authorization"], "Bearer test-secret")

    def test_http_requires_token_and_local_origin_and_can_end(self):
        server, url = chat.make_server(self.session)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        base, token = url.split("#")
        def call(path, body=None, **headers):
            req = request.Request(base + path, data=None if body is None else json.dumps(body).encode(), headers=headers)
            return request.urlopen(req, timeout=3)
        try:
            with self.assertRaises(error.HTTPError) as caught:
                call("state")
            self.assertEqual(caught.exception.code, 403)
            with self.assertRaises(error.HTTPError):
                call("end", {}, **{"X-Chat-Token": token, "Origin": "https://unrelated.example"})
            with self.assertRaises(error.HTTPError):
                call("state", **{"X-Chat-Token": token, "Host": "unrelated.example"})
            with call("state", **{"X-Chat-Token": token}) as response:
                state = json.load(response)
                self.assertNotIn("context", state)
                self.assertEqual(state["status"], "active")
            with call("end", {}, **{"X-Chat-Token": token}) as response:
                self.assertEqual(json.load(response)["status"], "ended")
            with call("") as response:
                self.assertIn("frame-ancestors 'none'", response.headers["Content-Security-Policy"])
        finally:
            server.shutdown()
            server.server_close()


class FakeClaude:
    """Stands in for `subprocess.Popen` of a Brutus run: records each call, answers with JSON."""
    calls = []

    def __init__(self, cmd, **kwargs):
        prompt_file = Path(cmd[cmd.index("--system-prompt-file") + 1])
        FakeClaude.calls.append({"cmd": cmd, "env": kwargs["env"], "cwd": kwargs["cwd"],
                                 "system": prompt_file.read_text(), "prompt_file": prompt_file})
        self.returncode, self.pid = 0, 0

    def communicate(self, prompt=None, timeout=None):
        FakeClaude.calls[-1]["input"] = prompt
        n = len(FakeClaude.calls)
        return json.dumps({"result": f"Answer {n}", "session_id": "sess-1", "is_error": False}), ""


class BrutusDeskTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        folder = self.root / "_steward"
        folder.mkdir()
        (self.root / "_prompts").mkdir()
        for name, text in {"prompt_steward.md": "You are Brutus, the steward.", "soul_steward.md": "I am Brutus.",
                           "commitments_steward.md": "1. Nothing hidden.", "positions_steward.md": "No unread folder.",
                           "conversations_steward.md": ""}.items():
            (folder / name).write_text(f"---\ntitle: x\n---\n\n{text}\n")
        (self.root / "_prompts" / "persona_brutus.md").write_text("---\ntitle: v\n---\n\nBlunt before gentle.\n")
        self.st = chat.steward_module()
        FakeClaude.calls = []
        self.session = chat.BrutusSession(self.root, "fable", "high")

    def tearDown(self):
        self.session.close()
        self.temp.cleanup()

    def turn(self, text):
        with patch.object(subprocess, "Popen", FakeClaude), patch.dict(os.environ, {"ANTHROPIC_API_KEY": "no"}):
            self.session.send(text)
            settle(self.session)
        return FakeClaude.calls[-1]

    def test_first_and_resumed_turn_commands_and_both_sides_logged(self):
        self.st.append(self.root, "user", "telegram", "Earlier on the phone.")
        self.assertEqual(self.session.public()["messages"][0]["content"], "Earlier on the phone.")
        first = self.turn("Hello at the desk.")
        cmd = first["cmd"]
        self.assertNotIn("--safe-mode", cmd)
        self.assertNotIn("--tools", cmd)
        self.assertNotIn("--resume", cmd)
        self.assertEqual(cmd[cmd.index("--model") + 1], "fable")
        self.assertEqual(cmd[cmd.index("--effort") + 1], "high")
        self.assertEqual(cmd[cmd.index("--max-turns") + 1], "200")
        self.assertEqual(cmd[cmd.index("--allowedTools") + 1], self.st.TOOLS)
        self.assertEqual(first["env"]["RAVENSNEST_STEWARD_SEAT"], "desk")
        self.assertNotIn("ANTHROPIC_API_KEY", first["env"])
        self.assertEqual(Path(first["cwd"]), self.root)
        self.assertIn("Earlier on the phone.", first["system"])
        self.assertNotIn("Hello at the desk.", first["system"])
        self.assertEqual(first["input"], "Hello at the desk.")
        self.assertFalse(first["prompt_file"].exists())
        entries = self.st.open_conversation(self.root)["entries"]
        self.assertEqual([(e["speaker"], e["seat"], e["text"]) for e in entries],
                         [("User", "telegram", "Earlier on the phone."), ("User", "desk", "Hello at the desk."),
                          ("Brutus", "desk", "Answer 1")])
        self.assertEqual(self.session.data["session"], "sess-1")
        self.assertEqual(self.session.data["cursor"], self.st.count(self.root))
        second = self.turn("And now?")
        self.assertEqual(second["cmd"][second["cmd"].index("--resume") + 1], "sess-1")
        self.assertEqual(second["input"], "And now?")   # nothing said elsewhere meanwhile

    def test_resumed_turn_carries_what_was_said_elsewhere(self):
        self.turn("First.")
        self.st.append(self.root, "user", "telegram", "Said on the phone in between.")
        call = self.turn("Back at the desk.")
        self.assertIn("--resume", call["cmd"])
        self.assertIn("Said on the phone in between.", call["input"])
        self.assertTrue(call["input"].endswith("Back at the desk."))
        self.assertNotIn("First.", call["input"])

    def test_failed_run_still_logs_the_message_and_shows_the_error(self):
        class Failing(FakeClaude):
            def communicate(self, prompt=None, timeout=None):
                self.returncode = 1
                return json.dumps({"is_error": True, "result": "usage limit reached"}), ""
        with patch.object(subprocess, "Popen", Failing):
            self.session.send("Are you there?")
            settle(self.session)
        self.assertIn("usage limit reached", self.session.error)
        entries = self.st.open_conversation(self.root)["entries"]
        self.assertEqual([(e["speaker"], e["text"]) for e in entries], [("User", "Are you there?")])
        self.assertIsNone(self.session.data["session"])

    def test_new_closes_the_conversation_and_drops_the_session(self):
        self.turn("Topic one.")
        with patch.object(self.st, "digest", return_value=(1, "wrote one digest")) as digest:
            with patch.object(subprocess, "Popen", FakeClaude):
                self.session.send("/new")
            deadline = time.monotonic() + 3
            while self.session.notice.endswith("…") and time.monotonic() < deadline:
                time.sleep(.01)
        digest.assert_called_once_with(self.root, latest=True)
        self.assertEqual(self.session.notice, "Digest written.")
        self.assertIsNone(self.session.data["session"])
        self.assertEqual(self.session.public()["messages"], [])
        self.assertEqual(len(self.st.conversations(self.root)), 2)
        state = json.loads((self.root / ".local_conversations" / "steward" / "desk.json").read_text())
        self.assertIsNone(state["session"])
        call = self.turn("Something else entirely.")
        self.assertNotIn("--resume", call["cmd"])
        self.assertNotIn("Topic one.", call["system"].split("## The conversation that is open now")[1])

    def test_a_conversation_ended_elsewhere_starts_a_fresh_session(self):
        self.turn("Desk topic.")
        self.st.close(self.root, "telegram")
        call = self.turn("New thing.")
        self.assertNotIn("--resume", call["cmd"])

    def test_nothing_is_written_for_ingestion(self):
        self.turn("Hello.")
        self.assertFalse((self.root / "content").exists())
        self.assertFalse((self.root / "daily_logs").exists())


class BrutusAbsentTests(unittest.TestCase):
    def test_refuses_without_a_steward(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(ValueError) as caught:
                chat.BrutusSession(Path(temp), "fable", "high")
            self.assertIn("keeps no steward", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
