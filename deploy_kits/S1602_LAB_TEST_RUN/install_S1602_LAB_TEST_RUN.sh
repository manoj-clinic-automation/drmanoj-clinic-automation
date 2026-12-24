#!/bin/bash
# =============================================================================
#  install_S1602_LAB_TEST_RUN.sh . NK Pathology, session 766, 24-Dec-2026 -- his 19:52 'Now proceed with the kit 2'. Kit 2 of the report check (D1640):
#  the TEST patient run.
#  NEW /root/finance/lab_test_run.py: /finance/lab/tools/labmate/report/testrun (his and Dr Bhawna's check of the newest TEST bill of each agreed package:
#      missing, extra, twice, a value in the wrong row, unit, range, the order the lines were made in), /testrun/sheet?p= (the staff's Hindi sheet of
#      values, made once and kept) and /testrun/do (a new sheet); table lab_test_sheet in lab.db; Labmate is never written.
#  /root/finance/lab_report_check.py f6f4a3d0 (S1598) -> TO: a way from Report fixes to the TEST patient run.
#  /root/finance/lab_door.py 70e81616 (S1595) -> TO: one MOUNTS line (S1602, after S1595); 40 mounted.
#  Proof: walk_s1602 (54: S1601's 47 kept + N12-N18), control = the old files (7 red), mut_s1602 36 mutants red.
# =============================================================================
set -u
KIT="S1602_LAB_TEST_RUN"
KDIR="$(cd "$(dirname "$0")" && pwd)"
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; FPY="${FPY:-/usr/bin/python3}"; RPY="${RPY:-$LAB/rvenv/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
RFROM="f6f4a3d0"; DFROM="70e81616"; LFROM="da720406"; CFROM="63c97403"; NFROM="1ed53304"; TFROM="ab3bbb0a"; FRAME="${FRAME:-/root/portal/home_frame.py}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1602_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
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
on_exit() { rm -f "$FIN"/.lab_test_run.py.s1602 "$FIN"/.lab_door.py.s1602 "$FIN"/.lab_report_check.py.s1602; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  FIN="$FIN" LAB="$LAB" SYSTEMCTL="$SYSTEMCTL" SVC="$SVC" bash "$KDIR/undo_s1602.sh" 2>&1 | sed 's/^/   /'
  say "   finance $(wait200). Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
place() { # <kit file> <live path> <reference for mode/owner>
  local tmp; tmp="$(dirname "$2")/.$(basename "$2").s1602"
  cat "$1" > "$tmp" && chmod --reference="$3" "$tmp" && chown --reference="$3" "$tmp" && mv -f "$tmp" "$2"; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/5] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for x in lab_test_run.py lab_report_check.py lab_door.py; do [ "$(m5 "$KDIR/to/$x")" = "$(to_of $x)" ] || { say "!! [1/5] the kit's $x is not at its TO pin - nothing installed"; exit 1; }; done
[ "$(m5 "$FIN/lab_test_run.py")" = "$(to_of lab_test_run.py)" ] && [ "$(m5 "$FIN/lab_report_check.py")" = "$(to_of lab_report_check.py)" ] && [ "$(m5 "$FIN/lab_door.py")" = "$(to_of lab_door.py)" ] && { say "$KIT: ALREADY INSTALLED."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/5] DRY RUN: kit gates green; no lock"
else for _t in $(seq 1 40); do mkdir "$LOCK" 2>/dev/null && { TOOK_LOCK=1; break; }; sleep "${LOCKNAP:-15}"; done
  [ "$TOOK_LOCK" = 1 ] || { say "!! [1/5] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; }
  echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/5] kit gates green; the build lock taken by $KIT"; fi
[ "$(m5 "$FIN/lab_report_check.py" | cut -c1-8)" = "$RFROM" ] || stop "!! [2/5] $FIN/lab_report_check.py is $(m5 "$FIN/lab_report_check.py" | cut -c1-8), not $RFROM (S1598) - STOP, nothing installed. Tell Claude."
[ "$(m5 "$FIN/lab_door.py" | cut -c1-8)" = "$DFROM" ] || stop "!! [2/5] $FIN/lab_door.py is $(m5 "$FIN/lab_door.py" | cut -c1-8), not $DFROM (S1595) - STOP, nothing installed. Tell Claude."
[ -e "$FIN/lab_test_run.py" ] && stop "!! [2/5] $FIN/lab_test_run.py is there already and is not this kit's - STOP, nothing installed. Tell Claude."
[ "$(m5 "$FIN/lab_labmate.py" | cut -c1-8)" = "$LFROM" ] && [ "$(m5 "$LAB/lab_codes.py" | cut -c1-8)" = "$CFROM" ] && [ "$(m5 "$LAB/lab_masters_now.py" | cut -c1-8)" = "$NFROM" ] && [ "$(m5 "$FIN/lab_test_list.py" | cut -c1-8)" = "$TFROM" ] \
  || stop "!! [2/5] lab_labmate.py / lab_codes.py / lab_masters_now.py / lab_test_list.py are not as S1601, S1587 and S1591 left them - STOP, nothing installed. Tell Claude."
for x in lab_report_check.py lab_door.py; do [ "$(m5 "$KDIR/was/$x")" = "$(m5 "$FIN/$x")" ] || stop "!! [2/5] the kit's $x is not the live file - nothing installed"; done
for x in "$FRAME" "$RPY" "$LAB/lab_reader.py" "$LAB/lab.db" "$FIN/finance.db"; do [ -e "$x" ] || stop "!! [2/5] $x is not there - nothing installed"; done
f0=$(hz); [ "$f0" = 200 ] || stop "!! [2/5] finance answers $f0 before the install - nothing installed"
mkdir -p "$SCR/live" "$SCR/new" "$SCR/was" && \cp -p "$FIN"/lab_*.py "$FIN/staff_home.py" "$FIN/home_foot.py" "$FIN/bhawna_home.py" "$FIN/reception_home.py" "$FIN/shavez_home.py" "$LAB/lab_reader.py" "$LAB/lab_masters.py" "$LAB/lab_codes.py" "$LAB/lab_masters_now.py" "$SCR/live/" \
  && \cp -p "$KDIR"/to/*.py "$SCR/new/" && \cp -p "$KDIR"/was/*.py "$SCR/was/" || stop "!! [2/5] could not lay out the walk folders"
for f in to/lab_test_run.py to/lab_report_check.py to/lab_door.py walk_s1602.py mut_s1602.py log_look.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$FPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/5] $f does not compile - nothing installed"; done
say "[2/5] lab_report_check.py at $RFROM, lab_door.py at $DFROM, no lab_test_run.py yet, S1601's, S1587's and S1591's files as installed; finance $f0; the kit compiles"
wk() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 900 "$FPY" -W ignore -B "$KDIR/$1" "$2" "$SCR/live" "$FRAME" 2>&1); }
for _try in 1 2 3; do
  W1=$(wk walk_s1602.py "$SCR/new"); R1=$(echo "$W1" | grep "^WALK" | tail -1)
  W0=$(wk walk_s1602.py "$SCR/was"); R0=$(echo "$W0" | grep -c "^RED")
  WM=$(wk mut_s1602.py "$SCR/new"); M1=$(echo "$WM" | grep "^MUTANTS" | tail -1); GOOD=0
  case "$R1" in "WALK "*) a=${R1#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge 54 ] && [ "$R0" -ge 7 ] && [ "$M1" = "MUTANTS 36/36" ] && GOOD=1;; esac
  [ "$GOOD" = 1 ] && break; sleep "${NAP:-5}"; done
[ "$GOOD" = 1 ] || { echo "$W1" | grep -E "^RED|WALK" | head -8 | cut -c1-260; echo "$WM" | grep -E "ALIVE|MUTANTS" | head -6; stop "!! [3/5] the walk: $R1 / control reds $R0 / $M1 - nothing installed"; }
say "[3/5] made-up data: $R1 (S1601's 47 kept); control (the old files) $R0 red; $M1"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walk green; NOTHING written"; exit 0; fi
PLACING=1
cp -p "$FIN/lab_report_check.py" "$FIN/lab_report_check.py.bak_S1602_$RFROM" && chmod 600 "$FIN/lab_report_check.py.bak_S1602_$RFROM" || restore "the backup of lab_report_check.py"
cp -p "$FIN/lab_door.py" "$FIN/lab_door.py.bak_S1602_$DFROM" && chmod 600 "$FIN/lab_door.py.bak_S1602_$DFROM" || restore "the backup of lab_door.py"
place "$KDIR/to/lab_test_run.py" "$FIN/lab_test_run.py" "$FIN/lab_door.py" || restore "placing lab_test_run.py"
place "$KDIR/to/lab_report_check.py" "$FIN/lab_report_check.py" "$FIN/lab_door.py" || restore "placing lab_report_check.py"
place "$KDIR/to/lab_door.py" "$FIN/lab_door.py" "$FIN/lab_door.py.bak_S1602_$DFROM" || restore "placing lab_door.py"
for x in lab_test_run.py lab_report_check.py lab_door.py; do [ "$(m5 "$FIN/$x")" = "$(to_of $x)" ] || restore "the read back of $x"; done
T0=$(date +%s); "$SYSTEMCTL" restart "$SVC" || restore "the restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/5]"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
DD=""
for d in /finance/lab/tools/labmate/report/testrun /finance/lab/tools/labmate/report/testrun/sheet?p=G00S02T13 /finance/lab/tools/labmate/report /finance/lab/tools/labmate /finance/lab/tools/labmate/read /finance/lab/tools /finance/lab/tests /finance/lab/masters; do
  x=$(door $d); DD="$DD$x "; case "$x" in 302|401|403) ;; *) restore "$d answers $x to an unsigned caller (closed wanted)";; esac; done
sleep "${NAP:-6}"
bad=$(flog | grep -iE "is not mounted|are not mounted|NOT mounted|card is not drawn" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
LL=$(loglook --since "@$T0"); ll=$?; LOGSAID="the log clean"
if [ "$ll" = 2 ]; then T1=$(( $(date +%s) + 5 )); sleep "${NAP:-25}"; loglook --since "@$T1" >/dev/null; [ $? = 0 ] || ll=1; fi
[ "$ll" = 1 ] && { echo "$LL" | sed 's/^/      /'; restore "an error in the lab's own pages after the restart (above)"; }
[ "$LL" = "LOG no error" ] || { echo "$LL" | sed 's/^/      /'; LOGSAID="the lab's pages clean in the log"; }
say "[4/5] lab_test_run.py (new), lab_report_check.py (backup .bak_S1602_$RFROM) and lab_door.py (backup .bak_S1602_$DFROM) placed, read back; $SVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); closed to an unsigned caller ($DD); $LOGSAID"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/5]"
PLACING=0
say "[5/5] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). The page: https://followup.dr-manoj.in/finance/lab/tools/labmate/report/testrun . Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1602.sh"
