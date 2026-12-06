#!/usr/bin/env python3
"""Render the README demo GIFs: one scripted Claude Code session per skill.

Each scene follows its skill's SKILL.md step by step and prints output in the exact shape the
skill prescribes. The data is made up (acme-lms, LMS-142, trainer-01...), so nothing private
leaks; lessons and pipeline log lines use the real formats of this repo.

    python3 -m pip install pillow fonttools
    python3 docs/demos/make_gifs.py            # every GIF into docs/demos/
    python3 docs/demos/make_gifs.py experts    # one GIF

macOS fonts: SF Mono (text, bold via its weight axis), Apple Symbols (⎿), Apple Color Emoji.
"""
import sys
import unicodedata
from pathlib import Path

from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent
COLS, ROWS = 100, 30
FS = 14
PAD_X, HEAD, FOOT = 16, 34, 50

MONO = "/System/Library/Fonts/SFNSMono.ttf"
FALLBACKS = ["/System/Library/Fonts/Apple Symbols.ttf", "/System/Library/Fonts/Menlo.ttc"]
EMOJI = "/System/Library/Fonts/Apple Color Emoji.ttc"

BG, BAR, FOOT_BG = (22, 24, 30), (38, 41, 52), (30, 33, 42)
C = {
    "fg": (214, 218, 228), "dim": (120, 126, 142), "user": (255, 255, 255), "tool": (110, 200, 130),
    "name": (255, 255, 255), "ok": (120, 210, 130), "warn": (238, 192, 90), "bad": (238, 108, 108),
    "accent": (200, 150, 255), "head": (255, 168, 106), "link": (110, 175, 255), "gutter": (70, 75, 92),
    "pill": (215, 119, 87),
}


def font(weight):
    f = ImageFont.truetype(MONO, FS)
    f.set_variation_by_axes([weight, weight])
    return f


REG, BOLD = font(400), font(700)
CMAP = TTFont(MONO).getBestCmap()
FB = [(ImageFont.truetype(p, FS), TTFont(p, fontNumber=0).getBestCmap()) for p in FALLBACKS]
EMO = ImageFont.truetype(EMOJI, 20)
CW = round(REG.getlength("M"))
LH = FS + 7
W = PAD_X * 2 + CW * COLS
H = HEAD + LH * ROWS + FOOT + 10
_emoji_cache = {}


def cells(ch):
    if unicodedata.combining(ch) or ch == "️":
        return 0
    if ord(ch) >= 0x1F000 or ch in "✅❌⚠" or unicodedata.east_asian_width(ch) in "WF":
        return 2
    return 1


def width(text):
    return sum(cells(c) for c in text)


