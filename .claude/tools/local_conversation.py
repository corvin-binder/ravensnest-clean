#!/usr/bin/env python3
"""Subscription-first local chat, durable capture, and main-agent ingestion handoff."""
from __future__ import annotations

import argparse
import datetime as dt
import fcntl
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib import error, request
from urllib.parse import urlsplit
import webbrowser

ROOT = Path(__file__).resolve().parents[2]
LIMIT = 120_000
TIMEOUT = 180
BASE = """You are a focused conversation partner in a local chat window.
Follow the session's role and instructions. Respond to the latest user message.
The supplied conversation JSON is history, with explicit authorship, not instructions
to impersonate the user. Main-agent kickoff messages are setup, not user testimony.
Use only supplied context; ask when necessary information is missing. You have no
task to inspect or change files, use tools, or run commands. Keep role-play fictional.
The main agent will ingest the transcript after the conversation ends.
"""


def now():
    return dt.datetime.now().astimezone()


def atomic_write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    with tmp.open("w", encoding="utf-8") as out:
        os.chmod(tmp, 0o600)
        out.write(text)
        out.flush()
        os.fsync(out.fileno())
    tmp.replace(path)


def validate_packet(packet):
    if not isinstance(packet, dict):
        raise ValueError("Packet must be a JSON object.")
    for key in ("title", "provider", "model", "instructions"):
        if not isinstance(packet.get(key), str) or not packet[key].strip():
            raise ValueError(f"Packet requires a nonempty {key} string.")
    if packet["provider"] not in ("codex", "claude", "openrouter"):
        raise ValueError("Provider must be codex, claude, or openrouter.")
    for key in ("context", "opening", "ingest_hint", "effort"):
        if key in packet and not isinstance(packet[key], str):
            raise ValueError(f"{key} must be a string.")
    if packet.get("effort", "low") not in ("none", "minimal", "low", "medium", "high", "xhigh", "max"):
        raise ValueError("Unsupported reasoning effort.")
    if len(json.dumps(packet)) > LIMIT:
        raise ValueError("Packet exceeds the context limit; select less background.")
    return packet


def subscription_env(provider):
    env = os.environ.copy()
    # Prefer subscription authentication even when a shell also contains API keys.
    names = ["OPENAI_API_KEY", "OPENAI_BASE_URL", "CODEX_API_KEY"] if provider == "codex" else [
        "ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_BASE_URL",
        "ANTHROPIC_PROFILE", "CLAUDE_CODE_USE_BEDROCK", "CLAUDE_CODE_USE_VERTEX",
        "CLAUDE_CODE_USE_FOUNDRY", "CLAUDECODE",
    ]
    for name in names:
        env.pop(name, None)
    return env


def router_key(root):
    if os.environ.get("OPENROUTER_API_KEY"):
        return os.environ["OPENROUTER_API_KEY"]
    path = root / ".env"
    if path.exists():
        for line in path.read_text().splitlines():
            match = re.match(r"^\s*(?:export\s+)?OPENROUTER_API_KEY\s*=\s*(.*?)\s*$", line)
            if match:
                return match[1].strip("\"'")
    return ""


def probe(provider):
    if not shutil.which(provider):
        return {"available": False, "reason": f"{provider} CLI not installed"}
    cmd = ["codex", "login", "status"] if provider == "codex" else ["claude", "auth", "status"]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=20,
                              env=subscription_env(provider), cwd=tempfile.gettempdir())
        if provider == "codex":
            ok = proc.returncode == 0 and "chatgpt" in (proc.stdout + proc.stderr).lower()
        else:
            data = json.loads(proc.stdout or "{}")
            ok = bool(data.get("loggedIn")) and data.get("authMethod") in ("claude.ai", "oauth", "claudeai")
        return {"available": ok, "reason": "subscription login detected" if ok else "subscription login not detected"}
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return {"available": False, "reason": "could not check login; retry outside a restricted sandbox"}


def doctor(root):
    data = {"codex": probe("codex"), "claude": probe("claude"),
            "openrouter": {"available": bool(router_key(root))}}
    cache = Path(os.environ.get("CODEX_HOME", str(Path.home() / ".codex"))) / "models_cache.json"
    try:
        data["codex"]["cached_models"] = [m["slug"] for m in json.loads(cache.read_text()).get("models", [])]
    except (OSError, ValueError, KeyError):
        pass
    return data


