#!/bin/bash
# =============================================================================
#  install_S1281_LAB_JOURNEY_INSTALL1.sh . install 1 of the NK lab journey = kits S1281 . S1282 . S1283 . S1284
#  (NK Pathology, session 692, 13-Dec-2026; his "go" 21:17 on mock-up v6 46e4jNkwzZgwp2d2vVcKPW, A-D265: one install
#  for reception + lab, live when he decides).
#   S1281_LAB_JOURNEY_SERVER     /root/finance/lab_journey.py      NEW (tables lab_sample . lab_event . lab_match .
#                                staff_balance . lab_ps . lab_book . lab_slip_cancel . lab_alert in lab.db; Labmate never
#                                written) + crontab # S1281_LAB_JOURNEY (every 2 min; does nothing while the switch is off)
#   S1282_LAB_JOURNEY_RECEPTION  /finance/lab/r . /r/reports . /r/books
#   S1283_LAB_JOURNEY_LAB        /finance/lab/pending
#   S1284_LAB_JOURNEY_DESK       /finance/lab/desk . /desk/ps . /finance/lab/check
#                                -- all three in /root/finance/lab_journey_web.py NEW
#   /root/finance/lab_door.py    95fb7a8b -> TO (one mount block, as S1194/S1198/S1201/S1208)
#  THE SWITCH STAYS OFF: finance setting lab.journey.on is not set by this kit. Until he says "live", staff see the old
#  pages exactly as today and only he can open the new ones (a preview). Live = golive_s1281.sh on (one line).
#  [3/6] the walk through the real mount on a made-up lab.db with the LIVE lab_staff / lab_reception / lab_discharge
#        (19) + the control (15 mutants red).  [5/6] live_s1281.py on a COPY of the live lab.db: counts only.
#  One line (keeps running if the window closes; its output also in /root/deploy/S1281_install.log):
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1281kit && \cp -rp /root/deploy/repo/deploy_kits/S1281_LAB_JOURNEY_INSTALL1 /tmp/s1281kit && : > /root/deploy/S1281_install.log && (setsid nohup bash /tmp/s1281kit/install_S1281_LAB_JOURNEY_INSTALL1.sh > /root/deploy/S1281_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1281_install.log)
# =============================================================================
set -u
KIT="S1281_LAB_JOURNEY_INSTALL1"
KDIR="$(cd "$(dirname "$0")" && pwd)"
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; FPY="${FPY:-/usr/bin/python3}"; FDB="${FDB:-$FIN/finance.db}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
CRONTAB="${CRONTAB:-crontab}"; TAG="# S1281_LAB_JOURNEY"
CL1="*/2 * * * * cd /tmp && PYTHONDONTWRITEBYTECODE=1 $FPY -I -B $FIN/lab_journey.py tick >> $LAB/journey_tick.log 2>&1 $TAG"
D_FROM="95fb7a8b"; S_PIN="3d70754b"; R_PIN="843257c6"
WALK_MIN="${WALK_MIN:-19}"; CONTROL_MIN="${CONTROL_MIN:-15}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1281_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
cron_n() { "$CRONTAB" -l 2>/dev/null | grep -c -F -- "$TAG"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:8106/finance/healthz"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 20 -w '%{http_code}' -H "X-Finance-Cron: $TOK" "http://127.0.0.1:8106$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$SVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$FIN/.lab_door.py.s1281" "$FIN/.lab_journey.py.s1281" "$FIN/.lab_journey_web.py.s1281"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  FIN="$FIN" SYSTEMCTL="$SYSTEMCTL" SVC="$SVC" CRONTAB="$CRONTAB" bash "$KDIR/undo_s1281.sh" 2>&1 | sed 's/^/   /'
  say "   finance $(wait200). Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
place() { # $1 kit file, $2 target, $3 mode, $4 pin name
  { cat "$KDIR/to/$1" > "$(dirname "$2")/.$1.s1281" && chmod "$3" "$(dirname "$2")/.$1.s1281" && mv -f "$(dirname "$2")/.$1.s1281" "$2"; } || restore "placing $1"
  [ "$(m5 "$2")" = "$(to_of "$4")" ] || restore "the read back of $1"; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for p in finance/lab_door.py finance/lab_journey.py finance/lab_journey_web.py; do
  [ "$(m5 "$KDIR/to/$(basename "$p")")" = "$(to_of "$p")" ] || { say "!! [1/6] the kit's $(basename "$p") is not at its TO pin - nothing installed"; exit 1; }; done
[ "$(m5 "$FIN/lab_door.py")" = "$(to_of finance/lab_door.py)" ] && [ "$(m5 "$FIN/lab_journey.py")" = "$(to_of finance/lab_journey.py)" ] && [ "$(m5 "$FIN/lab_journey_web.py")" = "$(to_of finance/lab_journey_web.py)" ] && [ "$(cron_n)" = 1 ] && { say "$KIT: ALREADY INSTALLED."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
[ "$(m5 "$FIN/lab_door.py" | cut -c1-8)" = "$D_FROM" ] || stop "!! [2/6] $FIN/lab_door.py is $(m5 "$FIN/lab_door.py" | cut -c1-8), not $D_FROM - STOP, nothing installed. Tell Claude."
[ "$(m5 "$KDIR/was/lab_door.py")" = "$(m5 "$FIN/lab_door.py")" ] || stop "!! [2/6] the kit's was/lab_door.py is not the live file - nothing installed"
[ "$(m5 "$FIN/lab_staff.py" | cut -c1-8)" = "$S_PIN" ] || stop "!! [2/6] $FIN/lab_staff.py is not at $S_PIN (the morning list this kit leads from) - STOP, nothing installed. Tell Claude."
[ "$(m5 "$FIN/lab_reception.py" | cut -c1-8)" = "$R_PIN" ] || stop "!! [2/6] $FIN/lab_reception.py is not at $R_PIN - STOP, nothing installed. Tell Claude."
for x in lab_journey.py lab_journey_web.py; do [ -e "$FIN/$x" ] && stop "!! [2/6] $FIN/$x already exists (not this kit's) - STOP, nothing installed. Tell Claude."; done
[ -s "$LAB/lab.db" ] || stop "!! [2/6] $LAB/lab.db is not there - STOP, nothing installed. Tell Claude."
[ -s "$FDB" ] || stop "!! [2/6] $FDB is not there - STOP, nothing installed. Tell Claude."
"$CRONTAB" -l > "$SCR/cron.before" 2>/dev/null && [ -s "$SCR/cron.before" ] || stop "!! [2/6] root's crontab could not be read - nothing installed. Tell Claude."
[ "$(cron_n)" = 0 ] || stop "!! [2/6] a line $TAG is in the crontab already - STOP, nothing installed. Tell Claude."
SU=$("$SYSTEMCTL" show -p User "$SVC" 2>/dev/null | sed -n 's/^User=//p')
[ -z "$SU" ] || [ "$SU" = root ] || stop "!! [2/6] $SVC runs as '$SU', not root - it could not write lab.db (mode 600). Tell Claude."
TOK=$("$SYSTEMCTL" show -p Environment "$SVC" 2>/dev/null | tr ' ' '\n' | sed -n 's/^FINANCE_CRON_TOKEN=//p')
[ -n "$TOK" ] || [ -n "${DOOR_CMD:-}" ] || stop "!! [2/6] the finance service's cron token could not be read - nothing installed. Tell Claude."
f0=$(hz); [ "$f0" = 200 ] || stop "!! [2/6] finance answers $f0 before the install - nothing installed"
for f in to/lab_door.py to/lab_journey.py to/lab_journey_web.py walk_s1281.py control_s1281.py live_s1281.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$FPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile - nothing installed"; done
say "[2/6] lab_door.py at $D_FROM, lab_staff.py at $S_PIN, lab_reception.py at $R_PIN; the two new files absent; lab.db, finance.db there; the crontab read; $SVC runs as ${SU:-root}; finance $f0; the kit compiles"
W1=$(cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 300 "$FPY" -W ignore -B "$KDIR/walk_s1281.py" "$KDIR/to" "$FIN" 2>&1); R1=$(echo "$W1" | tail -1)
case "$R1" in "WALK "*) a=${R1#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ] || { echo "$W1" | grep -E "^RED" | head -8 | cut -c1-260; stop "!! [3/6] the walk: $R1 - nothing installed"; };;
  *) echo "$W1" | tail -4 | cut -c1-220; stop "!! [3/6] the walk did not finish: $R1 - nothing installed";; esac
C1=$(cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 1500 "$FPY" -W ignore -B "$KDIR/control_s1281.py" "$KDIR/to" "$FIN" 2>&1); RC=$(echo "$C1" | tail -1)
case "$RC" in "CONTROL "*) a=${RC#CONTROL }; a=${a% red}; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$CONTROL_MIN" ] || { echo "$C1" | grep -v "^red " | head -6; stop "!! [3/6] the control: $RC - nothing installed"; };;
  *) echo "$C1" | tail -3 | cut -c1-220; stop "!! [3/6] the control did not finish - nothing installed";; esac
say "[3/6] the walk through the real mount (live lab_staff / lab_reception) on a made-up lab.db: $R1; the control: ${RC#CONTROL }"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
PLACING=1
cp -p "$FIN/lab_door.py" "$FIN/lab_door.py.bak_S1281_$D_FROM" || restore "the backup"
cp -p "$LAB/lab.db" "$LAB/lab.db.bak_S1281_$STAMP" && chmod 600 "$LAB/lab.db.bak_S1281_$STAMP" || restore "the lab.db backup"
place lab_journey.py "$FIN/lab_journey.py" 644 finance/lab_journey.py
place lab_journey_web.py "$FIN/lab_journey_web.py" 644 finance/lab_journey_web.py
place lab_door.py "$FIN/lab_door.py" 644 finance/lab_door.py
D=$(cd /tmp && PYTHONPYCACHEPREFIX="$SCR/pyc" LAB_DB="$LAB/lab.db" "$FPY" -W ignore -B - "$FIN" 2>&1 <<'PY'
import sys
sys.path.insert(0, sys.argv[1])
import lab_journey as J
c = J.con()
print("DATA tables %d/%d" % (sum(J.has(c, t) for t in J.OWN_TABLES), len(J.OWN_TABLES)))
PY
); echo "   $D"
case "$D" in "DATA tables 8/8") ;; *) restore "the data step";; esac
{ cat "$SCR/cron.before"; echo "$CL1"; } > "$SCR/cron.new" && "$CRONTAB" - < "$SCR/cron.new" && [ "$(cron_n)" = 1 ] || restore "the crontab line"
T0=$(date +%s); "$SYSTEMCTL" restart "$SVC" || restore "the restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
d1=$(door /finance/lab/r); d2=$(door /finance/lab/pending); d3=$(door /finance/lab/desk); d4=$(door /finance/lab/check); d5=$(door /finance/lab/aaya); d6=$(door /finance/lab/subah)
[ "$d1$d2$d3$d4$d5$d6" = 403403403403403403 ] || restore "the pages answer $d1/$d2/$d3/$d4/$d5/$d6 to an unsigned caller (403 wanted)"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback|is not mounted" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
say "[4/6] lab_journey.py, lab_journey_web.py, lab_door.py placed (backups .bak_S1281_*), read back; the journey's tables in lab.db; the crontab line in (every 2 min); $SVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the new and old lab pages mounted and closed; the log clean"
L5=$(cd /tmp && PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 300 "$FPY" -W ignore -B "$KDIR/live_s1281.py" "$FIN" "$LAB/lab.db" "$SCR" 2>&1); rc=$?
echo "$L5" | sed 's/^/   /' | cut -c1-300
[ $rc = 0 ] || restore "the live read: $(echo "$L5" | tail -1 | cut -c1-160)"
TK=$(cd /tmp && PYTHONDONTWRITEBYTECODE=1 "$FPY" -I -B "$FIN/lab_journey.py" tick 2>&1 | tail -1)
case "$TK" in "OFF "*|"TICK "*) ;; *) restore "the tick: $(echo "$TK" | cut -c1-160)";; esac
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
say "[5/6] the journey read a copy of the live lab.db (counts above); the tick: $TK"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST') -- the switch is OFF (staff see the old pages; the owner previews /finance/lab/r . /finance/lab/pending . /finance/lab/desk . /finance/lab/check). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1281.sh"
