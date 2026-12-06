#!/bin/bash
# Set up this machine: skill links for Claude/Codex/OpenCode, local redaction rules, daily schedule.
#   git clone git@github.com:thangdoan9999/agent-knowledge.git ~/thangdoan9999/agent-knowledge && ~/thangdoan9999/agent-knowledge/install.sh
set -euo pipefail
REPO="$(cd "$(dirname "$0")" && pwd)"
cd "$REPO"
# shellcheck source=/dev/null
source config.env
[ -f config.local.env ] && source config.local.env

for bin in git python3 claude; do
  command -v "$bin" >/dev/null || echo "warning: $bin not on PATH (needed by the daily job with AK_ENGINE=$AK_ENGINE)"
done

# Codex and OpenCode read ~/.agents/skills; Claude Code reads ~/.claude/skills.
# A real directory already there is moved aside, never overwritten.
mkdir -p "$HOME/.agents/skills" "$HOME/.claude/skills"
for dir in "$REPO"/skills/*/; do
  name="$(basename "$dir")"
  for link in "$HOME/.agents/skills/$name" "$HOME/.claude/skills/$name"; do
    [ -e "$link" ] && [ ! -L "$link" ] && mv "$link" "$link.bak.$(date +%s)" && echo "moved aside: $link"
  done
  ln -sfn "$REPO/skills/$name" "$HOME/.agents/skills/$name"
  ln -sfn "$HOME/.agents/skills/$name" "$HOME/.claude/skills/$name"
done
echo "skills linked: $(ls "$REPO/skills" | tr '\n' ' ')"

# Global rules: Claude and OpenCode use global/AGENTS.md as-is; Codex keeps its own
# AGENTS.md (persona) and gets a pointer line.
mkdir -p "$HOME/.config/opencode"
for link in "$HOME/.claude/CLAUDE.md" "$HOME/.config/opencode/AGENTS.md"; do
  [ -e "$link" ] && [ ! -L "$link" ] && mv "$link" "$link.bak.$(date +%s)" && echo "moved aside: $link"
  ln -sfn "$REPO/global/AGENTS.md" "$link"
done
pointer="Also follow the global rules in $REPO/global/AGENTS.md."
mkdir -p "$HOME/.codex"
grep -qF "$pointer" "$HOME/.codex/AGENTS.md" 2>/dev/null || printf '\n%s\n' "$pointer" >> "$HOME/.codex/AGENTS.md"
echo "global rules linked: ~/.claude/CLAUDE.md, ~/.config/opencode/AGENTS.md; pointer in ~/.codex/AGENTS.md"

if [ ! -f redact.local.txt ]; then
  cp redact.local.txt.example redact.local.txt
  echo "created redact.local.txt — fill in your company/product/ticket terms before the first run"
fi

# `ssh -T` exits 1 even on success, so match its greeting instead of its status.
greeting="$(ssh -o BatchMode=yes -o ConnectTimeout=8 -T git@github.com 2>&1 || true)"
if [[ "$greeting" == *"Hi $AK_REMOTE_OWNER!"* ]]; then
  echo "github ssh: authenticated as $AK_REMOTE_OWNER"
else
  echo "warning: 'ssh -T git@github.com' is not $AK_REMOTE_OWNER; the daily push will be refused until it is"
fi

case "$(uname)" in
  Darwin)
    plist="$HOME/Library/LaunchAgents/com.agent-knowledge.daily.plist"
    sed -e "s#__REPO__#$REPO#g" -e "s#__HOME__#$HOME#g" -e "s#__HOUR__#$AK_HOUR#g" -e "s#__MINUTE__#$AK_MINUTE#g" \
      launchd/com.agent-knowledge.daily.plist.tmpl > "$plist"
    launchctl bootout "gui/$(id -u)" "$plist" 2>/dev/null || true
    launchctl bootstrap "gui/$(id -u)" "$plist"
    echo "launchd: daily at $AK_HOUR:$(printf %02d "$AK_MINUTE"), log ~/Library/Logs/agent-knowledge.log"
    ;;
  *)
    line="$AK_MINUTE $AK_HOUR * * * /bin/bash $REPO/bin/run-daily.sh >> $HOME/.agent-knowledge.log 2>&1"
    ( crontab -l 2>/dev/null | grep -v 'agent-knowledge/bin/run-daily.sh'; echo "$line" ) | crontab -
    echo "cron: $line"
    ;;
esac
echo "test now: $REPO/bin/run-daily.sh --dry-run"
