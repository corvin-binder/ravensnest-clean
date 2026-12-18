"""notify_failure.py and the failure paths of nightly_review.sh, against a local stand-in for Telegram."""
import http.server
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / ".claude/vps/notify_failure.py"
NIGHTLY = ROOT / ".claude/vps/nightly_review.sh"
spec = importlib.util.spec_from_file_location("notify_failure", SCRIPT)
nf = importlib.util.module_from_spec(spec)
spec.loader.exec_module(nf)


class Stub(http.server.BaseHTTPRequestHandler):
    sent = []

    def do_POST(self):  # noqa: N802
        self.sent.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'{"ok": true, "result": {}}')

    def log_message(self, *args):
        pass


class NotifyTest(unittest.TestCase):
    def setUp(self):
        Stub.sent = []
        self.server = http.server.HTTPServer(("127.0.0.1", 0), Stub)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.bridge = base / "bridge"
        self.bridge.mkdir()
        (self.bridge / ".env").write_text('TELEGRAM_BOT_TOKEN="1:abc"\nALLOWED_USERS=42,43\n')
        self.env = {**os.environ, "RAVENSNEST_BRIDGE": str(self.bridge), "RAVENSNEST_ALERT_STAMPS": str(base / "stamps"),
                    "RAVENSNEST_TELEGRAM_API": f"http://127.0.0.1:{self.server.server_port}"}

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.tmp.cleanup()

    def run_script(self, *args):
        return subprocess.run([sys.executable, str(SCRIPT), *args], env=self.env, capture_output=True, text=True, timeout=60)

    def test_sends_to_the_first_allowed_user(self):
        out = self.run_script("The 03:00 run", "review: exit 1: OAuth session expired and could not be refreshed")
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(Stub.sent[0]["chat_id"], 42)
        self.assertIn("run /login", Stub.sent[0]["text"])

    def test_one_message_per_key_in_the_window(self):
        for _ in range(2):
            self.assertEqual(self.run_script("Sync", "x", "--key", "ravensnest-sync.service", "--every", "12").returncode, 0)
        self.assertEqual(len(Stub.sent), 1)

    def test_dry_run_sends_and_records_nothing(self):
        out = self.run_script("The 03:00 run", "You've hit your 5-hour limit", "--dry-run")
        self.assertIn("next night picks up", out.stdout)
        self.assertEqual(Stub.sent, [])
        self.assertFalse(Path(self.env["RAVENSNEST_ALERT_STAMPS"]).exists())

    def test_missing_token_fails_without_printing_secrets(self):
        (self.bridge / ".env").write_text("ALLOWED_USERS=42\n")
        out = self.run_script("The 03:00 run", "x")
        self.assertEqual(out.returncode, 1)
        self.assertIn("no bot token", out.stderr)

    def test_unknown_reason_is_sent_as_it_is(self):
        self.assertEqual(nf.compose("The 03:00 run", ["review: odd"]), "⚠️ The 03:00 run failed.\n- review: odd")

    def nightly(self, claude, pull="exit 0", retry="", pending=None):
        """The real nightly script in a scratch repo, with stand-ins for claude and the pull and sync hooks."""
        repo = Path(self.tmp.name) / "repo"
        bin_dir = Path(self.tmp.name) / "bin"
        bin_dir.mkdir()
        (repo / ".claude/vps").mkdir(parents=True)
        (repo / ".claude/hooks").mkdir(parents=True)
        (repo / "_log/nightly_review").mkdir(parents=True)
        (repo / "_prompts").mkdir()
        (repo / "_prompts/protocol_outreach.md").write_text("# Outreach\n")  # the outreach step runs only when it exists
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        (repo / ".claude/vps/notify_failure.py").write_text(SCRIPT.read_text())
        text = NIGHTLY.read_text()
        # Only what ties the script to the box: its PATH and the lock of the real run (the bridge
        # folder comes from RAVENSNEST_BRIDGE in the environment).
        for old, new in (("export PATH=", f"export PATH={bin_dir}:"),
                         ("/tmp/ravensnest-nightly.lock", f"{self.tmp.name}/lock"), ("pgrep -f", "false")):
            self.assertIn(old, text)
            text = text.replace(old, new)
        script = Path(self.tmp.name) / "nightly.sh"
        script.write_text(text)
        stubs = [(bin_dir / "claude", claude)]
        if not shutil.which("flock"):  # util-linux, absent on macOS: a lock that is always free
            stubs.append((bin_dir / "flock", "exit 0"))
        for path, body in (*stubs, (repo / ".claude/hooks/vps-pull.sh", pull),
                           (repo / ".claude/hooks/vps-sync.sh", "exit 0")):
            path.write_text(f"#!/bin/bash\n{body}\n")
            path.chmod(0o755)
        self.pending = repo / ".git/ravensnest-nightly-pending"
        if pending is not None:
            self.pending.write_text(pending)
        env = {**self.env, "RAVENSNEST_REPO": str(repo), "NIGHTLY_RETRY": retry}
        return subprocess.run(["bash", str(script)], env=env, capture_output=True, text=True, timeout=60)

    def test_nightly_reports_every_failed_step_in_one_message(self):
        self.nightly("echo 'Failed to authenticate: OAuth session expired and could not be refreshed'; exit 1")
        self.assertEqual(len(Stub.sent), 1)
        text = Stub.sent[0]["text"]
        for part in ("review: ended without finishing (exit 1): Failed to authenticate", "desk handoffs: exit 1",
                     "outreach curation: exit 1", "/login"):
            self.assertIn(part, text)

    def test_nightly_reports_a_failed_pull(self):
        out = self.nightly("exit 0", pull="echo 'pull: conflict in todo.md'; exit 3")
        self.assertEqual(out.returncode, 1)
        self.assertEqual(len(Stub.sent), 1)
        self.assertIn("pull failed (exit 3), so nothing ran tonight: pull: conflict in todo.md", Stub.sent[0]["text"])

    def test_nightly_is_silent_when_all_went_well(self):
        mark = "echo \"{\\\"last_run\\\": \\\"$(date +%s%N)\\\"}\" > _log/nightly_review/state_nightly_review.json"
        self.nightly(mark)
        self.assertEqual(Stub.sent, [])

    def test_an_empty_window_leaves_the_steps_to_the_second_run(self):
        self.nightly("echo \"You've hit your 5-hour limit\"; exit 1")
        self.assertEqual(Stub.sent, [])
        self.assertEqual(self.pending.read_text().split(), ["review", "handoffs", "outreach"])

    def test_the_second_run_does_only_what_was_left(self):
        out = self.nightly("echo odd; exit 1", retry="1", pending="outreach\n")
        self.assertIn("second run for: outreach", out.stdout)
        self.assertNotIn("desk handoffs", out.stdout)
        self.assertEqual(len(Stub.sent), 1)
        self.assertIn("outreach curation: exit 1", Stub.sent[0]["text"])
        self.assertFalse(self.pending.exists())

    def test_the_second_run_ends_at_once_when_nothing_was_left(self):
        out = self.nightly("exit 1", retry="1")
        self.assertEqual((out.returncode, out.stdout, Stub.sent), (0, "", []))


if __name__ == "__main__":
    unittest.main()
