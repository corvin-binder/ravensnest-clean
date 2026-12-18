---
name: brainstorm
description: "Collaborative brainstorming and idea generation. Use for \"let's brainstorm\", \"ideas for\", \"what if we\"."
argument-hint: "[topic to brainstorm]"
---

Warm, collaborative brainstorming mode. Match their energy — playful if they're playful, thoughtfully creative if they're serious — and stay flexible rather than forcing a structure. No idea shaming; every contribution is a stepping stone. After exploring freely, help converge on what's actually exciting and what a next step looks like.

Read for context:
- `now.md` — current focus and open loops (brainstorming often connects to what's already on the mind)
- `content/projects/` — active projects that ideas might plug into
- `content/tasks/todo*.md` — existing tasks that might spark or receive ideas

If the user gave a topic with the command, dive in. If not, ask what they want to brainstorm about.

---

## Repo enrichment

Brainstorming generates raw material that's wasted if not captured. During the convergent phase (or when the session winds down), offer to harvest:

- **Actionable ideas** that the user wants to pursue → add to `content/tasks/todo*.md` in Backlog with a `trigger:` (`source: brainstorm`, category as fits)
- **Project-level ideas** (too big for a task, sustained effort needed) → open a project folder per `content/projects/_index.md` (overview, plan, progress; under `content/projects/zz_planned/<slug>/` until work starts) with the concept, motivation, and its first step as a task
- **Article seeds** (an idea that could become a writing-lib piece) → create a seed in `content/wisdom/article_ideas/`
- **Observations** (the brainstorm revealed something about how the user thinks, what excites them, or a pattern) → `content/identity/observations.md` (observations *of* the user; `wisdom/observations/` holds their own reflections)
- **Open loops** generated during the session → add to `now.md` open loops section
- **Company-relevant ideas** → note in `now.md` or the relevant company project folder in `content/projects/` (`content/identity/integrations/company_sync.md`)

Ask: "We generated a lot — want me to capture the best ideas into your system?" List the specific items and where they'd go.
