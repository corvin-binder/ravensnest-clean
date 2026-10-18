---
name: droplet
description: Operate an optional remote Ravensnest host or messaging bridge. Use for server health, remote Git synchronization, service restarts, bridge updates, or remote Google Tasks and Calendar troubleshooting. Do not use for ordinary local repo work.
---

# Remote host operations

Treat every deployment as user-owned infrastructure. The bundled build in `.claude/vps/` sets defaults (paths under `/root`, the `remote-ravensnest` branch, the service names below); a deployment made another way may differ, so confirm before assuming.

## Establish the deployment

Read the remote-host section in `SETUP.md`. Resolve the host, SSH user, repository path, remote branch, service name, bridge implementation, and authentication model from the user's input or exported `RAVENSNEST_*` variables. Never infer an address, account, service, or credential from another installation, and never read or print `.env`, tokens, private keys, or OAuth caches.

If required values are absent, report exactly what is missing. Do not mutate a server merely because this skill was triggered.

## Ordinary checks

Use read-only checks first:

- service state and recent service logs;
- repository branch, worktree status, upstream, and recent commits;
- presence and executable state of `.claude/hooks/vps-pull.sh` and `vps-sync.sh`;
- whether `RAVENSNEST_REMOTE_SYNC=1` reaches the agent process;
- MCP process health without exposing its environment;
- whether the remote branch has silently diverged: run `git rev-list --left-right --count origin/main...HEAD` on the host rather than trusting the service or timer log;
- Google Tasks and Calendar credentials, without messaging the bridge: `python3 .claude/tools/google_workspace.py doctor` from the checkout refreshes the token and calls both APIs, and `python3 .claude/tools/google_workspace.py calendar` lists today's events. The same tool writes as well (`tasks add|update|done|delete`, `calendar add|update|delete`), so a remote run whose MCP server failed to register can still push instead of queueing.

Restart, upgrade, reconfigure, push, or harden only when the user asks for that action. Before changing SSH, firewall, users, or authentication, confirm a tested recovery path so the host cannot be locked out.

## Remote Git model

The bundled hooks implement one safe default: the remote works on its own branch, rebases onto `origin/main` before a turn, commits after a completed turn (leaving out any nested repo that `git add -A` would stage as an empty gitlink), and pushes only the remote-owned branch. Both scripts remain inert unless `RAVENSNEST_REMOTE_SYNC=1`, share a lock, and refuse to operate on the wrong branch.

Convergence is automatic. At every workstation session start on `main`, `.claude/hooks/git_converge.py` (`session-start`) fetches and folds `origin/main` and the remote branch into `main`, then pushes (about one fetch of latency; clean merges are computed in memory with `git merge-tree`). A conflicting merge goes to a detached background job that merges in a temporary worktree and lets a headless agent run settle it. On the host, both sync scripts hand a conflicting rebase to `git_converge.py resolve` before falling back to blocking (pull) or pushing un-rebased (sync). The resolver's run carries `RAVENSNEST_GIT_RESOLVER=1` so the sync hooks skip it, strips `ANTHROPIC_API_KEY` so it stays on subscription auth, and logs to `.git/ravensnest-converge.log`. The workstation hook expects the remote branch to be `remote-ravensnest`; set `RAVENSNEST_REMOTE_BRANCH` there if yours differs. With `RAVENSNEST_DESK_SYNC=1` the same convergence also runs from the `Stop` hook (`git_converge.py desk-sync`) at the end of every workstation turn, committing whatever the turn left behind first — the fix for the drift an always-on remote agent otherwise causes, where the workstation sits dirty for hours and its owner meets the conflict at the next commit. Never discard commits to make synchronization look clean.

A stranded branch (now only possible when the resolver fails; check its log first) never heals on its own, and the logs hide it. `vps-sync.sh` exits early when nothing sits ahead of the upstream, so once the remote's commits conflict with `origin/main`, every timer run reports success while nothing syncs, and `vps-pull.sh` blocks every agent turn with exit 2. The symptom is a bridge that answers nothing. To recover: salvage whatever `main` is missing into `main` from the workstation, then on the host tag the old head, `git rebase origin/main`, `--skip` the stale commits, and run `vps-sync.sh`. The bundled command guard matches hard-reset text even inside an `ssh` command string, so rebase and skip rather than resetting.

The sync pushes the remote branch with `--force-with-lease` after every rebase, so a workstation checkout of that branch goes stale silently. Fetch, or `git ls-remote origin <remote-branch>`, before concluding the remote did not commit.

