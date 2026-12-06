---
name: lessons
description: Personal cross-project lessons learned (tool and framework gotchas, debugging patterns, how the user wants agents to work). Use when starting a non-trivial task, when an error or unexpected behaviour appears, or before touching a tool, library or workflow that may have bitten before.
---

Lessons live in `~/thangdoan9999/agent-knowledge/` (one file per lesson under `lessons/`, named `NNN-<kind>-<topic>-<slug>.md`, distilled daily from past sessions). Look up only what bears on the task at hand:

1. Read `~/thangdoan9999/agent-knowledge/INDEX.md`: one line per topic with its latest titles, then the same lessons by kind (gotcha / technique / rule) and by date. Links go straight to each lesson file.
2. Pull the matching entries: `grep -ril '<keyword>' ~/thangdoan9999/agent-knowledge/lessons/` for each technology, error text or practice in play (or `ls lessons/*-<topic>-*`), then read the matching files.
3. Apply each relevant lesson's **Fix**, **Steps** or **In practice** (older entries: **How to apply**), and name it in one line when it changes what you do ("lesson: Gmail clips non-ASCII HTML → encoding entities").

Done when every technology and error in the current task has been checked against the index, and each matching lesson is either applied or judged irrelevant.

Lessons are general engineering knowledge; the project's own docs, `AGENTS.md`/`CLAUDE.md` and the user's instructions outrank them when they conflict.
