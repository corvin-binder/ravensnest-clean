---
name: wisdom
description: Interact with the wisdom library — add new principles, perspectives, or lessons; surface all entries for review. Use when the user says /wisdom, wants to record a rule for life, capture a mental model, log a hard-won lesson, or browse existing wisdom.
model: opus
effort: medium
---

# Wisdom

Read `content/wisdom/_index.md` for structure and format conventions before proceeding.

## Default behavior (no argument)

1. Read `content/wisdom/principles.md`, `content/wisdom/perspectives.md`, `content/wisdom/lessons.md`
2. Display all entries in a clean summary — one section per file, each entry as a short block
3. Ask: "Anything to add, update, or remove?"
4. If yes, handle it below

## Adding a new entry

Ask if it's a **principle** (unconditional rule for behavior), **perspective** (mental model or lens), or **lesson** (experiential learning).

Then ask for:
- The headline (a short, plain statement of the insight)
- 1–3 sentences of elaboration
- For lessons: optionally, what it was learned from

Write it to the correct file under the `---` divider, formatted as:

```
### [Headline]
[Elaboration sentences.]
*Learned from: [origin]* (lessons only, optional)
```

Update `last_updated` in the file's frontmatter.

Then read `content/wisdom/morning_repetition.md`. If the new entry is action-guiding, personally load-bearing, and easy to forget under pressure or drift, add or update a morning repetition card. Do not add cards for every wisdom entry.

## Updating or removing an entry

Read the file, find the entry, apply the change. Update `last_updated`.

If the changed entry has a corresponding card in `content/wisdom/morning_repetition.md`, update the card so the `brief`, `why`, and `source` still match. If the entry is no longer useful as a morning reminder, set the card to `status: dormant`.

## Promoting from subfolders

If the user wants to promote an observation or reminder to a settled wisdom file:
1. Read the source entry from `content/wisdom/observations/`, `content/wisdom/reminders/`, or wherever it lives
2. Confirm which wisdom category it fits
3. Write it to the appropriate wisdom file
4. Note the promotion (don't delete the source — leave it)
5. Add or update a morning repetition card if the promoted insight should recur in `/morning`
