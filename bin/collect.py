#!/usr/bin/env python3
"""Collect a compact transcript digest of Claude Code, Codex and OpenCode sessions.

Keeps only what a human typed and what the agent answered (no tool calls, tool
output or thinking), so the daily distill call stays small. Zero LLM tokens.
"""
import argparse
import datetime as dt
import glob
import json
import os
import re
import sqlite3
import sys

HOME = os.path.expanduser("~")
USER_MAX = 600       # chars kept per user message
ASSIST_MAX = 900     # chars kept per final assistant answer
SESSION_MAX = 3000   # chars kept per session block
TOTAL_MAX = 80000    # chars kept for the whole digest

# Harness-injected user messages, not something the human typed.
NOISE_PREFIXES = ("<", "# AGENTS.md", "Caveat:", "[Request interrupted", " # Files mentioned")


def parse_time(s):
    if s.endswith("h") and s[:-1].isdigit():
        return dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=int(s[:-1]))
    t = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
    return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)


def in_window(ts, since, until):
    try:
        t = parse_time(ts)
    except (ValueError, AttributeError, TypeError):
        return False
    return since <= t <= until


def clip(text, n):
    text = re.sub(r"\s+", " ", text).strip()
    return text if len(text) <= n else text[: n - 1] + "…"


def is_noise(text):
    return not text.strip() or text.lstrip().startswith(NOISE_PREFIXES) and not text.lstrip().startswith("<pasted")


def to_turns(messages):
    """[(role, text)] -> [(user_text, last_assistant_text)]."""
    turns, user, answer = [], None, ""
    for role, text in messages:
        if role == "user":
            if is_noise(text):
                continue
            if user is not None:
                turns.append((user, answer))
            user, answer = text, ""
        elif role == "assistant" and user is not None and text.strip():
            answer = text
    if user is not None:
        turns.append((user, answer))
    return turns


def claude_sessions(since, until):
    for path in glob.glob(os.path.join(HOME, ".claude/projects/*/*.jsonl")):
        if dt.datetime.fromtimestamp(os.path.getmtime(path), dt.timezone.utc) < since:
            continue
        cwd, start, msgs = None, None, []
        with open(path, errors="replace") as f:
            for line in f:
                try:
                    d = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if d.get("type") not in ("user", "assistant") or d.get("isSidechain"):
                    continue
                if not in_window(d.get("timestamp", ""), since, until):
                    continue
                cwd = cwd or d.get("cwd")
                start = start or d.get("timestamp")
                content = d.get("message", {}).get("content")
                if isinstance(content, str):
                    text = content
                else:
                    text = "\n".join(b.get("text", "") for b in content or [] if b.get("type") == "text")
                if text:
                    msgs.append((d["type"], text))
        if msgs:
            yield "claude", cwd, start, to_turns(msgs)


def codex_sessions(since, until):
    day = since.astimezone().date()
    paths = []
    while day <= until.astimezone().date():
        paths += glob.glob(os.path.join(HOME, ".codex/sessions", day.strftime("%Y/%m/%d"), "*.jsonl"))
        day += dt.timedelta(days=1)
    for path in paths:
        cwd, start, msgs = None, None, []
        with open(path, errors="replace") as f:
            for line in f:
                try:
                    d = json.loads(line)
                except json.JSONDecodeError:
                    continue
                p = d.get("payload") or {}
                if d.get("type") == "session_meta":
                    cwd = p.get("cwd")
                if d.get("type") != "response_item" or p.get("type") != "message":
                    continue
                if p.get("role") not in ("user", "assistant"):
                    continue
                if not in_window(d.get("timestamp", ""), since, until):
                    continue
                start = start or d.get("timestamp")
                for c in p.get("content") or []:
                    if c.get("type") in ("input_text", "output_text") and c.get("text"):
                        msgs.append((p["role"], c["text"]))
        if msgs:
            yield "codex", cwd, start, to_turns(msgs)


