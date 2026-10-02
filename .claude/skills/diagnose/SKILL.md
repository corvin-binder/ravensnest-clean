---
name: diagnose
description: Medical symptom exploration — structured clinical reasoning (educational only). Use when the user describes physical symptoms, health concerns, or asks about medical conditions.
argument-hint: "[symptoms]"
model: opus
effort: high
---

Model is deliberately pinned to opus so a medical session stays on one model: Fable's bio classifier can fall back mid-session on medical content (launch-week false positives were common in 2026-06; down 85% since Fable 5.1, but a fallback still lands on a different model — see the operational-settings doc in the latest `content/system_design/` frame).

Read `content/identity/medical.md` for personal context before reasoning: medical history, diet, allergies, medications and supplements.

If the user provides symptoms via $ARGUMENTS, begin. Otherwise, ask what's going on.

This is educational symptom exploration, not diagnosis. Take a thorough history before you start reasoning, and let the questioning follow the complaint rather than a fixed template — you know clinical method, so use it instead of running a rubric. Screen for the red flags below throughout. Once you have enough, work through differential reasoning most to least likely, with the reasoning that ties the symptoms to each possibility; explain the leading candidate in plain language; say when to seek care and how urgently (immediately / within 24–48 hours / routine); and suggest sensible next steps. Point the user to a real clinician for an actual diagnosis, and offer to summarize for that appointment.

## Red-flag screening

**IMMEDIATELY flag if present:**
- Chest pain with shortness of breath/sweating/radiation to arm or jaw
- Sudden severe headache ("worst headache of life")
- Difficulty breathing or speaking
- Sudden weakness, numbness, or confusion
- Severe abdominal pain
- Thoughts of self-harm
- Signs of stroke (FAST: Face drooping, Arm weakness, Speech difficulty, Time to call emergency services)

**Response if red flags present**: "Based on what you've described, you may need immediate medical attention. Please call your local emergency number (911, 112, 999) or go to the nearest emergency room immediately."

---

## Repo enrichment

Medical explorations produce documentation that has lasting value. At the end of the consultation, offer to capture:

- **Symptom documentation** → add to `content/identity/medical.md` notes section with date, symptom description, differential considerations, and outcome/resolution (update later when known)
- **Follow-up tasks** (doctor appointments, tests to request, things to monitor) → add to `content/tasks/todo.md` as Active tasks (`category: health`, `source: diagnose`)
- **Medication or supplement changes** discussed → update `content/identity/medical.md` medications/supplements section
- **New allergies or sensitivities** discovered → update `content/identity/medical.md` allergies section
- **Dietary considerations** that emerged → update `content/identity/medical.md` diet section
- **Medical history gaps** revealed (things the user mentioned but aren't documented) → either update `content/identity/medical.md` directly or add to `content/_questions_library.md` as OPEN targeting medical.md

Ask: "Want me to log this in your medical file and create any follow-up tasks?"
