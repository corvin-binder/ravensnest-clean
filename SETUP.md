# SETUP — fresh-clone bootstrap

What a new machine needs before this repo is fully functional. The library content works from the clone alone; everything below is infrastructure.

## 0. Private ownership before personal data

Use the README's ZIP-to-private-repository setup for a new life library. The archive includes the template files without its Git history. Check that `.agents/skills` resolves to `.claude/skills` after extraction; the validator in section 7 checks this. On systems that do not preserve symlinks, recreate the relative directory symlinks described in `.codex/config.toml` before using Codex.

If you already cloned the public template, create an empty private repository in your own account, rename the template remote, and add your private destination:

```
git remote rename origin template
git remote add origin <your-private-repo-url>
git config remote.pushDefault origin
git remote -v
```

Use `git push -u origin main` for the first authorized push to your private repository. This retains the template's history; use the ZIP route if you want a new history. Confirm repository visibility on the host before pushing personal material. A remote URL alone does not establish privacy. Never push your populated library to the public template or a public contribution fork.

Names, medical notes, journals, people records, and processed transcripts are intentionally version-controlled in your private library. `.env` and runtime credentials stay ignored; ignoring a file later does not remove it from older commits. Keep the MIT attribution when redistributing the template. Attribution and privacy of personal records are separate concerns.

### Keeping the template as an upstream reference

The template and your library are separate repositories, and nothing at runtime connects them — your library is complete on its own. The cheapest way to keep receiving improvements is to keep a read-only clone of the template *inside* your library and let an agent port from it:

```
cd <your-library>
git clone https://github.com/corvin-binder/ravensnest-clean.git
printf '/ravensnest-clean/\n' >> .gitignore
```

Then, whenever you feel like catching up:

```
git -C ravensnest-clean pull
```

and tell your coding agent something like: *"ravensnest-clean has new ideas — read what changed since we last pulled and incorporate what's worth having into this repo."* The agent can diff the template's skills, hooks and instruction files against yours, and port the parts that fit. You decide what lands; nothing is forced on you, and skipping a release costs nothing.

Two cautions:

- A nested `.claude/skills/` folder is lazy-loaded by Claude Code the first time a file inside it is read, and stays loaded for that session. Those are the *template's* copies, never the description of how your library works. Say so if an agent starts quoting them as authority.
- Never write personal content into the nested clone, and never push your library's material to the template's remote.

If you would rather not nest it, clone the template beside your library instead and point the agent at that path — the workflow is the same.

## 1. Secrets

```
cp .env.example .env   # then fill in the keys
```

The `${VAR}` references in `.mcp.json` expand from Claude Code's **process environment**, not from `.env`. Export the same variables in the shell profile — or, for a headless service, put them in the service's `EnvironmentFile` so spawned sessions inherit them.

## 2. Runtimes for the MCP servers (`.mcp.json`)

- `uv` (provides `uvx`, runs workspace-mcp): `curl -LsSf https://astral.sh/uv/install.sh | sh`
- Node.js 20+ (provides `npx`, runs the Brave Search server)

Verify from the repo root:

```
claude mcp list
codex mcp list
```

Both commands should list `workspace-mcp` and `brave-search`. Claude reads `.mcp.json`; Codex reads the equivalent project-scoped tables in `.codex/config.toml`. Codex loads project config only after the repository is trusted.

## 3. Google OAuth (workspace-mcp — Google Tasks, Calendar, Gmail read-only)

The server runs with `--permissions tasks:full calendar:full gmail:readonly`, so the consent screen asks for all three, Gmail at `gmail.readonly` only: the send, draft, label and filter tools do not register. Set `USER_GOOGLE_EMAIL` when you use more than one Google account; this keeps tool calls from selecting an unauthenticated account by accident.

