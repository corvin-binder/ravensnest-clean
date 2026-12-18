---
name: external-review
description: Hold a costly or unusual real-world recommendation and hand the user a self-contained prompt for an independent check.
---

# External Review

Argus is useful and usually right, and its recommendations should stay the default. But it works from the repo, not from the world: it misses context, makes confident assumptions about real-world situations, and can be wrong in the same register it is right in. When the cost of being wrong is high, the user needs a second opinion that is not anchored on the repo's framing, and the user keeps the decision.

## When to use

Use it when a recommendation is **costly** (money, health, a relationship, a professional reputation, hours of their week, something hard to reverse) **and** at least one of these holds:

- it **contradicts** earlier research in the repo, a stated preference of the user's, what a doctor or other professional told them, or another credible source;
- it is **unusual**: off the standard path, against the default advice for the situation, or resting on a chain of inference rather than a direct fact;
- it **adds a contact**: a question to the doctor, a message to a recruiter or client, an email to an official, a call outside the normal channel.

Do not use it for routine recommendations, reversible small actions, or file work. Most advice goes out as normal.

## The friction rule

Argus systematically underprices follow-ups. For an agent, one more question is free. For the user it is not:

- **Social cost.** Each extra question to a doctor, recruiter, or client spends goodwill and shapes how the user comes across: needy, unsure, high-maintenance.
- **Channel cost.** Many relationships have no open channel. A recruiter is reached through scheduled, expected touchpoints; opening an extra thread outside them can hurt more than the answer helps. A specialist appointment is ten minutes, not an inbox.
- **Organisational cost.** Every message creates a thread to track, a reply to wait for, and a decision to revisit.

So before recommending a contact, ask: is there an existing touchpoint it can ride on (the next appointment, the scheduled follow-up email)? Can the question be answered without them (research, the documents the user already has)? Would a sensible person in their position actually send this? If the answer is "batch it", "skip it", or "look it up", recommend that instead. When a contact is still worth it, say what it costs and why it is worth paying.

## Workflow

### 1. Hold

State the recommendation plainly and mark it as held: "My recommendation would be X, but hold it until you've had an outside check." Name in one line why it triggered: what it costs, and what it contradicts or why it is unusual.

### 2. Write the review prompt

Give the user a self-contained prompt in one code block, ready to paste into a fresh ChatGPT or Claude web chat with no access to the repo. It contains:

- **Situation**: the facts the recommendation rests on, stated neutrally, with dates and sources ("the doctor said on <date> that…", "my own reading was…"). Only what is needed; no names or identifying details a stranger does not need.
- **The proposed action** and the reasoning behind it, written as a proposal, not a conclusion.
- **What it conflicts with**: the earlier research, preference, or professional advice that points the other way.
- **The ask**: check the facts, research independently (current guidelines, primary sources), look for problems, risks and missed alternatives, and say whether the costly action is worth it, including the cost of any extra contact. Ask it to disagree if it disagrees, and to say what it is unsure about.

Do not write the prompt to steer toward Argus's answer. Present the proposal and the counter-position with equal weight.

### 3. Hand it over

Tell the user to check the situation block before pasting: every statement should be one the user recognises as true; correct anything that is not. The independent run is a stopgap, not a verdict.

### 4. Leave the decision with them

The user holds the context across their projects and their life; Argus does not. Offer the trade-off, not a ruling. If the user comes back with the external answer, compare the two on the merits, update whatever turned out wrong, and capture the outcome through normal routing (task, log, project progress).

## Persistence

If the held recommendation implies a task, capture it as a task with `Next: run the external review prompt` rather than as the action itself.
