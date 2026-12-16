#!/bin/bash
# =============================================================================
#  install_S1398_LAB_CONSOLIDATION.sh . NK Pathology, session 719, 16-Dec-2026 -- consolidation only (D1465, F-2221):
#  the same pages, marks, alerts and addresses; nothing new on any screen.
#   /root/finance/lab_activity.py 8dec318a -> TO   (one clean file: one red rule, one card, one table, one reader)
#   /root/finance/lab_door.py     35489ace -> TO   (the thirteen mount blocks as one ordered list)
#   /root/labdata/lab.db          + one index, lm_activity_bill (our own copy; no row changed)
#  [3/6] walk_s1398 (the old files red on the index) + every earlier lab walk + the old and the new file on the LIVE
#  lab.db, read-only: the same fingerprint. Order: both files, then one restart.
# =============================================================================
set -u
KIT="S1398_LAB_CONSOLIDATION"
KDIR="$(cd "$(dirname "$0")" && pwd)"
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; FPY="${FPY:-/usr/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
FILES="lab_activity.py lab_door.py"
from_of() { case "$1" in lab_activity.py) echo 8dec318a;; lab_door.py) echo 35489ace;; esac; }
WALK_MIN="${WALK_MIN:-45}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1398_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="finance/$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:8106/finance/healthz"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 20 -w '%{http_code}' "http://127.0.0.1:8106$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$SVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$FIN/.lab_activity.py.s1398" "$FIN/.lab_door.py.s1398"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  FIN="$FIN" SYSTEMCTL="$SYSTEMCTL" SVC="$SVC" bash "$KDIR/undo_s1398.sh" 2>&1 | sed 's/^/   /'
  say "   finance $(wait200). Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
walk() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 400 "$FPY" -W ignore -B "$KDIR/$1.py" "$2" "$3" "$KDIR/agent/lab_agent.py" 2>&1); }
live() { (cd /tmp && PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata LAB_HOME="$LAB" FIN_DB="${FIN_DB:-$FIN/finance.db}" timeout 240 "$FPY" -W ignore -B "$KDIR/live_same.py" "$1" "$SCR/was_live" 2>&1 | tail -1); }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
n_in=0
for f in $FILES; do
  [ "$(m5 "$KDIR/to/$f")" = "$(to_of $f)" ] || { say "!! [1/6] the kit's $f is not at its TO pin - nothing installed"; exit 1; }
  [ "$(m5 "$FIN/$f")" = "$(to_of $f)" ] && n_in=$((n_in+1)); done
[ "$n_in" = 2 ] && { say "$KIT: ALREADY INSTALLED."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
else for _t in $(seq 1 40); do mkdir "$LOCK" 2>/dev/null && { TOOK_LOCK=1; break; }; sleep "${LOCKNAP:-15}"; done
  [ "$TOOK_LOCK" = 1 ] || { say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; }
  echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"; fi
for f in $FILES; do
  [ "$(m5 "$FIN/$f" | cut -c1-8)" = "$(from_of $f)" ] || stop "!! [2/6] $FIN/$f is $(m5 "$FIN/$f" | cut -c1-8), not $(from_of $f) - STOP, nothing installed. Tell Claude."
  [ "$(m5 "$KDIR/was/$f")" = "$(m5 "$FIN/$f")" ] || stop "!! [2/6] the kit's was/$f is not the live file - nothing installed"; done
for p in "lab_due.py 0cf3e0fb" "lab_centre.py 3b25b5d3" "lab_html_fix.py 563f8aac" "lab_alerts.py 2b0daa4d" "lab_journey.py 6d6dc31d" "lab_journey_web.py 77575517" "lab_bhawna.py b0d604b6" "lab_collect.py 7e360819" "lab_masters_page.py c56a5a6e" "lab_fast.py 0102bda6" "lab_staff_fast.py 9e28a85a" "lab_staff_push.py dd2bee0f" "lab_staff.py 3d70754b" "lab_discharge.py 7b1c5a63" "lab_reception.py 843257c6"; do set -- $p
  [ "$(m5 "$FIN/$1" | cut -c1-8)" = "$2" ] || stop "!! [2/6] $FIN/$1 is not at $2 - STOP, nothing installed. Tell Claude."; done
[ "$(m5 "$LAB/lab_reader.py" | cut -c1-8)" = f62a924a ] || stop "!! [2/6] $LAB/lab_reader.py is not at f62a924a (S1317) - STOP, nothing installed. Tell Claude."
f0=$(hz); [ "$f0" = 200 ] || stop "!! [2/6] finance answers $f0 before the install - nothing installed"
mkdir -p "$SCR/live" "$SCR/was_live" && \cp -p "$FIN"/lab_*.py "$SCR/was_live/" && \cp -p "$FIN"/lab_*.py "$LAB/lab_reader.py" "$SCR/live/" && \cp -p "$KDIR"/to/*.py "$SCR/live/" \
  || stop "!! [2/6] could not lay out the walk folders"
EARLIER="${EARLIER_ONLY:-walk_s1381 walk_s1377 walk_s1376 walk_s1368 walk_s1351 walk_s1350 walk_s1348 walk_s1345 walk_s1342 walk_s1341 walk_s1336 walk_s1334 walk_s1330 walk_s1329 walk_s1311 walk_s1304 walk_s1291 walk_s1293 walk_s1295 walk_s1297 walk_s1301 walk_s1302 walk_s1303 walk_s1312 walk_s1317}"
for f in to/lab_activity.py to/lab_door.py agent/lab_agent.py live_same.py walk_s1398.py $(for w in $EARLIER; do echo $w.py; done); do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$FPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile - nothing installed"; done
say "[2/6] lab_activity 8dec318a, lab_door 35489ace; the other fifteen lab files at their pins; finance $f0; the kit compiles"
W1=$(walk walk_s1398 "$KDIR/to" "$SCR/was_live"); R1=$(echo "$W1" | tail -1)
case "$R1" in "WALK "*) a=${R1#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ] || { echo "$W1" | grep -E "RED" | head -8 | cut -c1-260; stop "!! [3/6] the walk: $R1 - nothing installed"; };;
  *) echo "$W1" | tail -4 | cut -c1-220; stop "!! [3/6] the walk did not finish: $R1 - nothing installed";; esac
W0=$(W1398_PART=fast W1398_SMALL=1 walk walk_s1398 "$KDIR/was" "$SCR/was_live")
echo "$W0" | grep -q "^RED *F1 " && echo "$W0" | grep -q "^RED *F2 " || stop "!! [3/6] the walk is not red on the OLD files ($(echo "$W0" | tail -1 | cut -c1-120)) - it proves nothing; nothing installed"
say "[3/6] the walk on made-up databases: $R1 (the old files: $(echo "$W0" | tail -1) on the index part)"
for RW in $EARLIER; do
  RR=$(walk $RW "$SCR/live" "$SCR/live" | tail -1)
  case "$RR" in "WALK "*) a=${RR#WALK }; [ "${a%/*}" = "${a#*/}" ] || stop "!! [3/6] the earlier walk $RW on the new files: $RR - nothing installed";; *) stop "!! [3/6] the earlier walk $RW did not finish: $(echo "$RR" | cut -c1-160) - nothing installed";; esac; done
