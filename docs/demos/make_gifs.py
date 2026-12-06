#!/usr/bin/env python3
"""Render the README demo GIFs: one scripted terminal session per skill.

The sessions are illustrative re-enactments with made-up data (acme-lms,
LMS-142, trainer-01...), not recordings of real work, so nothing private leaks.

    python3 -m pip install pillow
    python3 docs/demos/make_gifs.py            # all GIFs into docs/demos/
    python3 docs/demos/make_gifs.py lessons    # one GIF
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent
FONT_PATH = "/System/Library/Fonts/SFNSMono.ttf"  # Menlo lacks Vietnamese tone marks
FONT_SIZE = 15
COLS, ROWS = 92, 22
PAD_X, PAD_TOP, PAD_BOTTOM = 18, 44, 16

BG = (24, 26, 33)
BAR = (40, 43, 54)
COLORS = {
    "fg": (212, 216, 226),
    "dim": (128, 134, 150),
    "user": (255, 255, 255),
    "tool": (125, 196, 255),
    "ok": (126, 211, 133),
    "warn": (240, 196, 92),
    "bad": (240, 110, 110),
    "accent": (215, 150, 255),
    "head": (255, 170, 110),
}

# Each event: ("type", text) types a prompt, ("tool", text) / ("say", text, color)
# prints a line, ("blank",) prints an empty line, ("wait", ms) holds the frame.
SCENES = {
    "lessons": ("lessons — check past gotchas before touching a tool", [
        ("type", "The Gmail digest shows broken Vietnamese characters, fix it"),
        ("tool", "● Skill(lessons)"),
        ("tool", "● Read INDEX.md  → topic: email (4 lessons)"),
        ("tool", "● Bash grep -ril 'gmail' lessons/"),
        ("say", "  lessons/031-gotcha-email-gmail-clips-non-ascii-html.md", "dim"),
        ("blank",),
        ("say", "lesson: Gmail clips non-ASCII HTML → encode as HTML entities", "accent"),
        ("blank",),
        ("say", "Root cause: the template sends raw UTF-8 inside <td>; Gmail cuts", "fg"),
        ("say", "the body at the first multi-byte run over 102 KB.", "fg"),
        ("say", "Fix: escape non-ASCII to &#NNNN; before sending (mailer.py:48).", "ok"),
    ]),
    "experts": ("experts — triage, then 1-3 specialists or a debate", [
        ("type", "/experts review PR #212 — adds tenant_id to enrolments (migration)"),
        ("tool", "● Skill(experts)  Step 0: gh pr diff 212 · read AGENTS.md"),
        ("say", "Triage: migration on a core table + learner data → LARGE → DEBATE", "head"),
        ("blank",),
        ("say", "Round 1  rails-be   backfill locks enrolments ~40s       [blocker]", "fg"),
        ("say", "         devops     no rollback step in Cloud Build      [should-fix]", "fg"),
        ("say", "         architect  tenant_id should be NOT NULL later   [should-fix]", "fg"),
        ("say", "Round 2  rails-be concedes: batch backfill solves the lock", "fg"),
        ("say", "Round 3  chief → decision brief", "fg"),
        ("blank",),
        ("say", "Khuyến nghị: tách 2 PR — thêm cột + backfill theo batch, rồi NOT NULL", "ok"),
        ("say", "Ý kiến thiểu số (architect): làm 1 PR với maintenance window.", "dim"),
        ("say", "Lesson candidate written: lessons/074-gotcha-rails-backfill-lock.md", "accent"),
    ]),
    "explaining-bug-fixes": ("explaining-bug-fixes — Before / Impact / Fix", [
        ("type", "Write the PR description for the timezone fix"),
        ("tool", "● Skill(explaining-bug-fixes)"),
        ("say", "### Before", "head"),
        ("say", "Due dates were saved as server time, not the org's timezone.", "fg"),
        ("say", "- **A 9 AM Sydney deadline was stored as 9 AM UTC**", "fg"),
        ("say", "### Impact if unfixed", "head"),
        ("say", "- **Every assessment due date for non-UTC orgs (all 38)**", "fg"),
        ("say", "- Students locked out 10-11 hours early; no error shown", "fg"),
        ("say", "### Fix", "head"),
        ("say", "Parse the date in org.time_zone before saving.", "fg"),
        ("blank",),
        ("type", "Reply to the reviewer's comments"),
        ("say", "@reviewer **Timezone parse — ✓ FIXED** in github.com/acme/lms/commit/9f3c1a2", "ok"),
        ("say", "@reviewer **Rename helper — ✗ NOT FIXED.** Kept: used in 12 other places.", "warn"),
    ]),
    "ac-checklist": ("ac-checklist — one QA unit per acceptance criterion", [
        ("type", "Turn the ACs of LMS-142 into ClickUp comments for QA"),
        ("tool", "● clickup_get_task LMS-142 → \"Notification settings\" ✓"),
        ("tool", "● Grep NewClassAssignedNotifier → class_trainers_controller.rb:57"),
        ("tool", "● Read db/seeds.rb → admin-01, trainer-01, trainer-02, class-02"),
        ("tool", "● clickup_create_comment ×7 (1 intro + 6 ACs)"),
        ("blank",),
        ("say", "**AC3 — New Class Assigned** (Trainer)", "head"),
        ("say", "Accounts: admin-01 (actor), trainer-02 (recipient)", "fg"),
        ("say", "Steps: Class Management → class-02 → Add Trainer → trainer-02", "fg"),
        ("say", "       → log in as trainer-02, check /notifications/all", "fg"),
        ("say", "Expected: in-app \"You have been assigned to class-02.\"; NO email", "ok"),
        ("blank",),
        ("say", "Evidence: _(pending)_", "dim"),
    ]),
    "link-ac-comments-to-pr": ("link-ac-comments-to-pr — every AC one click from the PR", [
        ("type", "Link the AC comments into PR #212"),
        ("tool", "● gh pr view 212 --json body → ClickUp task LMS-142"),
        ("tool", "● clickup_get_task_comments → 9 comments, 6 match 'AC<n> — '"),
        ("tool", "● sort by AC number (API returns newest first)"),
        ("tool", "● gh pr edit 212 --body-file /tmp/pr-212.md"),
        ("blank",),
        ("say", "### Manual QA — AC checklist", "head"),
        ("say", "1. [AC1 — Enrolment Confirmed](…/t/LMS-142?comment=901)", "fg"),
        ("say", "2. [AC2 — Assessment Submitted](…/t/LMS-142?comment=902)", "fg"),
        ("say", "3. [AC3 — New Class Assigned](…/t/LMS-142?comment=903)", "fg"),
        ("blank",),
        ("say", "Note: ?comment= links are a URL convention — spot-check one.", "warn"),
    ]),
    "writing-pr-descriptions": ("writing-pr-descriptions — follows each repo's own conventions", [
        ("type", "Open the PR for this branch"),
        ("tool", "● git log --oneline -20 → prefix [f]/[b], ticket LMS-\\d+"),
        ("tool", "● .github/pull_request_template.md found → checklist copied verbatim"),
        ("tool", "● bruno/notifications/ → payload taken from the spec"),
        ("tool", "● base branch: develop · label: pr-review"),
        ("blank",),
        ("say", "Title: [f] LMS-142 - Notification settings per role", "head"),
        ("say", "### ClickUp Task ID + Link (if applicable):", "fg"),
        ("say", "[#LMS-142] https://app.clickup.com/t/LMS-142", "fg"),
        ("say", "### Summary · ### API Changes · ### Evidence", "fg"),
        ("blank",),
        ("say", "Draft ready. Create the PR with this body? (y/n)", "warn"),
    ]),
    "grouped-commits": ("grouped-commits — split a big diff into ordered commits", [
        ("type", "Split my changes into commits"),
        ("tool", "● git status · git diff · git log --oneline -10"),
        ("say", "14 files changed, 3 untracked", "dim"),
        ("blank",),
        ("say", "### Commit 1: chore(deps): Add rrule gem", "head"),
        ("say", "- Gemfile, Gemfile.lock", "fg"),
        ("say", "### Commit 2: feat(db): Add notification_settings table", "head"),
        ("say", "- db/migrate/20261201_create_notification_settings.rb", "fg"),
        ("say", "### Commit 3: feat(notifications): Add per-role settings model", "head"),
        ("say", "- app/models/notification_setting.rb", "fg"),
        ("say", "### Commit 4: test(notifications): Cover role defaults", "head"),
        ("say", "- spec/models/notification_setting_spec.rb", "fg"),
        ("blank",),
        ("say", "Read-only: nothing staged or committed.", "dim"),
    ]),
    "delegating-to-herdr-agents": ("delegating-to-herdr-agents — Claude plans, opencode codes, codex reviews", [
        ("type", "Fix the off-by-one in the pagination helper"),
        ("say", "Root cause: page * size skips the first row (paginate.ts:22)", "fg"),
        ("tool", "● Write TASK-fix-pagination.md (goal, files, checks, guardrail)"),
        ("tool", "● herdr tab create --label fix-pagination"),
        ("tool", "● herdr agent start fixer --kind opencode  (zai-coding-plan/glm-5.3)"),
        ("say", "  … working · working · idle — out/report.md written", "dim"),
        ("tool", "● herdr agent start reviewer --kind codex -- -m gpt-6.1-terra"),
        ("say", "  … review: 0 blockers, 1 nit (rename var)", "dim"),
        ("tool", "● git status → only src/paginate.ts + spec changed; nothing pushed", "tool"),
        ("blank",),
        ("say", "✓ Diff ready for you. Commit it? (shows file list first)", "ok"),
    ]),
    "herdr-projects": ("herdr-projects — the work board, from any agent's shell", [
        ("type", "Add a task to bump Rails to 8.1 and put codex on it"),
        ("tool", "● herdr-projects add \"Bump Rails to 8.1\" --desc \"…\" --delegate \\"),
        ("say", "      --worker.agent codex", "tool"),
        ("say", "  LMS-150 added · agent codex started in its own worktree", "ok"),
        ("blank",),
        ("type", "What's on the board?"),
        ("tool", "● herdr-projects list"),
        ("say", "  LMS-142  done     claude    Notification settings per role", "fg"),
        ("say", "  LMS-148  blocked  opencode  Fix CSV export (needs your OK)", "warn"),
        ("say", "  LMS-150  working  codex     Bump Rails to 8.1", "tool"),
        ("say", "  LMS-151  idle     —         Audit log for SSO logins", "dim"),
    ]),
    "weekly-retro": ("weekly-retro — numbers first, then what to change", [
        ("type", "How did I do this week?"),
        ("tool", "● git log --since='7 days' --author=me (3 repos)"),
        ("tool", "● gh pr list --state merged --search 'merged:>2026-11-29'"),
        ("blank",),
        ("say", "Metric          This week   Last week   Benchmark (DORA elite)", "head"),
        ("say", "PRs merged      6           4           —", "fg"),
        ("say", "Lead time       1.8 days    3.1 days    < 1 day", "fg"),
        ("say", "Review rounds   1.3         2.4         —", "fg"),
        ("say", "Reverts         0           1           change fail < 15%", "fg"),
        ("blank",),
        ("say", "What happened: smaller PRs → half the review rounds.", "ok"),
        ("say", "Next: split LMS-150 before review; aim lead time < 1.5 days.", "accent"),
    ]),
    "explain-be": ("explain-be — backend code in plain words, with TypeScript analogies", [
        ("type", "/explain-be app/jobs/result_mailer_job.rb"),
        ("say", "In one sentence", "head"),
        ("say", "When a trainer marks an assessment, the student gets an email.", "fg"),
        ("say", "Flow", "head"),
        ("say", "Mark button → results_controller.rb:31 → ResultMailerJob (later)", "fg"),
        ("say", "             → result_mailer.rb:12 → email to Anna (8/10)", "fg"),
        ("say", "Syntax decoder", "head"),
        ("say", "perform_later(id)  | queueMicrotask(() => run(id)) | run it later", "fg"),
        ("say", "after_commit :x    | ngAfterSave hook (no call site) | runs on save", "fg"),
        ("say", "Watch out", "head"),
        ("say", "- job = a task the server runs later; a failed email retries 3×", "warn"),
    ]),
    "english-prompt-coach": ("english-prompt-coach — learn English from your own prompts", [
        ("type", "/english-prompt-coach 7d"),
        ("tool", "● python3 collect.py --days 7 → 184 prompts"),
        ("blank",),
        ("say", "### 1. Vietnamese mixed in — ×23", "head"),
        ("say", "✗ fix bug này giúp tôi", "bad"),
        ("say", "✓ Please fix this bug.", "ok"),
        ("say", "Rule: Thay \"giúp tôi\" bằng \"please\" ở đầu câu.", "fg"),
        ("say", "### 2. Missing auxiliary — ×9", "head"),
        ("say", "✗ i still not understand", "bad"),
        ("say", "✓ I still don't understand.", "ok"),
        ("blank",),
        ("say", "Progress vs last week: pattern 1 improving (31 → 23)", "accent"),
    ]),
    "daily-pipeline": ("bin/run-daily.sh — how lessons get here every evening", [
        ("type", "bin/run-daily.sh --dry-run"),
        ("say", "collect   claude 14 · codex 6 · opencode 3 sessions → 41 KB digest", "fg"),
        ("say", "redact    12 org terms, 2 emails, 1 token → placeholders", "fg"),
        ("say", "distill   claude:haiku → 5 lessons (JSON)", "fg"),
        ("say", "merge     +3 new, 2 duplicates by title skipped", "fg"),
        ("say", "          lessons/072-gotcha-git-worktree-stale-lock.md", "dim"),
        ("say", "          lessons/073-technique-rspec-freeze-time.md", "dim"),
        ("say", "          lessons/074-rule-agents-confirm-commit-contents.md", "dim"),
        ("say", "gate      redact re-check: 0 hits ✓", "ok"),
        ("say", "dry-run: no commit, no push", "warn"),
    ]),
}


def load_font():
    try:
        return ImageFont.truetype(FONT_PATH, FONT_SIZE)
    except OSError:
        return ImageFont.load_default(FONT_SIZE)


FONT = load_font()
CW = round(FONT.getlength("M"))
LH = FONT_SIZE + 7
W = PAD_X * 2 + CW * COLS
H = PAD_TOP + PAD_BOTTOM + LH * ROWS


def render(title, lines, cursor=False):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 30], fill=BAR)
    for i, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        d.ellipse([14 + i * 20, 9, 26 + i * 20, 21], fill=c)
    d.text((W // 2, 15), title, font=FONT, fill=COLORS["dim"], anchor="mm")
    shown = lines[-ROWS:]
    for row, (text, color) in enumerate(shown):
        d.text((PAD_X, PAD_TOP + row * LH), text, font=FONT, fill=COLORS[color])
    if cursor and shown:
        text, _ = shown[-1]
        x = PAD_X + round(FONT.getlength(text))
        y = PAD_TOP + (len(shown) - 1) * LH
        d.rectangle([x + 2, y + 1, x + CW, y + FONT_SIZE + 2], fill=COLORS["fg"])
    return img


def build(name):
    title, events = SCENES[name]
    lines, frames, durations = [], [], []

    def snap(ms, cursor=False):
        frames.append(render(title, lines, cursor))
        durations.append(ms)

    snap(600, cursor=False)
    for ev in events:
        kind = ev[0]
        if kind == "type":
            if lines:
                lines.append(("", "fg"))
            prefix = "> "
            text = ev[1]
            lines.append((prefix, "user"))
            for i in range(0, len(text), 3):
                lines[-1] = (prefix + text[: i + 3], "user")
                snap(45, cursor=True)
            snap(700, cursor=True)
        elif kind == "tool":
            lines.append((ev[1], "tool"))
            snap(380)
        elif kind == "say":
            lines.append((ev[1], ev[2]))
            snap(220)
        elif kind == "blank":
            lines.append(("", "fg"))
        elif kind == "wait":
            durations[-1] += ev[1]
    durations[-1] += 3500

    path = OUT / f"{name}.gif"
    palette_src = frames[-1].quantize(colors=64, method=Image.Quantize.MEDIANCUT)
    pal = [f.quantize(palette=palette_src, dither=Image.Dither.NONE) for f in frames]
    pal[0].save(path, save_all=True, append_images=pal[1:], duration=durations,
                loop=0, optimize=True, disposal=1)
    print(f"{path.relative_to(OUT.parent.parent)}  {len(frames)} frames  "
          f"{path.stat().st_size // 1024} KB")


if __name__ == "__main__":
    for name in sys.argv[1:] or SCENES:
        build(name)
