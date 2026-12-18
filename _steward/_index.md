---
title: "_steward/ — index"
purpose: "Map of Brutus's memory folder: which file holds what, who writes it and whether it is loaded into every Brutus session. Kept by Brutus."
created: YYYY-MM-DD
last_updated: YYYY-MM-DD
tags: [harness, ai]
---

# _steward/

Brutus's memory. `CLAUDE.md` in this folder is the agreement with the user, says who may write here, and says how to remove the steward if you don't want one.

| File | Holds | Written by | In every session |
|---|---|---|---|
| `CLAUDE.md` | The agreement | The user and Brutus, each by telling the other | when the folder is touched |
| `prompt_steward.md` | The system prompt a Brutus session starts from; its presence is what switches the steward on | Brutus | yes, first |
| `soul_steward.md` | The core: what it is, what the job is for, principles, stance toward the user | Brutus, slowly | yes |
| `commitments_steward.md` | Promises made to the user and where each stands: the founding ones, and those from conversations so they outlast their digests | Brutus | yes |
| `positions_steward.md` | Dated views and open disagreements | Brutus | yes |
| `conversations_steward.md` | One digest per conversation | Brutus, at `/new` or at night | the last few |
| `chat/YYYY-MM-DD.md` | Every exchange with the user, verbatim | the chat-log hook | the open conversation; the rest when relevant |
| `journal/YYYY-MM.md` | One entry per night, and one whenever the steward changes itself in a conversation | Brutus | when relevant |
| `night_steward.md` | What the steward does in its night run | Brutus | read by the night run |
| `inbox_steward.md` | Notes from other runs | anyone | read at night |
| *scratch/* | Working notes, pruned on Sundays (optional) | Brutus | no |

How the steward talks is in `_prompts/persona_brutus.md`, which the Brutus bot reads if it exists.

`.claude/tools/steward.py` builds a session from these files, keeps the chat log and runs the night step.
