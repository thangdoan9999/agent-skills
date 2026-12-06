#!/usr/bin/env python3
"""Merge distilled lessons into lessons/NNN-<kind>-<topic>-<slug>.md and rebuild INDEX.md.

One file per lesson, numbered in the order lessons were learned, so `ls lessons/`
reads as a timeline and `ls lessons/*-gotcha-*` or `ls lessons/*-git-*` filters it.

  merge.py --context        print existing topics/titles (fed to the distiller)
  merge.py --date D < out   parse the distiller's JSON and add new lesson files
  merge.py --reindex        rebuild INDEX.md only
  merge.py --reject NNN     delete lesson #NNN, list its title in REJECTED.md, reindex
"""
import argparse
import datetime as dt
import glob
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import redact  # noqa: E402

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LESSONS = os.path.join(REPO, "lessons")
INDEX = os.path.join(REPO, "INDEX.md")
REJECTED = os.path.join(REPO, "REJECTED.md")
SEQ = os.path.join(LESSONS, ".seq")  # highest number ever used, so pruned numbers are never reused
REJECTED_RE = re.compile(r"^- #\d+ (.+)$", re.M)
# header of a lesson file: number + title, id + date, kind + topic
HEAD_RE = re.compile(r"\A# #(\d+) (.+)\n<!-- id:([0-9a-f]{10}) · (\S+) -->\n`(\w+)` · (\S+) · ")
INDEX_TITLES = 8  # latest titles listed per topic in INDEX.md
SLUG_WORDS = 6

# Per kind: (json field, label) rendered as bullets under the TL;DR line.
KINDS = {
    "gotcha": [("symptom", "Symptom"), ("cause", "Cause"), ("fix", "Fix"), ("recall_when", "Recall when")],
    "technique": [("use_when", "Use when"), ("steps", "Steps"), ("why", "Why it works")],
    "insight": [("claim", "Claim"), ("evidence", "Evidence"), ("so_what", "So what")],
    "rule": [("rule", "Rule"), ("why", "Why"), ("in_practice", "In practice")],  # no longer distilled
}
LEGACY = [("why", "Why"), ("how_to_apply", "How to apply")]  # distiller output without a known kind


def lesson_id(title):
    norm = re.sub(r"[^a-z0-9]+", " ", title.lower()).strip()
    return hashlib.sha1(norm.encode()).hexdigest()[:10]


def slug(title, topic):
    """First words of the title, minus those already in the topic part of the filename."""
    words = [w for w in re.findall(r"[a-z0-9]+", title.lower()) if w not in topic.split("-")]
    return "-".join(words[:SLUG_WORDS]) or "lesson"


def lessons():
    """(num, kind, topic, title, date, id, filename) per lesson file, oldest first."""
    for path in sorted(glob.glob(os.path.join(LESSONS, "*.md"))):
        with open(path) as f:
            m = HEAD_RE.match(f.read())
        if m:
            yield int(m[1]), m[5], m[6], m[2], m[4], m[3], os.path.basename(path)


def rejected():
    if not os.path.exists(REJECTED):
        return []
    with open(REJECTED) as f:
        return REJECTED_RE.findall(f.read())


def last_num():
    try:
        with open(SEQ) as f:
            seq = int(f.read().strip() or 0)
    except (OSError, ValueError):
        seq = 0
    return max([seq] + [row[0] for row in lessons()])


def context():
    by_topic = {}
    for _, _, topic, title, *_ in lessons():
        by_topic.setdefault(topic, []).append(title)
    for topic in sorted(by_topic):
        print(f"- {topic}: " + "; ".join(by_topic[topic]))
    titles = rejected()
    if titles:
        print("\n## Rejected as ordinary: never propose these or anything of the same class\n")
        print("\n".join(f"- {t}" for t in titles))


def reject(num):
    """Delete lesson #num and record its title in REJECTED.md."""
    for n, _, _, title, _, _, name in lessons():
        if n == num:
            os.remove(os.path.join(LESSONS, name))
            with open(REJECTED, "a") as f:
                f.write(f"- #{n:03d} {title}\n")
            print(f"rejected #{n:03d} {title}", file=sys.stderr)
            return
    sys.exit(f"no lesson #{num:03d}")


