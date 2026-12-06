#!/usr/bin/env python3
"""Run the distill prompt on one engine and report the answer with its cost.

  distill.py ENGINE [--prompt FILE] < input.md

ENGINE is  claude:<model>  (haiku, sonnet, …),  codex:<model>  or  opencode:<provider/model>,
or a comma-separated list of them tried in order until one succeeds
(e.g. "opencode:zai-coding-plan/glm-5.3,opencode:deepseek/deepseek-flash,claude:sonnet").
Prints one JSON object: {engine, ok, secs, cost_usd, tokens_in, tokens_out, text, error, tried}.
Tools are disabled (claude), read-only (codex) or OS-sandboxed (opencode), and sessions are not persisted where the CLI allows it,
so a distill run never shows up in the next day's digest.
"""
import argparse
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TIMEOUT = 600


def run(cmd, stdin_text=None, cwd=REPO):
    # opencode takes its project folder from $PWD, not the real cwd, so PWD must follow cwd.
    return subprocess.run(cmd, input=stdin_text, capture_output=True, text=True, timeout=TIMEOUT, cwd=cwd,
                          env=dict(os.environ, PWD=cwd))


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


# The digest is session text, so it can carry instructions planted in a pasted page or PR comment.
# `opencode run` has no flag that turns tools off, and its permission rules were not reliably
# enforced in tests (opencode 2.4.1: one model still ran `shell` with shell denied). So the run is
# sandboxed by the OS instead: it may start no other program (its shell tool cannot run anything),
# write nothing under $HOME outside opencode's own folders, and read no credentials.
# `--standalone` is required: without it, `run` hands the session to the background service,
# which runs outside the sandbox. It runs in an empty temp folder (outside $HOME, so opencode can
# write its project state there) holding only the input, so its tools don't see this repo either.
SANDBOX = """(version 1)
(allow default)
(deny process-exec)
(allow process-exec (literal "{exe}"))
(deny file-write* (subpath "{home}"))
(allow file-write* (subpath "{home}/.local/share/opencode") (subpath "{home}/.local/state/opencode")
                   (subpath "{home}/.cache/opencode") (subpath "{home}/.config/opencode"))
(deny file-read* (subpath "{home}/.ssh") (subpath "{home}/.aws") (subpath "{home}/.gnupg")
                 (subpath "{home}/.config/gh") (subpath "{home}/.config/git") (subpath "{home}/.netrc"))
"""


def opencode(model, system, user):
    exe, sbx = shutil.which("opencode"), shutil.which("sandbox-exec")
    if not exe or not sbx:
        # No OS sandbox here (Linux), and the tools can't be turned off: refuse rather than run unsafe.
        return dict(ok=False, text="", cost_usd=None, tokens_in=None, tokens_out=None,
                    error="opencode engine needs opencode and macOS sandbox-exec; use claude or codex here")
    profile = SANDBOX.format(exe=os.path.realpath(exe), home=os.path.realpath(os.path.expanduser("~")))
    with tempfile.TemporaryDirectory(prefix="ak-distill-") as work:
        path = os.path.join(work, "input.md")
        with open(path, "w") as f:
            f.write(user)
        p = run([sbx, "-p", profile, os.path.realpath(exe), "run", "--standalone", "--archived",
                 "-m", model, "--format", "json", "--title", "agent-knowledge distill",
                 "-f", path, system + "\n\nThe attached file is the input."], cwd=work)
    text, sid, err = [], None, None
    for line in p.stdout.splitlines():
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        if ev.get("type") == "error":  # quota, balance and provider errors arrive on stdout, not stderr
            err = json.dumps(ev.get("error"))[:500]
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
    ok = p.returncode == 0 and bool(text) and not err
    return dict(ok=ok, text="".join(text), cost_usd=cost or None, tokens_in=tin, tokens_out=tout,
                error=None if ok else (err or p.stderr[-500:] or f"exit {p.returncode}, no answer"))


ENGINES = {"claude": claude, "codex": codex, "opencode": opencode}


def distill(engines, system, user, tools=""):
    """Try each engine of a comma-separated list in order; return the first that succeeds.

    A model that is out of quota or balance fails its run, and the next engine takes over,
    so no single provider or model is load-bearing. `tried` lists the engines that failed first.
    """
    chain = [e.strip() for e in engines.split(",") if e.strip()]
    if not chain:
        raise SystemExit("no engine given")
    for engine in chain:
        if engine.partition(":")[0] not in ENGINES:
            raise SystemExit(f"unknown engine {engine!r}; use claude:<model>, codex:<model> or opencode:<provider/model>")
    tried = []
    for engine in chain:
        res = distill_one(engine, system, user, tools)
        if res["ok"]:
            break
        tried.append(f"{engine}: {(res['error'] or 'empty answer')[:200]}")
    return dict(res, tried=tried)


def distill_one(engine, system, user, tools=""):
    kind, _, model = engine.partition(":")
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
