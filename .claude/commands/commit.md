---
description: Commit staged changes with a conventional commit message
allowed-tools: Bash(git add:*), Bash(git commit:*), Bash(git status:*), Bash(git diff:*)
model: haiku
---

<git_status>
!`git status`
</git_status>

<git_diff>
!`git diff --cached`
</git_diff>

Stage any relevant untracked files, then create a commit with a concise, conventional commit message.
If $ARGUMENTS is provided, use it as the commit message directly.
