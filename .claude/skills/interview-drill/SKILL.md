---
name: interview-drill
description: Spaced-repetition drill for interview answers — asks questions from a markdown deck (the career-wide one by default), grades each answer with a blunt LLM verdict and model answer, makes the user retry weak ones, and reschedules each card SM-2 (Anki) style by how well the user did. Use for "drill me", "interview drill", "practice my answers", "spaced repetition for the interview", when preparing any interview round, whenever the user has a spare ten minutes for interview practice, or to add, re-prioritise or retire cards. For free-form mock interviews or role-play use /local-conversation instead.
---

# Interview drill

A drill, not a chat: question → answer → verdict → retry → next. The main agent prepares the bank and launches; the drill window runs the loop; state and an attempt log sit next to the bank. Tool: `.claude/tools/interview_drill.py` (a sibling of `local_conversation.py` that imports its provider layer and window opener, so providers, subscription isolation and `doctor` are shared).

## The bank

**Default deck: `content/career/interview_drill/drill_bank_career.md`** — one deck for the whole job search, not one per round, so practice compounds across loops. Use it unless the user names another bank. When a new loop starts, add its company-specific cards (tagged with the company) and re-rank `**Priority:**` so that round's cards come first; when the loop ends, delete or generalise those cards. A separate `drill_bank_<x>.md` is still possible for something unrelated to job interviews.

Cards can come from `content/positions/`: an interview is likely to ask for a view the user holds ("your take on where the field is heading", "why this company"), so a card that asks them to state it in a minute keeps the answer consistent with the record. When a drilled answer drifts from the recorded position, file the drift as a tension (`content/positions/tensions_positions.md`), not as a grading note.

The tool derives `drill_state_<x>.json` (intervals, ease, due dates, sessions) and `drill_log_<x>.md` (append-only attempts) from the bank's name. All three are library files and get committed.

```markdown
## Grader brief
Who the candidate is, the role, the round format, what the company rewards, delivery defects to flag.
Sent with every grading call. Optional but it is what makes the feedback specific.

## hm-001 · Short title
**Q:** The question as the interviewer would ask it.
**Variants:** alternative phrasing one | alternative phrasing two
**Tags:** behavioural, story-migration
**Priority:** 1
**Strong answer contains:**
- ingredient one
**Traps:**
- known failure mode on this question
**Reference:** stories_round.md §2; ../facts_company.md §Section
```

A card is any `## <id> · <title>` heading (`—`, `-`, `|` also work as separators); single-`#` headings group cards and are ignored. Only `**Q:**` matters; `**Priority:**` (1 first, default 2) orders new cards; every other field is optional, and unknown `**Label:**` fields and prose between cards are ignored. Variants may be `|`-separated or bullets. `**Reference:**` paths resolve from the bank's folder (then the repo root); a `§Section` pulls just that heading's section (or a bold `**Q16.**`-style label's paragraph) into the grader call, so ingredients can stay short and the model answer is built from the user's own material. Never change a card id once it has history; retire a card by deleting it (its state is kept and ignored). Write ingredients as components, not scripts — the grader rewards components present, not wording.

## Launch

Read the `CLAUDE.md`/`_index.md` chain down to the bank's folder (for the career deck: `content/career/`), then check the bank and providers:

```sh
python3 .claude/tools/interview_drill.py doctor
python3 .claude/tools/interview_drill.py status --bank content/career/interview_drill/drill_bank_career.md
```

Launch in the background with output redirected, exactly like `/local-conversation` (never pipe it; read the log for the `opened` URL; poll at most every 60 s; stay attached until it ends):

```sh
nohup python3 .claude/tools/interview_drill.py start --bank content/career/interview_drill/drill_bank_career.md --max 10 \
  --provider claude --model sonnet --effort medium > .local_conversations/drill_career.out 2>&1 &
```

Options: `--tag acme` narrows to one tag; `--cram` tops the session up with not-yet-due cards (the night before a round). When nothing is due and no new cards are left, `start` drills the soonest-due cards early instead of refusing (a `nothing-due` event) — the user wants to be able to drill at any moment. The grader should be a capable model at medium effort — Sonnet is the default; honour a requested model. One grading call takes roughly 5–15 s.

In the window: answers are typed or dictated (macOS dictation: fn twice) with a live word count against the 150–300 target; ⌘+Enter submits. "Pass — show me" scores 0 without a provider call and shows the ingredients to retry from. A failed grading call keeps the answer and offers Regrade.

## Scheduling

SM-2 as Anki runs it; only the **first attempt of a session** moves a card. The grader's score is the grade: 0–1 **again** (a lapse: interval back to 1 day, ease −0.2), 2 **hard** (interval ×1.2, ease −0.15), 3 **good** (1 day, then 3, then interval × ease, starting ease 2.5), and a 3 with nothing missed, no trap and no delivery flag counts as **easy** (×1.3 bonus, ease +0.15). Late reviews credit half the extra wait; early (cram) reviews never shrink an interval. Intervals cap at 60 days so every card returns at least every two months. Below 3, the user retries immediately after the verdict and the card comes back once, 3–4 cards later, with another phrasing; retries and in-session repeats are logged but do not move the schedule.

Queue: cards failed last time first, then due cards by how overdue they are relative to their interval, then new cards by priority and file order, capped by `--max`. The asked phrasing is random and avoids the previous one. State from the earlier Leitner version (a `box` field) is migrated on the next review.

## After the session

The `ended` event names the log and state. Read that session's section of `drill_log_<round>.md` and report progress in a few lines: which cards are still weak (`status` lists the weakest and what is due in the coming week), which traps keep firing, what changed since last time. If a pattern repeats across cards (for example "we not I" everywhere), say so and offer to add it to the round's prep notes. Practice answers are practice, not new biographical facts, and grader feedback is agent-authored — don't route either into identity or career records; a genuinely new fact the user states in an answer can be captured the normal way after the user confirms it. Then mark the session reviewed (the launcher already added a daily-log pointer):

```sh
python3 .claude/tools/interview_drill.py mark-reviewed --bank PATH --session SESSION_ID
```

`status` lists unreviewed sessions if the main chat was interrupted.

## Paste-into-any-LLM fallback

```sh
python3 .claude/tools/interview_drill.py export-prompt --bank PATH --max 10 --out .local_conversations/drill_prompt.md
python3 .claude/tools/interview_drill.py import-results --bank PATH --file results.md   # or --file - for stdin
```

The exported prompt carries the due cards, grading rules and grader brief, and tells the chat to finish with a fenced `drill-results` JSON block. Import reads the last such block from whatever the user pastes back, applies the same scheduling, and appends the attempts to the log (source `import-results`). The chat model copies the answers, so they may be less verbatim than the window's.
