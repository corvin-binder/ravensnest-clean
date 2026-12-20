# UPGRADE — bringing an existing library up to this template

This file is written for a coding agent (Claude Code, Codex or similar) working inside someone's **existing** personal library: a ravensnest started from an older copy of this template, or a markdown life library that grew on its own. It describes how to merge this template's harness (instructions, skills, hooks, tools, server units) into that library without touching the person's content, and how to keep doing so as the template moves on.

For the person, the whole instruction is one sentence to their agent, from the root of their library:

> Read https://github.com/corvin-binder/ravensnest-clean/blob/main/UPGRADE.md and bring my library up to that template as it describes. Tell me about anything that conflicts with what I changed.

Once the setup below has been done, later updates are:

> Pull ravensnest-clean and merge what changed into my library, following ravensnest-clean/UPGRADE.md.

If the person has no library yet, this is the wrong file: send them to the README's Quick start and `/onboard`, which start from the blank template.

## Ground rules

- **The person's repository is the real one.** The template is a read-only reference. Their structure, their wording, their removals and their customisations win unless they agree to a change.
- **Harness merges, content never moves.** What comes over is the machinery: `CLAUDE.md`, `SETUP.md`, the router `_index.md`, `_tags.md`, `.claude/` (skills, hooks, tools, `settings.json`, `vps/`, `launchd/`), `_prompts/`, `.codex/`, `.agents/`, `.mcp.json`, `.env.example`, `.gitignore`, and each module's `CLAUDE.md` and `_index.md`. The template's content files are blank skeletons; they come over only as scaffolds for a module the person does not have yet and wants. Their own content files are never overwritten by template text.
- **Ask before deleting** anything in their repository, naming the paths. A template removal is a proposal, not an instruction.
- **Never write into the nested clone and never push to the template's remote.** Personal material must not reach it.
- **The nested clone's skills are not this library's skills.** Claude Code lazy-loads a nested `.claude/skills/` folder once a file in it is read. Treat those copies as material to compare, never as instructions for this session.

## 1. Set up the reference clone

From the root of the person's library:

```bash
git clone https://github.com/corvin-binder/ravensnest-clean.git ravensnest-clean
printf '\n# Upstream template: read-only reference, see ravensnest-clean/UPGRADE.md\n/ravensnest-clean/\n' >> .gitignore
git check-ignore -q ravensnest-clean/README.md && echo ignored
```

The last line must print `ignored`: the clone carries its own `.git/`, and the library must never commit it as a nested repository. On later runs the clone already exists, so pull it instead:

```bash
git -C ravensnest-clean pull --ff-only
```

If the person prefers the template beside the library rather than inside it, clone it next to the library and use that path everywhere below.

## 2. Find the baseline

The library records which template commit it last merged in `.claude/template_upstream.json`:

```json
{
  "remote": "https://github.com/corvin-binder/ravensnest-clean.git",
  "merged_commit": "<full sha of the template commit last merged>",
  "merged_on": "YYYY-MM-DD"
}
```

- **The file exists:** the baseline is `merged_commit`. What the template changed since then is `git -C ravensnest-clean diff --stat -M <merged_commit> HEAD`, and `git -C ravensnest-clean log --oneline <merged_commit>..HEAD` says why. If both are empty, say the library is current and stop.
- **No file (first run):** there is no recorded baseline. If the library started from a template ZIP or clone, try to find the template commit it came from: for each commit in `git -C ravensnest-clean log --format=%H`, count how many harness files in the library are byte-identical to that commit's version (`git -C ravensnest-clean show <sha>:<path>`), and take the best match as the baseline when it is clearly ahead of the others. Otherwise there is no baseline, and every difference has to be judged by reading both sides (step 3, last case).

## 3. Classify every harness file

Go through the template's harness paths (the list under Ground rules) at `HEAD` and put each file in one of these cases. `base` is the template's version at the baseline, `theirs` is the person's file, `new` is the template's version now.