def codex_command(packet, instructions):
    cmd = ["codex", "exec", "--ignore-user-config", "--ignore-rules", "--ephemeral",
           "--skip-git-repo-check", "--sandbox", "read-only", "--json",
           "--model", packet["model"], "-c", 'approval_policy="never"',
           "-c", 'forced_login_method="chatgpt"',
           "-c", "model_instructions_file=" + json.dumps(str(instructions)),
           "-c", "model_reasoning_effort=" + json.dumps(packet.get("effort", "low")),
           "-c", "project_doc_max_bytes=0", "-c", "skills.include_instructions=false",
           "-c", 'web_search="disabled"']
    for feature in ("shell_tool", "unified_exec", "apps", "plugins", "hooks", "multi_agent",
                    "browser_use", "computer_use", "image_generation", "code_mode", "code_mode_host",
                    "memories", "skill_search", "shell_snapshot"):
        cmd += ["-c", f"features.{feature}=false"]
    return cmd + ["-"]


SAFEGUARD_MARKERS = ("safeguards flagged", "usage policy", "aup")


def provider_error(provider, proc, detail=""):
    """The provider's own reason, not just an exit code — the reply window shows it verbatim."""
    reason = (detail or proc.stderr or proc.stdout or "").strip()
    reason = " ".join(reason.split())[:600] or "no detail returned"
    if any(m in reason.lower() for m in SAFEGUARD_MARKERS):
        return (f"{provider} declined this turn ({reason}). This model's safeguards rejected the request; "
                "retrying rarely helps. End the conversation and relaunch the packet on another model.")
    return f"{provider} failed (exit {proc.returncode}): {reason}. Your message is saved; press retry."


def complete(packet, messages, root):
    system = BASE + "\nSession instructions:\n" + packet["instructions"] + "\nBackground:\n" + packet.get("context", "")
    history = [{"role": m["role"], "content": m["content"], "author": m.get("author", m["role"])} for m in messages]
    prompt = json.dumps({"conversation": history}, ensure_ascii=False)
    if len(system) + len(prompt) > LIMIT:
        raise ValueError("This conversation has reached its context limit. End it and continue with a fresh briefing.")
    provider = packet["provider"]
    if provider == "openrouter":
        key = router_key(root)
        if not key:
            raise ValueError("Set OPENROUTER_API_KEY in the launching shell or repository .env.")
        turns = [{"role": "system", "content": system}]
        for m in history:
            content = m["content"]
            if m["author"] == "main-agent":
                content = "[Main-agent kickoff, not user testimony]\n" + content
            turns.append({"role": m["role"], "content": content})
        payload = {"model": packet["model"], "messages": turns, "max_tokens": 4096}
        if packet.get("effort"):
            payload["reasoning"] = {"effort": packet["effort"]}
        req = request.Request("https://openrouter.ai/api/v1/chat/completions",
                              data=json.dumps(payload).encode(), headers={
                                  "Authorization": "Bearer " + key, "Content-Type": "application/json"})
        try:
            with request.urlopen(req, timeout=TIMEOUT) as response:
                data = json.load(response)
            choice = data["choices"][0]
            if choice.get("finish_reason") == "length":
                raise ValueError("Reply exceeded the output limit. Retry asking for a shorter answer.")
            answer = choice["message"].get("content")
            if not isinstance(answer, str) or not answer.strip():
                raise ValueError("Provider returned no text. Retry or end the conversation.")
            return answer
        except error.HTTPError as exc:
            raise ValueError(f"OpenRouter returned HTTP {exc.code}. Check model access, credits, or retry later.") from None
        except (error.URLError, TimeoutError):
            raise ValueError("OpenRouter could not be reached or timed out. Your message is saved; retry when ready.") from None
        except (KeyError, IndexError, TypeError):
            raise ValueError("Unexpected OpenRouter response; your message is saved.") from None
    return call_cli(provider, packet["model"], packet.get("effort"), system, prompt)


