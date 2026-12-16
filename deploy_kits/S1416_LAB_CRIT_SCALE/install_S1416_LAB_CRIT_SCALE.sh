#!/bin/bash
# =============================================================================
#  install_S1416_LAB_CRIT_SCALE.sh . NK Pathology, session 721, 16-Dec-2026 -- URGENT: 12 false critical values at 15:00.
#   /root/finance/lab_critical.py c4.. -> TO  the scale of a value from the normal range on its own report; the false ones
#       are withdrawn by themselves; a low platelet count per cu mm with no unit is no longer missed
#   /root/finance/lab_bhawna.py   -> TO  the report page judges by the same rule
#   /root/labdata/lab_reader.py f62a924a -> TO  the small updates bring no unit list: the kept one is used; the blanked
#       units are put back once ([5/6])
# =============================================================================
set -u
KIT="S1416_LAB_CRIT_SCALE"
KDIR="$(cd "$(dirname "$0")" && pwd)"
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; FPY="${FPY:-/usr/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
FILES="lab_critical.py lab_bhawna.py"
RPY="${RPY:-/root/labdata/rvenv/bin/python3}"; R_FROM=f62a924a
from_of() { case "$1" in lab_critical.py) echo 821450ca;; lab_bhawna.py) echo 0a911df4;; esac; }
WALK_MIN="${WALK_MIN:-6}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1416_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="finance/$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:8106/finance/healthz"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 20 -w '%{http_code}' "http://127.0.0.1:8106$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$SVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$FIN"/.lab_*.py.s1416 "$LAB/.lab_reader.py.s1416"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  LAB="$LAB" FIN="$FIN" SYSTEMCTL="$SYSTEMCTL" SVC="$SVC" bash "$KDIR/undo_s1416.sh" 2>&1 | sed 's/^/   /'
  say "   finance $(wait200). Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
