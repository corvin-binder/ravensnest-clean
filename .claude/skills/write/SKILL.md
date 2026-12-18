---
name: write
description: "Long-form article production: turn outlines, drafts or transcripts into finished prose."
---

Consult `/writing-style` for universal anti-AI rules and prose craft principles.

Read for context:
- `content/wisdom/article_ideas/` — check if this piece has a seed with prior thinking
- `content/identity/expertise.md` — calibrate voice and depth to what the author actually knows

For register, use the user's supplied draft or writing samples first. If `writing-lib/` exists and contains relevant finished pieces, read 2–3 as additional voice references. If the repository or samples are absent, proceed from the supplied material and `/writing-style`; ask about audience or tone only when needed to write the piece. Do not require a neighboring repository or invent an established authorial voice.

An article that belongs to `writing-lib/` is not written here: that system's pipeline has the author narrate the final text and the agent never writes its publishable prose (`writing-lib/CLAUDE.md`), so hand the request to its skills. For other writing connected to it, read its `prompts/style_guide.md` if present. An absent optional style guide does not block ordinary writing.

If the user supplied a topic, outline, draft, or transcript, begin. Otherwise ask what they want to write.

---

# Article Production

## 1. Understand the input

The user may provide:
- A topic (write from research)
- An outline with notes (expand into prose)
- A transcript (transform spoken ideas into written form)
- A draft (polish and improve)

Determine which, and ask clarifying questions if the scope or angle is unclear.

## 2. Research if needed

If writing from a topic, research the subject via web search before writing. Gather current information, expert perspectives, and concrete examples.

## 3. Produce the content

Write section by section in a consistent voice. When working from a transcript, keep the style and wording recognizable while making the changes necessary for good writing.

## 4. Self-review

Before presenting, check the draft against `/writing-style`: no AI-slop vocabulary, no formulaic structures (rule of three, listicle disguise), no inflated significance or promotional tone, active voice, varied rhythm, every claim earned rather than asserted. For a piece that will be published, ask whether to run the Pangram check once the draft is final (`/writing-style` §Pangram check); never run it unasked.

## Working from Transcripts

When the input is a spoken transcript being transformed into written form:
- The ideas are sacred — preserve them faithfully
- The wording is a guide — keep recognizable phrasing where it works
- Spoken tics and repetition get cleaned up
- Reorganize for written flow (spoken structure often meanders productively, but writing needs tighter progression)
- Add examples, evidence, or elaboration where the speaker gestured at ideas without fully developing them

---

## Repo enrichment

Writing sessions often produce artifacts worth capturing. When the piece is complete, offer:

- **Finished article** → save to the appropriate location (ask the user where)
- **Article ideas that emerged during writing** (tangents worth their own piece) → create seeds in `content/wisdom/article_ideas/`. Positions in `content/positions/` that survived a test and carry a real thesis are the best seed source.
- **Observations about the user's thinking** (patterns, interests, or positions that surfaced) → `content/identity/observations.md` (observations *of* the user; `wisdom/observations/` holds their own reflections)
- **Expertise updates** (the writing revealed knowledge depth in a domain) → update `content/identity/expertise.md`

Ask: "Want me to save this anywhere or capture anything that came up during writing?"
