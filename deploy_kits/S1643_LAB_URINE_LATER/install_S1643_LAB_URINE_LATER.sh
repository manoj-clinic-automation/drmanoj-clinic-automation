#!/bin/bash
# =============================================================================
#  install_S1643_LAB_URINE_LATER.sh . NK Pathology, session 783, 26-Dec-2026 -- D1686, S771_DTH_URINE_LATER_PLAN (his 06:51-07:12 26-Dec).
#  DTH indoor urine (IPD paid, Ayushman, TPA) done on a later Lab No.: pending, the DTH tap, reception's question, the link of the urine line,
#  charged twice shown, the 3-day reminder, 'not done' after 7 days.
#  NEW /root/finance/lab_urine_later.py . /root/finance/lab_door.py 7b09ea92 -> TO (one MOUNTS line) . crontab +1 line # S1643_LAB_URINE_LATER
#  (every 5 minutes, with the pulse mark). lab_collect.py, lab_journey_web.py, lab_journey.py and Labmate are not changed.
#  Proof at [3/5]: walk_s1643 30/30, control (the old lab_door) red, mut_s1643 8/8; walk_s1619 (91, carried with its files) the same on the
#  new files as on the old; the scan once on a COPY of today's lab.db.
# =============================================================================
set -u
KIT="S1643_LAB_URINE_LATER"
KDIR="$(cd "$(dirname "$0")" && pwd)"
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; FPY="${FPY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
FILES="lab_door.py"; NEW="lab_urine_later.py"
from_of() { case "$1" in lab_door.py) echo 7b09ea92;; esac; }
NEEDS="lab_collect.py:6db1d5b8 lab_journey_web.py:3d36bd33 lab_journey.py:3afc44ab lab_alerts.py:6060467d lab_staff.py:e750b91a lab_day_report.py:1e441825 lab_critical.py:59c0cbac lab_msg.py:dd939863"
MARK="# S1643_LAB_URINE_LATER"
[ -x "$VPY" ] && (cd /tmp && "$VPY" -c "import flask") >/dev/null 2>&1 || VPY="$FPY"           # the tick's python: the portal's (Web Push), else finance's
CRONLINE="*/5 * * * * sleep 50; [ -e $LAB/_off/URINE_OFF ] || (cd /tmp && TZ=Asia/Kolkata flock -n /tmp/s1643_urine.lock $VPY -B $FIN/lab_urine_later.py tick >> $LAB/urine_later.log 2>&1) ; $FIN/pulse_mark.sh lab_urine_later.py \$? $MARK"
FRAME="${FRAME:-/root/portal/home_frame.py}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1643_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:8106/finance/healthz"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 20 -w '%{http_code}' "http://127.0.0.1:8106$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$SVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
flogcat() { if [ -n "${LOGCAT_CMD:-}" ]; then $LOGCAT_CMD "$@"; else journalctl -u "$SVC" -o cat --no-pager "$@" 2>/dev/null; fi; }
cr_read() { if [ -n "${CRONTAB_FILE:-}" ]; then cat "$CRONTAB_FILE" 2>/dev/null; else crontab -l 2>/dev/null; fi; }
cr_write() { if [ -n "${CRONTAB_FILE:-}" ]; then cat > "$CRONTAB_FILE"; else crontab -; fi; }
loglook() { flogcat "$@" | "$FPY" -B "$KDIR/log_look.py"; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { for x in $FILES $NEW; do rm -f "$FIN/.$x.s1643"; done; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  FIN="$FIN" LAB="$LAB" SYSTEMCTL="$SYSTEMCTL" SVC="$SVC" CRONTAB_FILE="${CRONTAB_FILE:-}" bash "$KDIR/undo_s1643.sh" 2>&1 | sed 's/^/   /'
  say "   finance $(wait200). Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
place() { # <kit file> <live path> <reference for mode/owner>
  local tmp; tmp="$(dirname "$2")/.$(basename "$2").s1643"
  cat "$1" > "$tmp" && chmod --reference="$3" "$tmp" && chown --reference="$3" "$tmp" && mv -f "$tmp" "$2"; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/5] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for x in $FILES $NEW; do [ "$(m5 "$KDIR/to/$x")" = "$(to_of $x)" ] || { say "!! [1/5] the kit's $x is not at its TO pin - nothing installed"; exit 1; }; done
all=1; for x in $FILES $NEW; do [ "$(m5 "$FIN/$x")" = "$(to_of $x)" ] || all=0; done; cr_read | grep -qF "$MARK" || all=0
[ "$all" = 1 ] && { say "$KIT: ALREADY INSTALLED."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/5] DRY RUN: kit gates green; no lock"
else for _t in $(seq 1 40); do mkdir "$LOCK" 2>/dev/null && { TOOK_LOCK=1; break; }; sleep "${LOCKNAP:-15}"; done
  [ "$TOOK_LOCK" = 1 ] || { say "!! [1/5] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; }
  echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/5] kit gates green; the build lock taken by $KIT"; fi
for x in $FILES; do [ "$(m5 "$FIN/$x" | cut -c1-8)" = "$(from_of $x)" ] || stop "!! [2/5] $FIN/$x is $(m5 "$FIN/$x" | cut -c1-8), not $(from_of $x) - STOP, nothing installed. Tell Claude."; done
for n in $NEEDS; do x=${n%%:*}; [ "$(m5 "$FIN/$x" | cut -c1-8)" = "${n#*:}" ] || stop "!! [2/5] $FIN/$x is not as the 26-Dec bundle has it (${n#*:}) - STOP, nothing installed. Tell Claude."; done
for x in $FILES; do [ "$(m5 "$KDIR/was/$x")" = "$(m5 "$FIN/$x")" ] || stop "!! [2/5] the kit's $x is not the live file - nothing installed"; done
for x in $NEW; do [ ! -e "$FIN/$x" ] || [ "$(m5 "$FIN/$x")" = "$(to_of $x)" ] || stop "!! [2/5] $FIN/$x is there already and is not this kit's - nothing installed. Tell Claude."; done
for x in "$FRAME" "$LAB/lab_reader.py" "$LAB/lab.db" "$FIN/finance.db" "$FIN/pulse_mark.sh" "$VPY"; do [ -e "$x" ] || stop "!! [2/5] $x is not there - nothing installed"; done
f0=$(hz); [ "$f0" = 200 ] || stop "!! [2/5] finance answers $f0 before the install - nothing installed"
mkdir -p "$SCR/live" && \cp -p "$FIN"/lab_*.py "$FIN"/lab_*.json "$FIN/staff_home.py" "$FIN/home_foot.py" "$FIN/bhawna_home.py" "$FIN/reception_home.py" \
  "$FIN/shavez_home.py" "$LAB/lab_reader.py" "$LAB/lab_masters.py" "$LAB/lab_codes.py" "$LAB/lab_masters_now.py" "$SCR/live/" \
  && rm -f "$SCR/live/lab_urine_later.py" || stop "!! [2/5] could not lay out the walk folders"
for f in to/lab_door.py to/lab_urine_later.py walk_s1643.py mut_s1643.py live_s1643.py walk_s1619.py log_look.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$FPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/5] $f does not compile - nothing installed"; done
say "[2/5] lab_door.py at its pin, the files beside it as the 26-Dec bundle has them; finance $f0; the kit compiles"
wk() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata HOME_FRAME="$FRAME" timeout 900 "$FPY" -W ignore -B "$KDIR/$1" "$2" "$SCR/live" "$FRAME" 2>&1); }
for _try in 1 2 3; do
  W1=$(wk walk_s1643.py "$KDIR/to"); R1=$(echo "$W1" | grep "^WALK" | tail -1)
  W0=$(wk walk_s1643.py "$KDIR/was"); R0=$(echo "$W0" | grep -c "^RED")
  WM=$(wk mut_s1643.py "$KDIR/to"); M1=$(echo "$WM" | grep "^MUTANTS" | tail -1)
  C1=$(wk walk_s1619.py "$KDIR/to" | grep "^WALK" | tail -1); C0=$(wk walk_s1619.py "$KDIR/was" | grep "^WALK" | tail -1); GOOD=0
  case "$R1" in "WALK "*) a=${R1#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge 30 ] && [ "$R0" -ge 25 ] && [ "$M1" = "MUTANTS 8/8" ] \
    && [ "$C1" = "$C0" ] && [ "${C1#WALK }" = "91/91" ] && GOOD=1;; esac
  [ "$GOOD" = 1 ] && break; sleep "${NAP:-5}"; done
[ "$GOOD" = 1 ] || { echo "$W1" | grep -E "^RED|WALK" | head -8 | cut -c1-260; echo "$WM" | grep -E "ALIVE|BROKEN|MUTANTS" | head -9
  stop "!! [3/5] the walk: $R1 / control reds $R0 / $M1 / walk_s1619 new $C1, old $C0 - nothing installed"; }
say "[3/5] made-up data: $R1; control (the old lab_door) $R0 red; $M1; walk_s1619 $C1 on the new files as on the old"
"$FPY" -B -c "import sqlite3,sys
for a,b in ((sys.argv[1],sys.argv[2]),(sys.argv[3],sys.argv[4])):
    s=sqlite3.connect('file:'+a+'?mode=ro',uri=True); d=sqlite3.connect(b); s.backup(d); d.close(); s.close()" "$LAB/lab.db" "$SCR/lab_copy.db" "$FIN/finance.db" "$SCR/fin_copy.db" \
  || stop "!! [3/5] could not copy lab.db for the look - nothing installed"
mkdir -p "$SCR/run" && \cp -p "$SCR/live"/*.py "$SCR/run/" && \cp -p "$KDIR"/to/*.py "$SCR/run/" || stop "!! [3/5] could not lay out the look folder"
LV=$( (cd /tmp && LAB_DB="$SCR/lab_copy.db" FIN_DB="$SCR/fin_copy.db" LAB_DTH_DB="$SCR/none.db" LAB_HOME="$SCR" TZ=Asia/Kolkata PYTHONPYCACHEPREFIX="$SCR/pyc" \
  timeout 300 "$VPY" -W ignore -B "$KDIR/live_s1643.py" "$SCR/run" 2>&1) ); lv=$?
[ "$lv" = 0 ] || { echo "$LV" | tail -6 | cut -c1-260; stop "!! [3/5] the scan on a copy of today's lab.db did not run - nothing installed"; }
echo "$LV" | grep "^LIVE" | sed 's/^LIVE /      /'
say "[3/5] the scan run once on a COPY of today's lab.db (above; the copy removed at the end)"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walk green; NOTHING written"; exit 0; fi
PLACING=1
for x in $FILES; do cp -p "$FIN/$x" "$FIN/$x.bak_S1643_$(from_of $x)" && chmod 600 "$FIN/$x.bak_S1643_$(from_of $x)" || restore "the backup of $x"; done
for x in $NEW; do place "$KDIR/to/$x" "$FIN/$x" "$FIN/lab_door.py" || restore "placing $x"; done
for x in $FILES; do place "$KDIR/to/$x" "$FIN/$x" "$FIN/$x.bak_S1643_$(from_of $x)" || restore "placing $x"; done
for x in $FILES $NEW; do [ "$(m5 "$FIN/$x")" = "$(to_of $x)" ] || restore "the read back of $x"; done
T0=$(date +%s); "$SYSTEMCTL" restart "$SVC" || restore "the restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/5]"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
DD=""
for d in /finance/lab/urine /finance/lab/dth /finance/lab/r /finance/lab/desk /finance/lab/check; do
  x=$(door $d); DD="$DD$x "; case "$x" in 302|401|403) ;; *) restore "$d answers $x to an unsigned caller (closed wanted)";; esac; done
sleep "${NAP:-6}"
bad=$(flog | grep -iE "is not mounted|are not mounted|NOT mounted|card is not drawn" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
LL=$(loglook --since "@$T0"); ll=$?; LOGSAID="the log clean"
if [ "$ll" = 2 ]; then T1=$(( $(date +%s) + 5 )); sleep "${NAP:-25}"; loglook --since "@$T1" >/dev/null; [ $? = 0 ] || ll=1; fi
[ "$ll" = 1 ] && { echo "$LL" | sed 's/^/      /'; restore "an error in the lab's own pages after the restart (above)"; }
[ "$LL" = "LOG no error" ] || { echo "$LL" | sed 's/^/      /'; LOGSAID="the lab's pages clean in the log"; }
cr_read > "$SCR/cron.old"; \cp -p "$SCR/cron.old" "$LAB/crontab.bak_S1643_$STAMP" && chmod 600 "$LAB/crontab.bak_S1643_$STAMP" || restore "the crontab's backup"
if ! grep -qF "$MARK" "$SCR/cron.old"; then { cat "$SCR/cron.old"; echo "$CRONLINE"; } | cr_write || restore "writing the crontab"; fi
[ "$(cr_read | grep -cF "$MARK")" = 1 ] || restore "the crontab's read back"
TK=$( (cd /tmp && TZ=Asia/Kolkata "$VPY" -B "$FIN/lab_urine_later.py" tick 2>&1) | tail -3); case "$TK" in "TICK "*) ;; *) restore "the first tick: $(echo "$TK" | tail -1 | cut -c1-160)";; esac
echo "$TK" >> "$LAB/urine_later.log"
say "[4/5] lab_urine_later.py placed, lab_door.py placed (backup .bak_S1643_7b09ea92), read back; $SVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); closed to an unsigned caller ($DD); $LOGSAID; the crontab line in (every 5 minutes, backup $LAB/crontab.bak_S1643_$STAMP); the first tick: ${TK#TICK }"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/5]"
PLACING=0
say "[5/5] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Dr Bhawna and you: https://followup.dr-manoj.in/finance/lab/urine . Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1643.sh"
