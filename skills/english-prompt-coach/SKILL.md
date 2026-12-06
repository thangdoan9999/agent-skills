---
name: english-prompt-coach
description: After a feature ships, mine the user's own prompts for repeated grammar mistakes and Vietnamese phrases, and drill the correct English.
disable-model-invocation: true
---

Goal: the user writes every prompt in correct English by reflex. Coach from their **real prompts**, never generic examples.

## 1. Collect prompts

Args may name a window (`7d`, `since 2026-11-10`, a branch/ticket like `LMS-142`). Default: last 7 days.

Run `python3 <this skill's folder>/collect.py --days 7` (the `collect.py` next to this SKILL.md) (or `--since YYYY-MM-DD`, `--grep LMS-142`). It reads `~/.claude/history.jsonl` and `~/.codex/history.jsonl`, drops slash commands, pasted blobs and agent-written task strings, and prints one prompt per line with date.

Done when you hold the user-typed prompts for the window.

## 2. Find patterns

Group by **pattern**, not by sentence. A pattern counts only if it appears 2+ times, or once if it is a Vietnamese phrase the user reaches for in place of English. Look for:

- Vietnamese words/phrases mixed in (`giúp tôi`, `đi`, `nhé`, `cho tôi`, `sửa lại`, `kiểm tra`).
- Grammar: missing auxiliaries (`i still not understand`), wrong tense, missing articles, subject-verb agreement, plural (`a features`), word order in questions, run-ons with no punctuation, lowercase `i`.
- Unnatural wording a native dev would not use (`help me create`, `do exactly that`), plus the idiomatic dev phrase.

Every pattern ends with the user's **exact quote** and frequency.

## 3. Report (in Vietnamese explanation, English examples)

For the top 10 patterns, most frequent first:

```
### 1. <pattern name> — ×<count>
❌ <exact user quote>
✅ <correct English, same meaning, natural dev tone>
💡 <one-line rule, Vietnamese>
```

Then **Prompt templates**: 5 ready-to-copy English sentences for the user's most common requests (review PR, fix bug, explain, commit, create ticket), built from their own phrasing.

Then **Quiz**: 5 Vietnamese prompts the user really wrote; ask them to type the English. Grade their answers when they reply.

## 4. Track progress

Append the run to `~/.agents/english-coach/log.md` (outside any repo; prompts are private): date, window, patterns with counts. Before reporting, read the previous entries and mark each pattern **new**, **improving** (count fell) or **still repeating**. Done when the log has today's entry.