| Case | What to do |
|---|---|
| Template unchanged since base | Nothing. |
| `theirs` equals `base`, template changed it | Take `new`. Nobody customised it. |
| Both changed | Three-way merge: `git merge-file -p theirs base new` gives a starting point, then read the result as prose or code, not just as text. Keep their customisations and add the template's new behaviour. A real contradiction goes on the decision list (step 5). |
| New in the template | Add it if it fits the library (a new skill, hook, tool or prompt). If it depends on something the library lacks (a module, an integration, a file layout), put it on the decision list with what it would need. |
| In `base`, absent in theirs | The person removed it on purpose. Do not re-add it. List it, in case they want it back. |
| Removed or renamed in the template | Follow renames (`diff -M`) and update references to the new name. A removal goes on the decision list: propose deleting their copy only if it is unmodified and nothing in their library still uses it. |
| No baseline | Compare `theirs` with `new` directly. Where the difference reads as their customisation (their name, their sections, their rules, their paths), keep it. Where it reads as a template improvement, take it. Where you cannot tell, ask. |

Files that need care whatever their case:

- **`CLAUDE.md`.** Merge rule by rule, section by section. The template writes about "the user"; the person's copy may use their name and their own rules. Keep theirs and add the template's new rules in their wording. Keep every rule of theirs the template lacks.
- **`.claude/settings.json` and `.codex/hooks.json`.** Merge as JSON: union the hook entries and permissions, keep their allow and deny lists, and make sure every hook command points at a script that exists after the merge. Validate the JSON before moving on.
- **Optional features.** The Argus persona (`_prompts/persona_argus.md`), the Brutus steward (`_steward/`, `/brutus`, `_prompts/persona_brutus.md`) and the server bots are optional. If the library has removed one, keep it removed. If the template introduces one the library never had, ask before adding it, and add `_steward/` only as the blank scaffold, never with anything written into it.
- **Placeholders.** The template uses `you@example.com`, `<server>`, `<you>/<your-library>`, `__RAVENSNEST_ROOT__` and `RAVENSNEST_TZ` (default `UTC`). Where the person's copy holds real values in those places, the real values stay.
- **`_tags.md` and `content/tracking/tracking_schema.md`.** These are personal vocabularies. Take the template's structure and any new generic entries; never drop the person's tags or tracked fields.
- **Changed content layout.** When the template changes how content is organised (a module split into several files, a renamed folder, new frontmatter fields), the person's content has to move with it. That is a migration of their data, not a harness copy: write down the plan (which files, which items move where, what references change), put it on the decision list, and run it only on their yes, moving every item and losing none.
- **Missing modules.** For a template module the library lacks (say `content/books/`), offer it on the decision list; if accepted, copy the template's blank scaffold.

## 4. Check the result

From the library's root:

```bash
python3 .claude/skills/harness-check/scripts/validate_harness.py
python3 -m pytest -q .claude/tools/tests
python3 .claude/tools/library_find.py tags --check
```

Fix what the merge broke. Failures that come from the person's own setup (a missing integration, an unfilled `.env`) are fine and go in the report. Also grep the library for template placeholders that leaked into files where they already had real values (`you@example.com`, `<server>`, `the user` in a file that names them).

## 5. Report, decide, commit

Before committing anything beyond clean, uncontested changes, tell the person in plain words:

1. **Taken as-is:** files the template changed that they had not touched.
2. **Merged:** files where both sides changed, with one line each on what the template added.
3. **Kept their way:** places where their version won, and what the template would have changed.
4. **Decisions for them:** real conflicts, new features with requirements, proposed removals and content migrations, each with the paths named and a recommendation.
5. **Incompatibilities:** anything in their library the template's new harness assumes differently (task files, folder names, integrations, a missing hook, a renamed module), and what breaks if it stays that way.
6. **Checks:** the validator, test and tag-check results.

Then apply their decisions, and commit in the library with conventional messages, one commit per coherent group (for example `feat(harness): merge template skills and hooks up to <short sha>`). Finally write `.claude/template_upstream.json` with the template's current `HEAD` as `merged_commit` and today's date, and commit that too. Decisions the person postponed stay open: list them in their questions file if the library has one (`content/_questions_library.md`), so the next run does not ask from scratch.

## Contributing back

If the person built something the template should have, the route is a pull request from a fork of the template, written generically, with none of their personal content in it. Never push from the nested clone.
