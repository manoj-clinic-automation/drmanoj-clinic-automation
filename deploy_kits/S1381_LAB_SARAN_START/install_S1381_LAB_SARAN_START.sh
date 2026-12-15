#!/bin/bash
# =============================================================================
#  install_S1381_LAB_SARAN_START.sh . NK Pathology, session 709, 15-Dec-2026 -- his word 18:27 "saran from sept" (F-2181):
#   /root/finance/lab_centre.py   6d9706e2 (S1350) -> TO   (Saran's account starts at the setting lab.saran.start; 2026-09
#                                                          when the setting is absent; Jan-Aug not carried)
#   setting (finance.db, NK's own key): lab.saran.start = 2026-09
#  [3/6] walk_s1381 6/6 (the old file red) + every earlier lab walk on the new files.
# =============================================================================
set -u
KIT="S1381_LAB_SARAN_START"
KDIR="$(cd "$(dirname "$0")" && pwd)"
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; FPY="${FPY:-/usr/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
FROM_C="6d9706e2"; DOOR_PIN="35489ace"; HF_PIN="563f8aac"; ACT_PIN="d1d37bb0"; A_PIN="2b0daa4d"; J_PIN="6d6dc31d"; W_PIN="77575517"
B_PIN="b0d604b6"; COL_PIN="7e360819"; M_PIN="c56a5a6e"; F_PIN="0102bda6"; R_PIN="f62a924a"; SF_PIN="9e28a85a"; SP_PIN="dd2bee0f"
WALK_MIN="${WALK_MIN:-6}"; SETV="2026-09"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1381_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="finance/$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:8106/finance/healthz"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 20 -w '%{http_code}' "http://127.0.0.1:8106$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$SVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$FIN/.lab_centre.py.s1381"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  FIN="$FIN" FPY="$FPY" SYSTEMCTL="$SYSTEMCTL" SVC="$SVC" bash "$KDIR/undo_s1381.sh" 2>&1 | sed 's/^/   /'
  say "   finance $(wait200). Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
walk() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 300 "$FPY" -W ignore -B "$KDIR/$1.py" "$2" "$3" "$KDIR/agent/lab_agent.py" 2>&1); }
inlist() { case " $2 " in *" $1 "*) return 0;; *) return 1;; esac; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
getset() { "$FPY" -c "import sqlite3,sys; c=sqlite3.connect('file:'+sys.argv[1]+'?mode=ro', uri=True, timeout=60); r=c.execute(\"SELECT value FROM setting WHERE key='lab.saran.start'\").fetchone(); print(r[0] if r else '')" "$FIN/finance.db" 2>/dev/null; }
[ "$(m5 "$KDIR/to/lab_centre.py")" = "$(to_of lab_centre.py)" ] || { say "!! [1/6] the kit's lab_centre.py is not at its TO pin - nothing installed"; exit 1; }
if [ "$(m5 "$FIN/lab_centre.py")" = "$(to_of lab_centre.py)" ] && [ "$(getset)" = "$SETV" ]; then
  say "$KIT: ALREADY INSTALLED."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
else for _t in $(seq 1 40); do mkdir "$LOCK" 2>/dev/null && { TOOK_LOCK=1; break; }; sleep 15; done
  [ "$TOOK_LOCK" = 1 ] || { say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; }
  echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"; fi
[ "$(m5 "$FIN/lab_centre.py" | cut -c1-8)" = "$FROM_C" ] || stop "!! [2/6] $FIN/lab_centre.py is $(m5 "$FIN/lab_centre.py" | cut -c1-8), not $FROM_C (S1350) - STOP, nothing installed. Tell Claude."
[ "$(m5 "$KDIR/was/lab_centre.py")" = "$(m5 "$FIN/lab_centre.py")" ] || stop "!! [2/6] the kit's was/lab_centre.py is not the live file - nothing installed"
for p in "lab_door.py $DOOR_PIN" "lab_html_fix.py $HF_PIN" "lab_activity.py $ACT_PIN" "lab_alerts.py $A_PIN" "lab_journey.py $J_PIN" "lab_journey_web.py $W_PIN" "lab_bhawna.py $B_PIN" "lab_collect.py $COL_PIN" "lab_masters_page.py $M_PIN" "lab_fast.py $F_PIN" "lab_staff_fast.py $SF_PIN" "lab_staff_push.py $SP_PIN"; do set -- $p
  [ "$(m5 "$FIN/$1" | cut -c1-8)" = "$2" ] || stop "!! [2/6] $FIN/$1 is not at $2 - STOP, nothing installed. Tell Claude."; done
