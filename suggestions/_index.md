---
title: "suggestions/ — improvements proposed by people running the template"
purpose: "Where pull requests from existing libraries land: one file per pull request with harness or structure improvements found while merging the template (UPGRADE.md step 6). Read by the template's maintainer, who ports what is worth having and removes the file once it is settled."
---

# suggestions/

Each file is one pull request from someone who merged this template into their own library and found something the template should have. Their agent writes it while merging, following `UPGRADE.md` step 6, and opens the pull request from a branch of their fork. Nothing is ever pushed straight to `main`.

**Name:** `YYYY-MM-DD_<short-topic>.md`.

**Format:** one heading per suggestion. Under each:

- **What:** the behaviour, rule, skill, hook, tool or convention.
- **Why:** the failure it prevents or the gap it fills, as seen in their library.
- **Where:** the template paths it would touch.
- **Proposed text or code**, if any, written generically: "the user", placeholders for accounts, hosts, paths and time zones, and no examples drawn from anyone's life.

No personal content of any kind. Only harness and structure.

The maintainer ports what fits into the template and deletes the file once every suggestion in it is taken or declined.
