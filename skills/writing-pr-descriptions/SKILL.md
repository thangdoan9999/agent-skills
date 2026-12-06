---
name: writing-pr-descriptions
description: Use when creating or updating a pull request title/description in any repo, before running gh pr create or gh pr edit, including stacked PRs (e.g. BE then FE) — detects that repo's own ticket/branch convention, PR template, and API-spec source rather than assuming one team's format
---

# Writing PR Descriptions

> Personal skill, not committed to any repo. Works across projects by detecting each repo's own conventions instead of assuming one team's format.

## Overview

Generic PR-authoring skill. Detect this repo's ticket pattern, type-prefix convention, PR template location, and API-doc source, then draft a reviewer-friendly PR body for explicit approval before creating/updating anything.

## When to Use

- About to run `gh pr create` or `gh pr edit`
- After grouped-commits / finishing-a-development-branch, before opening the PR

## Step 1: Detect This Repo's Conventions

Gather these before writing anything — don't assume a previous repo's format carries over:

1. **Ticket pattern** — check the current branch name and `git log --oneline -20` for a ticket-looking token (e.g. `[A-Z]{2,}-\d+`, or a tracker-specific id). If found, note it. If the repo clearly has no ticket system, skip ticket sections entirely.
2. **Type-prefix convention** — scan the same log for a leading tag (`[f]`, `[feat]`, `fix:`, …) and match it against the current branch's own prefix (`feature/`, `bugfix/`, `chore/`, `docs/`, …). **History wins over the branch name when they disagree** — e.g. a bug fix shipped on a `feature/` branch is still a bug-fix prefix.
3. **PR template** — look for, in order: `.github/pull_request_template.md`, `.github/PULL_REQUEST_TEMPLATE.md`, `pull_request_template.md` / `PULL_REQUEST_TEMPLATE.md` at repo root, `docs/pull_request_template.md`. If found, copy its checklist **verbatim** — don't fix its grammar, don't add or remove items. If none exists, use the fallback in Step 4.
4. **API-spec source** — if the PR adds/changes an API, look for `bruno/`, `http/` (REST Client `.http` files), a Postman collection, or an OpenAPI/Swagger file. Only source payload/response from one of these if it actually documents the endpoint. Never invent a payload or response that isn't in the spec.
5. **Base branch** — `gh repo view --json defaultBranchRef -q .defaultBranchRef.name`, don't assume `master`/`main`.
6. **Review label** — `gh label list --limit 200 --search review`. Use the label that marks a PR as ready for review (e.g. `pr-review`). If the repo has none, or the choice is unclear, leave the label off and say so in the draft.

Ask the user only when something is genuinely ambiguous (e.g. two conflicting prefix conventions active in recent history).

## Step 2: Title

`[type] TICKET-ID[ TICKET-ID...] - Description`

