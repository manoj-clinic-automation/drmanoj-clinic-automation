#!/bin/bash
# =============================================================================
#  install_S1311_LAB_PAGES_LIVE.sh . NK Pathology, session 701, 14-Dec-2026 -- his 06:46: an open page never refreshed.
#   /root/finance/lab_collect.py a7ef5f8f -> TO  one block: GET /finance/lab/c/stamp + every lab journey page asks it
#   every 20 s and refreshes itself (a bar instead while someone is typing). Nothing else changes.
#  [3/6] walk 6/6 + the S1308 / S1304 / S1291 (S1308 copy) / S1293 / S1295 / S1297 / S1301 / S1302 / S1303 walks + the control.
#  One line (keeps running if the window closes; its output also in /root/deploy/S1311_install.log):
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1311kit && \cp -rp /root/deploy/repo/deploy_kits/S1311_LAB_PAGES_LIVE /tmp/s1311kit && : > /root/deploy/S1311_install.log && (setsid nohup bash /tmp/s1311kit/install_S1311_LAB_PAGES_LIVE.sh >> /root/deploy/S1311_install.log 2>&1 &) ; sleep 2 ; tail -f /root/deploy/S1311_install.log
# =============================================================================
set -u
KIT="S1311_LAB_PAGES_LIVE"
KDIR="$(cd "$(dirname "$0")" && pwd)"
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; FPY="${FPY:-/usr/bin/python3}"; TG="${TG:-/root/portal/tile_grants.json}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"; CRON_CMD="${CRON_CMD:-crontab}"; CRON_BAK="${CRON_BAK:-/root/deploy}"
C_FROM="a7ef5f8f"; J_PIN="9e6f7f54"; D_PIN="f83a8e98"; W_PIN="b1cb7646"; M_PIN="c56a5a6e"
WALK_MIN="${WALK_MIN:-6}"; CONTROL_MIN="${CONTROL_MIN:-5}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1311_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:8106/finance/healthz"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 20 -w '%{http_code}' -H "X-Finance-Cron: $TOK" "http://127.0.0.1:8106$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$SVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$FIN/.lab_collect.py.s1311"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  FIN="$FIN" SYSTEMCTL="$SYSTEMCTL" SVC="$SVC" CRON_CMD="$CRON_CMD" FPY="$FPY" bash "$KDIR/undo_s1311.sh" 2>&1 | sed 's/^/   /'
  say "   finance $(wait200). Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
place() { # $1 kit file, $2 target, $3 mode, $4 pin name
  { cat "$KDIR/to/$1" > "$(dirname "$2")/.$1.s1311" && chmod "$3" "$(dirname "$2")/.$1.s1311" && mv -f "$(dirname "$2")/.$1.s1311" "$2"; } || restore "placing $1"
  [ "$(m5 "$2")" = "$(to_of "$4")" ] || restore "the read back of $1"; }
walk() { # $1 walk, $2 folder -> its output
  (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 300 "$FPY" -W ignore -B "$KDIR/$1.py" "$2" "$FIN" 2>&1); }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for x in lab_collect.py; do [ "$(m5 "$KDIR/to/$x")" = "$(to_of finance/$x)" ] || { say "!! [1/6] the kit's $x is not at its TO pin - nothing installed"; exit 1; }; done
