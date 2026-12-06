#!/usr/bin/env python3
"""Run the distill prompt on one engine and report the answer with its cost.

  distill.py ENGINE [--prompt FILE] < input.md

ENGINE is  claude:<model>  (haiku, sonnet, …),  codex:<model>  or  opencode:<provider/model>.
Prints one JSON object: {engine, ok, secs, cost_usd, tokens_in, tokens_out, text, error}.
Tools are disabled / read-only and sessions are not persisted where the CLI allows it,
so a distill run never shows up in the next day's digest.
"""
import argparse
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TIMEOUT = 600


def run(cmd, stdin_text=None):
    return subprocess.run(cmd, input=stdin_text, capture_output=True, text=True, timeout=TIMEOUT, cwd=REPO)


def claude(model, system, user, tools=""):
    p = run(
        ["claude", "-p", "--model", model, "--tools", tools, "--disable-slash-commands", "--strict-mcp-config",
         "--no-session-persistence", "--system-prompt", system, "--output-format", "json"],
        user,
    )
    d = json.loads(p.stdout or "{}")
    u = d.get("usage") or {}
    tokens_in = sum(u.get(k, 0) for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
    return dict(ok=not d.get("is_error") and p.returncode == 0, text=d.get("result", ""), cost_usd=d.get("total_cost_usd"),
                tokens_in=tokens_in, tokens_out=u.get("output_tokens"), error=None if p.returncode == 0 else p.stderr[-500:])


def codex(model, system, user):
    with tempfile.NamedTemporaryFile("r", suffix=".txt") as out:
        cmd = ["codex", "exec", "--ephemeral", "--skip-git-repo-check", "-s", "read-only", "--json", "-o", out.name]
        if model:
            cmd += ["-m", model]
        p = run(cmd + ["-"], system + "\n\n---\n\n" + user)
        text = out.read()
    usage = {}
    for line in p.stdout.splitlines():
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        usage = ev.get("usage") or usage
    return dict(ok=p.returncode == 0 and bool(text), text=text, cost_usd=None,
                tokens_in=usage.get("input_tokens"), tokens_out=usage.get("output_tokens"),
                error=None if p.returncode == 0 else p.stderr[-500:])


def opencode(model, system, user):
    with tempfile.NamedTemporaryFile("w", suffix=".md", dir=os.path.join(REPO, "digest"), delete=False) as f:
        f.write(user)
    try:
        p = run(["opencode", "run", "-m", model, "--format", "json", "--title", "agent-knowledge distill",
                 "-f", f.name, system + "\n\nThe attached file is the input."])
    finally:
        os.unlink(f.name)
    text, sid = [], None
    for line in p.stdout.splitlines():
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        sid = sid or ev.get("sessionID")
        part = ev.get("part") or {}
        if part.get("type") == "text" and part.get("text"):
            text.append(part["text"])
    # `run --format json` emits no usage events; the session row carries the totals.
    cost = tin = tout = None
    db = os.path.expanduser("~/.local/share/opencode/opencode.db")
    if sid and os.path.exists(db):
        con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        row = None
        for table in ("session_v2", "session"):  # v2 on current OpenCode, legacy table before it
            try:
                row = con.execute(f"select cost, tokens_input + tokens_cache_read, tokens_output + tokens_reasoning "
                                  f"from {table} where id = ?", (sid,)).fetchone()
            except sqlite3.OperationalError:
                continue
            if row:
                break
        con.close()
        if row:
            cost, tin, tout = row
    return dict(ok=p.returncode == 0 and bool(text), text="".join(text), cost_usd=cost or None,
                tokens_in=tin, tokens_out=tout, error=None if p.returncode == 0 else p.stderr[-500:])


ENGINES = {"claude": claude, "codex": codex, "opencode": opencode}


def distill(engine, system, user, tools=""):
    kind, _, model = engine.partition(":")
    if kind not in ENGINES:
        raise SystemExit(f"unknown engine {engine!r}; use claude:<model>, codex:<model> or opencode:<provider/model>")
    start = time.time()
    try:
        if kind == "claude":
            res = ENGINES[kind](model, system, user, tools)
        else:
            res = ENGINES[kind](model, system, user)
    except (subprocess.TimeoutExpired, json.JSONDecodeError, FileNotFoundError) as e:
        res = dict(ok=False, text="", cost_usd=None, tokens_in=None, tokens_out=None, error=repr(e))
    return dict(engine=engine, secs=round(time.time() - start, 1), **res)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("engine")
    ap.add_argument("--prompt", default=os.path.join(REPO, "prompts/distill.md"))
    ap.add_argument("--tools", default="",
                    help='tool list for the claude engine, e.g. "WebSearch,WebFetch" (empty = no tools)')
    args = ap.parse_args()
    with open(args.prompt) as f:
        system = f.read()
    res = distill(args.engine, system, sys.stdin.read(), args.tools)
    print(json.dumps(res, ensure_ascii=False))
    sys.exit(0 if res["ok"] else 1)


if __name__ == "__main__":
    main()
