---
name: pattern
description: "Capture an instance of a known failure pattern firing, or propose a new one. Use for '/pattern', 'I just did the X thing again', or when a debrief reveals a recurring mistake. Appends to the instance log in content/identity/blind_spots.md and refines the entry if warranted."
argument-hint: "[pattern name or 'new']"
model: opus
effort: medium
---

# Pattern

Capture-and-file operation. Logs an instance of a known failure pattern, or proposes a new one. Keeps `content/identity/blind_spots.md` a living document instead of a static description.

If the user wants to dwell on the pattern beyond logging, use the therapeutic or direct challenge style as appropriate.

## Trigger

- `/pattern` — interactive: ask which pattern fired or whether it's new
- `/pattern [name]` — known pattern (fuzzy match against headings in `blind_spots.md`)
- `/pattern new` — propose a new entry

## Workflow

### 1. Identify the pattern

Read `content/identity/blind_spots.md`. Match the user's description (or `$ARGUMENTS`) against existing pattern headings.

- **Match found** → confirm: "Logging an instance of *[pattern title]*. Right one?"
- **Multiple plausible matches** → list them, ask which (or "all that apply")
- **No match** → ask: "This doesn't match an existing pattern. Want to log it as a new candidate, or is it actually one of these *[list 2-3 closest]*?"
- **Argument is `new`** → skip to "Proposing a new pattern" below

### 2. Capture the instance

Ask three short questions (don't over-engineer):

1. **What happened?** — one or two sentences of context. Concrete, dated.
2. **What's the takeaway?** — what would have caught it earlier, or what to do differently next time. One line.
3. **Severity** *(optional, only if it seems load-bearing)* — minor / notable / costly.

### 3. Append to the instance log

In `content/identity/blind_spots.md`, under the matched pattern's `**Recent instances**` section, prepend (newest on top):

```
- YYYY-MM-DD — [one-line context] — [one-line takeaway]
```

If `*(none logged yet)*` is present, replace it.

Update `last_updated` in frontmatter.

### 4. Refine if warranted

After logging, check:

- **Detection signals** — did this instance reveal a signal that should be added to the list? Offer: "This instance suggests a new detection signal: *[X]*. Add it?"
- **Strategy status** — if this is the third+ instance in a few months despite the active strategy, flag: "This is the [N]th instance — the active strategy may not be working. Update status to `not working` or `partial`?"
- **Pattern description** — if the instance reveals a shape the description misses, offer to refine the **Pattern** field.

Don't force changes. Offer; user decides.

### 5. Cross-system flags

- If the instance has an obvious task implication (e.g., a planning gap to fill), offer to add it to `content/tasks/todo.md`
- If a known support could prevent recurrence, mention it from `content/conditions/supports_catalog.md`
- If this is the third+ recent instance of any pattern, suggest using `/therapy` or `/decide` to work it deeper

## Proposing a new pattern

If the instance doesn't fit existing entries:

1. Ask the user to name the pattern (short title)
2. Draft a candidate entry with all six fields (Pattern, Impact, Detection signals, Active strategy, Strategy status, Recent instances) — leave fields the user can't fill yet as `*(to refine)*`
3. Show the draft, get confirmation
4. Append to `content/identity/blind_spots.md` under a new `## [Title]` heading
5. Open a question in `content/_questions_library.md` to flesh out the empty fields

New patterns are provisional until reviewed in the `/weekly-review` pattern audit.

## Notes

- Keep this fast. The whole capture should be <2 minutes when a pattern is known. The point is friction-low logging, not deep work.
- Do not psychoanalyze in this skill — log the fact, optionally offer a deeper skill.
- Identity-file convention: substantive shifts in pattern descriptions should route through `content/_questions_library.md`, not be silently rewritten. Logging instances and adding detection signals is fine direct-edit.
