---
title: Tag Vocabulary
purpose: Defines the tags the library uses, where they are required, and how an agent filters by them. Read before writing or changing a `tags:` line; `library_find.py` reads the domain, name and topic tables below as the list of valid tags, and the topic table as the aliases and home file of each subject for `library_find.py topic`.
created: YYYY-MM-DD
last_updated: YYYY-MM-DD
---

# Tags

A tag answers one question: *which files, across all folders, are about this?* The folder says what kind of thing a file is; the tag says what it is about. Tags come from a fixed list, so an agent can read the whole vocabulary in one screen and filter with it, and so the same subject is never spelled three ways.

There are three kinds, all written in the one `tags:` frontmatter list, domains first, then topics, then names:

```yaml
tags: [health, routines, sleep, alex]
```

The tables below are a starter vocabulary. Adapt the domains to your life once, at `/onboard` or the first weekly review; the names and topics grow by themselves as the library fills.

## Domains

The closed list. Every tagged file carries one to three. Pick by what the file is about, not by where it lives; a file about one thing gets one.

| Tag | Covers |
|---|---|
| `health` | Body, medical findings, diet, sleep, training, substances |
| `psychology` | Patterns, emotions, inner work, blind spots, how the user reacts and why |
| `values` | What the user values, ethics in their own life, how they decide, goals |
| `relationships` | Partner, family, friends, parenthood, social life and social skill |
| `work` | Current paid work: employer or clients, contracts, delivery, colleagues |
| `career` | Job search, applications, interviews, CV, positioning, compensation |
| `finances` | Money, taxes, insurance, bookkeeping, legal and financial documents |
| `home` | Home and moves, vehicles, pets, household admin |
| `ai` | AI: the user's views on it and their work with it |
| `philosophy` | Ethics as a subject, rationality, epistemics, big-picture arguments |
| `meditation` | Contemplative practice and what comes out of it |
| `routines` | Habits, daily structure, planning, productivity, self-tracking |
| `learning` | Study, model checks, things the user wants to understand or be tested on |
| `communication` | Writing, speaking, talks, articles, how the user comes across |
| `community` | Events, meetups, hosting, the communities the user belongs to as people |
| `reading` | Books and taste in reading |
| `biography` | The user's life before and outside the library: formative events, the long arcs |
| `harness` | This library and its agents: structure, skills, bots, the server |

Adding, renaming or dropping a domain is a decision about the library, made with the user and recorded here. If nothing fits a file, the file is probably about a person or project, and the name below is the tag.

## Names

A name tag says who or what a file is about. It is valid when it is the name the library already uses, which is also the string a text search would hit; `library_find.py` picks these up from the folders without a table row:

- **A person:** the first name as in their file under `content/people/` (`alex`), or the whole file stem when the first name is not enough (`alex_morgan`).
- **A project:** its slug, which is its folder name under `content/projects/` and the `project:` value on its tasks.
- **An employer or application:** its folder name under `content/career/`.
- **An admin matter:** its folder name under `content/personal_admin/`.
- **Anything else that recurs** and has no file or folder of its own (a company, a community, a recurring event, an organisation): a row in the table below, the slug in backticks and a line on who or what it is.

| Tag | Who or what |
|---|---|

A name is added to this table when it has come up on three or more days and still has no file or folder. A person who matters enough to tag usually deserves a person file instead.

## Topics

A topic is a subject the user keeps coming back to that is finer than a domain: one they have a position, a condition, a medical section or a project on, or one that has recurred on five or more log entries across three or more days. A topic is added in the turn that first needs it, by one row here; old slugs and spelling variants go in as aliases, so earlier tags keep resolving and `library_find.py topic` finds the text that uses them. The home is the file to read first (a `§` names the section); an empty home is one the user has not named yet. A position on a topic usually becomes its home: `content/positions/position_<topic>.md`.

| Topic | Also matches | Home |
|---|---|---|
| `sleep` | bedtime | `content/identity/medical.md` |
| `diet` | food, allergies, nutrition | `content/identity/medical.md` |
| `medication` | supplements | `content/identity/medical.md` |
| `substances` | caffeine, alcohol | `content/identity/medical.md` |
| `exercise` | training, weights, running | `content/identity/habits.md` |
| `morning-routine` | morning_routine | `content/identity/plan_morning_routine.md` |
| `stress` | overwhelm | `content/identity/psychology.md` |
| `energy` | | `content/conditions/feedback_loops.md` |
| `introspection` | self-knowledge | |
| `tracking` | daily check, metrics | `content/tracking/tracking_schema.md` |
| `writing` | article, newsletter, blog | `.claude/skills/writing-style/SKILL.md` |
| `speaking` | presentation, slides, talk | |
| `interviews` | interview_prep, recruiter screen, drill | `content/career/_index.md` |
| `negotiation` | salary, compensation | |
| `delegation` | | |
| `taxes` | tax, tax return | `content/personal_admin/_index.md` |
| `social-status` | status game, authority, credibility | |
| `rationality` | frames, epistemics | |
| `ai-safety` | alignment | |
| `outreach` | | `_prompts/protocol_outreach.md` |

## Where tags are required

Tags go on the file that is the way into a subject, not on every file behind it. Files deeper in a project, application or person folder are found through that entry file and carry none.

| Place | What is tagged |
|---|---|
| `content/identity/`, `positions/`, `conditions/`, `history/`, `tracking/`, `books/` | Every file except indexes, templates and full-text books |
| `content/synthesis/` | The top-level files and each thread |
| `content/wisdom/` | The flat files and every entry in `observations/`, `reminders/`, `article_ideas/`, `long_term_vision/` |
| `content/people/` | Every person file; for a person with a folder, its `_index.md` |
| `content/projects/` | Each project's `overview_<slug>.md` |
| `content/career/` | The profile, current-situation and interview-prep files (`content/career/_index.md` says which) |
| `content/personal_admin/` | Every markdown file |
| `content/tasks/` | The supporting files (rhythm, recurring tasks, checklists); not the task lists themselves |
| `content/zources/` | Every source, pending and processed |
| `daily_logs/` | The `Tags:` line under each entry: the same vocabulary, names first |

A `writing-lib/` neighbour, if you keep one, has its own vocabulary and index.

## Using them

- **One subject:** `python3 .claude/tools/library_find.py topic <subject>` takes a topic, an alias, a domain, a name or any phrase and prints the home file, the files about it, the sections that treat it, the dated log entries, the sources and the user's earlier writing in `writing-lib/` if that neighbour exists.
- **Filter:** `library_find.py find --tag health` lists every entry file carrying a tag with its stated purpose, a topic counting its aliases; add terms to narrow (`find --tag alex sleep`). With `--scope logs` it lists the daily-log entries whose `Tags:` line carries it.
- **Check:** `library_find.py tags --check` lists tags outside the vocabulary, required files with no domain, and log-entry tags of the last 14 days outside the vocabulary with the nearest topic (`--since` for another start). `library_find.py tags` shows the counts.
- **Write:** one to three domains, then the topics and names the file is substantially about, six tags at most. A word that only appears in the file is not a tag; search finds it without help. No tag for where a file lives or what format it is: the path and `type:` say that.