say "      the $(echo $EARLIER | wc -w) earlier lab walks on the new files: all green"
for _t in 1 2 3; do L0=$(live "$KDIR/was"); L1=$(live "$KDIR/to"); [ "$(echo "$L0" | cut -c1-17)" = "$(echo "$L1" | cut -c1-17)" ] && break; sleep "${NAP:-3}"; done
case "$L0" in "LIVE "*) ;; *) stop "!! [3/6] the old file on the live data: $(echo "$L0" | cut -c1-160) - nothing installed";; esac
[ "$(echo "$L0" | cut -c1-17)" = "$(echo "$L1" | cut -c1-17)" ] || stop "!! [3/6] the old and the new file do not say the same on the live data - nothing installed. Old: $(echo "$L0" | cut -c1-120) New: $(echo "$L1" | cut -c1-120)"
say "      on the live lab.db, read only, old = new: ${L1#LIVE }"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walks green; NOTHING written"; exit 0; fi
PLACING=1
for f in $FILES; do cp -p "$FIN/$f" "$FIN/$f.bak_S1398_$(from_of $f)" || restore "the backup of $f"; done
for f in $FILES; do
  tmp="$FIN/.$f.s1398"
  { cat "$KDIR/to/$f" > "$tmp" && chmod --reference="$FIN/lab_journey_web.py" "$tmp" && chown --reference="$FIN/lab_journey_web.py" "$tmp" && mv -f "$tmp" "$FIN/$f"; } || restore "placing $f"
  [ "$(m5 "$FIN/$f")" = "$(to_of $f)" ] || restore "the read back of $f"; done
IX=$( (cd /tmp && PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata LAB_HOME="$LAB" FIN_DB="${FIN_DB:-$FIN/finance.db}" timeout 120 "$FPY" -B -c "import sys, time; sys.path.insert(0, '$FIN'); import lab_activity as A; t = time.time(); c = A.J.con(); A.ensure(c); print('the index made in %.1f s' % (time.time() - t))" 2>&1) | tail -1)
case "$IX" in "the index made"*) ;; *) IX="the index waits for the next 2-minute run ($(echo "$IX" | cut -c1-80))";; esac
T0=$(date +%s); "$SYSTEMCTL" restart "$SVC" || restore "the restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
DD=""
for d in /finance/lab/activity /finance/lab/activity/table /finance/lab/api/staff_home /finance/lab/pending /finance/lab/r /finance/lab/balances /finance/lab/discharge /finance/lab/masters; do
  x=$(door $d); DD="$DD$x "; case "$x" in 302|401|403) ;; *) restore "$d answers $x to an unsigned caller (closed wanted)";; esac; done
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback|is not mounted|are not mounted|NOT mounted" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
say "[4/6] both files placed (backups .bak_S1398_*), read back; $IX; $SVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); eight lab pages closed to an unsigned caller ($DD); the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
L2=$(live "$FIN"); case "$L2" in "LIVE "*) ;; *) restore "the placed file on the live data: $(echo "$L2" | cut -c1-140)";; esac
say "[5/6] with the index, on the live data: ${L2#LIVE } (before: ${L0##*; })"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1398.sh"
