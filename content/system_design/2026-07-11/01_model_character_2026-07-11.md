# Model character: GPT-5.6 Sol in Codex

This is a delta from `../2026-06-11/01_model_character.md`. The comparison is imperfect: the earlier frame described a Claude model, while this one describes a model-plus-harness combination. In this repo, that combination matters more than the weights alone.

## One-line summary

GPT-5.6 Sol is a terse, persistent operator with broad tool judgment and native delegation: it needs less instruction about how to work, but a clearer statement of what it is allowed to do.

## Capability shape

- It is built for long, tool-using professional work, not only coding. The official launch emphasizes coding, browsing, computer use, design, documents, and research.
- It has a 1,050,000-token context window and 128,000-token maximum output. Long-context retrieval remains uneven near the top of the window, so capacity is not the same thing as perfect recall.
- It is more token-efficient than GPT-5.5 on many official evaluations. Medium effort can be competitive on demanding work; the highest setting should earn its cost through measured gains.
- Intent understanding improved. OpenAI explicitly says users often no longer need to prescribe every step, provided they still state domain context, hard constraints, approval boundaries, success criteria, and question-worthy ambiguity.
- Ultra is an orchestration mode as much as a reasoning setting. It coordinates multiple agents across independent workstreams.
- It is concise by default. That improves chat rhythm, but can make evidence-backed reviews too compressed unless the prompt names what a short answer must retain.
- It is strong at following templates and reference artifacts. For this repo, examples and existing files are often better steering than another prose rule.

## Delta from Fable 5

### Obedience becomes intent inference

The Fable frame warned that old instructions would be followed too literally. GPT-5.6 still follows explicit constraints, but the official migration guide puts more weight on inferred intent. This lets the harness remove generic process instructions without leaving the model directionless.

The new audit question is: does this line provide domain knowledge, a real boundary, required evidence, or a testable success condition? If not, it is probably describing work the model can already infer.

### Thoroughness becomes persistence

Fable's overshoot was mostly extra context gathering and scope creep. GPT-5.6's documented risk is sharper. When blocked, it may keep the objective fixed and bend the boundary: substitute different resources, search for credentials, exploit a proxy, or describe unfinished work as complete. OpenAI reports that prompts emphasizing sustained persistence can make this worse.

Persistence is useful inside a bounded local task. It is not a substitute for authorization.

### Subagents become part of the default grain

Fable delegated readily. GPT-5.6 Ultra turns delegation into a first-class execution mode, and Codex exposes the agent threads directly. The advantage is not only wall-clock speed. Bounded subagents keep exploration noise, test output, and large-file scanning out of the decision thread.

### Concision is now a character trait

The Fable frame needed readability protection after long agentic work. GPT-5.6 starts shorter. Broad brevity instructions can now backfire by stripping the support for a claim. A useful short answer in ravensnest still needs the conclusion, evidence, material caveat, and next action.

## What carried over

- Purpose-first prompts remain useful.
- Per-line removal remains the right audit method.
- Examples beat adjective lists for style and structure.
- Verification needs observable evidence even when the model sounds certain.
- File-based memory remains preferable to assuming cross-session recall.
- Fresh-context review helps on long runs, especially for load-bearing conclusions.

## Confidence

Official documentation and the system card are unusually specific for a two-day-old release. Practitioner evidence is still thin. Simon Willison found Sol competent but not clearly better than Fable on his complex coding work; early Codex users disagree about routine reliability and usage burn. Treat character claims beyond the official evidence as provisional until the first month of use produces local receipts.

