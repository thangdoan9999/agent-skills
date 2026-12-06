# Replying to a reviewer on your own PR

The reader is the reviewer, and the fix is already pushed. The reply tells them it is done and where to look; the commit carries the detail.

## Steps

1. **Collect the comments.** Inline: `gh api repos/<owner>/<repo>/pulls/<n>/comments`. Conversation tab: `gh api repos/<owner>/<repo>/issues/<n>/comments`. Done when every reviewer comment is paired with the commit that addresses it (`git rev-parse <sha>` for the full SHA).
2. **Draft one reply per comment** in the format below and show them in chat.
3. **Post after explicit approval** (see Posting), then give the user each reply's URL.

## Format

Every reply opens each point with a **status line**: the point's label, an icon and one uppercase status word, then one short sentence. Leave a blank line after each status line so each point has room to breathe.

After the status line, emphasise the key phrases per the **Emphasis** rule in `SKILL.md` (e.g. **ALREADY FIXED ON MASTER**, **NEW EVIDENCE**).

- `**<Label> — ✅ FIXED** in <sha>. <what the user now sees.>`
- `**<Label> — ❌ NOT FIXED.** <short reason.>`

Every point gets one of the two, decided before posting; an unfixed point is ❌ NOT FIXED with its reason. The label is the reviewer's own (Blocking, Nit, Optional, F1…).

### Inline thread

Reply in the thread itself, tagging the reviewer:

```markdown
@<reviewer> **✅ FIXED** in https://github.com/<owner>/<repo>/pull/<n>/commits/<full-sha>. <one sentence, only when the fix differs from the ask.>
```

Each reply links the commit for its own comment.

### All findings in one comment

When the findings sit in one review body or conversation comment, post one conversation comment:

```markdown
@<reviewer> Thanks for the review!

- **Blocking — ✅ FIXED** in <short-sha>. <one-sentence result.>

- **Nit — ❌ NOT FIXED.** <short reason.>

**<Evidence title, e.g. 360px>**

[UPLOAD: <file>.png]

<details>
<summary>How the fix works</summary>

<explanation: what changed, what was checked.>
</details>
```

- Keep the reviewer's reading time short: status lines on top, the explanation inside `<details>`.
- Evidence (screenshots, videos, tables) sits outside `<details>`, each under its own bold title. Its layout is flexible: group or tabulate it to fit the case. For screenshots, see the annotated screenshots section of `record-pr-evidence`.

### Follow-up after an earlier reply

When you change a fix you already replied about, post a follow-up in the same short shape: tag, finding ID, what changed in one clause, the one commit that matters, and any action the reviewer or deployer must take.

```markdown
@<reviewer> Follow-up on F3: moved the owner backfill to a maintenance task (https://github.com/<owner>/<repo>/pull/<n>/commits/<full-sha>). After deploy, run `Maintenance::BackfillOwnerAdminRoleTask` once.
```

- Link only the commit that carries the change the reviewer cares about, not every related commit.
- Leave out implementation detail (callbacks, helpers, where the PR description was edited). The commit carries it.

## Posting

- **Inline comment**: reply in its thread with `gh api repos/<owner>/<repo>/pulls/<n>/comments/<comment-id>/replies -f body="..."`.
- **Conversation comment**: `gh pr comment <n> --body "..."`.