Only the repository's own `CLAUDE.md` and `.claude/` reach an agent on the host; user-global instructions and settings on a workstation do not travel. Keep every preference and guard hook in the repository.

## The bundled droplet

`.claude/vps/` holds a complete build for an Ubuntu 24.04 server, and `install_droplet.sh` applies it. It is idempotent, so it is also the repair path; SETUP.md §8 is the first-time walkthrough.

| Piece | Where on the server | Source in the repo |
|---|---|---|
| Bridge: `claude-code-telegram`, pinned commit and dependencies | pipx venv `/root/.local/share/pipx/venvs/claude-code-telegram`, unit `claude-telegram.service` | `install_droplet.sh`, `bridge_constraints.txt`, `claude-telegram.service` |
| Bridge patches | inside that venv's `site-packages/src/` | `bridge_patches.diff` |
| Bridge config | `/root/claude-code-telegram/.env` (600), `mcp-servers.json` (written once from the Google values in `.env`) | `bridge.env.example` |
| Chat bot | `ravensnest-chat.service`, token in `/root/claude-code-telegram/chat.env` | `.claude/tools/telegram_chat.py`, `chat.env.example` |
| Git sync | the repo's `vps-pull.sh` / `vps-sync.sh`, switched on by `RAVENSNEST_REMOTE_SYNC=1` in the units; `ravensnest-sync.timer` every 10 minutes | `.claude/hooks/`, `ravensnest-sync.*` |
| 03:00 review | `ravensnest-nightly.timer` → `nightly_review.sh`; log `.git/ravensnest-nightly.log` | `ravensnest-nightly.*`, `nightly_review.sh` |
| 22:30 checklist | `ravensnest-evening.timer` → `evening_checklist_push.sh`; log `.git/ravensnest-evening.log` | `ravensnest-evening.*`, `evening_checklist_push.sh` |
| Commit tier trailers | `.git/hooks/prepare-commit-msg` | `prepare-commit-msg` |

The bridge loads its `.env` itself from the unit's working directory (pydantic-settings). A key takes effect only if it is a field of the bridge's `Settings` class; unknown keys are silently ignored. `CLAUDE_EFFORT` and the `TELEGRAM_COALESCE_*` keys exist only because the patch adds them. What the patch does:

- `VOICE_PROVIDER=local` sends voice notes through the repo's `transcribe.py` (AssemblyAI, key from the bridge's `.env`), and the bot echoes the transcript before answering.
- Telegram-split messages (over 4096 characters) are buffered and run as one prompt; a per-user lock keeps runs from overlapping.
- Leading words switch the run: `new` starts a fresh session, `fable`/`opus`/`sonnet`/`haiku` set the model, `low|medium|high|extra high|max effort` sets the effort. The choice sticks until changed, restarted, or `new`.
- Each run exports `RAVENSNEST_RUN_MODEL` / `RAVENSNEST_RUN_EFFORT`, so `run_tier.py` and the commit trailers know the tier.
- A run that stopped early (max turns, budget, error) gets a "Run did not finish" banner instead of shipping its narration as the answer.
- `httpx` logging is pinned to WARNING; upstream logged the bot token in every poll URL.

A `pipx upgrade claude-code-telegram` wipes the patches. Re-run the installer with `RAVENSNEST_REINSTALL_BRIDGE=1` to return to the pinned commit and patch again; moving to a newer upstream means regenerating the diff against it first.

Common operations, from the workstation:

```bash
H=root@<server>
ssh $H 'systemctl status claude-telegram --no-pager'
ssh $H 'journalctl -u claude-telegram -n 60 --no-pager'
ssh $H 'journalctl -u claude-telegram --no-pager | grep "did not finish"'
ssh $H 'systemctl list-timers "ravensnest-*" --no-pager'
ssh $H 'git -C /root/projects/ravensnest status -sb'
ssh $H 'bash /root/projects/ravensnest/.claude/vps/install_droplet.sh'   # repair
ssh $H 'npm i -g @anthropic-ai/claude-code'                               # update Claude Code
```

