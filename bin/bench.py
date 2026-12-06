#!/usr/bin/env python3
"""Compare distill engines on the same redacted digest.

  bench.py --engines claude:haiku claude:sonnet codex:gpt-6.1-sol opencode:zai-coding-plan/glm-5.3-flash \
           [--input digest/X.md] [--since 24h] [--judge claude:opus]

Writes digest/bench/<timestamp>/ (raw answers + report.md) and prints the report.
Without --input, builds a fresh digest from the last --since window (collect + redact).
--judge grades every lesson blind (engines hidden, order shuffled) against the digest.
"""
import argparse
import datetime as dt
import json
import os
import random
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import distill  # noqa: E402
import merge  # noqa: E402
import redact  # noqa: E402

REPO = distill.REPO


def build_input(since):
    raw = subprocess.run([sys.executable, "-I", os.path.join(REPO, "bin/collect.py"), "--since", since,
                          "--exclude", REPO], capture_output=True, text=True, check=True).stdout
    return redact.redact(raw, redact.load_rules())


def lessons_of(text):
    try:
        return merge.parse(text), True
    except json.JSONDecodeError:
        return [], False


def leak_count(text, rules):
    return sum(1 for line in text.splitlines() for rx, repl in rules if rx.search(line) and rx.sub(repl, line) != line)


def judge(engine, digest, candidates):
    order = list(range(len(candidates)))
    random.shuffle(order)
    ids = {f"L{n + 1}": i for n, i in enumerate(order)}
    listing = "\n".join(
        f"{lid}: [{candidates[i]['topic']}] {candidates[i]['title']} — {candidates[i]['lesson']}" for lid, i in ids.items()
    )
    with open(os.path.join(REPO, "prompts/judge.md")) as f:
        system = f.read()
    res = distill.distill(engine, system, f"# Digest\n\n{digest}\n\n# Candidates\n\n{listing}\n")
    grades = {}
    try:
        for g in json.loads(res["text"][res["text"].find("["): res["text"].rfind("]") + 1]):
            if g.get("id") in ids:
                grades[ids[g["id"]]] = g
    except json.JSONDecodeError:
        pass
    return grades, res


def fmt(v, spec="{}"):
    return "–" if v is None else spec.format(v)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--engines", nargs="+", required=True)
    ap.add_argument("--input")
    ap.add_argument("--since", default="24h")
    ap.add_argument("--judge")
    args = ap.parse_args()

    digest = open(args.input).read() if args.input else build_input(args.since)
    ctx = subprocess.run([sys.executable, "-I", os.path.join(REPO, "bin/merge.py"), "--context"],
                         capture_output=True, text=True).stdout
    user = f"{digest}\n\n## Existing lessons\n{ctx}"
    with open(os.path.join(REPO, "prompts/distill.md")) as f:
        system = f.read()

    out_dir = os.path.join(REPO, "digest/bench", dt.datetime.now().strftime("%Y%m%d-%H%M%S"))
    os.makedirs(out_dir)
    with open(os.path.join(out_dir, "input.md"), "w") as f:
        f.write(user)

    rules = redact.load_rules()
    rows, candidates = [], []
    for engine in args.engines:
        print(f"… {engine}", file=sys.stderr)
        res = distill.distill(engine, system, user)
        with open(os.path.join(out_dir, engine.replace("/", "_").replace(":", "__") + ".json"), "w") as f:
            json.dump(res, f, ensure_ascii=False, indent=1)
        items, valid = lessons_of(res["text"])
        for it in items:
            candidates.append(dict(it, engine=engine))
        rows.append(dict(res, n=len(items), valid=valid and res["ok"], leaks=leak_count(res["text"], rules)))

    judge_note = ""
    if args.judge and candidates:
        print(f"… judge {args.judge}", file=sys.stderr)
        grades, jres = judge(args.judge, digest, candidates)
        with open(os.path.join(out_dir, "judge.json"), "w") as f:
            json.dump({"grades": grades, "run": jres}, f, ensure_ascii=False, indent=1)
        for row in rows:
            mine = [g for i, g in grades.items() if candidates[i]["engine"] == row["engine"]]
            good = [g for g in mine if g.get("evidenced") and g.get("portable") and (g.get("useful") or 0) >= 4]
            row["good"] = len(good)
            row["useful"] = round(sum(g.get("useful") or 0 for g in mine) / len(mine), 2) if mine else None
            row["portable"] = f"{sum(1 for g in mine if g.get('portable'))}/{len(mine)}" if mine else None
            row["evidenced"] = f"{sum(1 for g in mine if g.get('evidenced'))}/{len(mine)}" if mine else None
        judge_note = (f"\nJudge: `{args.judge}` ({len(grades)}/{len(candidates)} graded, "
                      f"${fmt(jres.get('cost_usd'), '{:.4f}')}, {jres['secs']}s). "
                      "**good** = evidenced ∧ portable ∧ useful ≥ 4.\n")

    head = "| engine | ok | lessons | good | useful | portable | evidenced | leaks | secs | tokens in/out | cost $ |"
    lines = [f"# Distill bench {os.path.basename(out_dir)}", "",
             f"Input: {len(user):,} chars{' from ' + args.input if args.input else ', last ' + args.since}.", "",
             head, "|" + "---|" * (head.count("|") - 1)]
    for r in rows:
        lines.append(
            f"| {r['engine']} | {'✓' if r['valid'] else '✗'} | {r['n']} | {fmt(r.get('good'))} | {fmt(r.get('useful'))} "
            f"| {fmt(r.get('portable'))} | {fmt(r.get('evidenced'))} | {r['leaks']} | {r['secs']} "
            f"| {fmt(r['tokens_in'])}/{fmt(r['tokens_out'])} | {fmt(r['cost_usd'], '{:.4f}')} |"
        )
    lines.append(judge_note)
    for r in rows:
        if r.get("error"):
            lines.append(f"- `{r['engine']}` error: {r['error'].strip()[:300]}")
    report = "\n".join(lines) + "\n"
    with open(os.path.join(out_dir, "report.md"), "w") as f:
        f.write(report)
    print(report)
    print(f"raw answers: {out_dir}", file=sys.stderr)


if __name__ == "__main__":
    main()
