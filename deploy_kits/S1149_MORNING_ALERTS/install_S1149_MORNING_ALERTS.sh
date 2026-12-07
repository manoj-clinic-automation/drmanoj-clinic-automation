#!/bin/bash
# install_S1149_MORNING_ALERTS.sh -- S1149 (the parent, S641, 07-Dec-2026; the S638 plan s1, mock-up v6 FINAL). Needs S1145 installed.
#   The morning card's alerts: every 10 minutes Mon-Sat 08:00-20:50 the marks (his strip), a push per open line at its time (stand-ins
#   for the absent, a dead phone to the stand-in at once), and his 11:30 English message to his own devices.
#   FILE (the parent's): NEW /root/finance/morning_push.py + one crontab line (# S1149_MORNING_ALERTS). No service restart.
#   [1/6] kit sums  [2/6] the ground (S1145 in place, the file absent, the crontab read)  [3/6] walk_s1149 green on a copy of the live
#   database (pushes stubbed), RED without the file (the control)  [4/6] place + read back + the crontab line  [5/6] one --status
#   run on the live database (read only) and one --sweep --no-push on a copy  [6/6] ON. Any red after [4/6]: put back. DRY=1: [1]-[3].
#   --undo: bash /root/deploy/repo/deploy_kits/S1149_MORNING_ALERTS/install_S1149_MORNING_ALERTS.sh --undo
#   cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1149kit && \cp -rp /root/deploy/repo/deploy_kits/S1149_MORNING_ALERTS /tmp/s1149kit && bash /tmp/s1149kit/install_S1149_MORNING_ALERTS.sh
set -u
KIT="S1149_MORNING_ALERTS"; TAG="# S1149_MORNING_ALERTS"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"
VPY="${VPY:-/root/wa/venv/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; CRONTAB="${CRONTAB:-crontab}"
LIVE_DB="${LIVE_DB:-$FD/finance.db}"
N="morning_push.py"; NEW="$FD/$N"; ME="$FD/morning_entry.py"
CL1="*/10 8-20 * * 1-6 [ -e /root/finance/_off/ALL_OFF ] || TZ=Asia/Kolkata /root/wa/venv/bin/python3 -B /root/finance/morning_push.py --sweep >> /root/finance/logs/morning_push.log 2>&1 $TAG the morning card's marks, alerts and his 11:30 message (every 10 min, Mon-Sat 08:00-20:50)"
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1149_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; CRON_CHANGED=0; FINISHED=0
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
cron_n() { "$CRONTAB" -l 2>/dev/null | grep -c -F -- "$TAG"; }
cron_ok() { "$CRONTAB" -l 2>/dev/null | grep -q -x -F -- "$CL1"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
put_back() { local ok=0
  if [ "$CRON_CHANGED" = 1 ] || [ "$(cron_n)" != 0 ]; then
    if "$CRONTAB" -l > "$SCR/crontab.raw" 2>/dev/null && [ -s "$SCR/crontab.raw" ]; then
      grep -v -F -- "$TAG" "$SCR/crontab.raw" > "$SCR/crontab.back"
      if [ -s "$SCR/crontab.back" ] || [ ! -s "$SCR/crontab.before" ]; then
        "$CRONTAB" - < "$SCR/crontab.back" && [ "$(cron_n)" = 0 ] && say "   the crontab line is out" || { say "   !! the crontab line NOT out"; ok=1; }
      else say "   !! the crontab would be left empty - NOT written. Tell Claude."; ok=1; fi
    else say "   !! root's crontab could not be read - NOT edited (never from a bad read). The line $TAG may still be there. Tell Claude."; ok=1; fi; fi
  if [ -f "$NEW" ]; then mv -f "$NEW" "$FD/.$N.off_S1149" && say "   $N taken out (kept as .$N.off_S1149)" || { say "   !! $N NOT taken out"; ok=1; }; fi
  [ "$ok" = 0 ] && { CHANGED=0; CRON_CHANGED=0; }; return $ok; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; say "   Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && { [ "$CHANGED" = 1 ] || [ "$CRON_CHANGED" = 1 ]; }; then say "!! the run ended before its proof - putting back"; put_back; fi
  release; rm -rf "${SCR:?}"; rm -f "$FD/.$N.s1149"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
py() { local p="$1"; shift; (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-900}" "$p" -W ignore -B "$@" 2>&1); }
allgreen() { echo "$1" | grep -E '^RESULT ' | tail -1 | awk '{split($2,a,"/"); exit !(a[1]==a[2] && a[2]>0)}'; }
lay() { mkdir -p "$1/finance"; \cp -p "$FD"/*.py "$FD"/*.html "$FD"/*.json "$1/finance/" 2>/dev/null
  find "$1" -maxdepth 2 \( -iname '*config*' -o -iname '*secret*' -o -name '*.db' \) -type f -delete; }

if [ "${1:-}" = "--undo" ]; then
  [ ! -f "$NEW" ] && "$CRONTAB" -l >/dev/null 2>&1 && [ "$(cron_n)" = 0 ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  [ ! -f "$NEW" ] || [ "$(m5 "$NEW")" = "$(pin "to/$N")" ] || stop "!! --undo: $N $(m8 "$NEW") is not S1149's (a later change?) - not undoing. Tell Claude."
  "$CRONTAB" -l > "$SCR/crontab.before" 2>/dev/null && [ -s "$SCR/crontab.before" ] || stop "!! --undo: root's crontab could not be read - nothing undone (never from a bad read). Tell Claude."
  take_lock "--undo:" undo; CHANGED=1; put_back || { release; say "!! --undo incomplete - tell Claude"; exit 1; }
  FINISHED=1; release; say "$KIT: UNDONE (the file and the crontab line out; its table kept)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/6] KIT_ID.txt names another kit - nothing installed"
[ -n "$(pin "to/$N")" ] && [ "$(m5 "to/$N")" = "$(pin "to/$N")" ] || stop "!! [1/6] the kit's $N is not as built - nothing installed"
say "   [1/6] kit sums ok"
[ -x "$VPY" ] || stop "!! [2/6] $VPY is not there - STOP. Tell Claude."
[ -f "$LIVE_DB" ] || stop "!! [2/6] the database is missing - STOP. Tell Claude."
[ "$(m5 "$NEW")" = "$(pin "to/$N")" ] && [ "$(cron_n)" = 1 ] && cron_ok && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
[ "$(m5 "$ME")" = "$(pin "needs/morning_entry.py")" ] || stop "!! [2/6] $ME is $(m8 "$ME"), not S1145's TO - install S1145 first. Nothing installed."
[ -f "$NEW" ] && stop "!! [2/6] $NEW is already there ($(m8 "$NEW")) - not this kit's ground: STOP. Tell Claude."
"$CRONTAB" -l > "$SCR/crontab.before" 2>/dev/null && [ -s "$SCR/crontab.before" ] || stop "!! [2/6] root's crontab could not be read - it is never edited from a bad read. Nothing installed."
[ "$(cron_n)" = 0 ] || stop "!! [2/6] the crontab already carries $TAG - nothing installed. Tell Claude."
[ "${TZ_CHECK:-$(date +%z)}" = "+0530" ] || stop "!! [2/6] the server clock is not IST (${TZ_CHECK:-$(date +%z)}) - the cron hours would be wrong. Nothing installed. Tell Claude."
[ -d "${LOGDIR:-/root/finance/logs}" ] || stop "!! [2/6] ${LOGDIR:-/root/finance/logs} is missing - the cron line could not log. Nothing installed. Tell Claude."
say "   [2/6] the ground: morning_entry.py at S1145's TO . $N absent . the crontab read ($(wc -l < "$SCR/crontab.before") lines)"
lay "$SCR/new"; lay "$SCR/old"; \cp "$KDIR/to/$N" "$SCR/new/finance/"
(cd "$SCR" && "$VPY" -c 'import py_compile,sys
py_compile.compile(sys.argv[2], cfile=sys.argv[1], doraise=True)' "$SCR/x.pyc" "$SCR/new/finance/$N") || stop "!! [3/6] $N does not compile - nothing installed"
if [ -n "${WALK_CMD:-}" ]; then W="$($WALK_CMD new)"; WC="$($WALK_CMD old)"; else
  W="$(py "$VPY" "$KDIR/walk_s1149.py" "$SCR/new/finance" "$LIVE_DB")"
  WC="$(py "$VPY" "$KDIR/walk_s1149.py" "$SCR/old/finance" "$LIVE_DB")"; fi
allgreen "$W" || { echo "$W" | grep -E "FAIL|Error" | head -8; stop "!! [3/6] walk_s1149 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/6] the control (the walk without the file) did not go red - nothing installed"
say "   [3/6] walk $(echo "$W" | grep '^RESULT' | tail -1); control red ($(echo "$WC" | grep '^RESULT' | tail -1))"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/6]" install
"$CRONTAB" -l > "$SCR/crontab.now" 2>/dev/null && [ -s "$SCR/crontab.now" ] || stop "!! [4/6] root's crontab could not be re-read - nothing installed."
grep -q -F -- "$TAG" "$SCR/crontab.now" && stop "!! [4/6] the crontab carries $TAG now - nothing installed. Tell Claude."
\cp "$SCR/crontab.now" "$SCR/crontab.before"                  # what is there NOW is what the line is added to (an edit since [2/6] kept)
CHANGED=1
t="$FD/.$N.s1149"; \cp "$KDIR/to/$N" "$t" && chmod --reference="$ME" "$t" && mv -f "$t" "$NEW" && [ "$(m5 "$NEW")" = "$(pin "to/$N")" ] || restore "[4/6] $N did not read back"
{ cat "$SCR/crontab.before"; echo "$CL1"; } > "$SCR/crontab.want"
CRON_CHANGED=1; "$CRONTAB" - < "$SCR/crontab.want" || restore "the crontab could not be written"
[ "$(cron_n)" = 1 ] && cron_ok || restore "the crontab line did not read back"
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/6] forced red (rehearsal)"
say "   [4/6] placed and read back: $N $(m8 "$NEW") . one crontab line $TAG"
if [ -n "${STATUS_CMD:-}" ]; then S1="$($STATUS_CMD)"; else
  S1="$(cd "$SCR" && TZ=Asia/Kolkata timeout 120 "$VPY" -B "$NEW" --status --db "$LIVE_DB" 2>&1)" || restore "[5/6] --status on the live database failed: $(echo "$S1" | tail -1 | cut -c1-120)"
  \cp "$LIVE_DB" "$SCR/copy.db" && S2="$(cd "$SCR" && TZ=Asia/Kolkata timeout 120 "$VPY" -B "$NEW" --sweep --no-push --db "$SCR/copy.db" 2>&1)" || restore "[5/6] a sweep on a copy failed: $(echo "$S2" | tail -1 | cut -c1-120)"
  S1="$S1 | $S2"; rm -f "$SCR/copy.db"; fi
echo "$S1" | grep -qE 'Traceback|Error' && restore "[5/6] $(echo "$S1" | grep -E 'Traceback|Error' | head -1 | cut -c1-120)"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/6] forced red (rehearsal)"
say "   [5/6] read on the live database: $(echo "$S1" | tr '\n' ' ' | cut -c1-200)"
FINISHED=1; CHANGED=0; CRON_CHANGED=0; release
say "   [6/6] ON: the sweep runs every 10 minutes (log /root/finance/logs/morning_push.log); your message at 11:30 on card days"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_S1149_MORNING_ALERTS.sh --undo"
