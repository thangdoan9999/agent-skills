---
name: ac-checklist
description: Use when a feature has a list of acceptance criteria (from a ticket, spec doc, or sheet) and you need to turn it into a manual QA pass — either a markdown checklist to hand someone, or individual ClickUp comments (one per AC) that get updated with evidence as each is tested
---

# AC Checklist

> Personal skill, not project-specific. Built from doing this for a notification-settings ticket across a Rails + Angular multi-tenant app, but the workflow applies to any ticket with an AC list.

## Overview

An AC checklist is **one unit per AC**, not one per step. Under each AC, nest plain (non-checkbox) bullets: which account to use, any precondition/setup, numbered action steps, and the expected result. One unit per AC keeps it fast to tick through; a unit per step turns an 18-AC feature into 70+ clicks and nobody finishes it.

The steps must be grounded in **real accounts and real trigger code**, not invented. Guessing ("log in as a trainer and do something") produces a checklist nobody can actually follow.

Two output shapes share this same content, chosen by where the testing will happen:
- **Markdown checklist** — one file, checkboxes, for a doc/PR/chat.
- **ClickUp comments** — one comment per AC on the ticket itself, each with a blank evidence line, so the tester updates evidence in place as they go instead of editing a shared block.

## When to Use

- A ticket/doc has a numbered AC list (or a spec sheet with rows) and QA needs a manual pass.
- The feature has multiple roles/accounts, each seeing different behavior.
- The feature involves async effects (emails, background jobs, notifications) that need a specific place to verify them.

Don't use this for a single-AC bugfix — just describe the repro steps directly.

## Workflow

1. **Get the spec.** Pull the AC list from the ticket + any linked doc/sheet (ClickUp doc, Google Sheet, Figma spec). Note defaults, conditions, and read-only/gated behavior per row — these become the "Expected" line.
2. **Ground each AC in actual trigger code**, don't guess the steps. Grep the codebase for the class/action/notifier tied to each AC's event (e.g. a `*Notifier`, `*Action`, or controller action). Read where it's called from to find the real user-facing action that fires it (which UI screen, which button, which background worker). This is what makes steps executable instead of hand-wavy.
3. **Use real test accounts and seed data**, don't invent placeholder users. Check what's actually seeded locally (roles, permissions, existing classes/enrolments/records) and name those exact accounts/entities in the steps (e.g. "class-01", "trainer-01") so the tester doesn't have to improvise setup.
4. **Pick the output shape** (markdown checklist vs ClickUp comments — ask if unclear) and write it in the exact shape below.

## Format: Markdown Checklist

Wrap the whole thing in a fenced ` ```markdown ` block so the user can copy-paste the raw source (not the rendered checkboxes).

```markdown
- [ ] **AC<n> — <short title>** (<role/condition>)
  - Account(s): <real account(s)>
  - Precondition: <only if setup is needed beyond login>
  - Steps: <action> → <action> → check <specific page/URL>
  - Expected: <what should appear, and where async effects land (e.g. a dev mail-catcher URL, a background-job queue)>
```

Example (from a notification-settings feature):

```markdown
- [ ] **AC6 — Unit Result Accepted** (Trainer, gated by RTO setting)
  - Accounts: student-01 (accepts), trainer-01 (marks + recipient, class-01)
  - Precondition: `rto_student_accept_unit_result_required = true`
  - Steps: student-01 completes a unit on class-01 → trainer-01 marks final result → student-01 clicks Accept → trainer-01 checks `/notifications/all`
  - Expected: in-app "Unit Result Accepted", NO email by default; flip setting to false → row disappears from settings
```

## Format: ClickUp Per-AC Comments

Same content, split one AC per comment instead of one checkbox per row. Drop `[ ]`/`[x]` — ClickUp comments aren't checklist items, so progress is tracked by whether the `Evidence:` line has been filled in, not by a checkbox state.

1. **Confirm the task first.** Call `clickup_get_task` with the ticket's custom ID (e.g. `ABC-123`) and confirm the title/task before posting — posting to the wrong task is hard to clean up.
2. **Post one intro comment first**, with shared setup info that would otherwise repeat in every AC comment (URLs, dev mail-catcher link, background-job requirement).
3. **Post one comment per AC**, in order, using `clickup_create_comment` (`entity_type: "task"`, `entity_id`: the task's real id from step 1, not the custom id).

Per-AC comment body:

```
**AC<n> — <short title>** (<role/condition>)
Accounts: <real account(s)>
Steps: <action> → <action> → check <specific page/URL>
Expected: <what should appear, and where async effects land>

Evidence: _(pending)_
```

Example intro comment:

```
Setup notes for the AC checks below:
- In-app: /notifications/all (admin/trainer) or /student/notifications/all (student)
- Email: http://localhost:8080/letter_opener (dev mail catcher, not a real inbox)
- Background jobs: `cloudtasker` must be running locally for async notifiers
```

Example AC comment (from a notification-settings feature):

```
**AC3 — New Class Assigned** (Trainer)
Accounts: admin-01 (actor), trainer-02 (recipient)
Steps: As admin-01, Class Management → class-02 (currently only trainer-01) → Add Trainer → assign trainer-02 → log in as trainer-02, check /notifications/all
Expected: in-app "You have been assigned to class-02."; NO email ever sent for this row

Evidence: _(pending)_
```

## Common Mistakes

- **Checkbox/comment per step instead of per AC** — defeats the point; the checklist becomes too slow to tick through.
- **Generic steps** ("perform the action that triggers X") instead of the actual UI path or real entity names — untestable without the author re-deriving it.
- **Skipping the code-grep step** — without finding the real trigger (notifier/action/controller), steps are guesses and often wrong about which role receives what.
- **Forgetting async verification spots** — if the feature involves email or background jobs, say explicitly where to check (mail catcher URL, job runner requirement) or the tester won't know what success looks like.
- **Inventing accounts/data** — always check what's actually seeded before writing steps; a checklist that references accounts that don't exist is useless.
- **Posting ClickUp comments without confirming the task ID first** — a custom ID typo posts 19 comments to the wrong ticket.
- **Skipping the intro comment** — without it, every AC comment either omits setup info or repeats it 18 times.