def emoji_img(ch):
    if ch not in _emoji_cache:
        im = Image.new("RGBA", (40, 40), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((0, 0), ch, font=EMO, embedded_color=True)
        box = im.getbbox() or (0, 0, 20, 20)
        side = LH - 4
        _emoji_cache[ch] = im.crop(box).resize((side, side), Image.LANCZOS)
    return _emoji_cache[ch]


def draw_text(img, d, x, y, text, color, bold=False):
    """Draw text on a fixed cell grid with font fallback; return the next x."""
    for ch in text:
        n = cells(ch)
        if n == 0:
            continue
        cp = ord(ch)
        if cp in CMAP:
            d.text((x, y), ch, font=BOLD if bold else REG, fill=color)
        elif ch in "✅❌⚠" or cp >= 0x1F000:
            img.paste(emoji_img(ch), (x, y - 1), emoji_img(ch))
        else:
            for f, cm in FB:
                if cp in cm:
                    d.text((x, y), ch, font=f, fill=color)
                    break
        x += CW * n
    return x


def spans(text, color, markdown):
    """Split '**bold**' runs when the line is rendered (assistant text); raw drafts keep the stars."""
    if not markdown or "**" not in text:
        return [(text, color, False)]
    out, bold = [], False
    for part in text.split("**"):
        if part:
            out.append((part, color, bold))
        bold = not bold
    return out


# A transcript line: (prefix spans, body spans, background)
def L(body, color="fg", prefix=(), markdown=False, bg=None):
    return (list(prefix), spans(body, color, markdown), bg)


def render(title, lines, step, cursor=False):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 30], fill=BAR)
    for i, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        d.ellipse([14 + i * 20, 10, 26 + i * 20, 22], fill=c)
    draw_text(img, d, (W - width(title) * CW) // 2, 8, title, C["dim"])
    shown = lines[-ROWS:]
    for row, (prefix, body, bg) in enumerate(shown):
        y = HEAD + row * LH
        if bg:
            d.rectangle([0, y - 3, W, y + LH - 3], fill=bg)
        x = PAD_X
        for text, color, bold in prefix + body:
            x = draw_text(img, d, x, y, text, C[color], bold)
        if cursor and row == len(shown) - 1:
            d.rectangle([x + 1, y, x + CW - 1, y + FS + 1], fill=C["fg"])
    fy = H - FOOT - 4
    d.rectangle([0, fy, W, H], fill=FOOT_BG)
    if step:
        n, total, label, note = step
        pill = f" STEP {n}/{total} "
        pw = width(pill) * CW
        d.rounded_rectangle([PAD_X, fy + 12, PAD_X + pw, fy + 34], radius=6, fill=C["pill"])
        draw_text(img, d, PAD_X, fy + 15, pill, (255, 255, 255), True)
        x = draw_text(img, d, PAD_X + pw + 12, fy + 15, label, C["name"], True)
        if note:
            draw_text(img, d, x + CW * 2, fy + 15, note, C["dim"])
    return img


def read_ms(text, base, per_char):
    """Time a line stays as the newest one: enough to read it, capped so a GIF keeps moving."""
    return min(base + per_char * width(text), 2600)


class Scene:
    def __init__(self, title):
        self.title, self.lines, self.frames, self.durs, self.texts = title, [], [], [], []
        self.step, self.after_tool, self.in_say = None, False, False

    def snap(self, ms, cursor=False):
        self.frames.append(render(self.title, self.lines, self.step, cursor))
        self.durs.append(ms)

    def run(self, events):
        self.snap(700)
        for ev in events:
            kind, args = ev[0], ev[1:]
            self.texts += [a for a in args if isinstance(a, str)]
            getattr(self, "ev_" + kind)(*args)
        self.durs[-1] += 6000
        return self

    # --- events -----------------------------------------------------------
    def ev_step(self, n, total, label, note=""):
        self.step = (n, total, label, note)
        self.in_say = False
        self.snap(1700)

    def ev_type(self, text):
        if self.lines:
            self.lines.append(L(""))
        pre = [("> ", "dim", True)]
        bg = (44, 47, 58)
        self.lines.append(L("", prefix=pre, bg=bg))
        for i in range(0, len(text), 3):
            self.lines[-1] = L(text[: i + 3], "user", prefix=pre, bg=bg)
            self.snap(40, cursor=True)
        self.snap(650, cursor=True)
        self.lines.append(L(""))
        self.after_tool = self.in_say = False

    def ev_tool(self, name, args=""):
        if self.lines and self.lines[-1][1] and self.lines[-1][1][0][0]:
            self.lines.append(L(""))
        body = [(name, "name", True), (f"({args})" if args else "", "fg", False)]
        self.lines.append(([("● ", "tool", False)], body, None))
        self.after_tool, self.in_say = True, False
        self.snap(read_ms(name + args, 550, 8))

    def ev_out(self, text, color="dim"):
        pre = "  ⎿  " if self.after_tool else "     "
        self.after_tool = False
        self.lines.append(L(text, color, prefix=[(pre, "dim", False)]))
        self.snap(read_ms(text, 220, 9))

    def ev_say(self, text, color="fg"):
        if not self.in_say:
            if self.lines and self.lines[-1][1] and self.lines[-1][1][0][0]:
                self.lines.append(L(""))
            self.lines.append(L(text, color, prefix=[("● ", "name", False)], markdown=True))
            self.in_say = True
        else:
            self.lines.append(L(text, color, prefix=[("  ", "fg", False)], markdown=True))
        self.after_tool = False
        self.snap(read_ms(text, 300, 15))

    def ev_md(self, text, color="fg"):
        """A raw draft line (PR body, comment): literal markdown in a gutter."""
        if self.lines and self.lines[-1][0] and self.lines[-1][0][0][0] != "  │ ":
            self.lines.append(L(""))
        self.in_say = False
        self.lines.append(L(text, color, prefix=[("  │ ", "gutter", False)]))
        self.after_tool = False
        self.snap(read_ms(text, 260, 13))

    def ev_term(self, text, color="fg"):
        """Plain terminal output (no Claude Code tool frame around it)."""
        self.lines.append(L(text, color))
        self.after_tool = self.in_say = False
        self.snap(read_ms(text, 220, 9))

    def ev_note(self, text):
        self.lines.append(L("# " + text, "accent"))
        self.after_tool = self.in_say = False
        self.snap(read_ms(text, 300, 14))

    def ev_blank(self):
        self.lines.append(L(""))

    def ev_wait(self, ms):
        self.durs[-1] += ms


def save(name, scene):
    path = OUT / f"{name}.gif"
    # One palette for all frames, built from a sample of them (emoji colours included), lets the
    # GIF encoder store only the changed rectangle of each frame.
    sample = scene.frames[:: max(1, len(scene.frames) // 12)] + [scene.frames[-1]]
    mosaic = Image.new("RGB", (W, H * len(sample)))
    for i, f in enumerate(sample):
        mosaic.paste(f, (0, H * i))
    # Small emoji lose their colours to the dark background unless they are sampled too.
    used = sorted({ch for f in scene.texts for ch in f if ch in "✅❌⚠" or ord(ch) >= 0x1F000})
    if used:
        strip = Image.new("RGB", (len(used) * 120, 120), BG)
        for i, ch in enumerate(used):
            strip.paste(emoji_img(ch).resize((110, 110)), (i * 120, 5), emoji_img(ch).resize((110, 110)))
        both = Image.new("RGB", (max(W, strip.width), mosaic.height + 120))
        both.paste(mosaic, (0, 0)); both.paste(strip, (0, mosaic.height))
        mosaic = both
    swatch = Image.new("RGB", (len(C) * 60, 60))
    for i, rgb in enumerate(C.values()):
        swatch.paste(rgb, (i * 60, 0, i * 60 + 60, 60))
    full = Image.new("RGB", (max(mosaic.width, swatch.width), mosaic.height + 60))
    full.paste(mosaic, (0, 0)); full.paste(swatch, (0, mosaic.height))
    palette = full.quantize(colors=200, method=Image.Quantize.MEDIANCUT)
    frames = [f.quantize(palette=palette, dither=Image.Dither.NONE) for f in scene.frames]
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=scene.durs,
                   loop=0, optimize=True, disposal=1)
    secs = sum(scene.durs) / 1000
    print(f"{path.relative_to(OUT.parent.parent)}  {len(frames)} frames  {secs:.0f}s  "
          f"{path.stat().st_size // 1024} KB")


def check_widths(name, events):
    for ev in events:
        if ev[0] == "tool" and width(ev[1] + ev[2] if len(ev) > 2 else ev[1]) + 4 > COLS:
            print(f"  ! {name}: tool line too wide: {ev[1]}({ev[2][:50]}…", file=sys.stderr)
        if ev[0] in ("say", "md", "out", "type", "term", "note"):
            pre = 5 if ev[0] in ("out", "md") else 2
            if width(ev[1].replace("**", "") if ev[0] == "say" else ev[1]) + pre > COLS:
                print(f"  ! {name}: line too wide ({width(ev[1])}): {ev[1][:60]}…", file=sys.stderr)


# ======================================================================================
# Scenes. ("step", n, total, label, note) drives the bottom bar; the rest is the transcript.
# ======================================================================================
SCENES = {}

SCENES["lessons"] = ("lessons — check past gotchas before touching a tool", [
    ("type", "Order confirmation emails show \"[Message clipped]\" in Gmail, but the HTML is only 18 KB"),
    ("step", 1, 3, "Read the index", "one line per topic, then by kind and date"),
    ("tool", "Skill", "lessons"),
    ("tool", "Read", "~/thangdoan9999/agent-knowledge/INDEX.md"),
    ("out", "Read 61 lines"),
    ("say", "Topic **email-rendering** has 3 lessons; one is about Gmail clipping."),
    ("step", 2, 3, "Pull the matching lessons", "grep for the tool and the error text"),
    ("tool", "Bash", "grep -ril 'gmail' ~/thangdoan9999/agent-knowledge/lessons/"),
    ("out", "lessons/004-gotcha-email-rendering-encode-non-ascii-characters-as-html.md"),
    ("out", "lessons/006-technique-email-rendering-reproduce-gmail-clipping-with-a-real.md"),
    ("tool", "Read", "lessons/004-gotcha-email-rendering-encode-non-ascii-characters-as-html.md"),
    ("out", "# #004 Encode non-ASCII characters as HTML entities to stop Gmail clipping", "fg"),
    ("out", "**TL;DR** Raw ©, –, · in an ISO-8859-1 re-encoded email can make Gmail show"),
    ("out", "\"[Message clipped]\"."),
    ("out", "- **Fix:** Replace every non-ASCII character with a numeric entity (&#169;, &#8211;)"),
    ("out", "- **Recall when:** Gmail clips an email well under the ~102KB size limit"),
    ("step", 3, 3, "Apply the fix, name the lesson", "one line when it changes what the agent does"),
    ("say", "lesson: **#004** Gmail clips non-ASCII HTML → encode as numeric entities", "accent"),
    ("tool", "Bash", "grep -nP '[^\\x00-\\x7F]' app/views/order_mailer/confirmation.html.erb"),
    ("out", "12:  © 2026 Acme · All rights reserved"),
    ("out", "40:  Delivery in 3–5 working days"),
    ("tool", "Update", "app/views/order_mailer/confirmation.html.erb"),
    ("out", "Updated 2 lines: © → &#169;   · → &#183;   – → &#8211;"),
    ("say", "Size was never the cause (18 KB is far under 102 KB). The email service re-encodes"),
    ("say", "the body as iso-8859-1, and raw non-ASCII bytes make Gmail clip it."),
    ("say", "To verify, send one and diff its .eml against a known-good email (**lesson #006**)."),
])

SCENES["experts"] = ("experts — triage, then specialists argue it out", [
    ("type", "/experts review PR #212, it adds tenant_id to enrolments with a backfill"),
    ("step", 1, 5, "Ground", "diff, repo rules, fresh lessons and world news"),
    ("tool", "Bash", "gh pr diff 212 --stat"),
    ("out", "db/migrate/20261201090000_add_tenant_id_to_enrolments.rb  | 21 +"),
    ("out", "app/models/enrolment.rb                                   |  8 +-"),
    ("out", "9 files changed, 412 insertions(+), 37 deletions(-)"),
    ("tool", "Read", "AGENTS.md"),
    ("tool", "Bash", "ls -t ~/thangdoan9999/agent-knowledge/digest/world-scan-* | head -1"),
    ("out", "digest/world-scan-2026-12-05-macbook.md   (Rails 8.1: new batch helpers)"),
    ("step", 2, 5, "Triage", "small → SOLO · medium → PANEL · large → DEBATE"),
    ("say", "Migration on a core table + learner data → **LARGE → DEBATE** (3 rounds)."),
    ("say", "Panel: **rails-be**, **devops**, **architect** (persona files read first)."),
    ("step", 3, 5, "Debate · round 1", "independent positions, nobody sees the others"),
    ("tool", "Task", "rails-be · independent position"),
    ("tool", "Task", "devops · independent position"),
    ("tool", "Task", "architect · independent position"),
    ("out", "rails-be   blocker     one UPDATE backfills 2M rows: table locked ~40s   migrate…rb:9", "fg"),
    ("out", "devops     should-fix  Cloud Build runs db:migrate before new code ships  cloudbuild.yaml:31", "fg"),
    ("out", "architect  should-fix  nullable tenant_id leaves rows readable by any org  enrolment.rb:4", "fg"),
    ("step", 3, 5, "Debate · round 2", "each expert must attack at least one point"),
    ("say", "**Round 2 — rebuttal**", "head"),
    ("say", "**architect → rails-be:** batching alone still leaves NULL rows visible for hours."),
    ("say", "**rails-be** concedes: NOT NULL + scope check in a 2nd PR, once the backfill is verified."),
    ("say", "**devops** defends: rollback step is a must, the migration is not reversible as written."),
    ("step", 4, 5, "Round 3 · chief writes the decision brief", "Vietnamese, evidence per claim"),
    ("say", "**KHUYẾN NGHỊ:** Tách 2 PR: thêm cột + backfill theo batch 1.000 dòng; NOT NULL ở PR 2."),
    ("say", "**VÌ SAO:** 1) UPDATE một lần khoá bảng ~40s (migrate…rb:9)"),
    ("say", "2) Cloud Build migrate trước khi code mới chạy (cloudbuild.yaml:31) 3) cột NULL lộ dữ liệu"),
    ("say", "**PHẢN ĐỐI MẠNH NHẤT:** 1 PR + maintenance window 5 phút đơn giản hơn, ít bước deploy hơn."),
    ("say", "**BẬT ĐỔI QUYẾT ĐỊNH NẾU:** bảng < 50k dòng (backfill < 2s, không cần batch)."),
    ("say", "**Ý THIỂU SỐ:** architect: \"làm 1 PR, chấp nhận downtime ngắn\"."),
    ("say", "**BƯỚC TIẾP THEO:** tác giả tách PR; devops thêm bước rollback vào cloudbuild.yaml."),
    ("say", "Đã kiểm: diff, cloudbuild.yaml · Giả định: ~2M dòng (chưa đo) · Độ tin cậy 80%", "dim"),
    ("step", 5, 5, "Capture the lesson", "only when the review caught a real bug"),
    ("tool", "Write", "lessons/037-gotcha-ruby-on-rails-batch-backfills-on-hot-tables.md"),
    ("say", "Lesson candidate ready for your review; the daily job will index it.", "accent"),
])

SCENES["explaining-bug-fixes"] = ("explaining-bug-fixes — your own fix: Before → Impact → Fix", [
    ("type", "Write the PR description for the due-date timezone fix"),
    ("step", 1, 4, "Before", "the exact wrong code, and why it never errored"),
    ("tool", "Bash", "git diff master -- app/services/due_date_parser.rb"),
    ("out", "3 lines changed"),
    ("md", "### Before", "head"),
    ("md", "Due dates were parsed in the server's zone (UTC), not the organisation's."),
    ("md", "```ruby"),
    ("md", "# app/services/due_date_parser.rb (before)"),
    ("md", "Time.zone.parse(params[:due_at])   # Time.zone is UTC on the server"),
    ("md", "```"),
    ("md", "- A Sydney trainer's 9:00 AM deadline was stored as 9:00 AM UTC"),
    ("md", "- Valid timestamp, so no error and no failing spec"),
    ("md", "- **STORED 10-11 HOURS LATE** for every non-UTC organisation"),
    ("step", 2, 4, "Impact if unfixed", "blast radius + why nobody noticed"),
    ("md", "### Impact if unfixed", "head"),
    ("md", "- **ALL 38 NON-UTC ORGS**: every assessment due date shifts"),
    ("md", "- Students see the right date but the late-submission lock fires hours off"),
    ("md", "- Hard to notice: the UI renders in local time, so the date *looks* right"),
    ("step", 3, 4, "Fix", "the mechanism, plus who is unaffected"),
    ("md", "### Fix", "head"),
    ("md", "Parse in the organisation's zone before saving."),
    ("md", "```ruby"),
    ("md", "Time.use_zone(org.time_zone) { Time.zone.parse(params[:due_at]) }"),
    ("md", "```"),
    ("md", "- UTC organisations: **UNCHANGED** (same result as before)"),
    ("step", 4, 4, "Why this approach", "the road not taken, one line"),
    ("md", "### Why this approach", "head"),
    ("md", "- Alternative considered: store a naive local time + zone column"),
    ("md", "- Chosen instead: one parse change, no migration, existing rows stay valid"),
    ("say", "Draft above. Update the PR body with it? (I'll run `gh pr edit 212 --body-file …`)", "warn"),
])

SCENES["explaining-bug-fixes-review"] = ("explaining-bug-fixes — review a PR, then reply to your reviewer", [
    ("type", "Review PR #219 from @lan"),
    ("step", 1, 5, "Filter the findings", "keep must-fixes in scope, each with file:line + repro"),
    ("tool", "Bash", "gh pr view 219 --json author,title"),
    ("out", "lan · [f] LMS-150 - Bulk enrol students from CSV"),
    ("say", "3 findings → **2 kept** (must-fix, in scope). The style nit stays here in chat."),
    ("step", 2, 5, "Draft one child comment first", "the format gets your OK before the rest"),
    ("say", "Child comment for **csv_enroller.rb:48**:"),
    ("md", "**[Enrolment] Rows after the first bad email are never imported**"),
    ("md", ""),
    ("md", "```ruby"),
    ("md", "rows.each do |row|"),
    ("md", "  return add_error(row) unless row.email_valid?   # exits `call`, not just this row"),
    ("md", "```"),
    ("md", ""),
    ("md", "**Problem**"),
    ("md", "- `return` inside `each` leaves the whole method on the first bad row"),
    ("md", ""),
    ("md", "**Impact**"),
    ("md", "- Upload 200 rows with row 3 invalid → **ONLY 2 STUDENTS ENROLLED**, no error shown"),
    ("md", ""),
    ("md", "Reproduced with a request spec on `4be1c07`."),
    ("md", ""),
    ("md", "**Fix**"),
    ("md", "Use `next` so the loop records the error and carries on."),
    ("say", "Is this format OK before I draft the rest?", "warn"),
    ("type", "ok"),
    ("step", 3, 5, "Draft the parent review", "tag the author, one earned compliment, short list"),
    ("say", "Parent review (the second child goes on enrolments.component.html:12):"),
    ("md", "@lan Good catch handling duplicate emails in `CsvEnroller`: a re-upload no longer"),
    ("md", "double-enrols anyone, which keeps **RE-UPLOADS SAFE**."),
    ("md", ""),
    ("md", "A few more things before merge:"),
    ("md", "1. Rows after a bad email are never imported (`csv_enroller.rb`)"),
    ("md", "2. Question: should trainers see the upload button too? (`enrolments.component.html`)"),
    ("step", 4, 5, "Post after your explicit OK", "one review, then check every line landed"),
    ("say", "Post this review with its 2 inline comments? (y/n)", "warn"),
    ("type", "y"),
    ("tool", "Bash", "gh api repos/acme/lms/pulls/219/reviews --input review.json"),
    ("out", "review posted · csv_enroller.rb:48 ✓ · enrolments.component.html:12 ✓"),
    ("step", 5, 5, "Replying on your own PR", "one reply per comment, status line first"),
    ("type", "Now reply to Minh's comments on my PR #212"),
    ("tool", "Bash", "gh api repos/acme/lms/pulls/212/comments"),
    ("out", "\"Blocking: parse in the org zone\" (line 14) · \"Nit: rename helper\" (line 30)"),
    ("md", "@minh **Blocking — ✅ FIXED** in https://github.com/acme/lms/pull/212/commits/9f3c1a2…"),
    ("md", "@minh **Nit — ❌ NOT FIXED.** The helper is **USED IN 12 OTHER PLACES**, so renaming"),
    ("md", "it belongs in its own PR."),
    ("say", "Two replies, each in its own thread. Post them? (y/n)", "warn"),
])

SCENES["ac-checklist"] = ("ac-checklist — acceptance criteria → a QA pass anyone can run", [
    ("type", "Turn the ACs of LMS-142 into ClickUp comments so QA can test them"),
    ("step", 1, 4, "Get the spec", "ticket + linked doc; defaults and gated rows become Expected"),
    ("tool", "clickup_get_task", "LMS-142"),
    ("out", "\"Notification settings per role\" · 6 ACs · linked sheet: Notification matrix"),
    ("step", 2, 4, "Ground each AC in the trigger code", "no guessed steps"),
    ("tool", "Grep", "NewClassAssignedNotifier"),
    ("out", "app/controllers/class_trainers_controller.rb:57   NewClassAssignedNotifier.call(…)"),
    ("tool", "Grep", "UnitResultAcceptedNotifier"),
    ("out", "app/actions/accept_unit_result.rb:23   gated by rto_student_accept_unit_result_required"),
    ("step", 3, 4, "Use real seeded accounts", "named exactly as in db/seeds.rb"),
    ("tool", "Read", "db/seeds.rb"),
    ("out", "admin-01, trainer-01, trainer-02, student-01 · class-01 (trainer-01), class-02"),
    ("step", 4, 4, "Confirm the task, then one comment per AC", "intro comment first"),
    ("say", "Task confirmed: **LMS-142 \"Notification settings per role\"**. Posting 1 intro + 6 ACs."),
    ("tool", "clickup_create_comment", "intro"),
    ("md", "Setup notes for the AC checks below:"),
    ("md", "- In-app: /notifications/all (admin/trainer) or /student/notifications/all"),
    ("md", "- Email: http://localhost:8080/letter_opener (dev mail catcher, not a real inbox)"),
    ("md", "- Background jobs: `cloudtasker` must be running for async notifiers"),
    ("tool", "clickup_create_comment", "AC3"),
    ("md", "**AC3 — New Class Assigned** (Trainer)"),
    ("md", "Accounts: admin-01 (actor), trainer-02 (recipient)"),
    ("md", "Steps: As admin-01, Class Management → class-02 → Add Trainer → assign trainer-02"),
    ("md", "       → log in as trainer-02, check /notifications/all"),
    ("md", "Expected: in-app \"You have been assigned to class-02.\"; NO email ever sent"),
    ("md", ""),
    ("md", "Evidence: _(pending)_"),
    ("say", "7 comments posted. Testers fill in each **Evidence:** line as they go.", "ok"),
])

SCENES["link-ac-comments-to-pr"] = ("link-ac-comments-to-pr — every AC one click from the PR", [
    ("type", "Link each AC comment from LMS-142 into the description of PR #212"),
    ("step", 1, 4, "Find the ClickUp task", "reuse the link already in the PR"),
    ("tool", "Bash", "gh pr view 212 --json body"),
    ("out", "### ClickUp Task ID + Link: [#LMS-142] https://app.clickup.com/t/9001/LMS-142"),
    ("step", 2, 4, "Fetch, filter, sort the comments", "API is newest-first; keep only \"AC<n> — \""),
    ("tool", "clickup_get_task_comments", "LMS-142"),
    ("out", "9 comments: 1 intro, 6 match ^AC\\d+ — , 2 evidence replies (skipped)"),
    ("say", "Sorted by AC number, not API order. Links use `<task url>?comment=<id>`."),
    ("step", 3, 4, "Insert the section, keep the rest", "read the full body first"),
    ("md", "### Manual QA — AC checklist", "head"),
    ("md", ""),
    ("md", "Each AC below has its own ClickUp comment on LMS-142 with steps and an evidence"),
    ("md", "placeholder:"),
    ("md", ""),
    ("md", "1. [AC1 — Enrolment Confirmed](https://app.clickup.com/t/9001/LMS-142?comment=901)"),
    ("md", "2. [AC2 — Assessment Submitted](https://app.clickup.com/t/9001/LMS-142?comment=902)"),
    ("md", "3. [AC3 — New Class Assigned](https://app.clickup.com/t/9001/LMS-142?comment=903)"),
    ("md", "…  6. [AC6 — Unit Result Accepted](https://app.clickup.com/t/9001/LMS-142?comment=906)"),
    ("say", "Placed right before `### Checklist`; Summary, API Changes and Evidence untouched."),
    ("step", 4, 4, "Apply with --body-file", "never a hand-typed --body"),
    ("tool", "Bash", "gh pr edit 212 --body-file /tmp/pr-212-body.md"),
    ("out", "https://github.com/acme/lms/pull/212"),
    ("say", "Spot-check one link: `?comment=` is a URL convention, not a documented permalink.", "warn"),
])

SCENES["writing-pr-descriptions"] = ("writing-pr-descriptions — this repo's format, not a generic one", [
    ("type", "Open the PR for this branch"),
    ("step", 1, 5, "Detect the repo's conventions", "ticket, prefix, template, API spec, base, label"),
    ("tool", "Bash", "git branch --show-current && git log --oneline -20"),
    ("out", "feature/LMS-142_notification_settings"),
    ("out", "a41c2d0 [f] LMS-138 - Course archive filters      e09b7f1 [b] LMS-131 - Fix CSV export"),
    ("tool", "Bash", "ls .github/pull_request_template.md bruno/notifications/"),
    ("out", ".github/pull_request_template.md   bruno/notifications/update-settings.bru"),
    ("tool", "Bash", "gh repo view --json defaultBranchRef; gh label list --search review"),
    ("out", "develop · pr-review"),
    ("step", 2, 5, "Title from the ticket", "[type] TICKET-ID - task name, not paraphrased"),
    ("tool", "clickup_get_task", "LMS-142"),
    ("say", "Title: **[f] LMS-142 - Notification settings per role**"),
    ("step", 3, 5, "Body: template sections + two-layer Summary", "checklist copied verbatim"),
    ("md", "### ClickUp Task ID + Link (if applicable):", "head"),
    ("md", "[#LMS-142] https://app.clickup.com/t/9001/LMS-142"),
    ("md", "### Summary", "head"),
    ("md", "Per-role notification settings for admins, trainers and students."),
    ("md", ""),
    ("md", "- **Settings page**: one toggle per event, **DEFAULTS FROM THE SHEET**, read-only rows"),
    ("md", ""),
    ("md", "- **Notifiers**: every notifier checks the setting **BEFORE SENDING**"),
    ("md", "<details><summary>Full change list</summary> … </details>"),
    ("md", "### Checklist", "head"),
    ("md", "- [x] Linted/tested locally"),
    ("md", "- [x] Will you update ticket status once this PR is raised?"),
    ("step", 4, 5, "API Changes from the spec only", "one endpoint, its own payload + response"),
    ("md", "### API Changes", "head"),
    ("md", "- **Update settings** `PUT {{baseUrl}}/api/v1/notification_settings` (admin only)"),
    ("md", "  <details><summary>Payload</summary> { \"event\": \"new_class_assigned\", … } </details>"),
    ("md", "### Evidence", "head"),
    ("md", "`[VIDEO: test-evidence/LMS-142/ac3-new-class-assigned.webm]`"),
    ("step", 5, 5, "Draft, then create", "assigned to you, with the review label"),
    ("say", "Create it with `gh pr create --base develop --assignee @me --label pr-review`? (y/n)", "warn"),
])

SCENES["grouped-commits"] = ("grouped-commits — one big working tree → ordered commits", [
    ("type", "Split my changes into commits"),
    ("step", 1, 4, "Read git state", "status, diff, and the repo's message style"),
    ("tool", "Bash", "git status --short && git log --oneline -10"),
    ("out", " M Gemfile  M Gemfile.lock  M app/models/enrolment.rb  M config/routes.rb"),
    ("out", "?? db/migrate/20261201_create_notification_settings.rb  ?? app/models/notification_setting.rb"),
    ("out", "?? app/components/settings/notification-toggle/  ?? spec/models/notification_setting_spec.rb"),
    ("out", "style: feat(scope): Imperative description"),
    ("step", 2, 4, "Read the new files", "exports, imports, architectural role"),
    ("tool", "Read", "app/models/notification_setting.rb"),
    ("out", "class NotificationSetting < ApplicationRecord · used by 3 notifiers + the toggle"),
    ("step", 3, 4, "Group by layer", "deps → config → db → domain → UI → routes → wiring → tests → docs"),
    ("say", "**deps** Gemfile, Gemfile.lock · **db** create_notification_settings.rb"),
    ("say", "**domain** notification_setting.rb, enrolment.rb · **UI** notification-toggle/"),
    ("say", "**routes** config/routes.rb · **tests** notification_setting_spec.rb"),
    ("step", 4, 4, "Commit plan", "each commit builds on the previous; nothing staged"),
    ("md", "### Commit 1: chore(deps): Add rrule gem for digest schedules", "head"),
    ("md", "- Gemfile"),
    ("md", "- Gemfile.lock"),
    ("md", "### Commit 2: feat(db): Add notification_settings table", "head"),
    ("md", "- db/migrate/20261201_create_notification_settings.rb"),
    ("md", "### Commit 3: feat(notifications): Add per-role setting model", "head"),
    ("md", "- app/models/notification_setting.rb"),
    ("md", "- app/models/enrolment.rb"),
    ("md", "### Commit 4: feat(settings): Add notification toggle component", "head"),
    ("md", "- app/components/settings/notification-toggle/"),
    ("md", "### Commit 5: feat(settings): Register settings route", "head"),
    ("md", "- config/routes.rb"),
    ("md", "### Commit 6: test(notifications): Cover role defaults", "head"),
    ("md", "- spec/models/notification_setting_spec.rb"),
    ("say", "Read-only: I ran no `git add` or `git commit`. Say which commits to make.", "dim"),
])

SCENES["delegating-to-herdr-agents"] = ("delegating-to-herdr-agents — Claude plans, opencode codes, codex reviews", [
    ("type", "Fix the pagination bug: page 2 repeats the last row of page 1"),
    ("step", 1, 6, "Decide what to delegate", "every code change goes to opencode"),
    ("tool", "Read", "src/lib/paginate.ts"),
    ("say", "Root cause: `offset = page * size - 1` (paginate.ts:22) overlaps by one row."),
    ("step", 2, 6, "Pick the agent and model", "first model that answers, never a guessed name"),
    ("tool", "Bash", "herdr-projects models opencode"),
    ("out", "zai-coding-plan/glm-5.3 · deepseek/deepseek-flash · opencode/hy4-flash-free · …"),
    ("say", "glm-5.3 answered \"Insufficient balance\" → switching to **deepseek/deepseek-flash**.", "warn"),
    ("step", 3, 6, "Write the task file", "goal, files, checks, one output, guardrail"),
    ("tool", "Write", "out/TASK-fix-pagination.md"),
    ("md", "Goal: fix the off-by-one in src/lib/paginate.ts:22; add a spec for page 2."),
    ("md", "Checks: npm test -- paginate · Output: out/report.md"),
    ("md", "Guardrail: return files only. No commit, no push, no gh, no posting."),
    ("step", 4, 6, "Start it in its own tab", "one agent per tab, labelled with the task"),
    ("tool", "Bash", "herdr tab create --label fix-pagination --env OPENCODE_CONFIG_CONTENT=… --no-focus"),
    ("tool", "Bash", "herdr agent start fixer --kind opencode --pane p_41"),
    ("tool", "Bash", "herdr agent prompt fixer \"Read out/TASK-fix-pagination.md and do exactly that task.\""),
    ("step", 5, 6, "Wait for the output", "file exists AND status is not working"),
    ("tool", "Bash", "herdr agent get fixer"),
    ("out", "working … working … idle · out/report.md written (2 files changed, tests 14/14)"),
    ("tool", "Bash", "herdr agent start reviewer --kind codex -- -m gpt-6.1-terra"),
    ("out", "review: 0 blockers, 1 nit (rename `off` → `offset`)"),
    ("step", 6, 6, "Review like a junior wrote it", "diff vs task file, guardrail held"),
    ("tool", "Bash", "git status --short && git log origin/main..HEAD"),
    ("out", " M src/lib/paginate.ts   M src/lib/paginate.spec.ts   · no new commits, nothing pushed"),
    ("say", "Diff matches the task. Commit these 2 files? And close the fix-pagination tab?", "ok"),
])

SCENES["herdr-projects"] = ("herdr-projects — the work board, from any agent's shell", [
    ("type", "Add a task to bump Rails to 8.1 and put codex on it"),
    ("step", 1, 4, "Add and delegate", "the agent works in its own git worktree"),
    ("tool", "Bash", "herdr-projects add \"Bump Rails to 8.1\" --desc \"…\" --delegate --worker.agent codex"),
    ("out", "LMS-150 added · codex started in worktree ../lms-wt/LMS-150"),
    ("step", 2, 4, "Read the board", "short name, state, who, title"),
    ("type", "What's on the board?"),
    ("tool", "Bash", "herdr-projects list"),
    ("out", "LMS-142   done        claude     Notification settings per role", "fg"),
    ("out", "LMS-148   blocked     opencode   Fix CSV export — \"Need your OK to delete the test data\"", "warn"),
    ("out", "LMS-149   plan ready  codex      Audit log for SSO logins", "accent"),
    ("out", "LMS-150   working     codex      Bump Rails to 8.1 (35%, ~20 min left)", "tool"),
    ("out", "LMS-151   idle        —          Archive old cohorts", "dim"),
    ("step", 3, 4, "Talk to a task's agent", "tell, review, retry"),
    ("type", "Tell LMS-148 yes, it can delete the test data"),
    ("tool", "Bash", "herdr-projects tell LMS-148 \"Yes, delete the seeded test data only.\""),
    ("out", "sent · LMS-148 → working"),
    ("step", 4, 4, "Finished work is reviewed, then waits for you", "approve only on your plain yes"),
    ("tool", "Bash", "herdr-projects show LMS-150"),
    ("out", "review: Pass · 2 minor · merge.by: you → waiting for approval"),
    ("say", "LMS-150 passed review with 2 minor notes. Merge it? (`herdr-projects approve LMS-150`)", "warn"),
])

SCENES["weekly-retro"] = ("weekly-retro — numbers first, then the one change that matters", [
    ("type", "How did I do this week?"),
    ("step", 1, 4, "Measure from git", "throughput, rework, tests, team rank, work mix"),
    ("tool", "Bash", "./weekly-retro.sh \"$(git config user.name)\" 1"),
    ("out", "=== Week 49 (2026-11-30 to 2026-12-06) ==="),
    ("out", "Throughput: 6 PRs referenced (~6 PRs/week)"),
    ("out", "Rework:    2/19 commits (10.5%)"),
    ("out", "Tests:     4 test files touched"),
    ("tool", "Bash", "git shortlog -sn --since='1 week ago'"),
    ("out", "19 you · 14 minh · 11 lan · 6 huy"),
    ("step", 2, 4, "Ask what git can't measure", "SPACE self-check: never guessed"),
    ("say", "Rate 1-5 this week: satisfaction, communication, efficiency?", "warn"),
    ("type", "4, 3, 2 - lots of meetings"),
    ("step", 3, 4, "Table + one insight", "Value = raw numbers · Verdict = icon + one word"),
    ("say", "**Week 49 (Nov 30 - Dec 6)**", "head"),
    ("say", "┌───────────────┬───────────────────┬─────────────────────────┬────────────┐"),
    ("say", "│ Metric        │ Value             │ Benchmark               │ Verdict    │"),
    ("say", "├───────────────┼───────────────────┼─────────────────────────┼────────────┤"),
    ("say", "│ Throughput    │ 6 PRs (6/tuần)    │ DORA proxy, trend only  │ ✅ up      │"),
    ("say", "│ Rework rate   │ 10.5% (2/19)      │ DORA CFR <15% elite     │ ✅ elite   │"),
    ("say", "│ Test coverage │ 4 files           │ any = good, zero = flag │ ✅ good    │"),
    ("say", "│ Team rank     │ #1 of 4           │ internal                │ ✅ lead    │"),
    ("say", "│ Work mix      │ 4 feature / 2 bug │ forward progress        │ ⚠️ watch   │"),
    ("say", "└───────────────┴───────────────────┴─────────────────────────┴────────────┘"),
    ("say", "**Insight:** output is strong, but efficiency 2/5 says meetings eat the deep work."),
    ("step", 4, 4, "Highest-leverage actions", "max 3, ranked by leverage, not effort"),
    ("say", "**High-impact actions**", "head"),
    ("say", "1. Block two 3-hour focus slots - fewer context switches, about +1 PR/week"),
    ("say", "2. Split LMS-150 before review - review rounds 2.4 → about 1.3"),
    ("say", "3. Add a spec with every bug fix - keeps rework under 10%"),
    ("say", "**Score:** 8/10. Fast and clean; protect focus time next week."),
])

SCENES["explain-be"] = ("explain-be — backend code in plain words, with TypeScript analogies", [
    ("type", "/explain-be app/jobs/result_mailer_job.rb"),
    ("step", 1, 3, "Trace the whole picture", "trigger, inputs, effects"),
    ("tool", "Read", "app/jobs/result_mailer_job.rb"),
    ("tool", "Grep", "ResultMailerJob.perform_later"),
    ("out", "app/controllers/results_controller.rb:31"),
    ("tool", "Read", "app/mailers/result_mailer.rb"),
    ("step", 2, 3, "Write the explanation", "one sentence → story → flow → decoder → watch out"),
    ("say", "**In one sentence**", "head"),
    ("say", "When a trainer marks an assessment, the student gets an email with the result."),
    ("say", "**The story**", "head"),
    ("say", "1. Trainer clicks **Mark** on Anna's assessment (score 8/10)."),
    ("say", "2. The server saves the score, then drops a note in its \"to do later\" tray (a job)."),
    ("say", "3. A background worker picks the note up and sends Anna her result email."),
    ("say", "**Flow**", "head"),
    ("md", "Mark button ─▶ PATCH /api/results/:id ─▶ results_controller.rb:31"),
    ("md", "                                          └─▶ ResultMailerJob (later) ─▶ email to Anna"),
    ("md", "interface ResultResponse { id: number; score: number; status: 'marked' }"),
    ("say", "**Syntax decoder**", "head"),
    ("md", "| Ruby                     | TypeScript / Angular            | Plain words              |"),
    ("md", "| perform_later(result.id) | queue.add(() => run(id))        | do it later, in the back |"),
    ("md", "| after_commit :notify     | a hook that fires after save    | runs with no call site   |"),
    ("say", "**Watch out**", "head"),
    ("say", "- job = a task the server runs later; a failed email retries 3 times"),
    ("say", "- Result.where(...) is **scoped to the current organisation** (multi-tenant)"),
    ("step", 3, 3, "Check before sending", "a non-tech reader could retell it"),
    ("say", "Ask: what breaks if I remove after_commit? / show me the test / where does the FE call this?", "dim"),
])

SCENES["english-prompt-coach"] = ("english-prompt-coach — learn English from your own prompts", [
    ("type", "/english-prompt-coach 7d"),
    ("step", 1, 4, "Collect your prompts", "Claude + Codex history, minus pastes and slash commands"),
    ("tool", "Bash", "python3 ~/.claude/skills/english-prompt-coach/collect.py --days 7"),
    ("out", "184 prompts (2026-11-30 → 2026-12-06)"),
    ("step", 2, 4, "Find repeated patterns", "2+ times, or any Vietnamese phrase · exact quotes"),
    ("tool", "Read", "~/.agents/english-coach/log.md"),
    ("out", "2026-11-29 · Vietnamese mixed in ×31 · missing auxiliary ×12"),
    ("step", 3, 4, "Top patterns → templates → quiz", "Vietnamese rule, English examples"),
    ("say", "**1. Vietnamese mixed in — ×23**  (improving: 31 → 23)", "head"),
    ("say", "❌ fix bug này giúp tôi"),
    ("say", "✅ Please fix this bug."),
    ("say", "💡 Thay \"giúp tôi\" bằng \"please\" ở đầu câu."),
    ("say", "**2. Missing auxiliary — ×9**  (improving: 12 → 9)", "head"),
    ("say", "❌ i still not understand why it fail"),
    ("say", "✅ I still don't understand why it fails."),
    ("say", "💡 Câu phủ định cần trợ động từ: don't / doesn't / didn't."),
    ("say", "**3. Missing article — ×6**  (new)", "head"),
    ("say", "❌ create PR for this branch   ✅ Create a PR for this branch."),
    ("say", "**Prompt templates**", "head"),
    ("say", "Review PR #212 and list the must-fix issues first."),
    ("say", "**Quiz** (prompts you really wrote): 1. \"commit đi\" → ?", "head"),
    ("type", "Commit it."),
    ("say", "✅ Correct. Even more natural: **\"Go ahead and commit.\"**", "ok"),
    ("step", 4, 4, "Track progress", "append today's run; the log stays outside any repo"),
    ("tool", "Bash", "echo \"2026-12-06 · 7d · vi ×23 · aux ×9 · article ×6\" >> ~/.agents/english-coach/log.md"),
    ("out", "logged · next run marks each pattern new / improving / still repeating"),
])

SCENES["daily-pipeline"] = ("bin/run-daily.sh — how a day of sessions becomes lessons", [
    ("type", "bin/run-daily.sh"),
    ("step", 1, 6, "Collect", "your asks + final answers from Claude, Codex, OpenCode (0 tokens)"),
    ("note", "collect.py: sessions since the last run, one window per day (prints nothing)"),
    ("step", 2, 6, "Redact", "org terms, secrets, emails, IPs, home paths → placeholders"),
    ("note", "redact.py pre → digest/<day>-<host>.md, kept local, never committed"),
    ("step", 3, 6, "Distill", "one LLM call per day; AK_ENGINE can list fallbacks"),
    ("term", "added 0 lesson(s)", "fg"),
    ("term", "2026-12-05 18:30:10 2026-12-04: claude:sonnet 2.9s in=9544 out=4 cost=0.038212", "fg"),
    ("term", "added 1 lesson(s)", "fg"),
    ("term", "2026-12-05 18:30:15 2026-12-05: claude:sonnet 5.0s in=10815 out=291 cost=0.0413807", "fg"),
    ("step", 4, 6, "Merge + world-scan", "one file per lesson, deduped by title; INDEX.md rebuilt"),
    ("term", "2026-12-05 18:30:33 world-scan: wrote digest/world-scan-2026-12-05-macbook.md (38 lines,", "fg"),
    ("term", "engine 17.7s, cost $0.1359969)", "fg"),
    ("step", 5, 6, "Gate", "re-check changed files; a hit rolls back only this run's files"),
    ("note", "redact.py gate lessons/036-….md INDEX.md → no hits, so the run goes on"),
    ("step", 6, 6, "Commit and push", "only to your own account; a failed push retries next run"),
    ("term", "2026-12-05 18:30:33 committed:  3 files changed, 15 insertions(+), 2 deletions(-)", "fg"),
    ("term", "2026-12-05 18:30:36 pushed to git@github.com:thangdoan9999/agent-knowledge.git", "fg"),
    ("type", "git show --stat --format=%s HEAD"),
    ("term", "lessons: 2026-12-05 (macbook)", "fg"),
    ("term", " INDEX.md                                                       |  5 ++++-"),
    ("term", " lessons/.seq                                                   |  2 +-"),
    ("term", " ...-gotcha-youtube-removes-demo-videos-showing-fake-patient.md | 10 ++++++++++"),
    ("type", "head -5 lessons/036-gotcha-youtube-removes-demo-videos-showing-fake-patient.md"),
    ("term", "# #036 YouTube removes demo videos showing fake patient records under harassment policy", "fg"),
    ("term", "`gotcha` · youtube · 2026-12-05"),
    ("term", "**TL;DR** YouTube's moderation flags visible personal/medical data in screen recordings"),
    ("term", "as harassment even when the data is fictional, so blur it or appeal with a demo-data note."),
    ("note", "from now on, the lessons skill surfaces #036 whenever a demo video comes up"),
])


if __name__ == "__main__":
    for name in sys.argv[1:] or SCENES:
        title, events = SCENES[name]
        check_widths(name, events)
        save(name, Scene(title).run(events))
