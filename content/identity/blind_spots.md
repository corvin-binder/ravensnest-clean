---
title: Blind Spots and Recurring Patterns
purpose: "The user's active failure modes and recurring patterns, each with compensating strategies and an instance log that /pattern appends to."
created: YYYY-MM-DD
last_updated: YYYY-MM-DD
tags: [psychology]
---

# Blind Spots and Recurring Patterns

Active failure modes and known recurring patterns — both blind (unseen in the moment) and visible-but-sticky (known but still firing). The critic's file. Used by `/cmv` and `/decide` for challenge, by Argus for proactive flagging, by `/pattern` to log instances, by `/morning` to match against today's context.

Each pattern carries five fields:

- **Pattern** — what the recurring shape looks like
- **Impact** — what it costs when it fires
- **Detection signals** — concrete cues that say "this is firing right now" (used for active surfacing in `/morning`, `/debrief`, `/prep`)
- **Active strategy** — what's been tried as a counter
- **Strategy status** — is the counter working (working / partial / not working / unknown)
- **Recent instances** — append-only log via `/pattern`. Newest on top. Each: `YYYY-MM-DD — one-line context — one-line takeaway`

Detection signals marked `[draft]` are inferred and not yet confirmed. Strategy status defaults to `unknown` until reviewed; updated during `/weekly-review` pattern audit.

> _Grow this over time. Each entry should be a real, recurring failure mode of yours — add them as you (or `/pattern`) notice them. Below is one blank template entry showing the format; copy it per pattern and delete this note._

---

## [Pattern name]

**Pattern**: [What the recurring shape looks like — the behavior, when it shows up.]

**Impact**: [What it costs when it fires.]

**Detection signals** *[draft YYYY-MM-DD]*:
- [Concrete cue that this is firing right now]
- [Another cue]

**Active strategy**: [What to do as a counter when it's detected.]

**Strategy status**: unknown

**Recent instances**:
- *(none logged yet — use `/pattern` to add)*
