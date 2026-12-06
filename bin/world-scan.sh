#!/bin/bash
# World-scan: what changed in the world that the expert panel should know.
#   bin/world-scan.sh          scan and write digest/world-scan-<day>-<host>.md
# Runs via bin/run-daily.sh (after the lessons loop, before push). Local file in
# digest/ (gitignored like the other digests), cleaned by AK_KEEP_DIGEST_DAYS.
# Needs a claude: engine for web tools; other engines are skipped with a log line.
set -euo pipefail
export PATH="/opt/homebrew/bin:/usr/local/bin:$HOME/.local/bin:$HOME/.opencode/bin:$PATH"

REPO="$(cd "$(dirname "$0")/.." && pwd)"
cd "$REPO"
# shellcheck source=/dev/null
source config.env
[ -f config.local.env ] && source config.local.env

log() { echo "$(date '+%F %T') world-scan: $*"; }
py() { python3 -I "$@"; }

case "$AK_ENGINE" in
  claude:*) ;;
  *) log "needs a claude: engine for web tools (AK_ENGINE=$AK_ENGINE); skipped"; exit 0 ;;
esac

HOST="$(hostname -s)"
day="$(date +%F)"
out="digest/world-scan-$day-$HOST.md"
mkdir -p digest
[ -s "$out" ] && { log "$out already exists; skipping"; exit 0; }

input="Today's date: $day."
prev="$(ls -t digest/world-scan-*.md 2>/dev/null | grep -v "/$out$" | head -1 || true)"
if [ -n "$prev" ]; then
  input="$input

Previous scan below (do not repeat these items):
$(head -c 8000 "$prev")"
fi

tmp="$(mktemp)"
trap 'rm -f "$tmp"' EXIT
if printf '%s\n' "$input" | py bin/distill.py "$AK_ENGINE" --prompt prompts/world-scan.md --tools "WebSearch,WebFetch" > "$tmp"; then
  py -c 'import json,sys; print(json.load(open(sys.argv[1]))["text"])' "$tmp" > "$out"
  log "wrote $out ($(wc -l < "$out" | tr -d ' ') lines, $(py -c 'import json,sys; d=json.load(open(sys.argv[1])); print("engine %ss, cost $%s" % (d.get("secs"), d.get("cost_usd")))' "$tmp"))"
else
  log "engine call failed: $(head -c 300 "$tmp")"
  rm -f "$out"
  exit 1
fi
