---
title: Company Sync
created: YYYY-MM-DD
last_updated: YYYY-MM-DD
---

# Company Sync — personal-lib ↔ company-lib

How this library relates to an optional sibling **business repo** and what flows between them.

> _This describes the integration pattern between your personal library and a separate business/company repository (the framework calls it `company-lib`). If you don't run a separate company repo, you can ignore or delete this file. If you do, replace "[your company]" below and keep the sync rules. Delete this note as you adapt it._

---

## The core distinction

**company-lib** tracks **[your company]** as an entity — strategy, product, market, tasks, contacts from a business perspective.

**personal-lib** (this library) tracks **you** as a person — including being a founder/operator, but from the human layer. The personal experience of the work, the goals and values that motivate it, the relationships with team and contacts as people (not just roles).

Overlap is normal. The question is: which library is the primary home?

| Lives in personal-lib | Lives in company-lib |
|----------------------|---------------------|
| Your goals as a founder (why this matters to you) | Company strategy and direction |
| Relationships with team members as people | Team member roles, responsibilities, task ownership |
| Your personal tasks with a work dimension | All company operational tasks |
| Mentors and advisors as people you value | Investors and partners as business contacts |
| Reflections on the experience of the work | Market analysis, product decisions |

---

## Regular sync points

### company-lib → personal-lib
- When a company task has a meaningful personal preparation or follow-up, add it to `content/tasks/todo.md` with the company task ID in the source/ref field
- When someone in company-lib contacts becomes personally significant (beyond the business relationship), add them to `content/people/professional/`
- When a strategic decision affects your personal goals or values alignment, note it in a reflection

### personal-lib → company-lib
- When a personal relationship surfaces a business opportunity or risk, note it in company-lib (relevant contact or ops file)
- When a personal reflection generates a strategic or product insight, it belongs in company-lib
- When your personal todo includes something that is actually a company task, move it there

---

## How to check for sync gaps

Periodically: scan `content/tasks/todo.md` here and your company task list for items that might belong in the other system. If in doubt, the task should live where the primary accountability is.
