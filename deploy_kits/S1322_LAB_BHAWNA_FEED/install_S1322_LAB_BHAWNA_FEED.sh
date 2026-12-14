#!/bin/bash
# =============================================================================
#  install_S1322_LAB_BHAWNA_FEED.sh . NK Pathology, session 701, 14-Dec-2026 -- his 09:39: NK's part of Dr Bhawna's new
#  portal home (the parent S697 builds the home itself and reads this).
#   /root/finance/lab_door.py   28f82c65 -> TO  one appended mount block.
#   /root/finance/lab_bhawna.py NEW            GET /finance/lab/api/bhawna_home (her lab tile's JSON) . POST
#       /finance/lab/api/bhawna_called . /finance/lab/report?k= (report check: Looks right / Ask to correct -> the lab
#       page) . the fixed green 'Portal home' bar on her lab pages. Her and the owner only. Own tables in lab.db only.
#  [3/6] walk 7/7 (the old file red) + the S1317 . S1312 . S1311 . S1308 . S1304 . S1291 . S1293 . S1295 . S1297 . S1301 .
#  S1302 . S1303 walks on the new files + the control.
#  One line (keeps running if the window closes; its output also in /root/deploy/S1322_install.log):
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1322kit && \cp -rp /root/deploy/repo/deploy_kits/S1322_LAB_BHAWNA_FEED /tmp/s1322kit && : > /root/deploy/S1322_install.log && (setsid nohup bash /tmp/s1322kit/install_S1322_LAB_BHAWNA_FEED.sh >> /root/deploy/S1322_install.log 2>&1 &) ; sleep 2 ; tail -f /root/deploy/S1322_install.log
# =============================================================================
set -u
KIT="S1322_LAB_BHAWNA_FEED"
KDIR="$(cd "$(dirname "$0")" && pwd)"
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; FPY="${FPY:-/usr/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
D_FROM="28f82c65"; R_PIN="f62a924a"; C_PIN="7e360819"; J_PIN="9e6f7f54"; W_PIN="b1cb7646"; M_PIN="c56a5a6e"
WALK_MIN="${WALK_MIN:-7}"; CONTROL_MIN="${CONTROL_MIN:-8}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1322_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:8106/finance/healthz"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 20 -w '%{http_code}' -H "X-Finance-Cron: $TOK" "http://127.0.0.1:8106$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$SVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$FIN/.lab_door.py.s1322" "$FIN/.lab_bhawna.py.s1322"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  FIN="$FIN" SYSTEMCTL="$SYSTEMCTL" SVC="$SVC" bash "$KDIR/undo_s1322.sh" 2>&1 | sed 's/^/   /'
  say "   finance $(wait200). Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
place() { # $1 kit file, $2 target, $3 pin name, $4 reference file for mode/owner
  local tmp; tmp="$(dirname "$2")/.$1.s1322"
  { cat "$KDIR/to/$1" > "$tmp" && chmod --reference="$4" "$tmp" && chown --reference="$4" "$tmp" && mv -f "$tmp" "$2"; } || restore "placing $1"
  [ "$(m5 "$2")" = "$(to_of "$3")" ] || restore "the read back of $1"; }
walk() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 300 "$FPY" -W ignore -B "$KDIR/$1.py" "$2" "$FIN" 2>&1); }
walkA() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 300 "$FPY" -W ignore -B "$KDIR/$1.py" "$2" "$FIN" "$KDIR/agent/lab_agent.py" 2>&1); }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
[ "$(m5 "$KDIR/to/lab_door.py")" = "$(to_of finance/lab_door.py)" ] && [ "$(m5 "$KDIR/to/lab_bhawna.py")" = "$(to_of finance/lab_bhawna.py)" ] \
  || { say "!! [1/6] the kit's files are not at their TO pins - nothing installed"; exit 1; }
if [ "$(m5 "$FIN/lab_door.py")" = "$(to_of finance/lab_door.py)" ] && [ "$(m5 "$FIN/lab_bhawna.py")" = "$(to_of finance/lab_bhawna.py)" ]; then
  say "$KIT: ALREADY INSTALLED."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
[ "$(m5 "$FIN/lab_door.py" | cut -c1-8)" = "$D_FROM" ] || stop "!! [2/6] $FIN/lab_door.py is $(m5 "$FIN/lab_door.py" | cut -c1-8), not $D_FROM - STOP, nothing installed. Tell Claude."
[ "$(m5 "$KDIR/was/lab_door.py")" = "$(m5 "$FIN/lab_door.py")" ] || stop "!! [2/6] the kit's was/lab_door.py is not the live file - nothing installed"
[ ! -e "$FIN/lab_bhawna.py" ] || stop "!! [2/6] $FIN/lab_bhawna.py is already there ($(m5 "$FIN/lab_bhawna.py" | cut -c1-8)) - STOP, nothing installed. Tell Claude."
for p in "lab_collect.py $C_PIN" "lab_journey.py $J_PIN" "lab_journey_web.py $W_PIN" "lab_masters_page.py $M_PIN"; do set -- $p
  [ "$(m5 "$FIN/$1" | cut -c1-8)" = "$2" ] || stop "!! [2/6] $FIN/$1 is not at $2 - STOP, nothing installed. Tell Claude."; done
