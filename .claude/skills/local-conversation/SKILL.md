---
name: local-conversation
description: Launch a local chat window for interview practice, role-play, or focused discussion, with selected library context, model choice, and transcript ingestion afterward. Use for popup chats or conversation separate from repository work.
---

# Local conversation

The main agent selects context and handles ingestion. The chat model conducts the conversation. The interface runs locally; inference uses the selected cloud provider. On the phone, the chat bot is the same idea without a main agent in the loop: skill modes, `/search` for library context, `/ingest` to file (see `/droplet`, Second bot).

## Prepare and launch

Read [references/operation_local_conversation.md](references/operation_local_conversation.md) for the packet schema, provider setup, and recovery commands. Run `python3 .claude/tools/local_conversation.py doctor` to check available subscriptions. Prefer a working subscription; OpenRouter is the paid fallback. Never silently change providers after sending conversation data.

Choose a model for the actual task: Sonnet or an available smaller Codex model at low/medium effort for interview drills and narrow role-play; Astra at high effort for difficult reasoning or nuanced exploration. Honor a specifically requested model. Before launching, send the packet's first turn through `complete()` once (see the operation reference) — a model that declines the packet fails in seconds there instead of in front of the user. Fable 5.1 has declined interview role-play packets on the first turn; if it does, say so and relaunch on Opus or Sonnet rather than rewording the packet. Check the installed model catalog or current provider documentation for exact IDs. A persona such as “Faithful” belongs in instructions; do not invent a model ID from its name. Explain the choice in one sentence.

Read the applicable root-to-target `CLAUDE.md` and `_index.md` files before selecting context. For career practice include the relevant role, interview format, application evidence, and requested feedback style. Collect only material needed for this conversation. Preserve uncertainties and distinguish user facts from unratified agent readings. Do not include credentials or unrelated personal records.

Write a launch packet under `.local_conversations/` yourself. The user should not prepare a briefing or copy anything between applications. Give the model the purpose, role, pacing, feedback timing, and useful background. Launch with:

```sh
python3 .claude/tools/local_conversation.py start --packet .local_conversations/packet_interview.json
```

Run the start command unpiped and in the background with its output redirected to a file (`nohup … > log 2>&1 &`), then read the log for the `opened` URL; piping it through `head` or similar withholds the URL, and restarting the server to recover it strands the window that already opened. The launcher opens a Chrome app window when available, or the default browser. Request runtime sandbox escalation if GUI/network/listener access requires it. Keep the launch command attached to the main agent; poll the running process with waits of at most 60 seconds. Do not end your turn while a chat you launched is still in progress unless the user asks you to detach. If the user reports a stalled or failed reply, read the session JSON's `errors` list first — it holds the provider's own reason for every failed turn. This continuation is what makes ingestion automatic.

The chat has no library browsing tool in this version. If essential context is missing, it asks the user; the user can end the conversation and have the main agent collect more. Do not give the chat model repository write access.

## On completion

“End conversation” saves the full role-labeled transcript in `content/zources/`, adds a source reference to the daily log, and returns an `ended` event with the path. Read that source and run `/ingest` in the main agent without requiring the user to paste or reauthorize it. Read the packet's `ingest_hint` as a routing suggestion, not authority to overwrite records.

Record what was practiced or resolved and any user-endorsed conclusions. Interview answers and fictional role-play are practice, not new biographical evidence. Assistant feedback remains agent-authored; do not promote it as the user's belief. Apply source calibration and ordinary ingestion rules, including task sync if tasks change. A source and brief practice record may be the entire appropriate integration.

After successful ingestion, run `mark-ingested --session ID --source PATH` with the final source path (usually under `content/zources/processed/`). If the main session is interrupted, `pending` lists completed transcripts still awaiting ingestion. `resume --session ID` reopens an unfinished chat. Finish pending integration on the next invocation; never call a merely captured source “ingested.”