walk() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 400 "$FPY" -W ignore -B "$KDIR/$1.py" "$2" "$3" "$KDIR/agent/lab_agent.py" 2>&1); }
look() { rm -rf "$SCR/copy"; mkdir -p "$SCR/copy" && chmod 700 "$SCR/copy"; (cd /tmp && PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 400 "$FPY" -W ignore -B "$KDIR/live_look.py" "$1" "$FIN" "$LAB" "$SCR/copy" 2>&1 | grep -E "^LOOK|Error" | tail -1); rm -rf "${SCR:?}/copy"; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
n_in=0
[ "$(m5 "$KDIR/to/lab_reader.py")" = "$(awk '$2=="labdata/lab_reader.py"{print $1}' "$KDIR/TO_PINS.md5")" ] || { say "!! [1/6] the kit's lab_reader.py is not at its TO pin - nothing installed"; exit 1; }
R_TO="$(m5 "$KDIR/to/lab_reader.py")"
for f in $FILES; do
  [ "$(m5 "$KDIR/to/$f")" = "$(to_of $f)" ] || { say "!! [1/6] the kit's $f is not at its TO pin - nothing installed"; exit 1; }
  [ "$(m5 "$FIN/$f")" = "$(to_of $f)" ] && n_in=$((n_in+1)); done
[ "$n_in" = 2 ] && [ "$(m5 "$LAB/lab_reader.py")" = "$R_TO" ] && { say "$KIT: ALREADY INSTALLED."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
else for _t in $(seq 1 40); do mkdir "$LOCK" 2>/dev/null && { TOOK_LOCK=1; break; }; sleep "${LOCKNAP:-15}"; done
  [ "$TOOK_LOCK" = 1 ] || { say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; }
  echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"; fi
for f in $FILES; do
  [ "$(m5 "$FIN/$f" | cut -c1-8)" = "$(from_of $f)" ] || stop "!! [2/6] $FIN/$f is $(m5 "$FIN/$f" | cut -c1-8), not $(from_of $f) - STOP, nothing installed. Tell Claude."
  [ "$(m5 "$KDIR/was/$f")" = "$(m5 "$FIN/$f")" ] || stop "!! [2/6] the kit's was/$f is not the live file - nothing installed"; done
for p in "lab_activity.py e2b8ad5b" "lab_alerts.py 5eaef7a4" "lab_centre.py 3b25b5d3" "lab_collect.py 506fd765" "lab_discharge.py 7b1c5a63" "lab_door.py 4d37eb9a" "lab_due.py 0cf3e0fb" "lab_fast.py 0102bda6" "lab_html_fix.py 563f8aac" "lab_journey.py ef40f856" "lab_journey_web.py 1d4bb64d" "lab_look.py ad4af587" "lab_masters_page.py f12e0749" "lab_reception.py 843257c6" "lab_staff.py 8ea2e553" "lab_staff_fast.py 0b2fa3b9" "lab_staff_push.py 4747f00a"; do set -- $p
  [ "$(m5 "$FIN/$1" | cut -c1-8)" = "$2" ] || stop "!! [2/6] $FIN/$1 is not at $2 - STOP, nothing installed. Tell Claude."; done
[ "$(m5 "$LAB/lab_reader.py" | cut -c1-8)" = f62a924a ] || stop "!! [2/6] $LAB/lab_reader.py is not at f62a924a (S1317) - STOP, nothing installed. Tell Claude."
f0=$(hz); [ "$f0" = 200 ] || stop "!! [2/6] finance answers $f0 before the install - nothing installed"
mkdir -p "$SCR/live" "$SCR/was_live" && \cp -p "$FIN"/lab_*.py "$SCR/was_live/" && \cp -p "$FIN"/lab_*.py "$LAB/lab_reader.py" "$SCR/live/" && \cp -p "$LAB/lab_reader.py" "$SCR/was_live/" && \cp -p "$KDIR"/to/*.py "$SCR/live/" \
  || stop "!! [2/6] could not lay out the walk folders"
EARLIER="${EARLIER_ONLY:-walk_s1408 walk_s1399 walk_s1398 walk_s1381 walk_s1377 walk_s1376 walk_s1368 walk_s1351 walk_s1350 walk_s1348 walk_s1345 walk_s1342 walk_s1341 walk_s1336 walk_s1334 walk_s1330 walk_s1329 walk_s1311 walk_s1304 walk_s1291 walk_s1293 walk_s1295 walk_s1297 walk_s1301 walk_s1302 walk_s1303 walk_s1312 walk_s1317}"
for f in $(for x in $FILES lab_reader.py; do echo to/$x; done) agent/lab_agent.py live_look.py walk_s1416.py $(for w in $EARLIER; do echo $w.py; done); do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$FPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile - nothing installed"; done
NEED=$(( $(du -k "$LAB/lab.db" 2>/dev/null | awk '{print $1}') * 2 + 200000 )); FREE=$(df -Pk "$SCR" | awk 'NR==2{print $4}')
[ "${FREE:-0}" -gt "$NEED" ] || stop "!! [2/6] not enough room in $SCR for a copy of the lab's database - nothing installed. Tell Claude."
say "[2/6] lab_critical 821450ca, lab_bhawna 0a911df4, lab_reader f62a924a and the other 17 lab files at their pins; finance $f0; the kit compiles"
W1=$(walk walk_s1416 "$KDIR/to" "$SCR/was_live"); R1=$(echo "$W1" | tail -1)
case "$R1" in "WALK "*) a=${R1#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ] || { echo "$W1" | grep -E "RED" | head -8 | cut -c1-260; stop "!! [3/6] the walk: $R1 - nothing installed"; };;
  *) echo "$W1" | tail -4 | cut -c1-220; stop "!! [3/6] the walk did not finish: $R1 - nothing installed";; esac
W0=$(walk walk_s1416 "$KDIR/was" "$SCR/was_live")
echo "$W0" | grep -q "^RED *C1 " && echo "$W0" | grep -q "^RED *R1 " || stop "!! [3/6] the walk is not red on the OLD files ($(echo "$W0" | tail -1 | cut -c1-120)) - it proves nothing; nothing installed"
say "[3/6] the walk on made-up databases: $R1 (the old files: $(echo "$W0" | tail -1) )"
for RW in $EARLIER; do
  RR=$(W1398_WAS="$SCR/live" walk $RW "$SCR/live" "$SCR/live" | tail -1)
  case "$RR" in "WALK "*) a=${RR#WALK }; [ "${a%/*}" = "${a#*/}" ] || stop "!! [3/6] the earlier walk $RW on the new files: $RR - nothing installed";; *) stop "!! [3/6] the earlier walk $RW did not finish: $(echo "$RR" | cut -c1-160) - nothing installed";; esac; done
say "      the $(echo $EARLIER | wc -w) earlier lab walks on the new files: all green"
L1=$(look "$SCR/live")
case "$L1" in "LOOK ok;"*) ;; *) stop "!! [3/6] the new files on a copy of the live data: $(echo "$L1" | cut -c1-300) - nothing installed";; esac
say "      on a copy of the live lab.db:${L1#LOOK ok;}"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walks green; NOTHING written"; exit 0; fi
PLACING=1
for f in $FILES; do cp -p "$FIN/$f" "$FIN/$f.bak_S1416_$(from_of $f)" || restore "the backup of $f"; done
for f in $FILES; do
  tmp="$FIN/.$f.s1416"
  { cat "$KDIR/to/$f" > "$tmp" && chmod --reference="$FIN/lab_door.py" "$tmp" && chown --reference="$FIN/lab_door.py" "$tmp" && mv -f "$tmp" "$FIN/$f"; } || restore "placing $f"
  [ "$(m5 "$FIN/$f")" = "$(to_of $f)" ] || restore "the read back of $f"; done