- Multiple tickets: list them all, space-separated.
- No ticket in this repo/branch: `[type] Description` (no dash).
- If a ticket-tracker tool is available (e.g. ClickUp's `clickup_get_task`), fetch the task and use its `name` field as the description — don't paraphrase a nested `[Category]` prefix inside it.
- Convert branch `_`/`-` separators to spaces in the description part.

## Step 3: Body

Section order: the PR template's own sections in the template's order (usually its ticket heading, then its checklist), then **Summary**, **API Changes**, **Evidence**. Keep the template's headings verbatim, e.g. `### ClickUp Task ID + Link (if applicable):`.

**Spacing (Summary only):** inside the Summary section (lead sentence, `**Bug**:` line, each bullet, and the bullets in its `Full change list` `<details>`), put an empty line between every line, so the rendered Summary has space between lines. Leave the checklist exactly as the template lays it out (items on consecutive lines) and don't add spacing to other sections. This is the user's standing preference for every PR body and every `gh pr edit`.

**Ticket section** (if applicable): `[#TICKET-ID] <tracker-url>` under the template's ticket heading.

**Summary — two layers:**

- A skim-in-10-seconds Summary: one lead sentence on what area changed, a `**Bug**:` line for bug PRs (concrete symptom, not "it was broken"), then one bullet per area/component — bold the area, one line for the main point, with its 2–4 key phrases in **bold + UPPERCASE** (the result, the scope, the reason, e.g. **NO LONGER SPLITS**, **ALL FOUR POPUPS**); key phrases only, never whole sentences. A small single-area PR (e.g. one new endpoint) can be a short paragraph with no bullets: what it does, what it reuses, what it does not do (see Example 4).
- A collapsed `<details><summary>Full change list</summary>` block below it holding every concrete change grouped by area. Only needed for PRs touching more than one area — skip it for a small PR and let the Summary bullets carry the whole change.
- Rules: English only even mid-conversation-in-another-language; no em-dash; no AI-sounding filler ("not just X but Y", "improved"/"enhanced"); state the mechanism that changed, not a vague claim; no sub-bullets in the Summary — nesting belongs in `<details>`.

**Checklist** — check `[x]` only items actually true this session (ran lint/tests and they passed). A "Will you update ticket status once this PR is raised?" item is a promise, not a done-check: tick it, as the user's own PRs do. If a security-review line exists and doesn't apply, leave it unchecked and append a short note like `N/A, no auth/tenant/user-input changes`.

**API Changes** (only if Step 1.4 found a spec and the PR touches an API):

- One bullet per endpoint: ``**<spec request name>** `<METHOD> <url as written in the spec>` `` followed by a short parenthetical with who can call it and any required params or limits, e.g. `(MasterAdmin only; rtoNumber required, max 20 characters, trimmed)`. Keep the spec's `{{baseUrl}}` and example values.
- Each endpoint gets its **own** payload `<details>` and its own response `<details>` directly under its bullet — never merge multiple endpoints into one shared block.
- Changing an existing endpoint: show only new/changed fields, collapse untouched ones to a single `....,` line, tag each differing field `// new` or `// changed`. A brand-new endpoint gets the full payload and response.
- GET endpoints have no request payload — show only the Response `<details>`.
- Response source, in order: the API spec's saved example; otherwise the serializer/view (jbuilder, serializer class, DTO) the endpoint renders, cross-checked against its request spec, with realistic example values and the API's real envelope and key casing. Every field shown must exist in that code. If neither source exists, omit the Response `<details>`.
- Error responses the PR introduces or a reviewer should know go inside the same Response `<details>`, after a one-line lead-in naming when they happen (see Example 4).

**Evidence** — paste whatever link/screenshot the user gave. Never fabricate one. When the videos aren't uploaded yet, put a `` `[VIDEO: <folder>/<file>.webm]` `` placeholder where each one goes so the user can drag it in later. Upload and posting steps: `record-pr-evidence/PR-EVIDENCE.md`.

Each AC (or ticket item, for a bug PR) is one `<details>` block written as a **test script a reviewer can replay** without the ticket, following company/lms PR #4573:

````markdown
<details><summary><b>✅ AC1 – SHORT UPPERCASE TITLE OF THE BEHAVIOUR</b></summary>

> **Who:** <account> (password `<pw>`)
> **Where:** <area> → <page>
>
> **Steps**
> 1. <action, bold the UI names you click>.
>    → <what shows, quoting UI text in **bold** or "quotes">.
> 2. ...
>
> **Expected:** <the AC or the ticket's "Expect" line in plain words>.
> **Result:** ✅ <what the video shows>. Bug PR: "Before: <bug>. After: <fixed>."

**Before**

https://github.com/user-attachments/assets/<id>

**After**

https://github.com/user-attachments/assets/<id>

</details>
````

- **Summary**: bold, UPPERCASE, starts with ✅ / ❌ / ⚠️, then `AC<n> –` (bug items: `<n> –`, numbered as the ticket lists them).
- **Description in a `>` blockquote**; videos sit below it, outside the quote. Feature PRs drop the Before video.
- **Steps**: numbered, one action each, each result on its own `→` line quoting exact UI text.
- **Setup** that makes the case reproduce (accounts, seed, font, org setting) goes in a shared `<details><summary><b>PREREQUISITES</b></summary>` block first, or a **Setup:** line when only one AC needs it.
- **Mobile**: `**📱 Mobile (390×844)**` + a `>` line on what differs; embed the video once, later ACs write `*Mobile video: see AC<n>.*` Leave mobile out when the screen has no mobile view, and say why in PREREQUISITES.
- Each block stands alone (its own Who/Where/Steps). Plain English, no internal measurements unless the AC is about them.
- Blank line after `</summary>` and before `</details>`, or GitHub won't render the video.

## Step 4: Fallback Body (No PR Template Found)

```markdown
### Ticket

[#TICKET-ID] <tracker-url>

### Summary

<as in Step 3>

### Checklist

- [ ] Linted/tested locally
- [ ] Tests added for the change (if applicable)

### Evidence

<link/screenshot>
```

## Step 5: Draft, Then Create

Always show the full title + body as a draft and get explicit go-ahead before running:

```bash
gh pr create --base <default-branch> --assignee @me --label <review-label> --title "..." --body "$(cat <<'EOF'
...
EOF
)"
gh pr edit <number> --body "$(cat <<'EOF' ... EOF)"
```

Every new PR, stacked ones included, is created assigned to the user and carrying the review label from Step 1.6. The draft names both. Done when `gh pr view <number> --json assignees,labels` shows them.

### Stacked PRs (e.g. BE first, FE on top)

When one branch holds work that should be reviewed as separate PRs:

1. Check the split is clean: list the top-level dirs each commit touches (`git show --name-only --format= <sha>`). A commit that mixes layers must be split before stacking.
2. Look at existing stacked PRs in the repo (`gh pr list --state all` filtered to non-default bases) for branch and title naming, e.g. `feature/TICKET_BE-...` / `feature/TICKET_FE-...`.
3. Create the lower branch from the default branch and cherry-pick its commits; create the upper branch from the lower branch and cherry-pick the rest. Leave the original branch untouched as a backup.
4. Open the lower PR first (base = default branch), then the upper PR with `--base <lower-branch>`, and put `Stacked on #<lower PR>` as the first line of its Summary so reviewers only read its own commits.
5. Put the branch plan (branch, base, commits) in the draft so the user approves the git operations along with the text.

## Example 1: Small Bug PR (No `<details>` Needed)

Branch `feature/ESQ-1481_...`, tracker task name `[Course Recommendation] Career Booster - Role should be added to the list`:

```markdown
### Summary

Fixes the add-role dropdown in the Career Booster modal.

**Bug**: The add-role dropdown wasn't filtered by the selected Sector. Picking a role from a different sector caused the UI to not render it, so adding a role silently did nothing.

- **`buildAddRoleOptions`**: filter `industryRoles` by `selectedSectorId` before building the dropdown options, extracted into a pure function for testability.

- **Tests**: unit tests covering sector filtering, dedup, and edge cases.
```

Title: `[b] ESQ-1481 - [Course Recommendation] Career Booster - Role should be added to the list`

## Example 2: Large Feature PR (Two-Layer)

```markdown
### Summary

UI rework of the school assessment editor and the student-facing scale question.

- **Questions step**: "Intro Screen" rename, A/B/C answer labels, per-type answer memory.

- **Results step**: card image read-only from the pathway card, "N unselected" badge per rule.

- **Editor shell**: three-pill step band replaces "Step N/3".

<details>
<summary>Full change list</summary>

**Questions step**

- Rename the pre-first-question entry to "Intro Screen" in the panel header and sidebar, drop the Q0 badge.

- Answer options are labelled A, B, C instead of 1, 2, 3.

- ...

**Results step**

- Result card image is shown read-only from the pathway card's own published image.

- ...

</details>
```

## Example 3: API Changes (Changed Endpoint, Only New Fields)

````markdown
### API Changes

- **20-1-1 Update a career provider** `PUT {{baseUrl}}/admin/career-providers/:id`

    <details>
    <summary>Payload</summary>

    ```json
    {
      ....,
      "suburb": "Fortitude Valley",   // new
      "postcode": "4006",             // new
      "state": "QLD"                  // new
    }
    ```

    </details>

    <details>
    <summary>Response</summary>

    ```json
    {
      ....,
      "suburb": "Fortitude Valley",   // new
      "postcode": "4006",             // new
      "state": "QLD"                  // new
    }
    ```

    </details>
````

## Example 4: Small BE PR, New Endpoint (Full Body, Paragraph Summary, Error Response)

A real PR from a repo whose template has the ticket heading first, then the checklist:

````markdown
### ClickUp Task ID + Link (if applicable):

[#ABC-1744] <ClickUp task URL>

### Checklist

1. [x] Have you gave this PR a good name?
2. [x] Have you lint your code locally prior to submission?
3. [x] Have you wrote tests for the changes (if any required)?
4. [x] Have you successfully ran tests with your changes locally?
5. [x] Will you update ClickUp task status once this PR is raised?

### Summary

New admin endpoint to check whether an RTO code is valid. It returns the RTO the code resolves to in the national register. It reuses the registry contacts call that the partner lookup uses, but drops the contacts. It is not tied to a provider and writes nothing.

### API Changes

- **37-3-6 Look up RTO code** `GET {{baseUrl}}/admin/rto/lookup?rtoNumber=21037` (MasterAdmin only; `rtoNumber` required, max 20 characters, trimmed)

    <details>
    <summary>Response</summary>

    ```json
    {
      "data": {
        "number": "21037",
        "legalName": "Example Training Pty Ltd",
        "tradingName": "Example Training",
        "status": "Current"
      },
      "success": true,
      "statusCode": "Ok"
    }
    ```

    An unknown code, or the registry being unreachable or not configured, returns a 400 with a `message`, e.g.

    ```json
    {
      "data": null,
      "success": false,
      "statusCode": "BaseError",
      "code": "BAD_REQUEST",
      "httpStatus": 400,
      "message": "We could not find that RTO number in the national register."
    }
    ```

    </details>
````

Note the checklist keeps that template's grammar ("gave", "lint", "wrote", "ran") verbatim.

## Common Mistakes

| Mistake | Fix |
| --- | --- |
| Assumed one team's ticket/prefix convention in a repo that uses something else | Re-detect per repo in Step 1, don't carry over the last repo's format |
| Generic title like "Fix bug" | Parse branch + history: `[b] TICKET-123 - Description` |
| One shared payload block for many endpoints | Give each endpoint its own payload + response `<details>` |
| Invented response fields because the spec didn't have an example | Derive the shape from the serializer/view and request spec; omit the Response `<details>` only when there's no code to derive it from |
| Dropped the Response entirely because the API spec had no saved example | Build it from the jbuilder/serializer the endpoint renders |
| Endpoint bullet with no access/params note | Add the parenthetical: who can call it, required params and limits |
| Assumed base branch is `master`/`main` | Check the repo's actual default branch |
| Created/edited the PR without showing a draft first | Always show the draft, wait for explicit go-ahead |
| Read a one-letter prefix from your own branch commits (`[b]` = backend) instead of the default branch's history (`[b]` = bug) | Detect the prefix from merged PR titles on the default branch |
| Checked "linted" because the pre-commit hook ran a formatter | Run the real linters on the changed files before checking the box |
| Summary bullets and paragraphs packed on consecutive lines, or spacing added to the checklist | Empty line between every Summary line; checklist stays as the template has it |
| Stacked PR body that doesn't say what it's stacked on | First Summary line: `Stacked on #<lower PR>` |