def opencode_sessions(since, until):
    db = os.path.join(HOME, ".local/share/opencode/opencode.db")
    if not os.path.exists(db):
        return
    lo, hi = int(since.timestamp() * 1000), int(until.timestamp() * 1000)
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        yield from opencode_v2(con, lo, hi)
        sessions = con.execute(
            "select id, directory from session where parent_id is null and time_updated >= ?", (lo,)
        ).fetchall()
        for sid, directory in sessions:
            rows = con.execute(
                "select json_extract(m.data,'$.role'), p.data from part p join message m on m.id = p.message_id "
                "where p.session_id = ? and p.time_created between ? and ? order by p.time_created, p.id",
                (sid, lo, hi),
            ).fetchall()
            msgs = []
            for role, data in rows:
                part = json.loads(data)
                if part.get("type") == "text" and not part.get("synthetic") and part.get("text"):
                    msgs.append((role, part["text"]))
            if msgs:
                start = dt.datetime.fromtimestamp(lo / 1000, dt.timezone.utc).isoformat()
                yield "opencode", directory, start, to_turns(msgs)
    finally:
        con.close()


def opencode_v2(con, lo, hi):
    """Newer OpenCode: session_v2 + session_message (one row per user/assistant message)."""
    if not con.execute("select 1 from sqlite_master where name = 'session_message'").fetchone():
        return
    sessions = con.execute(
        "select id, directory from session_v2 where parent_id is null and time_updated >= ?", (lo,)
    ).fetchall()
    for sid, directory in sessions:
        rows = con.execute(
            "select type, data, time_created from session_message where session_id = ? and type in ('user','assistant') "
            "and time_created between ? and ? order by seq",
            (sid, lo, hi),
        ).fetchall()
        msgs = []
        for role, data, _ in rows:
            d = json.loads(data)
            if role == "user":
                text = d.get("text") or ""
            else:
                text = "\n".join(c.get("text", "") for c in d.get("content") or [] if c.get("type") == "text")
            if text:
                msgs.append((role, text))
        if msgs:
            start = dt.datetime.fromtimestamp(rows[0][2] / 1000, dt.timezone.utc).isoformat()
            yield "opencode", directory, start, to_turns(msgs)


def render(tool, cwd, start, turns):
    head = f"### [{tool}] {os.path.basename(cwd or '?')} ({(start or '')[:10]})\n"
    lines = []
    for user, answer in turns:
        lines.append(f"U: {clip(user, USER_MAX)}")
        if answer:
            lines.append(f"A: {clip(answer, ASSIST_MAX)}")
    body = "\n".join(lines)
    if len(body) > SESSION_MAX:
        # Keep the opening ask and the latest exchanges, where outcomes and corrections land.
        half = SESSION_MAX // 2
        body = body[:half] + "\n[…]\n" + body[-half:]
    return head + body + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", default="24h", help="ISO time or Nh (default 24h)")
    ap.add_argument("--until", default=None)
    ap.add_argument("--exclude", action="append", default=[], help="skip sessions whose cwd is under this path")
    ap.add_argument("--dry-run", action="store_true", help="print stats instead of the digest")
    args = ap.parse_args()

    since = parse_time(args.since)
    until = parse_time(args.until) if args.until else dt.datetime.now(dt.timezone.utc)
    excludes = [os.path.realpath(p) for p in args.exclude]

    blocks, stats = [], {}
    for source in (claude_sessions, codex_sessions, opencode_sessions):
        for tool, cwd, start, turns in source(since, until):
            if not turns or any(os.path.realpath(cwd or "").startswith(e) for e in excludes):
                continue
            if sum(len(a) for _, a in turns) < 200:
                continue  # nothing substantive answered
            blocks.append((len(turns), render(tool, cwd, start, turns)))
            stats[tool] = stats.get(tool, 0) + 1

    # Longer conversations carry more lessons; fill the budget with them first.
    blocks.sort(key=lambda b: -b[0])
    out, used = [], 0
    for _, block in blocks:
        if used + len(block) > TOTAL_MAX:
            continue
        out.append(block)
        used += len(block)

    if args.dry_run:
        print(json.dumps({"sessions": stats, "kept_blocks": len(out), "chars": used}, indent=2))
    else:
        sys.stdout.write("\n".join(out))


if __name__ == "__main__":
    main()
