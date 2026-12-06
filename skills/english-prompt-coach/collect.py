#!/usr/bin/env python3
"""Print user-typed prompts from Claude Code and Codex history for a time window."""
import argparse, json, os, re, time
from datetime import datetime

p = argparse.ArgumentParser()
p.add_argument("--days", type=int, default=7)
p.add_argument("--since")
p.add_argument("--grep")
a = p.parse_args()
start = datetime.fromisoformat(a.since).timestamp() if a.since else time.time() - a.days * 86400

def rows():
    path = os.path.expanduser("~/.claude/history.jsonl")
    if os.path.exists(path):
        for line in open(path):
            r = json.loads(line)
            yield r["timestamp"] / 1000, r.get("display", "")
    path = os.path.expanduser("~/.codex/history.jsonl")
    if os.path.exists(path):
        for line in open(path):
            r = json.loads(line)
            yield r["ts"], r.get("text", "")

seen = set()
for ts, text in sorted(rows()):
    text = re.sub(r"\[Pasted text #\d+[^\]]*\]", "", text).strip()
    if ts < start or not text or text.startswith(("/", "!")) or len(text) > 600:
        continue
    if text.startswith(("Read /", "Read ~")) or text in seen:
        continue
    if a.grep and a.grep.lower() not in text.lower():
        continue
    seen.add(text)
    print(f"{datetime.fromtimestamp(ts):%Y-%m-%d} | {' '.join(text.split())}")
