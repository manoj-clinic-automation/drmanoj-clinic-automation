#!/bin/bash
# =============================================================================
#  install_S1595_LAB_REPORT_NOTES.sh . NK Pathology, session 766, 24-Dec-2026 -- his 10:28 (the notes that come with the reports), 10:57 (the order of the
#  investigations), 11:27 'Build' on mock-up v2. Kit 1 of the report check: what Labmate's own list shows, no print needed.
#  NEW /root/finance/lab_report_check.py: /finance/lab/tools/labmate/report (Report fixes: D the notes on our packages' tests, E the order) and its door;
#      table lab_note_fix in lab.db (proposals and Dr Bhawna's OK); Labmate is never written.
#  /root/finance/lab_labmate.py 5a06b4de (S1591) -> TO: one guarded card under the read card (the OK'd notes for support; the way to Report fixes).
#  /root/finance/lab_door.py b419d693 (S1558) -> TO: one MOUNTS line (S1595, after S1470); 39 mounted.
#  Proof: walk_s1595 (44: S1591's 36 kept + N1-N8), control = the old files (red), mut_s1595 16 mutants red.
# =============================================================================
set -u
KIT="S1595_LAB_REPORT_NOTES"
KDIR="$(cd "$(dirname "$0")" && pwd)"
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; FPY="${FPY:-/usr/bin/python3}"; RPY="${RPY:-$LAB/rvenv/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
FROM="5a06b4de"; DFROM="b419d693"; CFROM="63c97403"; NFROM="1ed53304"; TFROM="ab3bbb0a"; FRAME="${FRAME:-/root/portal/home_frame.py}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1595_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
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
on_exit() { rm -f "$FIN"/.lab_labmate.py.s1595 "$FIN"/.lab_door.py.s1595 "$FIN"/.lab_report_check.py.s1595; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  FIN="$FIN" LAB="$LAB" SYSTEMCTL="$SYSTEMCTL" SVC="$SVC" bash "$KDIR/undo_s1595.sh" 2>&1 | sed 's/^/   /'
  say "   finance $(wait200). Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
place() { # <kit file> <live path> <reference for mode/owner>
  local tmp; tmp="$(dirname "$2")/.$(basename "$2").s1595"
  cat "$1" > "$tmp" && chmod --reference="$3" "$tmp" && chown --reference="$3" "$tmp" && mv -f "$tmp" "$2"; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/5] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for x in lab_report_check.py lab_labmate.py lab_door.py; do [ "$(m5 "$KDIR/to/$x")" = "$(to_of $x)" ] || { say "!! [1/5] the kit's $x is not at its TO pin - nothing installed"; exit 1; }; done
[ "$(m5 "$FIN/lab_report_check.py")" = "$(to_of lab_report_check.py)" ] && [ "$(m5 "$FIN/lab_labmate.py")" = "$(to_of lab_labmate.py)" ] && [ "$(m5 "$FIN/lab_door.py")" = "$(to_of lab_door.py)" ] && { say "$KIT: ALREADY INSTALLED."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/5] DRY RUN: kit gates green; no lock"
else for _t in $(seq 1 40); do mkdir "$LOCK" 2>/dev/null && { TOOK_LOCK=1; break; }; sleep "${LOCKNAP:-15}"; done
  [ "$TOOK_LOCK" = 1 ] || { say "!! [1/5] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; }
  echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/5] kit gates green; the build lock taken by $KIT"; fi
[ "$(m5 "$FIN/lab_labmate.py" | cut -c1-8)" = "$FROM" ] || stop "!! [2/5] $FIN/lab_labmate.py is $(m5 "$FIN/lab_labmate.py" | cut -c1-8), not $FROM (S1591) - STOP, nothing installed. Tell Claude."
[ "$(m5 "$FIN/lab_door.py" | cut -c1-8)" = "$DFROM" ] || stop "!! [2/5] $FIN/lab_door.py is $(m5 "$FIN/lab_door.py" | cut -c1-8), not $DFROM (S1558) - STOP, nothing installed. Tell Claude."
[ -e "$FIN/lab_report_check.py" ] && stop "!! [2/5] $FIN/lab_report_check.py is there already and is not this kit's - STOP, nothing installed. Tell Claude."
[ "$(m5 "$LAB/lab_codes.py" | cut -c1-8)" = "$CFROM" ] && [ "$(m5 "$LAB/lab_masters_now.py" | cut -c1-8)" = "$NFROM" ] && [ "$(m5 "$FIN/lab_test_list.py" | cut -c1-8)" = "$TFROM" ] \
  || stop "!! [2/5] lab_codes.py / lab_masters_now.py / lab_test_list.py are not as S1587 and S1591 left them - STOP, nothing installed. Tell Claude."
for x in lab_labmate.py lab_door.py lab_test_list.py; do [ "$(m5 "$KDIR/was/$x")" = "$(m5 "$FIN/$x")" ] && { [ "$x" != lab_test_list.py ] || [ "$(m5 "$KDIR/to/$x")" = "$(m5 "$FIN/$x")" ]; } || stop "!! [2/5] the kit's $x is not the live file - nothing installed"; done
for x in lab_codes.py lab_masters_now.py; do [ "$(m5 "$KDIR/to/$x")" = "$(m5 "$LAB/$x")" ] && [ "$(m5 "$KDIR/was/$x")" = "$(m5 "$LAB/$x")" ] || stop "!! [2/5] the kit's $x is not the live one - nothing installed"; done
for x in "$FRAME" "$RPY" "$LAB/lab_reader.py" "$LAB/lab.db" "$FIN/finance.db"; do [ -e "$x" ] || stop "!! [2/5] $x is not there - nothing installed"; done
f0=$(hz); [ "$f0" = 200 ] || stop "!! [2/5] finance answers $f0 before the install - nothing installed"
mkdir -p "$SCR/live" "$SCR/new" "$SCR/was" && \cp -p "$FIN"/lab_*.py "$FIN/staff_home.py" "$FIN/home_foot.py" "$FIN/bhawna_home.py" "$FIN/reception_home.py" "$FIN/shavez_home.py" "$LAB/lab_reader.py" "$LAB/lab_masters.py" "$SCR/live/" \
  && \cp -p "$KDIR"/to/*.py "$SCR/new/" && \cp -p "$KDIR"/was/*.py "$SCR/was/" || stop "!! [2/5] could not lay out the walk folders"
for f in to/lab_report_check.py to/lab_labmate.py to/lab_door.py walk_s1595.py mut_s1595.py log_look.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$FPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/5] $f does not compile - nothing installed"; done
say "[2/5] lab_labmate.py at $FROM, lab_door.py at $DFROM, no lab_report_check.py yet, S1587's and S1591's files as installed; finance $f0; the kit compiles"
wk() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 900 "$FPY" -W ignore -B "$KDIR/$1" "$2" "$SCR/live" "$FRAME" 2>&1); }
for _try in 1 2 3; do
  W1=$(wk walk_s1595.py "$SCR/new"); R1=$(echo "$W1" | grep "^WALK" | tail -1)
  W0=$(wk walk_s1595.py "$SCR/was"); R0=$(echo "$W0" | grep -c "^RED")
  WM=$(wk mut_s1595.py "$SCR/new"); M1=$(echo "$WM" | grep "^MUTANTS" | tail -1); GOOD=0
  case "$R1" in "WALK "*) a=${R1#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge 44 ] && [ "$R0" -ge 8 ] && [ "$M1" = "MUTANTS 16/16" ] && GOOD=1;; esac
  [ "$GOOD" = 1 ] && break; sleep "${NAP:-5}"; done
[ "$GOOD" = 1 ] || { echo "$W1" | grep -E "^RED|WALK" | head -8 | cut -c1-260; echo "$WM" | grep -E "ALIVE|MUTANTS" | head -6; stop "!! [3/5] the walk: $R1 / control reds $R0 / $M1 - nothing installed"; }
say "[3/5] made-up data: $R1 (S1591's 36 kept); control (the old files) $R0 red; $M1"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walk green; NOTHING written"; exit 0; fi
PLACING=1
cp -p "$FIN/lab_labmate.py" "$FIN/lab_labmate.py.bak_S1595_$FROM" && chmod 600 "$FIN/lab_labmate.py.bak_S1595_$FROM" || restore "the backup of lab_labmate.py"
cp -p "$FIN/lab_door.py" "$FIN/lab_door.py.bak_S1595_$DFROM" && chmod 600 "$FIN/lab_door.py.bak_S1595_$DFROM" || restore "the backup of lab_door.py"
place "$KDIR/to/lab_report_check.py" "$FIN/lab_report_check.py" "$FIN/lab_door.py" || restore "placing lab_report_check.py"
place "$KDIR/to/lab_labmate.py" "$FIN/lab_labmate.py" "$FIN/lab_door.py" || restore "placing lab_labmate.py"
place "$KDIR/to/lab_door.py" "$FIN/lab_door.py" "$FIN/lab_door.py.bak_S1595_$DFROM" || restore "placing lab_door.py"
for x in lab_report_check.py lab_labmate.py lab_door.py; do [ "$(m5 "$FIN/$x")" = "$(to_of $x)" ] || restore "the read back of $x"; done
T0=$(date +%s); "$SYSTEMCTL" restart "$SVC" || restore "the restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/5]"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
DD=""
for d in /finance/lab/tools/labmate/report /finance/lab/tools/labmate /finance/lab/tools/labmate/read /finance/lab/tools /finance/lab/tests /finance/lab/masters; do
  x=$(door $d); DD="$DD$x "; case "$x" in 302|401|403) ;; *) restore "$d answers $x to an unsigned caller (closed wanted)";; esac; done
sleep "${NAP:-6}"
bad=$(flog | grep -iE "is not mounted|are not mounted|NOT mounted|card is not drawn" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
LL=$(loglook --since "@$T0"); ll=$?; LOGSAID="the log clean"
if [ "$ll" = 2 ]; then T1=$(( $(date +%s) + 5 )); sleep "${NAP:-25}"; loglook --since "@$T1" >/dev/null; [ $? = 0 ] || ll=1; fi
[ "$ll" = 1 ] && { echo "$LL" | sed 's/^/      /'; restore "an error in the lab's own pages after the restart (above)"; }
[ "$LL" = "LOG no error" ] || { echo "$LL" | sed 's/^/      /'; LOGSAID="the lab's pages clean in the log"; }
say "[4/5] lab_report_check.py (new), lab_labmate.py (backup .bak_S1595_$FROM) and lab_door.py (backup .bak_S1595_$DFROM) placed, read back; $SVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); closed to an unsigned caller ($DD); $LOGSAID"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/5]"
PLACING=0
say "[5/5] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). The page: https://followup.dr-manoj.in/finance/lab/tools/labmate/report . Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1595.sh"
