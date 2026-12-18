---
title: People Index
created: YYYY-MM-DD
last_updated: YYYY-MM-DD
---

# People

Personal CRM. One `.md` file per person, organized by closeness into subfolders.

---

## Structure

| Folder | Who goes here | Treatment |
|--------|--------------|-----------|
| `inner_circle/` | Closest — intimate friends, partner, family who matter most | Deep: full relationship document, psychological dynamics, what I could offer more proactively |
| `friends/` | Regular friends — genuine ongoing relationships | Medium: relationship context, open issues, next action |
| `professional/` | Mentors, collaborators, personally meaningful professional contacts | Focused on the human relationship, not the business one (that's in company-lib) |
| `acquaintances/` | Worth tracking — occasional contact, potential to develop | Light: who they are, why they matter, next action |

## Cross-cutting files

| File | Purpose |
|------|---------|
| `_data_view.md` | Generated summary table of all people — scan view |
| `_reflections.md` | Running reflections on the people system: what am I being asked for, where could I give more proactively, patterns across relationships |

## Adding a person

1. Choose the right folder based on closeness
2. Copy the relevant `_template_<tier>.md` or start from scratch following the conventions
3. Fill in `name`, `relationship`, `last_contact`, and `next_action` in frontmatter
4. Run `python3 .claude/tools/generate_people_views.py` to rebuild the summary tables
5. Add a task to `content/tasks/todo.md` if there's an immediate action

## Notes

- People who appear in both `content/people/professional/` and `company-lib/contacts/` are tracked differently: here for the human relationship, there for the business one. Both can coexist.
- `_data_view.md` and category tables are generated. Edit person frontmatter, not generated rows; keep `name`, `relationship`, `last_contact`, and `next_action` current, since the views are built from them.
- Things to do with someone, gestures to make, or things to bring up with them go in a `## Together` section of their file as `- [ ] **Title** — context (added YYYY-MM-DD)` lines; a person with a long list can get their own `list_together_<name>.md` beside their file. If you run the outreach queue (`_prompts/protocol_outreach.md`), the nightly run reads these lines and has the bots raise one now and then.
- When someone's closeness changes (acquaintance becomes friend), move the file to the appropriate folder and rerun the generator.
