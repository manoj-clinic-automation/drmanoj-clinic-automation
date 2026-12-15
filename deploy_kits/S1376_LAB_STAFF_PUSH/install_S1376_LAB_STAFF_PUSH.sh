#!/bin/bash
# =============================================================================
#  install_S1376_LAB_STAFF_PUSH.sh . NK Pathology, session 709, 15-Dec-2026 -- his word 17:16: "Notification currently
#  for the urgent samples and for the home collections needed"; and the parent's parent_S715_nk_alerts item 3.
#   /root/finance/lab_staff_push.py  NEW                      (a home job given to a collector -> him; an urgent sample
#                                                             -> lab.urgent.logins (sukhveer,ranjit); Hindi; 07-22)
#   /root/finance/lab_staff_fast.py  42660f66 (S1368) -> TO   (counts.to_ok + to_ok_url: printed reports waiting for the
#                                                             lab's OK tap, the pending page's own rule)
#   crontab  + one line # S1376_LAB_STAFF_PUSH -- every 2 minutes, /root/wa/venv's python
#  [3/6] walk_s1376 7/7 (the old files red) + every earlier lab walk on the new files (S1348, S1368 in S1376 editions).
#  One line (keeps running if the window closes; its output also in /root/deploy/S1376_install.log):
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1376kit && \cp -rp /root/deploy/repo/deploy_kits/S1376_LAB_STAFF_PUSH /tmp/s1376kit && : > /root/deploy/S1376_install.log && (setsid nohup bash /tmp/s1376kit/install_S1376_LAB_STAFF_PUSH.sh >> /root/deploy/S1376_install.log 2>&1 &) ; sleep 2 ; tail -f /root/deploy/S1376_install.log
# =============================================================================
set -u
KIT="S1376_LAB_STAFF_PUSH"
KDIR="$(cd "$(dirname "$0")" && pwd)"
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; FPY="${FPY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
CRON="${CRONTAB_CMD:-crontab}"; DEPLOY="${DEPLOY:-/root/deploy}"
FROM_FAST="42660f66"; DOOR_PIN="1b7fa719"; DOOR_PIN2="35489ace"; ACT_PIN="d1d37bb0"; A_PIN="2b0daa4d"; J_PIN="6d6dc31d"; W_PIN="77575517"
B_PIN="b0d604b6"; C_PIN="7e360819"; M_PIN="c56a5a6e"; S_PIN="6d9706e2"; F_PIN="0102bda6"; R_PIN="f62a924a"
TAG="# S1376_LAB_STAFF_PUSH"
LINE="*/2 * * * * [ -e $LAB/_off/PUSH_OFF ] || (cd /tmp && TZ=Asia/Kolkata flock -n /tmp/s1376_push.lock $VPY -B $FIN/lab_staff_push.py push >> $LAB/staff_push.log 2>&1) $TAG"
WALK_MIN="${WALK_MIN:-7}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1376_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
CRONB="$DEPLOY/crontab_before_S1376_$STAMP.txt"
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="finance/$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
cronn() { $CRON -l 2>/dev/null | grep -cF "$TAG"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:8106/finance/healthz"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 20 -w '%{http_code}' -H "X-Finance-Cron: $TOK" "http://127.0.0.1:8106$1"; fi; }
labpost() { if [ -n "${LABPOST_CMD:-}" ]; then $LABPOST_CMD "$1"; else curl -s -o /dev/null -m 20 -w '%{http_code}' -X POST -H 'Content-Type: application/json' --data '{}' "http://127.0.0.1:8106$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$SVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$FIN/.lab_staff_fast.py.s1376" "$FIN/.lab_staff_push.py.s1376"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  FIN="$FIN" LAB="$LAB" SYSTEMCTL="$SYSTEMCTL" SVC="$SVC" CRONTAB_CMD="$CRON" bash "$KDIR/undo_s1376.sh" 2>&1 | sed 's/^/   /'
  say "   finance $(wait200) . cron line $(cronn). Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
walk() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 300 "$FPY" -W ignore -B "$KDIR/$1.py" "$2" "$3" "$KDIR/agent/lab_agent.py" 2>&1); }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for f in lab_staff_fast.py lab_staff_push.py; do [ "$(m5 "$KDIR/to/$f")" = "$(to_of $f)" ] || { say "!! [1/6] the kit's $f is not at its TO pin - nothing installed"; exit 1; }; done
if [ "$(m5 "$FIN/lab_staff_fast.py")" = "$(to_of lab_staff_fast.py)" ] && [ "$(m5 "$FIN/lab_staff_push.py")" = "$(to_of lab_staff_push.py)" ] && [ "$(cronn)" = 1 ]; then
  say "$KIT: ALREADY INSTALLED."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