[ "$(m5 "$LAB/lab_reader.py" | cut -c1-8)" = "$R_PIN" ] || stop "!! [2/6] $LAB/lab_reader.py is not at $R_PIN (S1317) - STOP, nothing installed. Tell Claude."
[ -s "$LAB/lab.db" ] || stop "!! [2/6] $LAB/lab.db is not there - STOP, nothing installed. Tell Claude."
TOK=$("$SYSTEMCTL" show -p Environment "$SVC" 2>/dev/null | tr ' ' '\n' | sed -n 's/^FINANCE_CRON_TOKEN=//p')
[ -n "$TOK" ] || [ -n "${DOOR_CMD:-}" ] || stop "!! [2/6] the finance service's cron token could not be read - nothing installed. Tell Claude."
f0=$(hz); [ "$f0" = 200 ] || stop "!! [2/6] finance answers $f0 before the install - nothing installed"
mkdir -p "$SCR/live" && \cp -p "$LAB/lab_reader.py" "$SCR/live/" && \cp -p "$KDIR"/to/*.py "$SCR/live/" || stop "!! [2/6] could not lay out the walk folder"
for f in to/lab_door.py to/lab_bhawna.py agent/lab_agent.py walk_s1322.py control_s1322.py walk_s1317.py walk_s1312.py walk_s1311.py walk_s1308.py walk_s1304.py walk_s1303.py walk_s1302.py walk_s1291.py walk_s1293.py walk_s1295.py walk_s1297.py walk_s1301.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$FPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile - nothing installed"; done
say "[2/6] lab_door.py at $D_FROM, lab_bhawna.py not there yet; lab_collect $C_PIN . lab_journey $J_PIN . lab_journey_web $W_PIN . lab_masters_page $M_PIN . lab_reader $R_PIN; lab.db there; finance $f0; the kit compiles"
W1=$(walk walk_s1322 "$KDIR/to"); R1=$(echo "$W1" | tail -1)
case "$R1" in "WALK "*) a=${R1#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ] || { echo "$W1" | grep -E "^RED" | head -8 | cut -c1-260; stop "!! [3/6] the walk: $R1 - nothing installed"; };;
  *) echo "$W1" | tail -4 | cut -c1-220; stop "!! [3/6] the walk did not finish: $R1 - nothing installed";; esac
W0=$(walk walk_s1322 "$KDIR/was" | tail -1)
case "$W0" in "WALK "*) a=${W0#WALK }; [ "${a%/*}" != "${a#*/}" ] || stop "!! [3/6] the walk is green on the OLD file too ($W0) - it proves nothing; nothing installed";; *) ;; esac
for RW in walk_s1317 walk_s1312; do RR=$(walkA $RW "$SCR/live" | tail -1)
  case "$RR" in "WALK "*) a=${RR#WALK }; [ "${a%/*}" = "${a#*/}" ] || stop "!! [3/6] the earlier walk $RW on the new files: $RR - nothing installed";; *) stop "!! [3/6] the earlier walk $RW did not finish: $RR - nothing installed";; esac
  say "      the earlier walk $RW on the new files: $RR"; done
for RW in walk_s1311 walk_s1308 walk_s1304 walk_s1291 walk_s1293 walk_s1295 walk_s1297 walk_s1301 walk_s1302 walk_s1303; do
  RR=$(walk $RW "$SCR/live" | tail -1)
  case "$RR" in "WALK "*) a=${RR#WALK }; [ "${a%/*}" = "${a#*/}" ] || stop "!! [3/6] the earlier walk $RW on the new files: $RR - nothing installed";; *) stop "!! [3/6] the earlier walk $RW did not finish: $RR - nothing installed";; esac
  say "      the earlier walk $RW on the new files: $RR"; done
C1=$(cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 1500 "$FPY" -W ignore -B "$KDIR/control_s1322.py" "$KDIR/to" "$FIN" 2>&1); RC=$(echo "$C1" | tail -1)
case "$RC" in "CONTROL "*) a=${RC#CONTROL }; a=${a% red}; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$CONTROL_MIN" ] || { echo "$C1" | grep -v "^RED " | head -6; stop "!! [3/6] the control: $RC - nothing installed"; };;
  *) echo "$C1" | tail -3 | cut -c1-220; stop "!! [3/6] the control did not finish - nothing installed";; esac
say "[3/6] the walk through the real mount on a made-up lab.db: $R1 (the old file: $W0); the control: ${RC#CONTROL }"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
PLACING=1
cp -p "$FIN/lab_door.py" "$FIN/lab_door.py.bak_S1322_$D_FROM" || restore "the backup of lab_door.py"
place lab_bhawna.py "$FIN/lab_bhawna.py" finance/lab_bhawna.py "$FIN/lab_collect.py"
place lab_door.py "$FIN/lab_door.py" finance/lab_door.py "$FIN/lab_door.py"
T0=$(date +%s); "$SYSTEMCTL" restart "$SVC" || restore "the restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
d1=$(door /finance/lab/api/bhawna_home); d2=$(door /finance/lab/report); d3=$(door /finance/lab/desk); d4=$(door /finance/lab/c)
[ "$d1$d2$d3$d4" = 403403403403 ] || restore "the pages answer $d1/$d2/$d3/$d4 to an unsigned caller (403 wanted)"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback|is not mounted|are not mounted" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
say "[4/6] lab_bhawna.py and lab_door.py placed (backup .bak_S1322_$D_FROM), read back; $SVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the feed mounted and closed to an unsigned caller; the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
say "[5/6] nothing to read on the live data: Claude reads her feed from your login"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1322.sh"
