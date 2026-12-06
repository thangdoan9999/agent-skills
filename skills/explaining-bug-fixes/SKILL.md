---
name: explaining-bug-fixes
description: "Use when explaining a bug to someone who wasn't there, in three cases. Your own fix: a PR description, commit body or ticket note covering why it broke and why this fix. Reviewing someone else's PR: a parent review that tags the author, plus one inline comment per must-fix bug. Replying to a reviewer on your own PR: a ✅ FIXED / ❌ NOT FIXED status line per point, linking the fix commit. Skimmable format."
---

# Explaining Bug Fixes

## Overview

A diff shows _what_ changed. It doesn't show _why the old code was wrong_ or _why this fix over the alternatives_. This skill is the format for that explanation: a reviewer with zero debugging context should understand the bug and the fix in under a minute, without reading the full diff first.

## When to Use

- PR description or PR comment explaining a bug fix
- Commit message body for a non-trivial fix
- Ticket/note for a lead reviewing what happened
- **Review comments on someone else's PR**: read [`REVIEWING-A-PR.md`](REVIEWING-A-PR.md). It covers filtering findings, the parent and child comment format, and posting through `gh api`.
- **Replying to a reviewer's comment on your own PR** after pushing the fix: read [`REPLYING-TO-A-REVIEW.md`](REPLYING-TO-A-REVIEW.md). It covers the status-line reply format and posting it in the right thread.

The rest of this file covers your own fix.

Use the plain diff when the PR is a routine feature with no bug, a one-line typo fix, or a change the diff already explains.

## Core Pattern

Four sections, in this order. Skip a section only if genuinely empty (e.g. no `Why this approach` when there was only one reasonable fix).

````markdown
### Before

<One line: what the old code did, stated as fact not blame.>

```<lang>
// <file path> (before)
<smallest snippet showing the actual bug — not the whole function>
```
````

- <bullet: the mechanism, one fact per line>
- <bullet: why it didn't crash / wasn't caught>
- **<bold the exact wrong value or silent failure>**

### Impact if unfixed

- **<bold the blast radius: how many call sites / users / screens>**
- <bullet: concrete observable symptom>
- <bullet: why it was hard to notice (silent, no error, etc.)>

### Fix

<One line: the mechanism of the fix, not "improved X".>

```<lang>
// <file path> (after)
<smallest snippet showing the fix>
```

- <bullet: what changed>
- <bullet: what stayed the same / who is unaffected>

### Why this approach

- Alternative considered: <one line>
- Chosen instead: <one line, the actual reason>

```

## Rules

- **Emphasis:** **bold + UPPERCASE** the 2–4 phrases per point that carry it: the result (**STAYS ON ONE LINE**), the scope (**ALL FOUR**, **desktop AND 375px**), the reason (**ALREADY FIXED ON MASTER**), the outcome (**NEW EVIDENCE**). Key phrases only; emphasising whole sentences makes nothing stand out. Applies to all three cases: own-fix write-ups, review comments on others' PRs, and replies to a reviewer. Review comments on others' PRs follow the lower count in the scannable layout of `REVIEWING-A-PR.md`.
- One fact per line. Short sentences. A reviewer scans, doesn't read prose paragraphs.
- Snippets are the smallest excerpt that shows the bug/fix — not the whole file, not the whole function.
- State mechanism, not adjectives. "Returned `null`, no throw" beats "silently failed."
- No blame framing ("someone forgot to..."). Describe what the code did, not who did it.
- English only if the PR/repo convention is English, even mid-Vietnamese-conversation — match the destination, not the conversation language.
- No em-dash chaining, no "not just X but Y" — see your project's AI-sounding-language guidance if one exists.

## Quick Reference

| Section | One-line job |
|---|---|
| Before | Show the exact wrong code + why it didn't error |
| Impact if unfixed | Blast radius + why nobody noticed |
| Fix | Show the exact new code + what's unaffected |
| Why this approach | The road not taken, one line |

## Common Mistakes

- Writing "Fix" first and "Before" as an afterthought — the reader needs the wrong code before the right code means anything.
- Pasting the whole file instead of the 5-10 lines that matter.
- Skipping "Impact if unfixed" — this is the line that makes a lead actually care.
- Bolding full sentences instead of the 2–4 key phrases in each.
```