[ "$(m5 "$FIN/lab_staff_fast.py" | cut -c1-8)" = "$FROM_FAST" ] || stop "!! [2/6] $FIN/lab_staff_fast.py is $(m5 "$FIN/lab_staff_fast.py" | cut -c1-8), not $FROM_FAST (S1368) - STOP, nothing installed. Tell Claude."
[ "$(m5 "$KDIR/was/lab_staff_fast.py")" = "$(m5 "$FIN/lab_staff_fast.py")" ] || stop "!! [2/6] the kit's was/lab_staff_fast.py is not the live file - nothing installed"
[ -e "$FIN/lab_staff_push.py" ] && stop "!! [2/6] $FIN/lab_staff_push.py already exists ($(m5 "$FIN/lab_staff_push.py" | cut -c1-8)) - STOP, nothing installed. Tell Claude."
[ "$(cronn)" = 0 ] || stop "!! [2/6] the crontab already holds a $TAG line - STOP, nothing installed. Tell Claude."
case "$(m5 "$FIN/lab_door.py" | cut -c1-8)" in "$DOOR_PIN"|"$DOOR_PIN2") ;; *) stop "!! [2/6] $FIN/lab_door.py is not at $DOOR_PIN or $DOOR_PIN2 (S1377) - STOP, nothing installed. Tell Claude.";; esac
for p in "lab_activity.py $ACT_PIN" "lab_alerts.py $A_PIN" "lab_journey.py $J_PIN" "lab_journey_web.py $W_PIN" "lab_bhawna.py $B_PIN" "lab_collect.py $C_PIN" "lab_masters_page.py $M_PIN" "lab_centre.py $S_PIN" "lab_fast.py $F_PIN"; do set -- $p
  [ "$(m5 "$FIN/$1" | cut -c1-8)" = "$2" ] || stop "!! [2/6] $FIN/$1 is not at $2 - STOP, nothing installed. Tell Claude."; done
