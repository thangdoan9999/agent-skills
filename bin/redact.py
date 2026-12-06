#!/usr/bin/env python3
"""Redact company/private identifiers.

  redact.py pre  < raw.md > clean.md   replace every hit with a placeholder
  redact.py gate FILE...               exit 1 if any file still contains a hit

Rules come from redact.local.txt (gitignored, one per line):
  company                 literal term, case-insensitive, -> <ORG>
  re:NI-\\d+ => <TICKET>     regex with an optional placeholder (default <REDACTED>)
Built-in rules cover secrets, emails, IPs and home paths.
"""
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOCAL_RULES = os.path.join(REPO, "redact.local.txt")

BUILTIN = [
    (r"sk-ant-[A-Za-z0-9_-]{10,}", "<SECRET>"),
    (r"\bsk-[A-Za-z0-9_-]{20,}", "<SECRET>"),
    (r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}", "<SECRET>"),
    (r"\bgithub_pat_[A-Za-z0-9_]{20,}", "<SECRET>"),
    (r"\bAKIA[0-9A-Z]{16}\b", "<SECRET>"),
    (r"\bxox[abprs]-[A-Za-z0-9-]{10,}", "<SECRET>"),
    (r"\bSG\.[A-Za-z0-9_-]{16,}\.[A-Za-z0-9_-]{16,}", "<SECRET>"),
    (r"-----BEGIN [A-Z ]*PRIVATE KEY-----", "<SECRET>"),
    (r"(?i)\b(bearer)\s+[A-Za-z0-9._~+/-]{20,}=*", r"\1 <SECRET>"),
    (r"(?i)\b(password|passwd|secret|token|api[_-]?key)(\s*[:=]\s*)['\"]?[^\s'\"]{8,}", r"\1\2<SECRET>"),
    (r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}", "<SECRET>"),  # JWT
    (r"(?<![A-Za-z0-9._%+-])(?!git@)[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", "<EMAIL>"),  # git@host is an SSH remote
    (r"\b(?:\d{1,3}\.){3}\d{1,3}\b", "<IP>"),
    (r"/(?:Users|home)/[^/\s]+", "~"),
    (r"/(?:private/)?(?:tmp|var/folders)/[^\s`'\")\]]+", "<TMP>"),
]


def load_rules():
    rules = [(re.compile(p), r) for p, r in BUILTIN]
    if not os.path.exists(LOCAL_RULES):
        sys.exit(f"missing {LOCAL_RULES}: copy redact.local.txt.example and fill in your org terms")
    with open(LOCAL_RULES) as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            pattern, _, repl = line.partition(" => ")
            if pattern.startswith("re:"):
                rules.append((re.compile(pattern[3:], re.I), repl or "<REDACTED>"))
            else:
                # Literal: also catches hyphen/underscore joined forms like company-lms.
                rules.append((re.compile(r"(?<![A-Za-z0-9])" + re.escape(pattern) + r"(?![A-Za-z0-9])", re.I), repl or "<ORG>"))
    return rules


def redact(text, rules):
    for rx, repl in rules:
        text = rx.sub(repl, text)
    return text


def gate(paths, rules):
    hits = 0
    for path in paths:
        with open(path, errors="replace") as f:
            for n, line in enumerate(f, 1):
                for rx, repl in rules:
                    m = rx.search(line)
                    # A placeholder left by `pre` re-matches some rules; only unredacted text counts.
                    if m and rx.sub(repl, line) != line:
                        print(f"{path}:{n}: blocked by /{rx.pattern}/ -> {m.group(0)[:3]!r}…", file=sys.stderr)
                        hits += 1
    return hits


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("pre", "gate"):
        sys.exit(__doc__)
    rules = load_rules()
    if sys.argv[1] == "pre":
        sys.stdout.write(redact(sys.stdin.read(), rules))
    else:
        sys.exit(1 if gate(sys.argv[2:], rules) else 0)


if __name__ == "__main__":
    main()