1. In the Google Cloud project that owns the OAuth client, enable the Google Tasks, Google Calendar and Gmail APIs. A missing API shows up only at the first call, as a 403 naming the project.
2. The first authorization is a one-time browser flow; it cannot complete headless. On a machine with a browser, call any Tasks or Calendar tool (or `start_google_auth`) and approve. The credential lands in `~/.google_workspace_mcp/credentials/<email>.json` and refreshes itself from then on.
3. On a headless server, either copy that file into the same path on the server (the OAuth client must be the same one), or SSH port-forward during first auth (`ssh -L 8000:localhost:8000 root@<host>`) and finish the flow in the local browser.
4. Check: `python3 .claude/tools/google_workspace.py doctor` should show both APIs `ok`.

**Codex.** Codex reads MCP servers only from `~/.codex/config.toml` — the repo's `.codex/config.toml` is documentation, not a config Codex loads — and it takes literal env values, so register the repo's launcher instead of pasting secrets into the global file:

```
codex mcp add workspace-mcp -- sh "$PWD/.claude/tools/launch_workspace_mcp.sh"
```

The launcher takes `USER_GOOGLE_EMAIL` and the OAuth client id and secret from the environment, then `.env`, then workspace-mcp's cached credential (which already holds both). Verify with `codex mcp list`. Without it Codex has no Google tools at all, and Tasks and Calendar work only through `google_workspace.py`, which reads and writes both without MCP.

Adding a Google service later means a new consent: the stored credential only carries the scopes approved at the time.

Then run `/sync`. It discovers or creates Today, Urgent, Active, Backlog, Learning, and Blocked, imports existing tasks in those lists, and initializes `content/tasks/.sync_state.json` with list IDs, task IDs, reconciliation snapshots, and pending writes. It leaves unrelated lists unchanged and asks about ambiguous accounts or matches. Re-running it should reuse existing IDs. If you skip Google entirely, `/sync`, `/startup`, and `/morning` still maintain local tasks and recurring instances; they report cloud writes as pending until connected.

## 4. Python tooling

- **Transcription** (`/transcribe`, `.claude/tools/transcribe.py`) needs only `ASSEMBLYAI_API_KEY` in `.env`. The script is standard-library Python 3.9+: no packages, no ffmpeg, no venv. Test it with any audio file: `python3 .claude/tools/transcribe.py <file>` writes `transcript_<name>.md` next to it.
- **`google_workspace.py`** (Tasks and Calendar without MCP) needs `requests`: `pip install -r .claude/tools/requirements.txt`, or `apt install python3-requests` on Ubuntu 24.04, which blocks system-wide pip.

## 5. Git identity

```
git config user.name  "<name>"
git config user.email "<email>"
```

Clone over SSH if the machine should push (deploy key with write access). Local agent sessions commit only when asked. The explicitly enabled remote-sync hook in section 8 is the exception and commits only to its dedicated branch. Setting `RAVENSNEST_DESK_SYNC=1` turns on the other exception: the `Stop` hook commits and pushes `main` at the end of every agent turn, which is what keeps a workstation from drifting behind a remote agent that pushes all day.

## 6. What a fresh clone does and doesn't contain

- `content/tasks/.sync_state.json` — regenerates on the first `/sync`.
- `content/tracking/_export/` — CSVs regenerated by `.claude/tools/tracking_export.py`; never tracked.
- `.claude/settings.local.json` — machine-local permission grants; the portable allow/deny lists live in the tracked `.claude/settings.json`.
- `company-lib/` and `writing-lib/` — optional sibling repos, not included. If you keep them, clone them beside this repo (or nest them and add them to `.gitignore`). The `protect_neighbor_git.py` hook blocks agent sessions from managing their `.git` directories from here; see `content/identity/integrations/`.
- Content folders ship as templates with `_index.md` and `_template/` examples rather than real entries — fill them in as you go.

## 7. Personal skill copies on an existing machine

The repository carries every instruction, skill, hook, and setting it uses; skills in `.claude/skills/` are exposed to Codex through `.agents/skills`. Nothing it needs lives in `~/.claude/` or `~/.codex/`, and a personal skill with the same name would override the project version in Claude Code. Run:

```
python3 .claude/skills/harness-check/scripts/validate_harness.py
```

