---
name: grouped-commits
description: Use when there are multiple unstaged or untracked changes that should be split into separate logical commits, after implementing a feature spanning multiple files or layers
---

# Grouped Commits

> Analyze changed files and propose logically grouped commits with conventional commit messages. Read-only — does not run git commands.

## Process

### Step 1: Read Git State

- Run `git status` to list modified and untracked files
- Run `git diff` (unstaged) to understand what changed in modified files
- Run `git log --oneline -10` to match the repo's commit message style

### Step 2: Read New File Contents

For each untracked file/directory, read the file contents to understand:
- What it exports
- What it imports (dependency relationships)
- Its architectural role (config, infra, migration, domain logic, UI, API handler, entry point)

### Step 3: Group by Architectural Layer

Works across frontend, backend, mobile, CLI, and infra code, in any language. Assign each file to a layer, then group files within the same layer. See `references/layer-rules.md` for the full layer priority table, type detection, and scope detection rules — adapt the path signals there to this repo's actual directory conventions and language, and skip any layer that doesn't apply to this repo (e.g. no database layer in a frontend-only repo, no UI layer in a backend-only repo).

**Layer order:** dependencies → infra/config/tooling → database schema/migrations → utilities/shared/domain logic → UI/components → API/pages/routes/entry points → integration/wiring → tests → docs

**Splitting:** If a single layer has files spanning unrelated domains (e.g., two unrelated features both adding components), split into separate commits by domain.

**Merging:** If a utility file is only used by one component and both are new, merge them into one commit.

### Step 4: Output Commit Plan

Present the grouped commits in this format:

```
### Commit N: type(scope): Description in imperative mood
- path/to/file-a.ts
- path/to/directory/
```

## Constraints

- **Read-only**: Never run `git add`, `git commit`, or any write commands
- **Conventional commits**: Always use `type(scope): description` format — match the repo's existing style from `git log` if it differs
- **Layer ordering**: Commits must be ordered so each builds on the previous
- **No file content in output**: Only list file paths, not diffs or code