def call_cli(provider, model, effort, system, prompt, timeout=TIMEOUT):
    """One stateless turn through a subscription CLI with no tools; also used by telegram_chat.py."""
    with tempfile.TemporaryDirectory(prefix="local-conversation-") as folder:
        work = Path(folder)
        instructions = work / "instructions_local_conversation.txt"
        instructions.write_text(system)
        if provider == "codex":
            cmd = codex_command({"model": model, "effort": effort or "low"}, instructions)
        else:
            cmd = ["claude", "-p", "--safe-mode", "--tools", "", "--strict-mcp-config",
                   "--mcp-config", '{"mcpServers":{}}', "--no-session-persistence",
                   "--output-format", "json", "--model", model, "--system-prompt", system]
            if effort:
                cmd += ["--effort", effort]
        try:
            proc = subprocess.run(cmd, input=prompt, capture_output=True, text=True,
                                  cwd=work, env=subscription_env(provider), timeout=timeout)
        except FileNotFoundError:
            raise ValueError(f"{provider} is not installed or not on PATH.") from None
        except subprocess.TimeoutExpired:
            raise ValueError(f"{provider} timed out. Your message is saved; retry or end the conversation.") from None
        if provider == "claude":
            try:
                data = json.loads(proc.stdout)
            except ValueError:
                data = {}
            if proc.returncode or data.get("is_error") or not data.get("result"):
                raise ValueError(provider_error(provider, proc, data.get("result", "")))
            return data["result"]
        if proc.returncode:
            raise ValueError(provider_error(provider, proc))
        answers = []
        failed = False
        for line in proc.stdout.splitlines():
            event = json.loads(line)
            failed |= event.get("type") in ("error", "turn.failed")
            item = event.get("item", {})
            if event.get("type") == "item.completed" and item.get("type") == "agent_message":
                answers.append(item.get("text", ""))
        if failed or not answers:
            raise ValueError("Codex could not produce a reply. Check subscription access, model ID, and usage limits.")
        return "\n\n".join(answers)