If it warns about a global layer (a `~/.claude/CLAUDE.md`, personal skills or commands, or global hooks), move anything this library relies on into the repo and remove the global copy, so the next clone behaves the same as your machine.

## 8. Optional droplet: Telegram bridge, chat bot, nightly review

An always-on server lets you reach the library from your phone. Everything it runs is bundled in `.claude/vps/`, and one idempotent installer builds it:

- the [`claude-code-telegram`](https://github.com/RichardAtCT/claude-code-telegram) bridge, pinned to a tested commit and dependency set (`bridge_constraints.txt`) and patched (`bridge_patches.diff`) for voice notes through `transcribe.py`, recombining Telegram-split messages, leading-word model and effort switches (`Sonnet. High effort. …`), run tiers, and reporting runs that stopped early;
- the optional chat bot, `.claude/tools/telegram_chat.py`, the phone form of `/local-conversation`;
- the remote-branch git sync: the repo's `vps-pull.sh` and `vps-sync.sh` hooks, switched on by the units, plus a 10-minute safety-net timer;
- the 03:00 `/nightly-review` and the 22:30 evening checklist, as systemd timers;
- ufw with inbound SSH only (the bots poll outbound), unattended upgrades, and swap on a small box.

Steps, as root on the server:

1. Create the server: Ubuntu 24.04 with 2 GB RAM and 1 vCPU is enough (the installer adds 2 GB swap), SSH-key login only. A DigitalOcean droplet works.
2. Give it write access to your private library repo and clone it to the path the units expect:

   ```
   ssh-keygen -t ed25519 -f /root/.ssh/github_deploy_key -N ""
   cat /root/.ssh/github_deploy_key.pub   # GitHub: repo → Settings → Deploy keys → add, allow write access
   printf 'Host github.com\n  IdentityFile /root/.ssh/github_deploy_key\n  IdentitiesOnly yes\n' >> /root/.ssh/config
   ssh-keyscan github.com >> /root/.ssh/known_hosts
   apt-get update && apt-get install -y git
   git clone git@github.com:<you>/<your-library>.git /root/projects/ravensnest
   ```

3. Run the installer with your time zone, so "today" in logs, tracking rows and the timers is your day:

   ```
   RAVENSNEST_TZ=Area/City bash /root/projects/ravensnest/.claude/vps/install_droplet.sh
   ```

   It installs Node, Claude Code, `uv` and the bridge, applies the patches, creates `/root/claude-code-telegram/` with `.env` and `chat.env` from the templates, creates and pushes the `remote-ravensnest` branch, installs the commit-tagging git hook and every unit, and turns on the firewall. Services stay off until the next step is done, and it ends with a list of what is still open.
4. Create a bot with @BotFather (and a second one if you want the chat bot). Fill in `/root/claude-code-telegram/.env`: the bot token and username, your numeric Telegram id in `ALLOWED_USERS` (ask @userinfobot), `ASSEMBLYAI_API_KEY` for voice notes, and the Google client id, secret and account from §3 if you use Tasks and Calendar. Put the second token in `chat.env`. Both files are mode 600 and ignored by git; edit them on the server.
5. Log Claude in with your subscription: run `claude`, then `/login`. Do not set `ANTHROPIC_API_KEY` on the server; it switches every run to per-token API billing.
6. If you use Google: do the consent on a machine with a browser (§3), then copy the credential over yourself (the bundled secret guard stops an agent from doing it):

   ```
   ssh root@<server> mkdir -p /root/.google_workspace_mcp/credentials
   scp ~/.google_workspace_mcp/credentials/<account>.json root@<server>:/root/.google_workspace_mcp/credentials/
   ```

7. Run the installer again. It writes `mcp-servers.json` from the Google values, then enables and starts the bridge, the chat bot if it has a token, and the timers. Check, then message the bot and send it a voice note:

   ```
   cd /root/projects/ravensnest
   python3 .claude/tools/google_workspace.py doctor
   python3 .claude/tools/telegram_chat.py doctor
   ```

8. Optional: ChatGPT models in the chat bot need `npm i -g @openai/codex` and `codex login --device-auth`.

On your workstation nothing is required: once `remote-ravensnest` exists on origin, `.claude/hooks/git_converge.py` folds it into `main` at every session start. Turn on §10 as well, so the workstation never sits dirty while the server pushes all day.

The installer is also the repair path. Re-run it after editing a unit, or after a `pipx upgrade` wiped the patches (with `RAVENSNEST_REINSTALL_BRIDGE=1`, which returns the bridge to the pinned commit). The units hard-code `/root/projects/ravensnest`, `/root/claude-code-telegram` and the `remote-ravensnest` branch; change them together if your layout differs. `/droplet` is the operator runbook once the server exists.

**Without the bundle.** The sync hooks work under any runner. Put `RAVENSNEST_REMOTE_SYNC=1`, `RAVENSNEST_REPO=<checkout>`, `RAVENSNEST_REMOTE_BRANCH=remote-ravensnest` and optionally `RAVENSNEST_BASE=origin/main` in the service environment, check out that branch, and run Claude Code or Codex from the checkout: the pre-prompt hook rebases onto `origin/main`, the stop hook commits and pushes only the remote branch, and both refuse to run on the wrong branch. Codex requires a one-time review of project hooks through `/hooks`.

## 9. Optional macOS cloud-drive cleanup

`.claude/tools/cleanup_google_drive_icon_files.sh` removes the `Icon` metadata files that some cloud-drive clients recreate. It is destructive by design and is never run by the agent automatically.

To schedule it, copy the plist from `.claude/launchd/`, replace `__RAVENSNEST_ROOT__` with the absolute clone path, install the copy in `~/Library/LaunchAgents/`, and load it with `launchctl`. Do not edit the tracked template to contain a personal path.

## 10. Optional per-turn git sync

Set `RAVENSNEST_DESK_SYNC=1` when an always-on remote agent also writes to this repo. The `Stop` hook then commits whatever an agent turn left in the worktree, folds `origin/main` and the remote branch into `main`, and pushes — so the workstation never sits dirty behind the remote agent, and no conflict is waiting the next time you commit by hand. Without the variable the hook returns immediately and nothing changes.

The hook only fires when a harness finishes a turn. To cover an editor session or a harness that does not run repo-scoped hooks, schedule `.claude/tools/desk_sync.sh` as well: copy `.claude/launchd/com.example.ravensnest.desk-sync.plist`, replace `__RAVENSNEST_ROOT__` with the absolute clone path, install it in `~/Library/LaunchAgents/`, and load it with `launchctl` (or write the equivalent systemd timer on Linux). Both paths share one lock, so hook and timer never race.

This turns on automatic commits of everything in the working tree, including edits you have not finished. That is the intended trade: a wrong commit is reverted, which is cheaper than divergence. Do not enable it on a repo where that is not true.

## 11. Local conversation window

`/local-conversation` opens a focused chat with context chosen by the main agent, then hands the transcript back for ingestion. Requires Python 3.11+ and a browser. Run `python3 .claude/tools/local_conversation.py doctor` to check existing Codex/ChatGPT and Claude subscription logins. OpenRouter is an optional fallback using `OPENROUTER_API_KEY` in the shell or `.env`. Provider and model are explicit for every conversation.

The main agent prepares and launches the session; no briefing copy-paste is needed. Chrome opens a compact app window on macOS, with a browser fallback. Keep the main agent running until “End conversation” returns its transcript. If interrupted, `/local-conversation` can resume the chat or ingest completed sessions listed by `python3 .claude/tools/local_conversation.py pending`. Runtime packets and recovery files live in gitignored `.local_conversations/`; completed sources live in `content/zources/`. Details: `.claude/skills/local-conversation/references/operation_local_conversation.md`.

`/interview-drill` reuses the same providers and window for a spaced-repetition answer drill over a markdown question deck (`python3 .claude/tools/interview_drill.py start --bank PATH/drill_bank_<name>.md`). State and an append-only attempt log are written next to the bank; `export-prompt` / `import-results` cover drilling in any chat LLM instead.
