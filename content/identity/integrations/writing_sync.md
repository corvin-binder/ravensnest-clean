---
title: Writing Repo Sync
created: YYYY-MM-DD
last_updated: YYYY-MM-DD
---

# Writing Repo Sync — personal-lib ↔ writing repo

How an optional sibling **writing repo** and this personal library connect.

> _This describes the integration pattern between your personal library and a separate writing/content repository (the framework's reference example is called `writing-lib`). If you don't keep a separate writing repo, you can ignore or delete this file. Otherwise, swap in your own repo name and keep the flows. Delete this note as you adapt it._

---

## The relationship

The **writing repo** is the active writing system — projects, drafts, tools, published pieces.

**personal-lib** (this library) is the life system — but it's also a source of material and a destination for insights that come out of the writing.

---

## Flows

### personal-lib → writing repo

- Article ideas generated in `content/wisdom/article_ideas/` are seeds for writing projects. When one becomes active, create a project folder in the writing repo and note it here.
- Observations in `content/wisdom/observations/` can seed pieces. If a piece takes shape, move the seed to `article_ideas/` first, then to the writing repo when it's real.
- Personal context in `content/identity/` can inform writing — particularly the psychology, values, and expertise files inform the voice and perspective in articles.

### writing repo → personal-lib

- Published articles reveal what you think and value — they're a record of intellectual and emotional positions. Major articles worth referencing for self-understanding can be noted in `content/identity/` or `content/wisdom/observations/`.
- The writing process itself surfaces insights that should flow back — things noticed while writing, changes in position, patterns in what topics keep pulling attention.
- If a piece generates significant feedback or has an impact, note it in `content/wisdom/observations/` as data about what resonates with an audience.

---

## Article ideas status

Track which article ideas from `content/wisdom/article_ideas/` are active in the writing repo:

| Idea | Status | Writing-repo folder |
|------|--------|--------------------|
| | | |