def parse(raw):
    """The first JSON array of lesson objects in the distiller's answer.

    The model may wrap the array in prose or code fences, and prose can hold its own brackets
    ("Based on [the digest]…", "see [#012]"), so try a JSON decode at every '[' instead of slicing
    from the first '[' to the last ']'. An answer with no usable array is warned about and yields
    no lessons rather than crashing the daily run.
    """
    decoder = json.JSONDecoder()
    empty_array = False
    for i, ch in enumerate(raw):
        if ch != "[":
            continue
        try:
            items, _ = decoder.raw_decode(raw, i)
        except json.JSONDecodeError:
            continue
        if not isinstance(items, list):
            continue
        lessons = [x for x in items if isinstance(x, dict) and x.get("title") and x.get("lesson")]
        if lessons:
            return lessons
        empty_array = empty_array or not items
    if "[" in raw and not empty_array:
        print("merge: no JSON array of lessons found in the distiller's answer; nothing added", file=sys.stderr)
    return []


def render(item, num, kind, topic, title, lid, date, clean):
    out = [f"# #{num:03d} {title}", f"<!-- id:{lid} · {date} -->", f"`{kind}` · {topic} · {date}", ""]
    out += [f"**TL;DR** {clean(item['lesson'])}", ""]
    for key, label in KINDS.get(kind, LEGACY):
        value = item.get(key)
        if isinstance(value, list):
            steps = [clean(v) for v in value if clean(v)]
            if steps:
                out.append(f"- **{label}:**")
                out += [f"  {n}. {v}" for n, v in enumerate(steps, 1)]
        elif value and clean(value):
            out.append(f"- **{label}:** {clean(value)}")
    return "\n".join(out) + "\n"


def merge(raw, date):
    rules = redact.load_rules()
    existing = list(lessons())
    known = {row[5] for row in existing} | {lesson_id(t) for t in rejected()}
    num = last_num()
    added = 0
    for item in parse(raw):
        topic = re.sub(r"[^a-z0-9-]+", "-", str(item.get("topic", "misc")).lower()).strip("-") or "misc"
        kind = str(item.get("kind", "")).lower()
        kind = kind if kind in KINDS else "note"
        title = redact.redact(" ".join(str(item["title"]).split()), rules)
        lid = lesson_id(title)
        if lid in known:
            continue
        num += 1
        text = render(item, num, kind, topic, title, lid, date, lambda v: redact.redact(str(v).strip(), rules))
        with open(os.path.join(LESSONS, f"{num:03d}-{kind}-{topic}-{slug(title, topic)}.md"), "w") as f:
            f.write(text)
        known.add(lid)
        added += 1
    with open(SEQ, "w") as f:
        f.write(f"{num}\n")
    print(f"added {added} lesson(s)", file=sys.stderr)


def reindex():
    rows = sorted(lessons(), reverse=True)
    link = lambda r: f"[#{r[0]:03d}](lessons/{r[6]}) {r[3]}"  # noqa: E731
    lines = [
        "# Lessons index",
        "",
        "One file per lesson in `lessons/`, named `NNN-<kind>-<topic>-<slug>.md` in the order learned.",
        "`ls lessons/*-gotcha-*`, `ls lessons/*-git-*` or `grep -ri <keyword> lessons/` to filter.",
        "",
        "## By topic",
        "",
    ]
    for topic in sorted({r[2] for r in rows}):
        group = [r for r in rows if r[2] == topic]
        lines.append(f"- **{topic}** ({len(group)}): " + "; ".join(link(r) for r in group[:INDEX_TITLES]))
    lines += ["", "## By kind"]
    for kind in [*KINDS, "note"]:
        group = [r for r in rows if r[1] == kind]
        if group:
            lines += ["", f"### {kind} ({len(group)})", ""]
            lines += [f"- {link(r)} · {r[2]}" for r in group]
    lines += ["", "## Timeline", ""]
    for date in sorted({r[4] for r in rows}, reverse=True):
        lines.append(f"- {date}: " + " ".join(f"[#{r[0]:03d}](lessons/{r[6]})" for r in rows if r[4] == date))
    with open(INDEX, "w") as f:
        f.write("\n".join(lines) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--context", action="store_true")
    ap.add_argument("--reindex", action="store_true")
    ap.add_argument("--reject", type=int, metavar="NNN")
    ap.add_argument("--date", default=dt.date.today().isoformat())
    args = ap.parse_args()
    os.makedirs(LESSONS, exist_ok=True)
    if args.context:
        context()
        return
    if args.reject:
        reject(args.reject)
    elif not args.reindex:
        merge(sys.stdin.read(), args.date)
    reindex()


if __name__ == "__main__":
    main()
