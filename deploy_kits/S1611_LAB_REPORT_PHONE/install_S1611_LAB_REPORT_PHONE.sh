#!/bin/bash
# =============================================================================
#  install_S1611_LAB_REPORT_PHONE.sh . NK Pathology, session 770, 25-Dec-2026 -- his 10:03 'Build' on mock-up v4.
#  /root/finance/lab_day_report.py ae04e381 (S1608) or 6b7e5735 (S1609, placed, not installed -- this kit carries it) -> TO: the whole report
#      redrawn for the phone (Back, Portal, day arrows, six tiles, Staff / Not entered / Waiting, every line opening its page), his login and
#      Dr Bhawna's; Send per staff row and Send all (table lab_day_send); reception's missed entries also on its own list.
#  /root/finance/lab_staff_push.py 561f9df8 -> TO: rings each queued reminder once (Hindi), opening its page.
#  Proof: walk_s1611 (77: walk_s1609's 72 kept + N37-N41), control = the S1608 files (8 red), mut_s1611 12 mutants red.
# =============================================================================
set -u
KIT="S1611_LAB_REPORT_PHONE"
KDIR="$(cd "$(dirname "$0")" && pwd)"
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; FPY="${FPY:-/usr/bin/python3}"; RPY="${RPY:-$LAB/rvenv/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
FILES="lab_day_report.py lab_staff_push.py"; NEW=""
from_of() { case "$1" in lab_day_report.py) x=$(md5sum "$FIN/lab_day_report.py" 2>/dev/null | cut -c1-8); case "$x" in ae04e381|6b7e5735) echo "$x";; *) echo ae04e381;; esac;; lab_staff_push.py) echo 561f9df8;; esac; }
NEEDS="lab_critical.py:d1dd6c1f lab_owner.py:b552f431 lab_bhawna_more.py:1c9db1bd lab_alerts.py:6060467d lab_journey.py:3afc44ab lab_door.py:7b09ea92 lab_bhawna_pages.py:5b5b3fbf lab_collect.py:1a309ff6 lab_journey_web.py:82b7fe96 lab_card.py:cc16a627"
FRAME="${FRAME:-/root/portal/home_frame.py}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1611_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:8106/finance/healthz"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 20 -w '%{http_code}' "http://127.0.0.1:8106$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$SVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
flogcat() { if [ -n "${LOGCAT_CMD:-}" ]; then $LOGCAT_CMD "$@"; else journalctl -u "$SVC" -o cat --no-pager "$@" 2>/dev/null; fi; }
loglook() { flogcat "$@" | "$FPY" -B "$KDIR/log_look.py"; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { for x in $FILES $NEW; do rm -f "$FIN/.$x.s1611"; done; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  FIN="$FIN" LAB="$LAB" SYSTEMCTL="$SYSTEMCTL" SVC="$SVC" bash "$KDIR/undo_s1611.sh" 2>&1 | sed 's/^/   /'
  say "   finance $(wait200). Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
place() { # <kit file> <live path> <reference for mode/owner>
  local tmp; tmp="$(dirname "$2")/.$(basename "$2").s1611"
  cat "$1" > "$tmp" && chmod --reference="$3" "$tmp" && chown --reference="$3" "$tmp" && mv -f "$tmp" "$2"; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/5] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for x in $FILES $NEW; do [ "$(m5 "$KDIR/to/$x")" = "$(to_of $x)" ] || { say "!! [1/5] the kit's $x is not at its TO pin - nothing installed"; exit 1; }; done
all=1; for x in $FILES $NEW; do [ "$(m5 "$FIN/$x")" = "$(to_of $x)" ] || all=0; done; [ "$all" = 1 ] && { say "$KIT: ALREADY INSTALLED."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/5] DRY RUN: kit gates green; no lock"
else for _t in $(seq 1 40); do mkdir "$LOCK" 2>/dev/null && { TOOK_LOCK=1; break; }; sleep "${LOCKNAP:-15}"; done
  [ "$TOOK_LOCK" = 1 ] || { say "!! [1/5] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; }
  echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/5] kit gates green; the build lock taken by $KIT"; fi
for x in $FILES; do [ "$(m5 "$FIN/$x" | cut -c1-8)" = "$(from_of $x)" ] || stop "!! [2/5] $FIN/$x is $(m5 "$FIN/$x" | cut -c1-8), not $(from_of $x) - STOP, nothing installed. Tell Claude."; done
for n in $NEEDS; do x=${n%%:*}; [ "$(m5 "$FIN/$x" | cut -c1-8)" = "${n#*:}" ] || stop "!! [2/5] $FIN/$x is not as S1608 / S1605 left it (${n#*:}) - STOP, nothing installed. Tell Claude."; done
for x in lab_staff_push.py; do [ "$(m5 "$KDIR/was/$x")" = "$(m5 "$FIN/$x")" ] || stop "!! [2/5] the kit's $x is not the live file - nothing installed"; done
for x in "$FRAME" "$LAB/lab_reader.py" "$LAB/lab.db" "$FIN/finance.db"; do [ -e "$x" ] || stop "!! [2/5] $x is not there - nothing installed"; done
f0=$(hz); [ "$f0" = 200 ] || stop "!! [2/5] finance answers $f0 before the install - nothing installed"
mkdir -p "$SCR/live" "$SCR/new" "$SCR/was" && \cp -p "$FIN"/lab_*.py "$FIN"/lab_*.json "$FIN/staff_home.py" "$FIN/home_foot.py" "$FIN/bhawna_home.py" "$FIN/reception_home.py" "$FIN/shavez_home.py" "$LAB/lab_reader.py" "$LAB/lab_masters.py" "$LAB/lab_codes.py" "$LAB/lab_masters_now.py" "$SCR/live/" \
  && \cp -p "$KDIR"/to/*.py "$SCR/new/" && \cp -p "$KDIR"/was/*.py "$SCR/was/" || stop "!! [2/5] could not lay out the walk folders"
for f in to/lab_day_report.py to/lab_staff_push.py walk_s1611.py mut_s1611.py log_look.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$FPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/5] $f does not compile - nothing installed"; done
say "[2/5] lab_day_report.py at $(from_of lab_day_report.py), lab_staff_push.py at 561f9df8, the pages it wraps as installed; finance $f0; the kit compiles"
wk() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 900 "$FPY" -W ignore -B "$KDIR/$1" "$2" "$SCR/live" "$FRAME" 2>&1); }
for _try in 1 2 3; do
  W1=$(wk walk_s1611.py "$SCR/new"); R1=$(echo "$W1" | grep "^WALK" | tail -1)
  W0=$(wk walk_s1611.py "$SCR/was"); R0=$(echo "$W0" | grep -c "^RED")
  WM=$(wk mut_s1611.py "$SCR/new"); M1=$(echo "$WM" | grep "^MUTANTS" | tail -1); GOOD=0
  case "$R1" in "WALK "*) a=${R1#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge 77 ] && [ "$R0" -ge 8 ] && [ "$M1" = "MUTANTS 12/12" ] && GOOD=1;; esac
  [ "$GOOD" = 1 ] && break; sleep "${NAP:-5}"; done
[ "$GOOD" = 1 ] || { echo "$W1" | grep -E "^RED|WALK" | head -8 | cut -c1-260; echo "$WM" | grep -E "ALIVE|MUTANTS" | head -6; stop "!! [3/5] the walk: $R1 / control reds $R0 / $M1 - nothing installed"; }
say "[3/5] made-up data: $R1 (walk_s1609's 72 kept); control (the old files) $R0 red; $M1"
mkdir -p "$SCR/run" && \cp -p "$SCR/live"/*.py "$SCR/run/" && \cp -p "$KDIR"/to/*.py "$SCR/run/" || stop "!! [3/5] could not lay out the timing folder"
"$FPY" -B -c "import sqlite3,sys
for a,b in ((sys.argv[1],sys.argv[2]),(sys.argv[3],sys.argv[4])):
    s=sqlite3.connect('file:'+a+'?mode=ro',uri=True); d=sqlite3.connect(b); s.backup(d); d.close(); s.close()" "$LAB/lab.db" "$SCR/lab_copy.db" "$FIN/finance.db" "$SCR/fin_copy.db" || stop "!! [3/5] could not copy lab.db for the timing - nothing installed"
TT=$( (cd /tmp && LAB_DB="$SCR/lab_copy.db" FIN_DB="$SCR/fin_copy.db" LAB_DTH_DB="$SCR/none.db" LAB_HOME="$SCR" TZ=Asia/Kolkata PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 300 "$FPY" -W ignore -B "$SCR/run/lab_day_report.py" time 2>&1) | grep "^TOOK" | tail -1)
[ -n "$TT" ] || TT="TOOK ? (the timing did not finish)"
say "[3/5] yesterday's report worked out on a copy of today's lab.db: ${TT#TOOK } (kept nowhere; the copy removed at the end)"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walk green; NOTHING written"; exit 0; fi
PLACING=1
DRFROM=$(from_of lab_day_report.py); from_of_was() { case "$1" in lab_day_report.py) echo "$DRFROM";; *) from_of "$1";; esac; }
for x in $FILES; do cp -p "$FIN/$x" "$FIN/$x.bak_S1611_$(from_of_was $x)" && chmod 600 "$FIN/$x.bak_S1611_$(from_of_was $x)" || restore "the backup of $x"; done
for x in $FILES; do place "$KDIR/to/$x" "$FIN/$x" "$FIN/$x.bak_S1611_$(from_of_was $x)" || restore "placing $x"; done
for x in $FILES $NEW; do [ "$(m5 "$FIN/$x")" = "$(to_of $x)" ] || restore "the read back of $x"; done
T0=$(date +%s); "$SYSTEMCTL" restart "$SVC" || restore "the restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/5]"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
DD=""
for d in /finance/lab/check/report /finance/lab/me /finance/lab/b/check /finance/lab/check /finance/lab/r /finance/lab/pending; do
  x=$(door $d); DD="$DD$x "; case "$x" in 302|401|403) ;; *) restore "$d answers $x to an unsigned caller (closed wanted)";; esac; done
sleep "${NAP:-6}"
bad=$(flog | grep -iE "is not mounted|are not mounted|NOT mounted|card is not drawn" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
LL=$(loglook --since "@$T0"); ll=$?; LOGSAID="the log clean"
if [ "$ll" = 2 ]; then T1=$(( $(date +%s) + 5 )); sleep "${NAP:-25}"; loglook --since "@$T1" >/dev/null; [ $? = 0 ] || ll=1; fi
[ "$ll" = 1 ] && { echo "$LL" | sed 's/^/      /'; restore "an error in the lab's own pages after the restart (above)"; }
[ "$LL" = "LOG no error" ] || { echo "$LL" | sed 's/^/      /'; LOGSAID="the lab's pages clean in the log"; }
say "[4/5] lab_day_report.py and lab_staff_push.py placed (backups .bak_S1611_<pin>), read back; $SVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); closed to an unsigned caller ($DD); $LOGSAID"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/5]"
PLACING=0
say "[5/5] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). The whole report: https://followup.dr-manoj.in/finance/lab/check/report . Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1611.sh"