T0=$(date +%s); "$SYSTEMCTL" restart "$SVC" || restore "the restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
DD=""
for d in /finance/lab/alerts /finance/lab/desk /finance/lab/subah /finance/lab/api/bhawna_home /finance/lab/activity /finance/lab/activity/table /finance/lab/api/staff_home /finance/lab/pending /finance/lab/r /finance/lab/balances /finance/lab/discharge /finance/lab/masters; do
  x=$(door $d); DD="$DD$x "; case "$x" in 302|401|403) ;; *) restore "$d answers $x to an unsigned caller (closed wanted)";; esac; done
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback|is not mounted|are not mounted|NOT mounted" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
say "[4/6] lab_critical.py and lab_bhawna.py placed (backups .bak_S1416_*), read back; $SVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the lab pages closed to an unsigned caller ($DD); the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
cp -p "$LAB/lab_reader.py" "$LAB/lab_reader.py.bak_S1416_$R_FROM" || restore "the backup of lab_reader.py"
tmp="$LAB/.lab_reader.py.s1416"
{ cat "$KDIR/to/lab_reader.py" > "$tmp" && chmod --reference="$LAB/lab_reader.py" "$tmp" && chown --reference="$LAB/lab_reader.py" "$tmp" && mv -f "$tmp" "$LAB/lab_reader.py"; } || restore "placing lab_reader.py"
[ "$(m5 "$LAB/lab_reader.py")" = "$R_TO" ] || restore "the read back of lab_reader.py"
for _t in 1 2 3 4 5 6; do
  UN=$( (cd "$LAB" && PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 300 env -u LAB_SOURCES LAB_HOME="$LAB" "$RPY" -B "$LAB/lab_reader.py" reunit 2>&1) | tail -1 | cut -c1-200)
  case "$UN" in *"database is locked"*) say "      the lab's database is busy with another job - trying again in 20 seconds ($_t of 6)"; sleep "${LOCKNAP:-20}";; *) break;; esac; done
case "$UN" in "UNITS "*) ;; *) restore "the units put back: $UN";; esac
UD=$( [ -f "$LAB/dth/lab.db" ] && (cd "$LAB" && PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 300 env LAB_HOME="$LAB" LAB_SOURCES=dthpc "$RPY" -B "$LAB/lab_reader.py" reunit 2>&1) | tail -1 | cut -c1-200)
CL=$( (cd /tmp && PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata LAB_HOME="$LAB" FIN_DB="${FIN_DB:-$FIN/finance.db}" timeout 120 "$FPY" -W ignore -B -c "import sys; sys.path.insert(0, '$FIN'); import lab_journey as J, lab_critical as CR; c = J.con(); n = len(CR.open_list(c, force=True)); w = c.execute(\"SELECT COUNT(*) FROM lab_critical WHERE close_value=?\", (CR.FALSE_ALARM,)).fetchone()[0]; print('CRITICAL open %d, withdrawn as false %d' % (n, w))" 2>&1) | tail -1 | cut -c1-200)
case "$CL" in "CRITICAL open"*) ;; *) restore "the critical list with the placed files: $CL";; esac
say "[5/6] lab_reader.py placed; lab PC: ${UN#UNITS }; DTH laptop: ${UD#UNITS }; $CL"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1416.sh"
