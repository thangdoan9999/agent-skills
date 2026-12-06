#!/bin/bash
# Daily job: collect → redact → distill → merge → gate → commit → push.
#   run-daily.sh [--dry-run]   dry-run: distill and merge into the worktree, then stop before gate/commit/push
set -euo pipefail
export PATH="/opt/homebrew/bin:/usr/local/bin:$HOME/.local/bin:$HOME/.opencode/bin:$PATH"

REPO="$(cd "$(dirname "$0")/.." && pwd)"
cd "$REPO"
# shellcheck source=/dev/null
source config.env
[ -f config.local.env ] && source config.local.env

DRY=0
[ "${1:-}" = "--dry-run" ] && DRY=1
HOST="$(hostname -s)"
STATE=".state/$HOST.last_run"
mkdir -p .state digest

log() { echo "$(date '+%F %T') $*"; }
py() { python3 -I "$@"; }

# The lock holds the PID of its run. A crash, forced reboot or SIGKILL skips the EXIT trap, so a
# lock whose PID is gone is stale: take it over instead of exiting quietly on every later run.
LOCK=.state/lock
if ! mkdir "$LOCK" 2>/dev/null; then
  pid="$(cat "$LOCK/pid" 2>/dev/null || true)"
  if [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; then
    log "another run (pid $pid) holds $LOCK; exiting"; exit 0
  fi
  log "taking over a stale lock (pid ${pid:-unknown} is not running)"
fi
echo $$ > "$LOCK/pid"
trap 'rm -rf "$LOCK"' EXIT

# Push only to the personal account; refuse a remote that points anywhere else.
remote="$(git remote get-url origin 2>/dev/null || true)"
case "$remote" in
  git@github.com:"$AK_REMOTE_OWNER"/*|https://github.com/"$AK_REMOTE_OWNER"/*|https://"$AK_REMOTE_OWNER"@github.com/"$AK_REMOTE_OWNER"/*) ;;
  *) [ "$DRY" = 1 ] || { log "origin '$remote' is not owned by $AK_REMOTE_OWNER; refusing to run"; exit 1; } ;;
esac

# A plain `git pull` fails on a branch with no upstream, which would stop every run before
# push_pending ever sets one. Pull from the same-named remote branch when there is one, else skip.
pull_failed() { git rebase --abort 2>/dev/null || true; log "pull failed; retry next run"; exit 1; }
if [ -n "$remote" ]; then
  branch="$(git branch --show-current)"
  if git rev-parse --abbrev-ref '@{u}' >/dev/null 2>&1; then
    git pull --rebase --autostash --quiet || pull_failed
  elif git ls-remote --exit-code --heads origin "$branch" >/dev/null 2>&1; then
    git pull --rebase --autostash --quiet origin "$branch" || pull_failed
  else
    log "branch $branch has no upstream and no origin/$branch yet; skipping pull"
  fi
fi

# Lesson files already changed before this run, such as a candidate the experts skill wrote for
# review. If the redaction gate blocks, only what this run added is rolled back, never these.
pre_existing="$(git status --porcelain -uall -- lessons | cut -c4-)"

now="$(date -u +%FT%TZ)"
since="$(cat "$STATE" 2>/dev/null || date -u -v-24H +%FT%TZ 2>/dev/null || date -u -d '24 hours ago' +%FT%TZ)"
floor="$(date -u -v-"${AK_MAX_DAYS}"d +%FT%TZ 2>/dev/null || date -u -d "$AK_MAX_DAYS days ago" +%FT%TZ)"
[[ "$since" < "$floor" ]] && since="$floor"

# One window per day, so a catch-up after a week away still gets full per-day digests.
windows="$(py - "$since" "$now" <<'EOF'
import datetime as dt, sys
p = lambda s: dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
a, b = p(sys.argv[1]), p(sys.argv[2])
while a < b:
    c = min(a + dt.timedelta(days=1), b)
    print(a.strftime("%Y-%m-%dT%H:%M:%SZ"), c.strftime("%Y-%m-%dT%H:%M:%SZ"))
    a = c
EOF
)"

while read -r w_since w_until; do
  [ -n "$w_since" ] || continue
  day="${w_until:0:10}"
  digest="digest/$day-$HOST.md"
  py bin/collect.py --since "$w_since" --until "$w_until" --exclude "$REPO" | py bin/redact.py pre > "$digest"
  if [ "$(wc -c < "$digest")" -lt 500 ]; then
    log "$day: nothing substantive"; continue
  fi
  { cat "$digest"; printf '\n\n## Existing lessons\n'; py bin/merge.py --context; } > "$digest.input"
  if ! py bin/distill.py "$AK_ENGINE" < "$digest.input" > "$digest.out.json"; then
    log "$day: distill with $AK_ENGINE failed: $(head -c 300 "$digest.out.json")"; exit 1
  fi
  py -c 'import json,sys; print(json.load(open(sys.argv[1]))["text"])' "$digest.out.json" | py bin/merge.py --date "$day"
  log "$day: $(py -c 'import json,sys; d=json.load(open(sys.argv[1])); print("%(engine)s %(secs)ss in=%(tokens_in)s out=%(tokens_out)s cost=%(cost_usd)s" % d)' "$digest.out.json")"
done <<< "$windows"

# World-scan: what changed in the world that matters to the expert panel (local file, not committed).
if [ "$DRY" = 0 ]; then
  bash bin/world-scan.sh || log "world-scan failed (non-fatal)"
fi

push_pending() {
  # Also retries commits left unpushed by an earlier failed push. Never fails the run: under
  # `set -e` a failed push here would exit before the state is saved, and the next run would pay
  # to distill the same windows again. The commit stays local and the next run pushes it.
  [ -n "$remote" ] || return 0
  if ! git rev-parse --abbrev-ref '@{u}' >/dev/null 2>&1; then
    if git push --quiet -u origin HEAD; then log "pushed to $remote (upstream set)"
    else log "push failed; the commit stays local and the next run retries it"; fi
  elif [ -n "$(git log --oneline '@{u}..')" ]; then
    if git push --quiet; then log "pushed to $remote"
    else log "push failed; the commit stays local and the next run retries it"; fi
  fi
  return 0
}

changed="$(git status --porcelain -uall -- lessons INDEX.md | awk '{print $2}')"
if [ "$DRY" = 1 ]; then
  log "dry run: changes left in the worktree: ${changed:-none}"; exit 0
fi
if [ -z "$changed" ]; then
  log "no new lessons"; push_pending; echo "$now" > "$STATE"; exit 0
fi

# shellcheck disable=SC2086
if ! py bin/redact.py gate $changed; then
  git status --porcelain -uall -- lessons | cut -c4- | grep -vxF -f <(printf '%s\n' "$pre_existing") \
    | while read -r f; do
        if git ls-files --error-unmatch -- "$f" >/dev/null 2>&1; then git checkout -- "$f"; else rm -f -- "$f"; fi
      done || true
  py bin/merge.py --reindex
  log "redaction gate blocked the update; nothing committed (see lines above)"; exit 1
fi

git add -- lessons INDEX.md
git commit --quiet -m "lessons: ${now:0:10} ($HOST)"
log "committed: $(git log -1 --stat --format='%h %s' | tail -1)"
push_pending
echo "$now" > "$STATE"
find digest -maxdepth 1 -type f -mtime +"$AK_KEEP_DIGEST_DAYS" -delete
