---
name: link-ac-comments-to-pr
description: Use when a GitHub PR's linked ClickUp task already has one comment per AC (see ac-checklist) and you need the PR description to list each AC by name linking to its own ClickUp comment, for reviewers to jump straight to QA evidence
---

# Link AC Comments to PR

> Personal skill, not project-specific. Composes with ac-checklist: that skill posts the per-AC ClickUp comments, this one surfaces them in the PR description. Built from doing this on a real feature PR.

## Overview

Once a ClickUp task has one comment per AC (title + steps + `Evidence:` placeholder), a reviewer reading the PR shouldn't have to open ClickUp and hunt for which comment is which AC. This skill adds a short "Manual QA — AC checklist" section to the PR description: one line per AC, name only, linking straight to that AC's ClickUp comment.

**REQUIRED SUB-SKILL:** Use ac-checklist first if the per-AC comments don't exist yet — this skill only links to comments, it doesn't create them.

## When to Use

- A PR references a ClickUp task (usually in a "ClickUp Task ID + Link" section of the PR body).
- That task already has per-AC comments (one comment per AC, each starting with `AC<n> — <title>`).
- You want reviewers/testers to reach each AC's QA evidence directly from the PR.

Don't use this if the ClickUp task only has a single combined checklist comment — there's nothing to deep-link per AC in that case.

## Workflow

1. **Find the ClickUp task.** Read the PR body (`gh pr view <n> --json body`) for the "ClickUp Task ID + Link" section — reuse that exact domain/workspace/custom-id (e.g. `<workspace>.clickup.com` + `/t/<team-id>/ABC-123`), don't invent a different one.
2. **Fetch the comments** with `clickup_get_task_comments`. The API returns newest-first, so sort by the `AC<n>` number parsed out of `comment_text`, not by API order.
3. **Filter to AC comments only** — match `comment_text` starting with `AC<digits> — `. Skip the intro/setup comment and any threaded replies (evidence updates), which don't match that pattern.
4. **Build the link** for each AC: `<task url>?comment=<comment id>`. ClickUp doesn't return a permalink field for comments and this format isn't officially documented — it's a convention based on the task URL pattern. Flag this to the user so they spot-check one link in the browser.
5. **Read the current PR body in full** (not just the ClickUp section) before writing anything back — the section gets inserted/replaced, the rest of the body must survive untouched.
6. **Insert or replace the section**, placed right before the PR's `### Checklist` section (or at the end if there's no checklist section):
   ```markdown
   ### Manual QA — AC checklist

   Each AC below has its own ClickUp comment on <TASK-ID> with steps and an evidence placeholder:

   1. [AC1 — <title>](<link>)
   2. [AC2 — <title>](<link>)
   ...
   ```
   If this section already exists from a previous run, replace it in place rather than appending a duplicate.
7. **Write the full updated body to a temp file and apply it** with `gh pr edit <n> --body-file <file>` — never pass a hand-typed `--body` for a multi-section description, it's too easy to drop a section.

## Common Mistakes

- **Using API comment order as AC order** — `clickup_get_task_comments` returns newest-first; always parse and sort by the `AC<n>` number.
- **Including the intro/setup comment or evidence replies** in the numbered list — filter strictly on the `AC<n> — ` prefix.
- **Overwriting the whole PR body** instead of reading it first and preserving every other section — the ClickUp link line, the feature summary table, and the submission checklist all need to survive.
- **Inventing a different ClickUp domain/workspace ID** than what's already in the PR — always reuse the exact link already present in the PR's ClickUp section.
- **Presenting the comment-link format as verified** — it's a URL convention, not an API-confirmed permalink; always tell the user to spot-check one.
