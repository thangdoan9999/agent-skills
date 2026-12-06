# agent-skills

One repo that makes Claude Code, Codex and OpenCode work the same way on every machine:

- **Skills**: reusable workflows any of the three agents can load (PR review, QA checklists, bug write-ups, delegation…).
- **Lessons pipeline**: gotchas and techniques distilled **every evening** from my own agent sessions, company names stripped (the lessons themselves stay in a private repo).
- **Global rules**: one `global/AGENTS.md`, linked into `~/.claude`, `~/.codex` and `~/.config/opencode`.

> The GIFs below are **scripted re-enactments with made-up data** (`acme-lms`, `LMS-142`, `trainer-01`), not recordings of real work.
> This is the public showcase of a private working repo: lessons, playbook and history are left out.
> Each one follows its skill's `SKILL.md` step by step: the prompt you type, the tools it runs, and its output in the exact format the skill prescribes.
> The bar at the bottom names the current step. The daily-pipeline GIF uses real log lines from this repo.
> Regenerate them with `python3 docs/demos/make_gifs.py` (needs `pillow` and `fonttools`, and macOS fonts).

## Contents

| Skill | Use it when you want to… |
|---|---|
| [lessons](#lessons) | check past gotchas before touching a tool or after an error |
| [experts](#experts) | get a PR reviewed or a hard decision argued by specialists |
| [explaining-bug-fixes](#explaining-bug-fixes) | explain a bug fix, review someone's PR, or reply to a reviewer |
| [ac-checklist](#ac-checklist) | turn acceptance criteria into a QA pass anyone can follow |
| [link-ac-comments-to-pr](#link-ac-comments-to-pr) | link each AC's QA comment from the PR description |
| [writing-pr-descriptions](#writing-pr-descriptions) | open or update a PR in the repo's own format |
| [grouped-commits](#grouped-commits) | split a big working tree into ordered commits |
| [delegating-to-herdr-agents](#delegating-to-herdr-agents) | let cheaper agents write the code while Claude plans and reviews |
| [herdr-projects](#herdr-projects) | add, delegate and track tasks on the herdr work board |
| [weekly-retro](#weekly-retro) | see how your week went, in numbers |
| [explain-be](#explain-be) | understand backend code in plain words |
| [english-prompt-coach](#english-prompt-coach) | improve your English from your own prompts |

Start with [Install](#install). Plus the [daily pipeline](#daily-pipeline) that writes the lessons, and the [full setup](#full-setup-owners-machine) for the owner's own machines.

## Install

Pick only the skills you want. Needs `git`, `bash` and `python3`; works on macOS and Linux.

```sh
git clone https://github.com/thangdoan9999/agent-skills.git ~/agent-skills
cd ~/agent-skills

./install-skills.sh --list                    # what each skill does and what it needs
./install-skills.sh                           # choose from a numbered list
./install-skills.sh experts grouped-commits   # or name the skills
./install-skills.sh --all                     # or take every skill
```

Then restart your agent session (Claude Code, Codex or OpenCode) so it loads the new skills.

**Options**

| Option | What it does |
|---|---|
| `--agent claude` | install for one agent only: `claude`, `codex`, `opencode`, or `all` (default) |
| `--copy` | copy the files instead of linking them (they no longer update on `git pull`) |
| `--uninstall <skills>` | remove skills this script installed; anything else is left alone |

**Where the skills go**

| Agent | Folder |
|---|---|
| Claude Code | `~/.claude/skills/<skill>` |
| Codex, OpenCode | `~/.agents/skills/<skill>` |

- **Update:** `git pull` in the clone. Installed skills are links, so they update at once.
- **Safe:** a folder or link you already have under the same name is moved aside as `<skill>.bak.<time>`, never deleted.
- **Dependencies:** `link-ac-comments-to-pr` installs `ac-checklist` with it.
- **What each skill needs** (gh CLI, ClickUp connector, herdr…) is printed by `--list` and again after install.

---

## Skills

### lessons

**What it does:** before a non-trivial task, or when something breaks, the agent looks up `INDEX.md` and `lessons/` for that tool or error, and applies any matching fix.

**You get:** one line naming the lesson it used (`lesson: Gmail clips non-ASCII HTML → encode entities`), so the same mistake isn't made twice.

**Triggers on its own** when a task starts or an error appears.

![lessons demo](docs/demos/lessons.gif)

### experts

**What it does:** an expert council for reviews and decisions.

1. Reads the diff, the repo's `AGENTS.md`, and recent lessons and world news.
2. Triages the problem size:
   - **small** → one specialist answers (SOLO);
   - **medium** → 2-3 specialists review in parallel (PANEL);
   - **large** (migration, auth, payment, learner data) → a 3-round DEBATE.
3. A "chief" merges the findings into a decision brief in Vietnamese: recommendation, evidence, strongest counter-argument, minority opinion.
4. If it caught a real bug, writes a lesson candidate.

13 personas: Rails/PostgreSQL, Angular, NestJS/Prisma, Next.js/React, Expo, AI/LLM, DevOps, architect, Australian VET, LTI/H5P, HR cost, SaaS business, chief.

**Try:** `/experts review PR #212`, "review giúp tôi", "hỏi ý kiến chuyên gia".

![experts demo](docs/demos/experts.gif)

### explaining-bug-fixes

**What it does:** explains a bug to someone who wasn't there, in under a minute. Three cases:

- **Your own fix** → PR description or commit body with **Before → Impact if unfixed → Fix**.
- **Reviewing someone's PR** → one parent review tagging the author, plus one inline comment per must-fix bug.
- **Replying to a reviewer** → one reply per comment, starting `**<Label> — ✅ FIXED** in <commit URL>` or `**❌ NOT FIXED.** <reason>`.

**Try:** "write the PR description for this fix", "reply to the review comments".

**Your own fix:**

![explaining-bug-fixes demo: your own fix](docs/demos/explaining-bug-fixes.gif)

**Reviewing someone's PR, then replying to your own reviewer:**

![explaining-bug-fixes demo: review and reply](docs/demos/explaining-bug-fixes-review.gif)

### ac-checklist

**What it does:** turns a ticket's acceptance criteria into a manual QA pass, **one unit per AC**.

- Finds the real code that triggers each AC (notifier, controller action) instead of guessing.
- Uses real seeded accounts (`trainer-01`, `class-02`), not invented users.
- Output is either a markdown checklist, or **one ClickUp comment per AC** with an `Evidence: _(pending)_` line the tester fills in.

**Try:** "turn the ACs of LMS-142 into ClickUp comments".

![ac-checklist demo](docs/demos/ac-checklist.gif)

### link-ac-comments-to-pr

**What it does:** after `ac-checklist`, adds a **Manual QA — AC checklist** section to the PR description, one link per AC straight to its ClickUp comment.

- Sorts by AC number (the ClickUp API returns newest first).
- Reads the whole PR body first and keeps every other section untouched.
- Warns you to spot-check one link: `?comment=` is a URL convention, not a documented permalink.

![link-ac-comments-to-pr demo](docs/demos/link-ac-comments-to-pr.gif)

### writing-pr-descriptions

**What it does:** writes the PR title and body in **this repo's** format, not a generic one.

- Detects the ticket pattern and type prefix from `git log`.
- Copies the repo's PR template checklist verbatim.
- Takes API payloads only from a real spec (`bruno/`, `.http`, OpenAPI), never invented.
- Finds the base branch and the review label.
- Shows you the draft before running `gh pr create`/`gh pr edit`.

![writing-pr-descriptions demo](docs/demos/writing-pr-descriptions.gif)

### grouped-commits

**What it does:** reads `git status`/`git diff` and proposes separate conventional commits, ordered by layer: deps → config → migrations → domain → UI → routes → tests → docs.

**Read-only:** it never stages or commits; you decide.

![grouped-commits demo](docs/demos/grouped-commits.gif)

### delegating-to-herdr-agents

**What it does:** saves cost by splitting roles.

1. Claude finds the root cause and writes `TASK-<slug>.md` (goal, files, checks, guardrails).
2. **opencode** writes the code in its own herdr tab, on the first model that answers (`zai-coding-plan/glm-5.3` first, then any other available model when it is out of quota).
3. **codex** reviews the diff.
4. Claude checks the result and shows you; nothing is committed or pushed without your yes.

![delegating-to-herdr-agents demo](docs/demos/delegating-to-herdr-agents.gif)

### herdr-projects

**What it does:** lets any agent read and change your herdr work board from its shell: `add`, `list`, `delegate` (agent in its own worktree), `tell`, `report`, `review`, `approve`, schedules and limits.

**Try:** "add a task to bump Rails and put codex on it", "what's on the board?".

![herdr-projects demo](docs/demos/herdr-projects.gif)

### weekly-retro

**What it does:** a weekly retrospective grounded in git and PR data, benchmarked against DORA/SPACE.

**You get:** a metrics table (PRs merged, lead time, review rounds, reverts), what happened, and one or two concrete next steps. No numbers, no verdict.

**Try:** "how did I do this week?", "weekly retro".

![weekly-retro demo](docs/demos/weekly-retro.gif)

### explain-be

**What it does:** explains backend code for non-tech readers and frontend devs. Read-only.

Sections: **In one sentence** → **The story** → **Flow** (with `path:line`) → **Syntax decoder** (backend ↔ TypeScript/Angular) → **Watch out** (callbacks, background jobs, tenant scoping).

**Try:** `/explain-be app/jobs/result_mailer_job.rb`, `/explain-be "how does enrolment work"`.

![explain-be demo](docs/demos/explain-be.gif)

### english-prompt-coach

**What it does:** reads your own prompts from the last 7 days (`~/.claude/history.jsonl`, `~/.codex/history.jsonl`) and finds repeated mistakes and Vietnamese phrases.

**You get:** the top 10 patterns with your exact quote ❌, the natural English ✅, a one-line rule in Vietnamese, 5 ready-to-copy prompt templates, a quiz, and progress against last run (log kept outside the repo).

**Try:** `/english-prompt-coach 7d`.

![english-prompt-coach demo](docs/demos/english-prompt-coach.gif)

---

## Daily pipeline

Every evening at 18:30, launchd/cron runs `bin/run-daily.sh`:

```
collect.py   sessions since last run → user asks + final answers only (0 tokens)
redact.py    org terms (redact.local.txt) + secrets/emails/IPs → placeholders
distill.py   one call to $AK_ENGINE per day → JSON lessons
merge.py     lessons/NNN-<kind>-<topic>-<slug>.md (deduped by title) + INDEX.md
redact.py    gate: any hit → roll back, nothing committed
git commit + push (origin must belong to $AK_REMOTE_OWNER)
```

![daily pipeline demo](docs/demos/daily-pipeline.gif)

## Full setup (owner's machine)

`install.sh` installs every skill **plus** the owner's global rules, local redaction list and the daily lessons job. Others only need [Install](#install).

```sh
git clone git@github.com:thangdoan9999/agent-skills.git ~/thangdoan9999/agent-knowledge
~/thangdoan9999/agent-knowledge/install.sh          # skills/* + global/AGENTS.md links, redact.local.txt, launchd/cron
$EDITOR ~/thangdoan9999/agent-knowledge/redact.local.txt
~/thangdoan9999/agent-knowledge/bin/run-daily.sh --dry-run
```

## Commands

| | |
|---|---|
| `bin/run-daily.sh --dry-run` | distill into the worktree, no gate/commit/push |
| `bin/collect.py --since 24h --dry-run` | sessions per tool and digest size |
| `bin/bench.py --engines claude:haiku codex:gpt-6.1-sol opencode:zai-coding-plan/glm-5.3-flash --judge claude:opus` | compare engines on one digest (blind judge) |
| `launchctl kickstart gui/$(id -u)/com.agent-knowledge.daily` | run the scheduled job now |
| `python3 docs/demos/make_gifs.py [skill]` | regenerate the README GIFs |
| `./install-skills.sh --list` | list skills, what they do and need |

Settings: `config.env` (shared), `config.local.env` (per machine, gitignored).

## License

[PolyForm Noncommercial 1.0.0](LICENSE).

- **Allowed:** install, use, change and share the skills for personal, study, research or other noncommercial purposes; non-profits, schools and public bodies too.
- **Not allowed:** any commercial use, such as selling them, putting them in a paid product or service, or using them in paid client work.
- **Keep the notice:** when you share any part, include the license and its `Required Notice:` line.

For commercial use, ask the owner for a separate license.