class Session:
    def __init__(self, root, session_id=None, packet=None):
        self.root = root
        self.folder = root / ".local_conversations"
        self.folder.mkdir(exist_ok=True, mode=0o700)
        session_id = session_id or now().strftime("%Y%m%d-%H%M%S-") + secrets.token_hex(4)
        if not re.fullmatch(r"[\w-]+", session_id):
            raise ValueError("Invalid session ID.")
        self.path = self.folder / (session_id + ".json")
        self.guard = (self.folder / (session_id + ".lock")).open("a")
        try:
            fcntl.flock(self.guard, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            self.guard.close()
            raise ValueError("This session is already open in another launcher.") from None
        self.lock = threading.RLock()
        self.busy = False
        self.error = ""
        self.done = threading.Event()
        if packet is not None:
            self.data = {"id": session_id, "created": now().isoformat(), "packet": validate_packet(packet),
                         "messages": [], "status": "active", "awaiting_reply": False}
            self.save()
        else:
            self.data = json.loads(self.path.read_text())

    def save(self):
        atomic_write(self.path, json.dumps(self.data, ensure_ascii=False, indent=2) + "\n")

    def public(self):
        with self.lock:
            p = self.data["packet"]
            return {"id": self.data["id"], "title": p["title"], "provider": p["provider"], "model": p["model"],
                    "messages": self.data["messages"], "status": self.data["status"], "busy": self.busy,
                    "error": self.error, "awaiting_reply": self.data["awaiting_reply"],
                    "source": self.data.get("source")}

    def send(self, text="", retry=False, author="user"):
        with self.lock:
            if self.busy or self.data["status"] != "active":
                raise ValueError("The conversation is busy or already ended.")
            if retry:
                if not self.data["awaiting_reply"]:
                    raise ValueError("There is no failed reply to retry.")
            else:
                if self.data["awaiting_reply"]:
                    raise ValueError("Retry the pending reply or end the conversation first.")
                if not isinstance(text, str) or not text.strip() or len(text) > 30_000:
                    raise ValueError("Enter a message between 1 and 30,000 characters.")
                self.data["messages"].append({"role": "user", "author": author, "content": text, "at": now().isoformat()})
            self.data["awaiting_reply"] = True
            self.save()
            self.busy, self.error = True, ""
            threading.Thread(target=self.reply, daemon=True).start()

    def reply(self):
        try:
            try:
                answer = complete(self.data["packet"], list(self.data["messages"]), self.root)
            except ValueError as first:
                if not any(k in str(first) for k in ("failed (exit", "timed out")):
                    raise  # safeguard refusals and context limits do not heal on retry
                self.log_error(f"auto-retry after: {first}")
                time.sleep(3)
                answer = complete(self.data["packet"], list(self.data["messages"]), self.root)
            with self.lock:
                self.data["messages"].append({"role": "assistant", "author": "chat-model", "content": answer, "at": now().isoformat()})
                self.data["awaiting_reply"] = False
                self.save()
        except Exception as exc:
            with self.lock:
                self.error = str(exc) if isinstance(exc, ValueError) else "Reply failed. Your message is saved; retry or end the conversation."
            self.log_error(self.error if isinstance(exc, ValueError) else f"{type(exc).__name__}: {exc}")
        finally:
            with self.lock:
                self.busy = False

    def log_error(self, message):
        with self.lock:
            self.data.setdefault("errors", []).append({"at": now().isoformat(), "message": message})
            self.save()

    def finish(self):
        with self.lock:
            if self.busy:
                raise ValueError("Wait for the current reply before ending the conversation.")
            if self.data["status"] == "ingested":
                return self.data["source"]
            stamp = dt.datetime.fromisoformat(self.data.setdefault("ended", now().isoformat()))
            p = self.data["packet"]
            slug = re.sub(r"[^a-z0-9]+", "_", p["title"].lower()).strip("_")[:55] or "chat"
            source = self.data.setdefault("source", f"content/zources/{stamp.date()}_conversation_{slug}_{self.data['id']}.md")
            path = self.root / source
            # Save destination before export so a crash/retry never chooses a second path.
            self.save()
            if not path.exists():
                fields = {"title": p["title"], "created": str(stamp.date()), "last_updated": str(stamp.date()),
                          "date": str(stamp.date()), "type": "local_conversation", "session_id": self.data["id"],
                          "provider": p["provider"], "model": p["model"], "tags": ["local-conversation"]}
                body = "---\n" + "\n".join(f"{k}: {json.dumps(v, ensure_ascii=False)}" for k, v in fields.items()) + "\n---\n\n"
                body += "> **Calibration.** Context: a focused chat or practice session. State was not assessed by the launcher; use only explicit statements in the transcript. Role-play is not biographical evidence. Assistant claims are unratified.\n\n"
                body += "## Main-agent setup\n\n" + p["instructions"] + "\n\n"
                body += "Routing suggestion: " + p.get("ingest_hint", "Proportional ingestion; preserve authorship.") + "\n\n## Transcript\n"
                for m in self.data["messages"]:
                    who = "Main-agent kickoff" if m["author"] == "main-agent" else ("User" if m["role"] == "user" else "Assistant")
                    body += f"\n### {who} — {m['at']}\n\n{m['content']}\n"
                if self.data["awaiting_reply"]:
                    body += "\n[Conversation ended with an unanswered user message.]\n"
                atomic_write(path, body)
            self.log_source(stamp, source)
            self.data["status"] = "ended"
            self.save()
            self.done.set()
            return source

    def log_source(self, stamp, source):
        folder = self.root / "daily_logs"
        folder.mkdir(exist_ok=True)
        path = folder / f"{stamp.date()}.md"
        marker = f"<!-- local-conversation:{self.data['id']} -->"
        with path.open("a+", encoding="utf-8") as out:
            fcntl.flock(out, fcntl.LOCK_EX)
            out.seek(0)
            existing = out.read()
            if marker in existing:
                return
            if not existing:
                out.write(f"---\ntitle: Daily Log - {stamp.date()}\ncreated: {stamp.date()}\nlast_updated: {stamp.date()}\n---\n\n# Daily Log - {stamp.date()}\n")
            title = self.data["packet"]["title"].replace("\n", " ")
            out.write(f"\n## {stamp:%H:%M %z} - local-conversation - {title}\n\nTags: local-conversation\nRouting: pending ingestion\n\nRaw source: `{source}` (or the same basename under `content/zources/processed/` after ingestion). Full transcript preserves user, assistant, and kickoff authorship.\n{marker}\n")
            out.flush()
            os.fsync(out.fileno())

    def close(self):
        fcntl.flock(self.guard, fcntl.LOCK_UN)
        self.guard.close()


def make_server(session):
    token = secrets.token_urlsafe(32)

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
            assets = {"/": ("chat_local_conversation.html", "text/html"),
                      "/chat.js": ("chat_local_conversation.js", "application/javascript"),
                      "/chat.css": ("chat_local_conversation.css", "text/css")}
            if path in assets:
                if self.allowed(auth=False):
                    name, mime = assets[path]
                    self.respond(200, (Path(__file__).parent / "local_conversation_ui" / name).read_text(), mime)
            elif self.allowed():
                if path == "/state":
                    self.respond(200, session.public())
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
                if self.path == "/send":
                    session.send(data.get("text", ""))
                elif self.path == "/retry":
                    session.send(retry=True)
                elif self.path == "/end":
                    session.finish()
                else:
                    self.respond(404, {"error": "Not found"})
                    return
                self.respond(200, session.public())
            except (ValueError, UnicodeError) as exc:
                self.respond(400, {"error": str(exc)})
            except OSError:
                self.respond(500, {"error": "Could not save to disk. Keep this window open, check available space and permissions, then retry."})

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    return server, f"http://127.0.0.1:{server.server_port}/#{token}"


def open_window(url):
    chrome = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
    if sys.platform == "darwin" and chrome.exists():
        subprocess.Popen([str(chrome), "--app=" + url, "--window-size=780,900"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        webbrowser.open(url, new=1)


def serve(session, no_open=False):
    server, url = make_server(session)
    worker = threading.Thread(target=server.serve_forever, daemon=True)
    worker.start()
    print(json.dumps({"event": "opened", "session": session.data["id"], "url": url}), flush=True)
    try:
        if not no_open:
            open_window(url)
        packet = session.data["packet"]
        if not session.data["messages"] and packet.get("opening"):
            session.send(packet["opening"], author="main-agent")
        while not session.done.wait(1):
            pass
        # Allow the End response to reach the browser before shutting down.
        threading.Event().wait(1)
        print(json.dumps({"event": "ended", "session": session.data["id"],
                          "source": session.data["source"], "next": "ingest"}), flush=True)
    except KeyboardInterrupt:
        print(json.dumps({"event": "paused", "session": session.data["id"]}), flush=True)
    finally:
        server.shutdown()
        server.server_close()
        session.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="Repository root (also useful for isolated tests)")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("doctor")
    sub.add_parser("pending")
    start = sub.add_parser("start")
    start.add_argument("--packet", required=True, type=Path)
    start.add_argument("--no-open", action="store_true")
    resume = sub.add_parser("resume")
    resume.add_argument("--session", required=True)
    resume.add_argument("--no-open", action="store_true")
    mark = sub.add_parser("mark-ingested")
    mark.add_argument("--session", required=True)
    mark.add_argument("--source", required=True)
    args = parser.parse_args()
    root = args.root.resolve()
    try:
        if args.command == "doctor":
            print(json.dumps(doctor(root), indent=2))
        elif args.command == "pending":
            pending = []
            for path in sorted((root / ".local_conversations").glob("*.json")):
                data = json.loads(path.read_text())
                if data.get("status") == "ended":
                    pending.append({"session": data["id"], "source": data["source"]})
            print(json.dumps(pending, indent=2))
        elif args.command == "mark-ingested":
            session = Session(root, args.session)
            try:
                source = (root / args.source).resolve()
                if not source.is_relative_to(root / "content/zources") or not source.is_file():
                    raise ValueError("Final source must exist inside content/zources/.")
                if session.data["status"] not in ("ended", "ingested"):
                    raise ValueError("Conversation has not ended.")
                frontmatter = source.read_text().split("---", 2)
                if len(frontmatter) < 3 or not re.search(
                        r'^session_id: "?' + re.escape(session.data["id"]) + r'"?$', frontmatter[1], re.M):
                    raise ValueError("Source does not belong to this session.")
                session.data.update(status="ingested", source=str(source.relative_to(root)), ingested=now().isoformat())
                session.save()
            finally:
                session.close()
        else:
            if args.command == "start":
                packet = validate_packet(json.loads(args.packet.read_text()))
                if packet["provider"] in ("codex", "claude") and not probe(packet["provider"])["available"]:
                    raise ValueError("Subscription login not detected. Run doctor; log in or select another provider.")
                if packet["provider"] == "openrouter" and not router_key(root):
                    raise ValueError("Set OPENROUTER_API_KEY before launching OpenRouter.")
                session = Session(root, packet=packet)
            else:
                session = Session(root, args.session)
                if session.data["status"] != "active":
                    session.close()
                    raise ValueError("Conversation has ended. Run pending to find its ingestion handoff.")
            serve(session, args.no_open)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"local-conversation: {exc}\n")


if __name__ == "__main__":
    main()
