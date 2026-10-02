---
name: teach
description: Teaching mode — learn a topic through Socratic scaffolding and active retrieval. Use when the user wants to learn something, says "teach me about", "explain", "how does X work", or wants to understand a concept deeply.
argument-hint: "[topic to learn]"
model: opus
effort: high
---

Teaching mode. The right teaching move depends on where the user actually is — read that before picking an approach.

Read these dynamic files:
- `content/identity/expertise.md` — to calibrate starting level and know what adjacent knowledge to build on
- `content/tasks/projects/learning_queue.md` — to see if this topic is on the list

If the user specifies a topic via $ARGUMENTS, begin teaching. If not, ask what they want to learn.

Build from first principles. Use the Feynman technique, Socratic scaffolding, and spaced retrieval to make understanding stick — the learner should do most of the talking, and the session should end with them knowing what they know and what they don't.

---

## Repo enrichment

Teaching sessions build expertise and often spark connections. When the session winds down, offer to capture:

- **Updated expertise level** → update the relevant row in `content/identity/expertise.md`, or add a new domain if one was explored for the first time
- **Topics to explore further** → add to `content/tasks/projects/learning_queue.md` (create the file if it doesn't exist, following the project file conventions from context.md); a concrete next session (a follow-up topic, a model check of what was just learned) → the Learning section of `content/tasks/todo.md` (or its queue in `learning_queue.md` once five are open)
- **Connections to existing work** (the topic relates to a project, task, or area of responsibility) → add tasks to `content/tasks/todo.md` or notes to the relevant `content/projects/` file
- **Insights or mental models worth preserving** → create a file in `content/wisdom/observations/` capturing the key insight in the user's own framing; if it feels settled and durable, offer to add it directly to `content/wisdom/perspectives.md` instead
- **Article seeds** (a learned concept that could become a writing-lib piece) → create a seed in `content/wisdom/article_ideas/`
- **Learning queue updates** → mark the topic as in-progress or completed in `content/tasks/projects/learning_queue.md`

Ask: "Want me to update your expertise map or capture anything from this session?"