[ "$(m5 "$LAB/lab_reader.py" | cut -c1-8)" = "$R_PIN" ] || stop "!! [2/6] $LAB/lab_reader.py is not at $R_PIN (S1317) - STOP, nothing installed. Tell Claude."
[ -x "$VPY" ] || stop "!! [2/6] the cron's python $VPY is not there - nothing installed"
TOK=$("$SYSTEMCTL" show -p Environment "$SVC" 2>/dev/null | tr ' ' '\n' | sed -n 's/^FINANCE_CRON_TOKEN=//p')
[ -n "$TOK" ] || [ -n "${DOOR_CMD:-}" ] || stop "!! [2/6] the finance service's cron token could not be read - nothing installed. Tell Claude."
f0=$(hz); [ "$f0" = 200 ] || stop "!! [2/6] finance answers $f0 before the install - nothing installed"
mkdir -p "$SCR/live" "$SCR/was" && \cp -p "$FIN"/lab_*.py "$SCR/live/" && \cp -p "$LAB/lab_reader.py" "$SCR/live/" && \cp -p "$KDIR"/to/*.py "$SCR/live/" \
  && \cp -p "$FIN/lab_door.py" "$KDIR/was/lab_staff_fast.py" "$SCR/was/" || stop "!! [2/6] could not lay out the walk folders"
EARLIER="${EARLIER_ONLY:-walk_s1368 walk_s1363 walk_s1351 walk_s1350 walk_s1348 walk_s1345 walk_s1342 walk_s1341 walk_s1336 walk_s1334 walk_s1330 walk_s1329 walk_s1311 walk_s1304 walk_s1291 walk_s1293 walk_s1295 walk_s1297 walk_s1301 walk_s1302 walk_s1303 walk_s1312 walk_s1317}"
for f in to/lab_staff_fast.py to/lab_staff_push.py agent/lab_agent.py walk_s1376.py $(for w in $EARLIER; do echo $w.py; done); do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$FPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile - nothing installed"; done
say "[2/6] lab_staff_fast $FROM_FAST; lab_staff_push not yet there; no $TAG line; lab_door $(m5 "$FIN/lab_door.py" | cut -c1-8) . lab_activity $ACT_PIN . lab_alerts $A_PIN . lab_journey $J_PIN . lab_journey_web $W_PIN . lab_bhawna $B_PIN . lab_collect $C_PIN . lab_masters_page $M_PIN . lab_centre $S_PIN . lab_fast $F_PIN . lab_reader $R_PIN; finance $f0; the kit compiles"
mkdir -p "$SCR/to" && \cp -p "$FIN/lab_door.py" "$KDIR"/to/*.py "$SCR/to/" || stop "!! [2/6] could not lay out the walk folder"
W1=$(walk walk_s1376 "$SCR/to" "$FIN"); R1=$(echo "$W1" | tail -1)
case "$R1" in "WALK "*) a=${R1#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ] || { echo "$W1" | grep -E "^RED" | head -8 | cut -c1-260; stop "!! [3/6] the walk: $R1 - nothing installed"; };;
  *) echo "$W1" | tail -4 | cut -c1-220; stop "!! [3/6] the walk did not finish: $R1 - nothing installed";; esac
W0=$(walk walk_s1376 "$SCR/was" "$FIN" | tail -1)
case "$W0" in "WALK "*) a=${W0#WALK }; [ "${a%/*}" != "${a#*/}" ] || stop "!! [3/6] the walk is green on the OLD files too ($W0) - it proves nothing; nothing installed";; *) ;; esac
for RW in $EARLIER; do
  RR=$(walk $RW "$SCR/live" "$SCR/live" | tail -1)
  case "$RR" in "WALK "*) a=${RR#WALK }; [ "${a%/*}" = "${a#*/}" ] || stop "!! [3/6] the earlier walk $RW on the new files: $RR - nothing installed";; *) stop "!! [3/6] the earlier walk $RW did not finish: $RR - nothing installed";; esac
  say "      the earlier walk $RW on the new files: $RR"; done
say "[3/6] the walk through the real mount on a made-up lab.db: $R1 (the old files: $W0)"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walks green; NOTHING written"; exit 0; fi
$CRON -l > "$CRONB" 2>/dev/null; [ -s "$CRONB" ] || stop "!! [4/6] could not save the crontab - nothing placed"
PLACING=1
cp -p "$FIN/lab_staff_fast.py" "$FIN/lab_staff_fast.py.bak_S1376_$FROM_FAST" || restore "the backup of lab_staff_fast.py"
for f in lab_staff_fast.py lab_staff_push.py; do
  tmp="$FIN/.$f.s1376"
  { cat "$KDIR/to/$f" > "$tmp" && chmod --reference="$FIN/lab_door.py" "$tmp" && chown --reference="$FIN/lab_door.py" "$tmp" && mv -f "$tmp" "$FIN/$f"; } || restore "placing $f"
  [ "$(m5 "$FIN/$f")" = "$(to_of $f)" ] || restore "the read back of $f"; done
{ grep -vF "$TAG" "$CRONB"; echo "$LINE"; } > "$SCR/cron.new" && $CRON "$SCR/cron.new" && [ "$(cronn)" = 1 ] || restore "the cron line"
rm -f "$LAB/cache/staff/core.json"
T0=$(date +%s); "$SYSTEMCTL" restart "$SVC" || restore "the restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
d1=$(door /finance/lab/api/staff_home); d2=$(door /finance/lab/activity); d3=$(door /finance/lab/alerts); d4=$(labpost /finance/api/lab/heartbeat)
[ "$d1$d2$d3" = 403403403 ] || restore "the pages answer $d1/$d2/$d3 to an unsigned caller (403 wanted)"
[ "$d4" = 401 ] || restore "the lab PC's door answers $d4 to an unsigned heartbeat (401 wanted)"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback|is not mounted|are not mounted|NOT mounted" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
say "[4/6] 2 files placed (backup .bak_S1376_$FROM_FAST), read back; the cron line in place, every 2 minutes (crontab saved $CRONB); $SVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the card's door closed to an unsigned caller; the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
PR=$( (cd /tmp && TZ=Asia/Kolkata PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 170 "$VPY" -B "$FIN/lab_staff_push.py" push 2>&1); echo "EXIT $?")
echo "$PR" | grep -q "^EXIT 0" || restore "the first push pass did not finish: $(echo "$PR" | grep -v '^EXIT' | tail -1 | cut -c1-140)"
BR=$( (cd /tmp && TZ=Asia/Kolkata PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 170 nice -n 10 "$FPY" -B "$FIN/lab_staff_fast.py" build -v 2>&1); echo "EXIT $?")
echo "$BR" | grep -q "^EXIT 0" || restore "the card's rebuild did not finish: $(echo "$BR" | grep -v '^EXIT' | tail -1 | cut -c1-140)"
say "[5/6] the first push pass: $(echo "$PR" | grep -v '^EXIT' | tail -1 | cut -c1-110) (it only marks what is already there; nothing sent). The card rebuilt: $(echo "$BR" | grep -v '^EXIT' | tail -1 | cut -c1-140)"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1376.sh"
