#!/bin/bash
# repo_pull_s822.sh -- kit S822_PC_KITS_CURRENT_NEW_FILES (S456, the parent, 14-Nov-2026). D972, F-1386.
#   v2 -- kit S1013_PULL_LOCK_AGE (S569, the parent, 30-Nov-2026), F-1834: a build lock left by an installer that died is cleared
#   (its process gone and the lock 30 minutes old, or any lock 3 hours old), said in the log; and every run writes
#   /root/deploy/repo_pull_s822.state.json, so the health page's leg "repository pull" turns red when the pulls stop, or fail
#   twice running (one passing GitHub hiccup is logged, not shouted).
# Pulls the repository clone the Clinic PCs page serves its kits from, fast-forward only, so a kit repacked on Dr Manoj's PC
# and published by him reaches https://followup.dr-manoj.in/finance/pcs within half an hour -- no server line.
# Cron: 7,37 * * * *   # S822_REPO_PULL.   Nothing but `git pull --ff-only` in /root/deploy/repo; nothing is installed.
# Quiet unless the clone moved, a lock was cleared or the pull failed; one line per event in /root/deploy/repo_pull_s822.log.
set -u
# its own variable names (S822_*), so nothing an installer exports can reach them
REPO="${S822_REPO:-/root/deploy/repo}"
LOG="${S822_LOG:-/root/deploy/repo_pull_s822.log}"
LOCK="${S822_LOCK:-/root/deploy/.repo_pull_s822.lock}"
INSTALL_LOCK="${S822_INSTALL_LOCK:-/root/deploy/.claude_code_build.lock}"   # held by a running kit installer: skip this round
STATE="${S822_STATE:-/root/deploy/repo_pull_s822.state.json}"              # S1013: read by the health leg "repository pull"
DEAD_MIN="${S822_DEAD_MIN:-30}"     # S1013: a lock whose owner's process is gone, this old, is left over from a dead install
HARD_MIN="${S822_HARD_MIN:-180}"    # S1013: any lock this old (no install runs for three hours) is left over
export GIT_TERMINAL_PROMPT=0 LC_ALL=C
stamp() { date '+%F %T'; }
iso() { date -Iseconds; }
# S1013: the state file -- last_ok_iso (the newest run that reached the remote), last_fail_iso (the newest run that failed),
# last_run_iso, last_result, head, fails_in_row. Written whole each run (a temp file, then mv); the older values carried from the file.
# last_fail_iso moves only on the SECOND failure in a row, so one passing hiccup does not turn the leg red.
field() { [ -f "$STATE" ] && sed -n "s/.*\"$1\": \"\([^\"]*\)\".*/\1/p" "$STATE" 2>/dev/null | head -1; }
put_state() {   # $1 result words  $2 ok (1|0)  $3 failed (1|0)  $4 head
  local ok fl now nf; ok="$(field last_ok_iso)"; fl="$(field last_fail_iso)"; now="$(iso)"
  nf="$(field fails_in_row | tr -cd '0-9' | cut -c1-6)"; nf=$((10#${nf:-0}))
  if [ "$3" = 1 ]; then nf=$((nf + 1)); [ "$nf" -ge 2 ] && fl="$now"; else [ "$2" = 1 ] && nf=0; fi
  [ "$2" = 1 ] && ok="$now"
  printf '{"last_ok_iso": "%s", "last_fail_iso": "%s", "last_run_iso": "%s", "last_result": "%s", "head": "%s", "fails_in_row": "%s", "kit": "S1013"}\n' \
    "$ok" "$fl" "$now" "$(printf '%s' "$1" | tr -d '"\\' | cut -c1-160)" "$(printf '%s' "$4" | tr -cd '0-9a-f?')" "$nf" > "$STATE.tmp" \
    && mv -f "$STATE.tmp" "$STATE"
}
exec 9>"$LOCK" || exit 0
flock -n 9 || exit 0
if [ -d "$INSTALL_LOCK" ]; then
  # S1013 (F-1834): an installer takes this lock with "<KIT> <its process number> [<date time>]" (or "<KIT> undo") in owner, and
  # removes it when it ends. The process number is the first all-digit word after the kit (a date or time is never all digits).
  owner="$(head -c 200 "$INSTALL_LOCK/owner" 2>/dev/null | tr -d '\r\n')"
  pid="$(printf '%s' "$owner" | awk '{for(i=2;i<=NF;i++) if($i~/^[0-9]+$/){if($i+0<=4194304) print $i; exit}}')"
  mt="$(stat -c %Y "$INSTALL_LOCK" 2>/dev/null || date +%s)"; age=$(( ( $(date +%s) - mt ) / 60 ))
  [ "$age" -lt 0 ] && age="$HARD_MIN"   # a lock dated in the future cannot be trusted to age
  left=0
  if [ "$age" -ge "$HARD_MIN" ]; then left=1
  elif [ -n "$pid" ] && ! kill -0 "$pid" 2>/dev/null && [ "$age" -ge "$DEAD_MIN" ]; then left=1; fi
  if [ "$left" = 0 ]; then put_state "skipped: an install holds the build lock ($age min)" 0 0 "?"; exit 0; fi
  # the lock read again just before it goes: if it changed (released and taken anew), it is a new install's -- leave it
  if [ "$(head -c 200 "$INSTALL_LOCK/owner" 2>/dev/null | tr -d '\r\n')" != "$owner" ] || [ "$(stat -c %Y "$INSTALL_LOCK" 2>/dev/null)" != "$mt" ]; then
    put_state "skipped: the build lock changed while being read" 0 0 "?"; exit 0; fi
  rm -f "$INSTALL_LOCK/owner"; rmdir "$INSTALL_LOCK" 2>/dev/null
  if [ -d "$INSTALL_LOCK" ]; then
    echo "$(stamp) FAILED: a left-over build lock ($age min, owner: ${owner:-none}) could not be cleared" >> "$LOG"
    put_state "failed: a left-over build lock could not be cleared" 0 1 "?"; exit 0
  fi
  echo "$(stamp) CLEARED a left-over build lock ($age min, owner: ${owner:-none}, its process gone or over $HARD_MIN min)" >> "$LOG"
fi
[ -d "$REPO/.git" ] || { echo "$(stamp) FAILED: $REPO is not a git clone" >> "$LOG"; put_state "failed: not a git clone" 0 1 "?"; exit 0; }
cd "$REPO" || { put_state "failed: cannot enter the clone" 0 1 "?"; exit 0; }
before=$(git rev-parse --short=8 HEAD 2>/dev/null || echo "?")
out=$(timeout 150 git pull --ff-only -q 2>&1); rc=$?
after=$(git rev-parse --short=8 HEAD 2>/dev/null || echo "?")
if [ "$rc" -ne 0 ]; then
  echo "$(stamp) FAILED rc=$rc: $(printf '%s' "$out" | tail -1 | cut -c1-160)" >> "$LOG"
  put_state "failed: git pull rc=$rc" 0 1 "$after"
elif [ "$before" != "$after" ]; then
  echo "$(stamp) pulled $before -> $after" >> "$LOG"
  put_state "pulled $before to $after" 1 0 "$after"
else
  put_state "up to date" 1 0 "$after"
fi
# keep the log small: the last 400 lines
if [ -f "$LOG" ] && [ "$(wc -l < "$LOG")" -gt 600 ]; then tail -n 400 "$LOG" > "$LOG.tmp" && mv -f "$LOG.tmp" "$LOG"; fi
exit 0
