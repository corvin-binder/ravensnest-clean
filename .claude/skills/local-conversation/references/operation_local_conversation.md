# Local conversation operation

Python 3.11+ is sufficient; no frontend build or Python packages are required. Chrome opens a compact app window on macOS, with a browser fallback elsewhere. The launcher prints a private local URL that also reopens the current window. Sessions persist under gitignored `.local_conversations/`; exported transcripts and daily-log references remain searchable in the library.

## Launch packet

```json
{
  "title": "Interview practice",
  "provider": "codex",
  "model": "gpt-5.6-luna",
  "effort": "low",
  "instructions": "Act as the interviewer. Ask one question at a time. Give feedback after three answers. Start with a question about a difficult technical decision.",
  "context": "Relevant background selected by the main agent, with source paths and authorship labels.",
  "opening": "Begin the practice interview.",
  "ingest_hint": "Record topics practiced and agreed improvements in the relevant interview preparation notes. Preserve role-play as practice."
}
```

Required: `title`, `provider`, `model`, `instructions`. Providers: `codex`, `claude`, `openrouter`. `context`, `opening`, `ingest_hint`, and `effort` are optional. An opening starts a model turn automatically and is labeled as a main-agent kickoff rather than user testimony. Without it the window waits for the user's first message. Context is text, not a file access grant. Keep packet plus conversation under 120,000 characters; the launcher refuses larger requests without dropping history.

## Providers

- Codex: uses `codex exec` with the existing ChatGPT login, ephemeral runs, a separate temporary working directory, read-only sandbox, disabled shell/apps/plugins/MCP/custom hooks, and replacement conversation instructions. `--ignore-user-config` avoids inherited personal automation while preserving CLI-managed authentication. The default light example is `gpt-5.6-luna`; `gpt-6-astra` with `high` effort is the deliberate high-power choice. `doctor` shows locally cached model IDs, which are hints rather than proof of current account entitlement. A failed model request is surfaced, never silently substituted.
- Claude: uses `claude -p --safe-mode --tools ""` and existing claude.ai authentication. Safe mode keeps authentication while disabling personal/project customization. Do not replace it with `--bare`: the current CLI's bare mode skips subscription authentication. Use `sonnet` for ordinary role-play, or a verified exact model ID. The launcher excludes API-key/provider environment overrides on subscription routes. If `doctor` reports no subscription login, use `claude auth login` manually or another provider. Managed policy still applies.
- OpenRouter: set `OPENROUTER_API_KEY` in the launching shell or `.env`, and use an exact catalog ID such as `anthropic/claude-sonnet-4.6` only after checking availability. The launcher reads only that named key from `.env`; it never sends the file to a model. Requests use `/api/v1/chat/completions` with full role-labeled history. Subscription plans do not supply OpenRouter credits.

Official references, checked 2026-09-16: [Codex authentication](https://developers.openai.com/codex/auth), [Codex configuration](https://developers.openai.com/codex/config-reference/), [Claude programmatic usage](https://code.claude.com/docs/en/headless), [Claude authentication](https://code.claude.com/docs/en/authentication), [OpenRouter API](https://openrouter.ai/docs/api/reference/overview). Subscription access remains subject to account limits; check the provider's current usage screen for billing details.

## Commands and recovery

```sh
python3 .claude/tools/local_conversation.py doctor
python3 .claude/tools/local_conversation.py start --packet .local_conversations/packet_interview.json
python3 .claude/tools/local_conversation.py resume --session SESSION_ID
python3 .claude/tools/local_conversation.py pending
python3 .claude/tools/local_conversation.py mark-ingested --session SESSION_ID --source content/zources/processed/SOURCE.md
```

`--no-open` on start/resume prints the local URL without launching a browser. Closing the window leaves the server and saved conversation available. Ctrl-C stops the server and leaves the unfinished session resumable. Replies have a three-minute timeout; a failed turn can be retried without duplicating the user's message. A transient failure (non-zero exit, timeout) is retried once automatically after three seconds before the window shows an error. The error the window shows is the provider's own text — overload, rate limit, or a safeguard refusal — never a bare exit code; every failure, including the silent auto-retry, is appended to the session JSON's `errors` list with a timestamp. A safeguard refusal is not retried: relaunch the packet on another model.

Pre-flight a packet before handing the window over:

```sh
python3 -c "import json,sys; sys.path.insert(0,'.claude/tools'); import local_conversation as lc; p=json.load(open('.local_conversations/packet_interview.json')); print(lc.complete(p,[{'role':'user','content':'go','author':'user'}],lc.Path('.'))[:200])"
```

“End conversation” waits for an active reply to finish before becoming available. No transcript is deleted automatically.

The server binds only to `127.0.0.1`, checks Host/Origin, and requires a per-launch token for data and mutations. The token lives in the URL fragment and browser session storage, not exported transcripts. All messages render as text. API keys stay in the Python process. Codex and Claude are invoked as argument arrays, never shell command strings.

Automatic ingestion requires the main agent to remain attached. The window accurately says “saved for ingestion”; the launcher does not start an unattended repository-writing agent. Completed sessions stay visible in `pending` until the main agent explicitly marks them ingested.
