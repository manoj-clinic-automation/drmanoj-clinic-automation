#!/bin/bash
# =============================================================================
#  install_S1297_LAB_ESTIMATE.sh . kit S1297 (NK Pathology, session 698, 14-Dec-2026), on S1291 + S1293 + S1295.
#  Kit 6 part a: reception's Estimate tab (his mock-up V6_Estimate, rulings 13-Dec 20:13 / 20:17 / 20:23).
#   /root/finance/lab_journey_web.py   39f83a89 -> TO  GET /finance/lab/r/estimate (MKA sets . often together . search
#                                                      . the package accordion . discount on tests and MKA sets only .
#                                                      fasting . report time . when . Print A5); the tab is a link
#   /root/finance/lab_masters_page.py  21c52f6a -> TO  F-2156 (a one-source row is labelled by its source); seed_mka()
#                                                      -- the five MKA sets, at [5/6], lab_answer rows only
#  [3/6] walk 14/14 + the S1291 / S1293 / S1295 walks on the new files + the control (8 red).
#  One line (keeps running if the window closes; its output also in /root/deploy/S1297_install.log):
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1297kit && \cp -rp /root/deploy/repo/deploy_kits/S1297_LAB_ESTIMATE /tmp/s1297kit && : > /root/deploy/S1297_install.log && (setsid nohup bash /tmp/s1297kit/install_S1297_LAB_ESTIMATE.sh > /root/deploy/S1297_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1297_install.log)
# =============================================================================
set -u
KIT="S1297_LAB_ESTIMATE"
KDIR="$(cd "$(dirname "$0")" && pwd)"
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; FPY="${FPY:-/usr/bin/python3}"; FDB="${FDB:-$FIN/finance.db}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
W_FROM="39f83a89"; M_FROM="21c52f6a"; D_PIN="e4bd4209"; J_PIN="b5fc85e3"
WALK_MIN="${WALK_MIN:-14}"; CONTROL_MIN="${CONTROL_MIN:-8}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1297_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:8106/finance/healthz"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 20 -w '%{http_code}' -H "X-Finance-Cron: $TOK" "http://127.0.0.1:8106$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$SVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$FIN/.lab_journey_web.py.s1297" "$FIN/.lab_masters_page.py.s1297"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  FIN="$FIN" LAB="$LAB" FPY="$FPY" SYSTEMCTL="$SYSTEMCTL" SVC="$SVC" bash "$KDIR/undo_s1297.sh" 2>&1 | sed 's/^/   /'
  say "   finance $(wait200). Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
place() { # $1 kit file, $2 target, $3 mode, $4 pin name
  { cat "$KDIR/to/$1" > "$(dirname "$2")/.$1.s1297" && chmod "$3" "$(dirname "$2")/.$1.s1297" && mv -f "$(dirname "$2")/.$1.s1297" "$2"; } || restore "placing $1"
  [ "$(m5 "$2")" = "$(to_of "$4")" ] || restore "the read back of $1"; }
walk() { # $1 walk, $2 folder -> its last line
  (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 300 "$FPY" -W ignore -B "$KDIR/$1.py" "$2" "$FIN" 2>&1); }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for p in finance/lab_journey_web.py finance/lab_masters_page.py; do
  [ "$(m5 "$KDIR/to/$(basename "$p")")" = "$(to_of "$p")" ] || { say "!! [1/6] the kit's $(basename "$p") is not at its TO pin - nothing installed"; exit 1; }; done
