#!/bin/bash
# Install some or all skills of this repo for Claude Code, Codex and/or OpenCode.
#
#   ./install-skills.sh                      pick skills from a numbered list
#   ./install-skills.sh --list               show every skill with what it needs
#   ./install-skills.sh experts grouped-commits
#   ./install-skills.sh --all
#   ./install-skills.sh --agent claude experts     only for Claude Code (claude | codex | opencode | all)
#   ./install-skills.sh --copy experts             copy instead of symlink (no auto-update on git pull)
#   ./install-skills.sh --uninstall experts
#
# Claude Code reads ~/.claude/skills; Codex and OpenCode read ~/.agents/skills.
# Skills are symlinked by default, so `git pull` updates them. A real folder already
# installed under the same name is moved aside (<name>.bak.<time>), never overwritten.
set -euo pipefail
REPO="$(cd "$(dirname "$0")" && pwd)"
SKILLS="$REPO/skills"
MARK=".installed-from-agent-skills"

usage() { sed -n '2,15p' "$0" | sed 's/^# \{0,1\}//'; exit "${1:-0}"; }
die() { echo "error: $*" >&2; exit 1; }

# What a skill needs beyond the agent itself (shown in --list and after install).
needs() {
  case "$1" in
    ac-checklist) echo "ClickUp MCP connector for the comment mode" ;;
    link-ac-comments-to-pr) echo "gh CLI, ClickUp MCP connector; installs ac-checklist too" ;;
    writing-pr-descriptions|explaining-bug-fixes|weekly-retro) echo "git, gh CLI" ;;
    grouped-commits) echo "git" ;;
    delegating-to-herdr-agents) echo "herdr, opencode, codex" ;;
    herdr-projects) echo "herdr with the herdr-projects board" ;;
    english-prompt-coach) echo "python3; reads ~/.claude and ~/.codex history" ;;
    lessons) echo "your own lessons repo at ~/thangdoan9999/agent-knowledge (see bin/run-daily.sh)" ;;
    *) echo "-" ;;
  esac
}

# Skills another skill can't work without.
deps() {
  case "$1" in
    link-ac-comments-to-pr) echo "ac-checklist" ;;
  esac
}