[ "$(m5 "$FIN/lab_collect.py")" = "$(to_of finance/lab_collect.py)" ] && { say "$KIT: ALREADY INSTALLED."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
[ "$(m5 "$FIN/lab_collect.py" | cut -c1-8)" = "$C_FROM" ] || stop "!! [2/6] $FIN/lab_collect.py is $(m5 "$FIN/lab_collect.py" | cut -c1-8), not $C_FROM - STOP, nothing installed. Tell Claude."
[ "$(m5 "$KDIR/was/lab_collect.py")" = "$(m5 "$FIN/lab_collect.py")" ] || stop "!! [2/6] the kit's was/lab_collect.py is not the live file - nothing installed"
[ "$(m5 "$FIN/lab_journey.py" | cut -c1-8)" = "$J_PIN" ] || stop "!! [2/6] $FIN/lab_journey.py is not at $J_PIN (S1308) - STOP, nothing installed. Tell Claude."
[ "$(m5 "$FIN/lab_door.py" | cut -c1-8)" = "$D_PIN" ] || stop "!! [2/6] $FIN/lab_door.py is not at $D_PIN (S1304) - STOP, nothing installed. Tell Claude."
[ "$(m5 "$FIN/lab_journey_web.py" | cut -c1-8)" = "$W_PIN" ] || stop "!! [2/6] $FIN/lab_journey_web.py is not at $W_PIN (S1302) - STOP, nothing installed. Tell Claude."
[ "$(m5 "$FIN/lab_masters_page.py" | cut -c1-8)" = "$M_PIN" ] || stop "!! [2/6] $FIN/lab_masters_page.py is not at $M_PIN (S1301) - STOP, nothing installed. Tell Claude."
[ -s "$LAB/lab.db" ] || stop "!! [2/6] $LAB/lab.db is not there - STOP, nothing installed. Tell Claude."
TOK=$("$SYSTEMCTL" show -p Environment "$SVC" 2>/dev/null | tr ' ' '\n' | sed -n 's/^FINANCE_CRON_TOKEN=//p')
[ -n "$TOK" ] || [ -n "${DOOR_CMD:-}" ] || stop "!! [2/6] the finance service's cron token could not be read - nothing installed. Tell Claude."
f0=$(hz); [ "$f0" = 200 ] || stop "!! [2/6] finance answers $f0 before the install - nothing installed"
for f in to/lab_collect.py walk_s1311.py walk_s1308.py walk_s1304.py walk_s1303.py walk_s1302.py walk_s1291.py walk_s1293.py walk_s1295.py walk_s1297.py walk_s1301.py control_s1311.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$FPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile - nothing installed"; done
say "[2/6] lab_collect.py at $C_FROM, lab_journey.py $J_PIN, lab_door.py $D_PIN, lab_journey_web.py $W_PIN, lab_masters_page.py $M_PIN; lab.db there; finance $f0; the kit compiles"
W1=$(walk walk_s1311 "$KDIR/to"); R1=$(echo "$W1" | tail -1)
case "$R1" in "WALK "*) a=${R1#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ] || { echo "$W1" | grep -E "^RED" | head -8 | cut -c1-260; stop "!! [3/6] the walk: $R1 - nothing installed"; };;
  *) echo "$W1" | tail -4 | cut -c1-220; stop "!! [3/6] the walk did not finish: $R1 - nothing installed";; esac
W0=$(walk walk_s1311 "$KDIR/was" | tail -1)
case "$W0" in "WALK "*) a=${W0#WALK }; [ "${a%/*}" != "${a#*/}" ] || stop "!! [3/6] the walk is green on the OLD file too ($W0) - it proves nothing; nothing installed";; *) ;; esac
for RW in walk_s1308 walk_s1304 walk_s1291 walk_s1293 walk_s1295 walk_s1297 walk_s1301 walk_s1302 walk_s1303; do
  RR=$(walk $RW "$KDIR/to" | tail -1)
  case "$RR" in "WALK "*) a=${RR#WALK }; [ "${a%/*}" = "${a#*/}" ] || stop "!! [3/6] the earlier walk $RW on the new files: $RR - nothing installed";; *) stop "!! [3/6] the earlier walk $RW did not finish: $RR - nothing installed";; esac
  say "      the earlier walk $RW on the new files: $RR"; done
C1=$(cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 900 "$FPY" -W ignore -B "$KDIR/control_s1311.py" "$KDIR/to" "$FIN" 2>&1); RC=$(echo "$C1" | tail -1)
case "$RC" in "CONTROL "*) a=${RC#CONTROL }; a=${a% red}; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$CONTROL_MIN" ] || { echo "$C1" | grep -v "^RED " | head -6; stop "!! [3/6] the control: $RC - nothing installed"; };;
  *) echo "$C1" | tail -3 | cut -c1-220; stop "!! [3/6] the control did not finish - nothing installed";; esac
say "[3/6] the walk through the real mount on a made-up lab.db: $R1 (the old file: $W0); the control: ${RC#CONTROL }"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
PLACING=1
cp -p "$FIN/lab_collect.py" "$FIN/lab_collect.py.bak_S1311_$C_FROM" || restore "the backup"
place lab_collect.py "$FIN/lab_collect.py" 644 finance/lab_collect.py
T0=$(date +%s); "$SYSTEMCTL" restart "$SVC" || restore "the restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
d1=$(door /finance/lab/c/stamp); d2=$(door /finance/lab/c); d3=$(door /finance/lab/desk); d4=$(door /finance/lab/r)
[ "$d1$d2$d3$d4" = 403403403403 ] || restore "the pages answer $d1/$d2/$d3/$d4 to an unsigned caller (403 wanted)"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback|is not mounted|are not mounted" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
say "[4/6] lab_collect.py placed (backup .bak_S1311_$C_FROM), read back; $SVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the pages mounted, the stamp door closed to an unsigned caller; the log clean"
say "[5/6] nothing to read on the live data: the stamp is read by the pages themselves"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1311.sh"
