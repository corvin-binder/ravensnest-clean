---
name: career-application
description: "Write, revise, or review CVs, cover letters, motivation letters, and application answers in content/career/applications/. Use for any job-application task, including feedback on user-edited drafts and application-folder upkeep."
---

# Career Application

Use the career library as evidence and preserve the user's language and decisions. Do not draft from the target artifact alone.

## Load context first

1. Resolve the real target path with `rg --files content/career/applications`; do not assume an index or a path in the prompt is current.
2. Read the applicable instructions and indexes from the repository root to the target:
   - `CLAUDE.md`
   - `content/career/CLAUDE.md`
   - `content/career/_index.md`
   - `content/career/applications/_index.md`
   - the target application's `CLAUDE.md`
   - any `_index.md` between those files and the artifact
3. Read `content/career/application_playbook.md` and `content/career/submission_plan.md`.
4. Read `.claude/skills/writing-style/SKILL.md` directly. The in-repo copy is canonical.
5. Read the complete artifact being edited. Inspect `git status`, `git diff -- <path>`, and relevant rename history so the user's latest edits are visible. For an untracked or moved file, compare against the prior tracked version when one exists.
6. Read `content/career/cv_master.md` and the relevant sections of `content/career/profile_career.md`, `content/career/cv_background.md`, and `content/career/current_state_career.md`. Search first and expand around the relevant evidence; do not load large files indiscriminately.

For a CV task, also read the application folder's `CLAUDE.md` for company-specific CV judgment and any existing `cv_<company>.md` there. For a prose field, read its material, draft, polished, role-fit, and posting files when present.

## CVs: deliver one finished document

Write the application folder's `cv_<company>.md` directly. Never produce an edit brief against the root `content/career/cv_master.md`, and never enumerate what changed against a baseline — the user sends the CV, not the diff, and the diff costs them a second read to extract the document from the commentary.

- **Cut it to length before handing it over.** Whatever length the root `cv_master.md` fills in the user's real formatting is the target. Over-include while drafting, then cut yourself. Do not deliver a long CV with a ranked cut list attached and call the cutting their job.
- **Above the document, keep only what changes a decision:** the gaps the posting names that the record does not contain, with the wording to concede them; the claim boundaries that must not drift; and any deliberate deviation from the user's own prior edit pass. Three short blocks, not a numbered change log.
- **The root `content/career/cv_master.md` stays untouched.** It is a mirror of the formatted document the user actually sends. They apply what survives there and refresh the mirror.

## Work from authority, not plausibility

- Treat the user-written or the user-edited prose as authoritative. Preserve its claims, framing, register, and deliberate risks unless they ask for a rewrite of them.
- Identify the precise job of this artifact and what belongs in the CV or another field instead. Avoid duplicating evidence merely because it is strong.
- Use only claims supported by the comprehensive career sources or by the user's current input. If useful evidence is missing, name the gap; never invent a client, result, motivation, preference, or level of enthusiasm.
- Keep company-specific wording in the application folder. If new reusable evidence surfaces, add it to `profile_career.md` or `cv_background.md` before relying on it locally.
- Follow American English and the canonical writing-style skill. Remove generic admiration, inflated transitions, rhythmic triads, false contrasts, and other AI-shaped connective prose.

## Match the requested intervention

- **Continue or finish:** keep the existing opening and write only the missing continuation unless a local repair is necessary.
- **Polish:** make the smallest changes that improve clarity, rhythm, specificity, or fit.
- **Review:** diagnose first; do not edit unless the user asks for changes.
- **Create:** for a CV, deliver the finished document, cut to length. For a free-text prose field, use the playbook's material → user draft → polish workflow unless the user explicitly requests a complete draft.

When the user has deleted or rejected a section, determine why it failed from the surviving draft and instructions. Do not recreate the same argument in smoother language.

## Reconcile and verify

After editing:

1. Re-read the complete artifact as a reader would.
2. Check every factual claim against the loaded sources and every requirement against the posting or form.
3. Inspect the final diff to confirm that the user's retained prose was not silently overwritten.
4. Update the target `CLAUDE.md`, index, playbook, or comprehensive source only when the work changed a durable fact, artifact status, or reusable rule.
5. Report what changed, any evidence gap left unresolved, and the exact file edited.
