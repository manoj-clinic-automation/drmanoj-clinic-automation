#!/bin/bash
# =============================================================================
#  install_S1605_LAB_DAY_REPORT.sh . NK Pathology, session 770, 25-Dec-2026 -- his 06:27 'build' (install B of two).
#  NEW /root/finance/lab_day_report.py: yesterday's working, made once after 06:00 by the journey's tick and kept (lab.db lab_day_report);
#      its card at the top of his check, the whole report /finance/lab/check/report?d= (his login); reception's box of yesterday's
#      missed entries on /finance/lab/r; from 20:00 today's missed entries on reception's own message list.
#  /root/finance/lab_journey.py dfcddb15 (S1604) -> TO: the tick calls the report; an alert on a missed entry closes once entered.
#  /root/finance/lab_critical.py 5a000c19 -> TO: a critical value far outside its normal range carries 'check the entry in Labmate'.
#  /root/finance/lab_bhawna_pages.py 0fc17323 -> TO: her critical card says it.  /root/finance/lab_door.py 528dfa95 -> TO: MOUNTS S1605.
#  Proof: walk_s1605 (66: walk_s1604's 60 kept + N25-N30), control = the old files (6 red), mut_s1605 18 mutants red;
#  the report timed on a copy of today's lab.db before anything is placed.
# =============================================================================
set -u
KIT="S1605_LAB_DAY_REPORT"
KDIR="$(cd "$(dirname "$0")" && pwd)"
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; FPY="${FPY:-/usr/bin/python3}"; RPY="${RPY:-$LAB/rvenv/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
FILES="lab_journey.py lab_critical.py lab_bhawna_pages.py lab_door.py"; NEW="lab_day_report.py"
from_of() { case "$1" in lab_journey.py) echo dfcddb15;; lab_critical.py) echo 5a000c19;; lab_bhawna_pages.py) echo 0fc17323;; lab_door.py) echo 528dfa95;; esac; }
NEEDS="lab_collect.py:1a309ff6 lab_journey_web.py:82b7fe96 lab_card.py:cc16a627 lab_test_run.py:e262978c"
FRAME="${FRAME:-/root/portal/home_frame.py}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1605_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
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
on_exit() { for x in $FILES $NEW; do rm -f "$FIN/.$x.s1605"; done; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  FIN="$FIN" LAB="$LAB" SYSTEMCTL="$SYSTEMCTL" SVC="$SVC" bash "$KDIR/undo_s1605.sh" 2>&1 | sed 's/^/   /'
  say "   finance $(wait200). Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
place() { # <kit file> <live path> <reference for mode/owner>
  local tmp; tmp="$(dirname "$2")/.$(basename "$2").s1605"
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
for n in $NEEDS; do x=${n%%:*}; [ "$(m5 "$FIN/$x" | cut -c1-8)" = "${n#*:}" ] || stop "!! [2/5] $FIN/$x is not as S1604 / S1602 left it (${n#*:}) - STOP, nothing installed. Tell Claude."; done
[ -e "$FIN/lab_day_report.py" ] && stop "!! [2/5] $FIN/lab_day_report.py is there already and is not this kit's - STOP, nothing installed. Tell Claude."
for x in $FILES; do [ "$(m5 "$KDIR/was/$x")" = "$(m5 "$FIN/$x")" ] || stop "!! [2/5] the kit's $x is not the live file - nothing installed"; done
for x in "$FRAME" "$LAB/lab_reader.py" "$LAB/lab.db" "$FIN/finance.db"; do [ -e "$x" ] || stop "!! [2/5] $x is not there - nothing installed"; done
f0=$(hz); [ "$f0" = 200 ] || stop "!! [2/5] finance answers $f0 before the install - nothing installed"
mkdir -p "$SCR/live" "$SCR/new" "$SCR/was" && \cp -p "$FIN"/lab_*.py "$FIN"/lab_*.json "$FIN/staff_home.py" "$FIN/home_foot.py" "$FIN/bhawna_home.py" "$FIN/reception_home.py" "$FIN/shavez_home.py" "$LAB/lab_reader.py" "$LAB/lab_masters.py" "$LAB/lab_codes.py" "$LAB/lab_masters_now.py" "$SCR/live/" \
  && \cp -p "$KDIR"/to/*.py "$SCR/new/" && \cp -p "$KDIR"/was/*.py "$SCR/was/" || stop "!! [2/5] could not lay out the walk folders"
for f in to/lab_journey.py to/lab_critical.py to/lab_bhawna_pages.py to/lab_door.py to/lab_day_report.py walk_s1605.py mut_s1605.py log_look.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$FPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/5] $f does not compile - nothing installed"; done
say "[2/5] the four files at their pins, S1604's and S1602's files as installed, no lab_day_report.py yet; finance $f0; the kit compiles"
wk() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 900 "$FPY" -W ignore -B "$KDIR/$1" "$2" "$SCR/live" "$FRAME" 2>&1); }
for _try in 1 2 3; do
  W1=$(wk walk_s1605.py "$SCR/new"); R1=$(echo "$W1" | grep "^WALK" | tail -1)
  W0=$(wk walk_s1605.py "$SCR/was"); R0=$(echo "$W0" | grep -c "^RED")
  WM=$(wk mut_s1605.py "$SCR/new"); M1=$(echo "$WM" | grep "^MUTANTS" | tail -1); GOOD=0
  case "$R1" in "WALK "*) a=${R1#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge 66 ] && [ "$R0" -ge 6 ] && [ "$M1" = "MUTANTS 18/18" ] && GOOD=1;; esac
  [ "$GOOD" = 1 ] && break; sleep "${NAP:-5}"; done
[ "$GOOD" = 1 ] || { echo "$W1" | grep -E "^RED|WALK" | head -8 | cut -c1-260; echo "$WM" | grep -E "ALIVE|MUTANTS" | head -6; stop "!! [3/5] the walk: $R1 / control reds $R0 / $M1 - nothing installed"; }
say "[3/5] made-up data: $R1 (walk_s1604's 60 kept); control (the old files) $R0 red; $M1"
mkdir -p "$SCR/run" && \cp -p "$SCR/live"/*.py "$SCR/run/" && \cp -p "$KDIR"/to/*.py "$SCR/run/" || stop "!! [3/5] could not lay out the timing folder"
"$FPY" -B -c "import sqlite3,sys
for a,b in ((sys.argv[1],sys.argv[2]),(sys.argv[3],sys.argv[4])):
    s=sqlite3.connect('file:'+a+'?mode=ro',uri=True); d=sqlite3.connect(b); s.backup(d); d.close(); s.close()" "$LAB/lab.db" "$SCR/lab_copy.db" "$FIN/finance.db" "$SCR/fin_copy.db" || stop "!! [3/5] could not copy lab.db for the timing - nothing installed"
TT=$( (cd /tmp && LAB_DB="$SCR/lab_copy.db" FIN_DB="$SCR/fin_copy.db" LAB_DTH_DB="$SCR/none.db" LAB_HOME="$SCR" TZ=Asia/Kolkata PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 300 "$FPY" -W ignore -B "$SCR/run/lab_day_report.py" time 2>&1) | grep "^TOOK" | tail -1)
[ -n "$TT" ] || TT="TOOK ? (the timing did not finish)"
say "[3/5] yesterday's report worked out on a copy of today's lab.db: ${TT#TOOK } (kept nowhere; the copy removed at the end)"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walk green; NOTHING written"; exit 0; fi
PLACING=1
for x in $FILES; do cp -p "$FIN/$x" "$FIN/$x.bak_S1605_$(from_of $x)" && chmod 600 "$FIN/$x.bak_S1605_$(from_of $x)" || restore "the backup of $x"; done
for x in $FILES; do place "$KDIR/to/$x" "$FIN/$x" "$FIN/$x.bak_S1605_$(from_of $x)" || restore "placing $x"; done
place "$KDIR/to/$NEW" "$FIN/$NEW" "$FIN/lab_door.py.bak_S1605_528dfa95" || restore "placing $NEW"
for x in $FILES $NEW; do [ "$(m5 "$FIN/$x")" = "$(to_of $x)" ] || restore "the read back of $x"; done
T0=$(date +%s); "$SYSTEMCTL" restart "$SVC" || restore "the restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/5]"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
DD=""
for d in /finance/lab/check /finance/lab/check/report /finance/lab/r /finance/lab/alerts /finance/lab/b/you /finance/lab/pending /finance/lab/statement; do
  x=$(door $d); DD="$DD$x "; case "$x" in 302|401|403) ;; *) restore "$d answers $x to an unsigned caller (closed wanted)";; esac; done
sleep "${NAP:-6}"
bad=$(flog | grep -iE "is not mounted|are not mounted|NOT mounted|card is not drawn" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
LL=$(loglook --since "@$T0"); ll=$?; LOGSAID="the log clean"
if [ "$ll" = 2 ]; then T1=$(( $(date +%s) + 5 )); sleep "${NAP:-25}"; loglook --since "@$T1" >/dev/null; [ $? = 0 ] || ll=1; fi
[ "$ll" = 1 ] && { echo "$LL" | sed 's/^/      /'; restore "an error in the lab's own pages after the restart (above)"; }
[ "$LL" = "LOG no error" ] || { echo "$LL" | sed 's/^/      /'; LOGSAID="the lab's pages clean in the log"; }
say "[4/5] lab_day_report.py (new) and the four files placed (backups .bak_S1605_<pin>), read back; $SVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); closed to an unsigned caller ($DD); $LOGSAID"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/5]"
PLACING=0
say "[5/5] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). The whole report: https://followup.dr-manoj.in/finance/lab/check/report . Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1605.sh"