The repo also bundles one optional chat-only bot, `.claude/tools/telegram_chat.py`, the phone form of `/local-conversation`: a conversational skill's text becomes the system prompt under the Brutus persona (`_prompts/persona_brutus.md`; optional, delete it for none), one model answers per chat through the Claude or ChatGPT subscription CLI with no tools, `/search` loads a read-only library dump into the chat, every chat is logged to `daily_logs/chats/`, and `/ingest` files one through a headless `/ingest` run. It needs its own bot token (`CHAT_TELEGRAM_BOT_TOKEN`) and allowlist (`CHAT_ALLOWED_USERS`) in an ignored environment file, or points `CHAT_BRIDGE_ENV` at the main bridge's file for the allowlist and transcription key. Any message can open with a model and an effort phrase (`Opus. High effort.`), which holds for the rest of that chat; `/chats` and `/ingest <n>` file a chat that already ended. A mode can take a question id (`/world_model_test Q-066`): the bot loads the question and the record around it, the model checks the answer against that record, and the ingest resolves the question and routes positions to `content/positions/`. The ingest run is told to route across facts, values, psychology, tasks and wisdom, keep assistant arguments out of the user's position, turn detours into Learning tasks, and commit. It can also speak first, sparingly: it reads today's calendar every few minutes and opens a `ravensnest: learning/…` block's session when it starts, asks once if a block went unused, and reminds once in the evening about unfiled chats, under quiet hours, a daily cap and a minimum gap (`CHAT_QUIET_HOURS`, `CHAT_PUSH_MAX_PER_DAY`, `CHAT_PUSH_MIN_GAP_MINUTES`; `CHAT_PROACTIVE=off` stops it). Every run it starts is a headless subscription run that strips `ANTHROPIC_API_KEY`. Run `python3 .claude/tools/telegram_chat.py doctor` before putting it under a service manager.

For Google Tasks failures, separate three layers: MCP process startup, OAuth credential availability, and the Google account selected by the tool. Browser OAuth may require a local port-forward on a headless host. Never repair an account mismatch by copying an unrelated credential or by exposing a token. The usual account mismatch is the model filling the tool's account parameter with whatever address is ambient in context; setting `USER_GOOGLE_EMAIL` in the MCP server's own environment pins the right account. Check that line first when Tasks regresses.

Calendar runs through the same workspace-mcp server, account, and credential file as Tasks (enable both tool groups, e.g. `--tools tasks calendar`). The credential must carry the calendar scopes; a Tasks-only credential makes every calendar call start a browser flow that cannot finish headless. Do the consent on a workstation with a browser, then have the user copy the credential file to the same path on the host (same OAuth client; compare a hash of the client ID, never print it). The bundled secret guard blocks an agent from copying that file, which is intended.

Set the host's time zone to the user's local zone, so that "today" in daily logs, tracking rows, and the calendar day plan matches the user's day after midnight. The calendar skill still passes the zone explicitly on every write.

Bridge-level failure modes worth checking before anything deeper:

- **Unfinished runs shipped as answers.** A bridge that ignores the run's result subtype logs an early-stopped run as success, and the reply trails off mid-thought. Surface any non-success subtype as an error.
- **Subscription login expiry looks like an instant failed run.** A run that ends after one turn at zero cost with "OAuth session expired and could not be refreshed" means the host's Claude login lapsed; `claude auth status` shows `loggedIn: false`. Only the owner can fix it, interactively: `ssh -t <host> claude`, then `/login`. Every headless Claude job on the host fails until then.
- **Split messages.** Messaging platforms split long messages (Telegram at 4096 characters). A bridge that does not recombine fragments runs each one as a separate, context-free turn.
- **Slash commands fight dictation.** A bridge can treat a message's first word as a directive (`new` for a fresh session, a model alias to switch models, a phrase like `low effort` to set the effort level) and strip it before the prompt. Judge the recombined text, not each fragment, and expect false positives from messages that naturally open with the trigger word.
- **Local patches vanish on upgrade.** If the bridge package was patched in place, a package upgrade can silently revert it; keep a list of patched files and re-apply after every upgrade.
- **Latency is turns, and a fast default needs a smart back.** A briefing that issues one write per turn takes minutes on any model. Have the bridge export the run's model and effort (`RAVENSNEST_RUN_MODEL` / `RAVENSNEST_RUN_EFFORT`); `.claude/hooks/run_tier.py` then injects batching rules and, for the fast tier, a facts-and-mechanics-only rule. Tag the remote host's commits with `Run-Tier:` trailers (a `prepare-commit-msg` hook that calls `run_tier.py trailers`), and schedule a nightly `/nightly-review` on a strong model and high effort that audits every commit below the deep tier and queues the high-leverage items in `content/synthesis/queue_deep_integration.md`. Weigh the trade honestly before making the fast model the default: a weaker front buys seconds and spends them again on tool misuse and misreads, and the tier machinery is worth keeping either way — it lets a per-message override pick the fast model when the work is mechanical.
- **Model and effort settings may not reach the agent.** Confirm the spawned command line carries the configured model and effort rather than trusting the bridge's config file.