all_skills() { for d in "$SKILLS"/*/; do [ -f "$d/SKILL.md" ] && basename "$d"; done; }

# First sentence of the description in the SKILL.md frontmatter, cut to fit one line.
describe() {
  python3 -I - "$SKILLS/$1/SKILL.md" <<'PY'
import re, sys
text = open(sys.argv[1], encoding="utf-8").read()
m = re.search(r"^description:\s*(.+)$", text, re.M)
d = (m.group(1) if m else "").strip().strip('"')
d = re.split(r"(?<=[.!?])\s", d)[0]
print(d if len(d) <= 110 else d[:107] + "...")
PY
}

list() {
  printf '%-28s %s\n' SKILL "WHAT IT DOES"
  for s in $(all_skills); do
    printf '%-28s %s\n' "$s" "$(describe "$s")"
    printf '%-28s   needs: %s\n' "" "$(needs "$s")"
  done
}

targets() {
  case "$AGENT" in
    claude) echo "$HOME/.claude/skills" ;;
    codex|opencode) echo "$HOME/.agents/skills" ;;
    all) echo "$HOME/.claude/skills $HOME/.agents/skills" ;;
    *) die "unknown --agent '$AGENT' (use claude, codex, opencode or all)" ;;
  esac
}

# True when $2 was put there by this script for skill $1: a link into this repo, or a marked copy.
ours() {
  if [ -L "$2" ]; then
    [ "$(cd "$2" 2>/dev/null && pwd -P)" = "$(cd "$SKILLS/$1" && pwd -P)" ]
  else
    [ -f "$2/$MARK" ]
  fi
}

install_one() {
  local s="$1" dir dest
  for dir in $(targets); do
    mkdir -p "$dir"
    dest="$dir/$s"
    if [ -L "$dest" ] || [ -e "$dest" ]; then
      if ours "$s" "$dest"; then
        rm -rf "$dest"
      else  # someone else's folder or link: keep it, out of the way
        mv "$dest" "$dest.bak.$(date +%s)" && echo "  moved aside: $dest"
      fi
    fi
    if [ "$COPY" = 1 ]; then
      cp -R "$SKILLS/$s" "$dest" && : > "$dest/$MARK"
    else
      ln -s "$SKILLS/$s" "$dest"
    fi
    echo "  $s -> $dest"
  done
}

uninstall_one() {
  local s="$1" dir dest
  for dir in $(targets); do
    dest="$dir/$s"
    if [ -L "$dest" ] || [ -e "$dest" ]; then
      if ours "$s" "$dest"; then
        rm -rf "$dest" && echo "  removed $dest"
      else
        echo "  kept $dest (not installed by this script)"
      fi
    fi
  done
}

pick() {
  local names=() i=1 s choice
  for s in $(all_skills); do names+=("$s"); done
  # The menu goes to stderr: stdout is captured as the list of chosen skills.
  for s in "${names[@]}"; do
    printf '%2d) %-28s %s\n' "$i" "$s" "$(describe "$s")" >&2
    i=$((i + 1))
  done
  printf '\nSkills to install (numbers or names, space-separated; "all"): ' >&2
  read -r choice
  [ -n "$choice" ] || die "nothing chosen"
  for s in $choice; do
    if [ "$s" = all ]; then all_skills; return; fi
    case "$s" in
      ''|*[!0-9]*) echo "$s" ;;
      *) [ "$s" -ge 1 ] && [ "$s" -le "${#names[@]}" ] || die "no skill number $s"; echo "${names[$((s - 1))]}" ;;
    esac
  done
}

AGENT=all COPY=0 MODE=install ALL=0 CHOSEN=()
while [ $# -gt 0 ]; do
  case "$1" in
    -h|--help) usage ;;
    -l|--list) list; exit 0 ;;
    -a|--all) ALL=1 ;;
    --agent) [ $# -ge 2 ] || die "--agent needs a value"; AGENT="$2"; shift ;;
    --agent=*) AGENT="${1#--agent=}" ;;
    --copy) COPY=1 ;;
    --uninstall) MODE=uninstall ;;
    -*) echo "unknown option $1" >&2; usage 1 ;;
    *) CHOSEN+=("$1") ;;
  esac
  shift
done
targets >/dev/null  # validate --agent before touching anything

if [ "$ALL" = 1 ]; then
  CHOSEN=($(all_skills))
elif [ ${#CHOSEN[@]} -eq 0 ]; then
  [ -t 0 ] || usage 1
  CHOSEN=($(pick))
fi

# Validate names and add required skills, keeping the order and dropping repeats.
FINAL=()
add() { local x; for x in ${FINAL[@]+"${FINAL[@]}"}; do [ "$x" = "$1" ] && return; done; FINAL+=("$1"); }
for s in "${CHOSEN[@]}"; do
  [ -f "$SKILLS/$s/SKILL.md" ] || die "no skill named '$s' (see --list)"
  if [ "$MODE" = install ]; then
    for d in $(deps "$s"); do add "$d"; done
  fi
  add "$s"
done

if [ "$MODE" = uninstall ]; then
  echo "Uninstalling for $AGENT:"
  for s in "${FINAL[@]}"; do uninstall_one "$s"; done
  exit 0
fi

echo "Installing for $AGENT ($([ "$COPY" = 1 ] && echo copy || echo symlink)):"
for s in "${FINAL[@]}"; do install_one "$s"; done
header=0
for s in "${FINAL[@]}"; do
  n="$(needs "$s")"
  [ "$n" = "-" ] && continue
  [ "$header" = 1 ] || { printf '\nNeeds:\n'; header=1; }
  printf '  %-28s %s\n' "$s" "$n"
done
echo
echo "Restart your agent session to load new skills."