[ -f "$FIN/finance.db" ] || stop "!! [2/6] $FIN/finance.db is not there - nothing installed"
SET0="$(getset)"
[ "$(m5 "$LAB/lab_reader.py" | cut -c1-8)" = "$R_PIN" ] || stop "!! [2/6] $LAB/lab_reader.py is not at $R_PIN (S1317) - STOP, nothing installed. Tell Claude."
f0=$(hz); [ "$f0" = 200 ] || stop "!! [2/6] finance answers $f0 before the install - nothing installed"
mkdir -p "$SCR/live" "$SCR/was" "$SCR/to" && \cp -p "$FIN"/lab_*.py "$SCR/live/" && \cp -p "$LAB/lab_reader.py" "$SCR/live/" && \cp -p "$KDIR"/to/*.py "$SCR/live/" \
  && \cp -p "$KDIR"/to/*.py "$SCR/to/" && \cp -p "$KDIR/was/lab_centre.py" "$SCR/was/" || stop "!! [2/6] could not lay out the walk folders"
EARLIER="${EARLIER_ONLY:-walk_s1377 walk_s1376 walk_s1368 walk_s1363 walk_s1351 walk_s1350 walk_s1348 walk_s1345 walk_s1342 walk_s1341 walk_s1336 walk_s1334 walk_s1330 walk_s1329 walk_s1311 walk_s1304 walk_s1291 walk_s1293 walk_s1295 walk_s1297 walk_s1301 walk_s1302 walk_s1303 walk_s1312 walk_s1317}"
for f in to/lab_centre.py agent/lab_agent.py walk_s1381.py $(for w in $EARLIER; do echo $w.py; done); do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$FPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile - nothing installed"; done
say "[2/6] lab_centre $FROM_C; the other lab files at their pins (lab_door $DOOR_PIN . lab_staff_fast $SF_PIN . lab_staff_push $SP_PIN); lab.saran.start now '${SET0:-none}'; finance $f0; the kit compiles"
W1=$(walk walk_s1381 "$SCR/to" "$FIN"); R1=$(echo "$W1" | tail -1)
case "$R1" in "WALK "*) a=${R1#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ] || { echo "$W1" | grep -E "^RED" | head -8 | cut -c1-260; stop "!! [3/6] the walk: $R1 - nothing installed"; };;
  *) echo "$W1" | tail -4 | cut -c1-220; stop "!! [3/6] the walk did not finish: $R1 - nothing installed";; esac
W0=$(walk walk_s1381 "$SCR/was" "$FIN" | tail -1)
case "$W0" in "WALK "*) a=${W0#WALK }; [ "${a%/*}" != "${a#*/}" ] || stop "!! [3/6] the walk is green on the OLD file too ($W0) - it proves nothing; nothing installed";; *) ;; esac
for RW in $EARLIER; do
  RR=$(walk $RW "$SCR/live" "$SCR/live" | tail -1)
  case "$RR" in "WALK "*) a=${RR#WALK }; [ "${a%/*}" = "${a#*/}" ] || stop "!! [3/6] the earlier walk $RW on the new files: $RR - nothing installed";; *) stop "!! [3/6] the earlier walk $RW did not finish: $RR - nothing installed";; esac
  say "      the earlier walk $RW on the new files: $RR"; done
say "[3/6] the walk through the real mount on a made-up lab.db: $R1 (the old file: $W0)"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walks green; NOTHING written"; exit 0; fi
PLACING=1
cp -p "$FIN/lab_centre.py" "$FIN/lab_centre.py.bak_S1381_$FROM_C" || restore "the backup of lab_centre.py"
tmp="$FIN/.lab_centre.py.s1381"
{ cat "$KDIR/to/lab_centre.py" > "$tmp" && chmod --reference="$FIN/lab_journey_web.py" "$tmp" && chown --reference="$FIN/lab_journey_web.py" "$tmp" && mv -f "$tmp" "$FIN/lab_centre.py"; } || restore "placing lab_centre.py"
[ "$(m5 "$FIN/lab_centre.py")" = "$(to_of lab_centre.py)" ] || restore "the read back of lab_centre.py"
"$FPY" -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1], timeout=60); c.execute(\"DELETE FROM setting WHERE key='lab.saran.start'\"); c.execute(\"INSERT INTO setting (key, value) VALUES ('lab.saran.start', ?)\", (sys.argv[2],)); c.commit()" "$FIN/finance.db" "$SETV" || restore "the setting"
[ "$(getset)" = "$SETV" ] || restore "the read back of the setting"
T0=$(date +%s); "$SYSTEMCTL" restart "$SVC" || restore "the restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
d1=$(door /finance/lab/centre/saran); d2=$(door /finance/lab/activity); d3=$(door /finance/lab/api/staff_home)
for dd in $d1 $d2 $d3; do case "$dd" in 302|401|403) ;; *) restore "the pages answer $d1/$d2/$d3 to an unsigned caller (closed wanted)";; esac; done
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback|is not mounted|are not mounted|NOT mounted" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
say "[4/6] lab_centre.py placed (backup .bak_S1381_$FROM_C), read back; lab.saran.start = $(getset) (was '${SET0:-none}'); $SVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the pages closed to an unsigned caller ($d1/$d2/$d3); the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
PR=$( (cd /tmp && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 60 "$FPY" -B -c "import sys; sys.path.insert(0, '$FIN'); import lab_centre as C; assert C.START == '2026-09' and C.start() == '2026-09'; print('the placed lab_centre starts at', C.start())" 2>&1); echo "EXIT $?")
echo "$PR" | grep -q "^EXIT 0" || restore "the placed file's own check: $(echo "$PR" | grep -v '^EXIT' | tail -1 | cut -c1-140)"
say "[5/6] $(echo "$PR" | grep -v '^EXIT' | tail -1)"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1381.sh"
