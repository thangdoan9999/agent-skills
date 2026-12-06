---
name: delegating-to-herdr-agents
description: Use when handing a task (code change, evidence recording, PR description draft) to codex or opencode in herdr so Claude only plans and reviews, to cut cost.
---

# Delegating to herdr agents

Claude thinks, the delegate executes. Claude writes the plan, picks the agent, starts it in its own herdr tab, waits for its output, then reviews and shows the human before anything leaves the machine. Run the `herdr` skill's `HERDR_ENV=1` check first.

## 1. Decide what to delegate

Delegate every code change, including a one-line bug fix: opencode executes, then codex reviews the diff. Also delegate evidence recording (`record-pr-evidence`) and PR description drafts (`writing-pr-descriptions`). Claude only investigates the root cause, writes the task file with that context, and checks the result; it edits code itself only when opencode cannot run.

## 2. Pick the agent

| Task | Agent |
|---|---|
| Mechanical change, evidence recording, PR description draft | opencode `zai-coding-plan/glm-5.3` |
| Normal feature or bug in 1–3 files | codex `gpt-6.1-terra`, effort medium |
| BE+FE together, tricky bug, migration, second reviewer | codex `gpt-6.1-sol`, effort high |

opencode always runs on `zai-coding-plan/glm-5.3` (the human's choice): `glm-5.3-highspeed` is broken, and the flash variants are out. The codex ranking sol > terra > luna comes from the names, not from measurement. Before you use a model name, check it in `herdr-projects models <codex|opencode>`.

## 3. Write the task file

Write `<output dir>/TASK-<slug>.md`, so the prompt stays one line and the human can read exactly what the agent was told. Include:
- the goal, and the skill to follow by path;
- the exact repo or worktree path the work runs against, and the files to touch;
- the check commands, taken from the project's `AGENTS.md`/`CLAUDE.md`;
- **one output file** at a fixed path, holding a report or draft;
- the guardrail: the agent returns files only. It does not commit, push, run `gh`, or post anywhere.

## 4. Start the agent in its own tab

Give each agent its own tab, labelled with the task, so the human can review one agent per tab:

```bash
# opencode: v2 has no -m flag for its TUI, so pass the model through config
TAB=$(herdr tab create --workspace "$HERDR_WORKSPACE_ID" --cwd "$PWD" --label "<task>" \
  --env 'OPENCODE_CONFIG_CONTENT={"model":"zai-coding-plan/glm-5.3"}' --no-focus)
PANE=$(echo "$TAB" | python3 -c 'import json,sys;print(json.load(sys.stdin)["result"]["root_pane"]["pane_id"])')
herdr agent start <name> --kind opencode --pane "$PANE"

# codex
herdr agent start <name> --kind codex --pane "$PANE" -- -m gpt-6.1-terra -c model_reasoning_effort=medium

herdr agent prompt <name> "Read <TASK file> and do exactly that task."
```

The agent is running when `herdr agent read <name> --source visible` shows the expected model in its status bar, and `agent get` reports `working` a few seconds after the prompt. `herdr-projects delegate --worker.agent opencode/...` fails with "opencode quit as it started", because it passes `-m`. Use the tab flow above.

## 5. Wait on the output

Wait in the background until the output file exists **and** `herdr agent get <name>` reports a status other than `working`. A plain `agent wait` returns early when the pane is moved or the agent pauses between steps. When the agent ends up `blocked`, read its screen and ask the human before answering it.

## 6. Review, then hand to the human

Review the delegate's work as if a junior wrote it:
- check the diff or draft against the task file;
- check every value against its source (specs, `results.json`, the ticket);
- check that the guardrail held: `git status` is clean wherever the agent was told not to edit, and nothing was posted.

Fix small gaps yourself, or send one follow-up prompt to the same agent. Show the human the result. Commits, pushes, PR edits and posts happen only after their explicit yes. When the task is done and reported, ask the human whether to close the agent's tab and clear it (`herdr tab close <tab>`); close it only on their yes.