[ "$(m5 "$FIN/lab_journey_web.py")" = "$(to_of finance/lab_journey_web.py)" ] && [ "$(m5 "$FIN/lab_masters_page.py")" = "$(to_of finance/lab_masters_page.py)" ] && { say "$KIT: ALREADY INSTALLED."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
[ "$(m5 "$FIN/lab_journey_web.py" | cut -c1-8)" = "$W_FROM" ] || stop "!! [2/6] $FIN/lab_journey_web.py is $(m5 "$FIN/lab_journey_web.py" | cut -c1-8), not $W_FROM - STOP, nothing installed. Tell Claude."
[ "$(m5 "$FIN/lab_masters_page.py" | cut -c1-8)" = "$M_FROM" ] || stop "!! [2/6] $FIN/lab_masters_page.py is $(m5 "$FIN/lab_masters_page.py" | cut -c1-8), not $M_FROM - STOP, nothing installed. Tell Claude."
[ "$(m5 "$KDIR/was/lab_journey_web.py")" = "$(m5 "$FIN/lab_journey_web.py")" ] && [ "$(m5 "$KDIR/was/lab_masters_page.py")" = "$(m5 "$FIN/lab_masters_page.py")" ] || stop "!! [2/6] the kit's was/ files are not the live files - nothing installed"
[ "$(m5 "$FIN/lab_door.py" | cut -c1-8)" = "$D_PIN" ] || stop "!! [2/6] $FIN/lab_door.py is not at $D_PIN (S1281) - STOP, nothing installed. Tell Claude."
[ "$(m5 "$FIN/lab_journey.py" | cut -c1-8)" = "$J_PIN" ] || stop "!! [2/6] $FIN/lab_journey.py is not at $J_PIN (S1295) - STOP, nothing installed. Tell Claude."
[ -s "$LAB/lab.db" ] || stop "!! [2/6] $LAB/lab.db is not there - STOP, nothing installed. Tell Claude."
TOK=$("$SYSTEMCTL" show -p Environment "$SVC" 2>/dev/null | tr ' ' '\n' | sed -n 's/^FINANCE_CRON_TOKEN=//p')
[ -n "$TOK" ] || [ -n "${DOOR_CMD:-}" ] || stop "!! [2/6] the finance service's cron token could not be read - nothing installed. Tell Claude."
f0=$(hz); [ "$f0" = 200 ] || stop "!! [2/6] finance answers $f0 before the install - nothing installed"
for f in to/lab_journey_web.py to/lab_masters_page.py walk_s1297.py walk_s1291.py walk_s1293.py walk_s1295.py control_s1297.py live_s1297.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$FPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile - nothing installed"; done
say "[2/6] lab_journey_web.py at $W_FROM, lab_masters_page.py at $M_FROM, lab_door.py at $D_PIN, lab_journey.py at $J_PIN; lab.db there; finance $f0; the kit compiles"
W1=$(walk walk_s1297 "$KDIR/to"); R1=$(echo "$W1" | tail -1)
case "$R1" in "WALK "*) a=${R1#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ] || { echo "$W1" | grep -E "^RED" | head -8 | cut -c1-260; stop "!! [3/6] the walk: $R1 - nothing installed"; };;
  *) echo "$W1" | tail -4 | cut -c1-220; stop "!! [3/6] the walk did not finish: $R1 - nothing installed";; esac
W0=$(walk walk_s1297 "$KDIR/was" | tail -1)
case "$W0" in "WALK "*) a=${W0#WALK }; [ "${a%/*}" != "${a#*/}" ] || stop "!! [3/6] the walk is green on the OLD files too ($W0) - it proves nothing; nothing installed";; *) ;; esac
for RW in walk_s1291 walk_s1293 walk_s1295; do
  RR=$(walk $RW "$KDIR/to" | tail -1)
  case "$RR" in "WALK "*) a=${RR#WALK }; [ "${a%/*}" = "${a#*/}" ] || stop "!! [3/6] the earlier walk $RW on the new files: $RR - nothing installed";; *) stop "!! [3/6] the earlier walk $RW did not finish: $RR - nothing installed";; esac
  say "      the earlier walk $RW on the new files: $RR"; done
C1=$(cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 900 "$FPY" -W ignore -B "$KDIR/control_s1297.py" "$KDIR/to" "$FIN" 2>&1); RC=$(echo "$C1" | tail -1)
case "$RC" in "CONTROL "*) a=${RC#CONTROL }; a=${a% red}; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$CONTROL_MIN" ] || { echo "$C1" | grep -v "^RED " | head -6; stop "!! [3/6] the control: $RC - nothing installed"; };;
  *) echo "$C1" | tail -3 | cut -c1-220; stop "!! [3/6] the control did not finish - nothing installed";; esac
say "[3/6] the walk through the real mount on a made-up lab.db: $R1 (the old files: $W0); the control: ${RC#CONTROL }"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
PLACING=1
cp -p "$FIN/lab_journey_web.py" "$FIN/lab_journey_web.py.bak_S1297_$W_FROM" && cp -p "$FIN/lab_masters_page.py" "$FIN/lab_masters_page.py.bak_S1297_$M_FROM" || restore "the backups"
place lab_journey_web.py "$FIN/lab_journey_web.py" 644 finance/lab_journey_web.py
place lab_masters_page.py "$FIN/lab_masters_page.py" 644 finance/lab_masters_page.py
T0=$(date +%s); "$SYSTEMCTL" restart "$SVC" || restore "the restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
d1=$(door /finance/lab/r/estimate); d2=$(door /finance/lab/r); d3=$(door "/finance/lab/masters?tab=outputs"); d4=$(door /finance/lab/pending)
[ "$d1$d2$d3$d4" = 403403403403 ] || restore "the pages answer $d1/$d2/$d3/$d4 to an unsigned caller (403 wanted)"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback|is not mounted" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
say "[4/6] lab_journey_web.py, lab_masters_page.py placed (backups .bak_S1297_*), read back; $SVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the Estimate mounted and closed; the log clean"
L5=$(cd /tmp && PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 300 "$FPY" -W ignore -B "$KDIR/live_s1297.py" "$FIN" "$LAB/lab.db" "$SCR" 2>&1); rc=$?
echo "$L5" | sed 's/^/   /' | cut -c1-300
[ $rc = 0 ] || restore "the live read: $(echo "$L5" | tail -1 | cut -c1-160)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
say "[5/6] the MKA sets written to lab_answer; the Estimate read a copy of the live lab.db (counts above)"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1297.sh"
