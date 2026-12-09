#!/bin/bash
# =============================================================================
#  install_S1205_LAB_AGENT_15MIN.sh . kit S1205 (09-Dec-2026, NK Pathology session 665; the owner's "Do lab pc agent
#  setup now" 09:28; F-2084). The lab PC half is ALREADY in (lab agent S655.2 by signed job j_agent_S1205, 09:33 IST:
#  a Labmate copy every 15 minutes 07:30-21:30, an unchanged lab.mdb not sent, Captdata.mdb dropped). This is the
#  server half -- 15-minute copies kept 30 days would be ~18 GB:
#     /root/finance/lab_door.py fcd4d5e6 -> TO : a day's live copies thinned to that day's LAST copy after 48 h; the
#        one-time 2024/2025 archive sends never thinned; the 30-day rule unchanged. clinic-finance restarted once.
#  [3/6] the door walk on a made-up incoming folder (6) + the control (3 mutants red).
#  [5/6] the live index read (dry, read only): how many copies are here and how many the next finish would thin.
#  One line (keeps running if the window closes; its output also in /root/deploy/S1205_install.log):
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1205kit && \cp -rp /root/deploy/repo/deploy_kits/S1205_LAB_AGENT_15MIN /tmp/s1205kit && : > /root/deploy/S1205_install.log && (setsid nohup bash /tmp/s1205kit/install_S1205_LAB_AGENT_15MIN.sh > /root/deploy/S1205_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1205_install.log)
# =============================================================================
set -u
KIT="S1205_LAB_AGENT_15MIN"
KDIR="$(cd "$(dirname "$0")" && pwd)"
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; FPY="${FPY:-/usr/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
D_FROM="fcd4d5e6"; WALK_MIN="${WALK_MIN:-6}"; CONTROL_MIN="${CONTROL_MIN:-3}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1205_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:8106/finance/healthz"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD; else curl -s -o /dev/null -m 20 -w '%{http_code}' -X POST -H 'Content-Type: application/json' -d '{}' "http://127.0.0.1:8106/finance/api/lab/snap/status"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$SVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$FIN/.lab_door.py.s1205"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  FIN="$FIN" SYSTEMCTL="$SYSTEMCTL" SVC="$SVC" bash "$KDIR/undo_s1205.sh" 2>&1 | sed 's/^/   /'
  say "   finance $(wait200). Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
dwalk() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$FPY" -u -W ignore -B "$KDIR/walk_door_s1205.py" "$KDIR/server" ${1:-} 2>&1 | grep -v "is not mounted"); }
red() { case "$1" in "WALK "*) a=${1#WALK }; [ "${a%%/*}" != "${a#*/}" ];; *) true;; esac; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
[ "$(m5 "$KDIR/server/lab_door.py")" = "$(to_of finance/lab_door.py)" ] || { say "!! [1/6] the kit's lab_door.py is not at its TO pin - nothing installed"; exit 1; }
if [ "$(m5 "$FIN/lab_door.py")" = "$(to_of finance/lab_door.py)" ]; then say "$KIT: ALREADY INSTALLED."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
[ "$(m5 "$FIN/lab_door.py" | cut -c1-8)" = "$D_FROM" ] || stop "!! [2/6] $FIN/lab_door.py is $(m5 "$FIN/lab_door.py" | cut -c1-8), not $D_FROM - STOP, nothing installed. Tell Claude."
[ "$(m5 "$KDIR/was/lab_door.py" | cut -c1-8)" = "$D_FROM" ] || stop "!! [2/6] the kit's was/lab_door.py is not the live file - nothing installed"
f0=$(hz); [ "$f0" = 200 ] || stop "!! [2/6] finance answers $f0 before the install - nothing installed"
for f in server/lab_door.py walk_door_s1205.py; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$FPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile - nothing installed"; done
say "[2/6] lab_door.py at $D_FROM; finance $f0; the kit compiles"
nred=0; W0=""
for m in nolast noarch nohours; do R=$(dwalk $m | tail -1); W0="$W0 $m:${R#WALK }"; red "$R" && nred=$((nred+1)); done
[ "$nred" -ge "$CONTROL_MIN" ] || stop "!! [3/6] the control: only $nred of 3 mutants went red ($W0) - nothing installed"
W1=$(dwalk); R1=$(echo "$W1" | tail -1)
case "$R1" in "WALK "*) a=${R1#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ] || { echo "$W1" | grep -E "^RED" | head -6 | cut -c1-260; stop "!! [3/6] the door walk: $R1 - nothing installed"; };;
  *) echo "$W1" | tail -4 | cut -c1-220; stop "!! [3/6] the door walk did not finish: $R1 - nothing installed";; esac
say "[3/6] the door walk on a made-up incoming folder $R1; the control: $nred of 3 mutants red"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
PLACING=1
cp -p "$FIN/lab_door.py" "$FIN/lab_door.py.bak_S1205_$D_FROM" || restore "the backup"
{ cat "$KDIR/server/lab_door.py" > "$FIN/.lab_door.py.s1205" && chmod 644 "$FIN/.lab_door.py.s1205" && mv -f "$FIN/.lab_door.py.s1205" "$FIN/lab_door.py"; } || restore "placing lab_door.py"
[ "$(m5 "$FIN/lab_door.py")" = "$(to_of finance/lab_door.py)" ] || restore "the read back of lab_door.py"
T0=$(date +%s); "$SYSTEMCTL" restart "$SVC" || restore "the restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
d1=$(door); case "$d1" in 400|401|403|429|503) ;; *) restore "the lab door answers $d1 to an unsigned caller (400/401/403 wanted)";; esac
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback|lab_door NOT mounted" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
say "[4/6] lab_door.py placed (backup .bak_S1205_$D_FROM), read back; $SVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the lab door up and closed to an unsigned caller ($d1); the log clean"
L5=$(cd /tmp && LAB_HOME="$LAB" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$FPY" -W ignore -B -c "
import json, os, sys, time
sys.path.insert(0, '$FIN')
import lab_door as d
idx = d._index_read()
mt = lambda n: os.path.getmtime(os.path.join(d.SNAP_DIR, n)) if os.path.isfile(os.path.join(d.SNAP_DIR, n)) else None
drop = d._thin_names(idx, time.time(), mt)
print('LIVE copies in the index %d . on disk %d . the next finish thins %d . keep %d days, thin after %d h' % (
    len(idx), sum(1 for n in idx if mt(n) is not None), len(drop), d.KEEP_DAYS, d.THIN_HOURS))
" 2>&1 | grep -v "is not mounted"); rc=$?
echo "$L5" | sed 's/^/   /' | cut -c1-300
echo "$L5" | grep -q "^LIVE copies" || restore "the live read: $(echo "$L5" | tail -1 | cut -c1-160)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
say "[5/6] the live index read; thinning runs at the next copy the lab PC sends"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1205.sh"
