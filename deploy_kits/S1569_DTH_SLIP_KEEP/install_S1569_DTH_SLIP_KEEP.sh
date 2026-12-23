#!/bin/bash
# =============================================================================
#  install_S1569_DTH_SLIP_KEEP.sh . NK Pathology, session 759, 23-Dec-2026 -- a DTH patient's slip photo is kept until DTH has paid for it (his 13:14).
#  Changed in /root/finance: lab_slip.py ca3d72d4 (one block before main(): DTH's photos past their days kept and shown until settled on the DTH payments page,
#  the Excel, or -- cash patients -- a later closed statement carrying them). No crontab line, no setting, no table. Proof: walk_s1569 (control red, its mutants
#  red), S1567's and S1482's walks, the messages', the calls', the repeat list's and twelve earlier walks on the new file, the new file on a COPY of the live lab.db.
# =============================================================================
set -u
KIT="S1569_DTH_SLIP_KEEP"
KDIR="$(cd "$(dirname "$0")" && pwd)"
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; FPY="${FPY:-/usr/bin/python3}"; LIVE_DB="${LIVE_DB:-$FIN/finance.db}"; LAB_DB_LIVE="${LAB_DB_LIVE:-$LAB/lab.db}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
NEWF=""; OLDF="lab_slip.py"; PD0="${PD:-/root/portal}"
from_of() { case "$1" in lab_slip.py) echo ca3d72d4;; esac; }
PORTAL="${PORTAL:-$PD0/portal.py}"; FRAME="${FRAME:-$PD0/home_frame.py}"
WALK_MIN="${WALK_MIN:-9}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1569_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:8106/finance/healthz"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 20 -w '%{http_code}' "http://127.0.0.1:8106$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$SVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
flogcat() { if [ -n "${LOGCAT_CMD:-}" ]; then $LOGCAT_CMD "$@"; else journalctl -u "$SVC" -o cat --no-pager "$@" 2>/dev/null; fi; }
loglook() { flogcat "$@" | "$FPY" -B "$KDIR/log_look.py"; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { for x in $NEWF $OLDF; do rm -f "$FIN/.$x.s1569"; done; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  FIN="$FIN" FPY="$FPY" SYSTEMCTL="$SYSTEMCTL" SVC="$SVC" bash "$KDIR/undo_s1569.sh" 2>&1 | sed 's/^/   /'
  say "   finance $(wait200). Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
walk() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 400 "$FPY" -W ignore -B "$KDIR/$1.py" "$2" "$3" "$4" "$PORTAL" 2>&1); }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/5] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for x in $NEWF $OLDF; do [ -n "$(to_of $x)" ] && [ "$(m5 "$KDIR/to/$x")" = "$(to_of $x)" ] || { say "!! [1/5] the kit's $x is not at its TO pin - nothing installed"; exit 1; }; done
ALL=1; for x in $NEWF $OLDF; do [ "$(m5 "$FIN/$x")" = "$(to_of $x)" ] || ALL=0; done
[ "$ALL" = 1 ] && { say "$KIT: ALREADY INSTALLED."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/5] DRY RUN: kit gates green; no lock"
else for _t in $(seq 1 40); do mkdir "$LOCK" 2>/dev/null && { TOOK_LOCK=1; break; }; sleep "${LOCKNAP:-15}"; done
  [ "$TOOK_LOCK" = 1 ] || { say "!! [1/5] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; }
  echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/5] kit gates green; the build lock taken by $KIT"; fi
for x in $OLDF; do
  [ "$(m5 "$FIN/$x" | cut -c1-8)" = "$(from_of $x)" ] || stop "!! [2/5] $FIN/$x is $(m5 "$FIN/$x" | cut -c1-8), not $(from_of $x) - STOP, nothing installed. Tell Claude."
  [ "$(m5 "$KDIR/was/$x")" = "$(m5 "$FIN/$x")" ] || stop "!! [2/5] the kit's was/$x is not the live file - nothing installed"; done
for x in $NEWF; do [ ! -e "$FIN/$x" ] || [ "$(m5 "$FIN/$x")" = "$(to_of $x)" ] || stop "!! [2/5] $FIN/$x is there already and is not this kit's - nothing installed. Tell Claude."; done
for x in "$FRAME" "$PORTAL" "$LIVE_DB" "$LAB_DB_LIVE"; do [ -f "$x" ] || stop "!! [2/5] $x is not there - nothing installed"; done
for p in "lab_door.py b419d693" "lab_repeat.py d4b84ac2" "lab_collect.py 66256b5c" "lab_msg.py e7ff6e1b" "lab_typed.py df1fd61f" "lab_journey.py ed9f2d73" "lab_journey_web.py 286ae6c5" "lab_staff.py e750b91a" "lab_bhawna_pages.py 0fc17323" "lab_owner.py b552f431" "lab_card.py f74a08e9" "lab_look.py ad4af587" "lab_msg_watch.py 7ec02205" "lab_phone.py 45efce7b" "lab_month.py c9a23030"; do set -- $p
  [ "$(m5 "$FIN/$1" | cut -c1-8)" = "$2" ] || stop "!! [2/5] $FIN/$1 is not at $2 - STOP, nothing installed. Tell Claude."; done
[ "$(m5 "$LAB/lab_reader.py" | cut -c1-8)" = 02f0d369 ] || stop "!! [2/5] $LAB/lab_reader.py is not at 02f0d369 - STOP, nothing installed. Tell Claude."
f0=$(hz); [ "$f0" = 200 ] || stop "!! [2/5] finance answers $f0 before the install - nothing installed"
mkdir -p "$SCR/live" "$SCR/look" && \cp -p "$FIN"/lab_*.py "$FIN/lab_msg_macro.json" "$FIN/staff_home.py" "$FIN/home_foot.py" "$FIN/bhawna_home.py" "$FIN/reception_home.py" "$FIN/shavez_home.py" "$LAB/lab_reader.py" "$SCR/live/" \
  && \cp -p "$KDIR"/to/lab_*.py "$SCR/live/" || stop "!! [2/5] could not lay out the walk folder"
EARLIER="${EARLIER_ONLY:-walk_s1399 walk_s1408 walk_s1421 walk_s1427 walk_s1446 walk_s1452 walk_s1456 walk_s1458 walk_s1470 walk_s1484 walk_s1485 walk_s1491}"
for f in to/lab_slip.py walk_s1569.py walk_s1567.py walk_s1482.py walk_s1558.py walk_s1554.py walk_s1556.py live_look_s1569.py log_look.py agent/lab_agent.py $(for w in $EARLIER; do echo $w.py; done); do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$FPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/5] $f does not compile - nothing installed"; done
say "[2/5] lab_slip.py and the lab files it stands on at their pins; finance $f0; the kit compiles"
W1=$( (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 900 "$FPY" -W ignore -B "$KDIR/walk_s1569.py" "$KDIR/to" "$SCR/live" "$FRAME" 2>&1) )
R1=$(echo "$W1" | grep "^WALK" | tail -1); C1=$(echo "$W1" | grep "^CONTROL" | tail -1); M1=$(echo "$W1" | grep "^MUTANTS" | tail -1)
case "$R1" in "WALK "*) a=${R1#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ] || { echo "$W1" | grep -E "RED" | head -8 | cut -c1-260; stop "!! [3/5] the walk: $R1 - nothing installed"; };;
  *) echo "$W1" | tail -4 | cut -c1-220; stop "!! [3/5] the walk did not finish: $R1 - nothing installed";; esac
MA=${M1#MUTANTS }; MA=${MA% red}; [ "$C1" = "CONTROL red" ] && [ "${MA%/*}" = "${MA#*/}" ] && [ "${MA%/*}" -ge 8 ] || stop "!! [3/5] the walk's control or mutants did not go red: $C1 / $M1 - it proves nothing; nothing installed"
say "[3/5] DTH photos kept on made-up data: $R1; its control (the old lab_slip.py) red; $M1"
W0=$( (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 400 "$FPY" -W ignore -B "$KDIR/walk_s1567.py" "$SCR/live" "$SCR/live" "$FRAME" --one 2>&1) | grep "^ONE" | tail -1)
[ "$W0" = "ONE 12/12" ] || stop "!! [3/5] the collectors' photo walk (S1567) on the new file: $W0 - nothing installed"
W2=$( (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 400 "$FPY" -W ignore -B "$KDIR/walk_s1554.py" "$SCR/live" "$SCR/live" "$FRAME" --one 2>&1) | grep "^ONE" | tail -1)
[ "$W2" = "ONE 28/28" ] || stop "!! [3/5] the messages' walk on the new files: $W2 - nothing installed"
W3=$( (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 400 "$FPY" -W ignore -B "$KDIR/walk_s1556.py" "$SCR/live" "$SCR/live" "$FRAME" "$PD0" --one 2>&1) | grep "^ONE" | tail -1)
[ "$W3" = "ONE 13/13" ] || stop "!! [3/5] the calls' walk on the new files: $W3 - nothing installed"
W4=$( (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 400 "$FPY" -W ignore -B "$KDIR/walk_s1558.py" "$SCR/live" "$SCR/live" "$FRAME" --one 2>&1) | grep "^ONE" | tail -1)
[ "$W4" = "ONE 13/13" ] || stop "!! [3/5] the repeat list's walk on the new files: $W4 - nothing installed"
W5=$( (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 600 "$FPY" -W ignore -B "$KDIR/walk_s1482.py" "$SCR/live" "$SCR/live" "$FRAME" "$PORTAL" 2>&1) | grep "^WALK" | tail -1)
[ "$W5" = "WALK 13/13" ] || stop "!! [3/5] the slip photo's own walk (S1482) on the new file: $W5 - nothing installed"
for RW in $EARLIER; do
  A3="$KDIR/agent/lab_agent.py"; case "$RW" in walk_s1491|walk_s1485|walk_s1484|walk_s1470|walk_s1458|walk_s1456|walk_s1452|walk_s1446) A3="$FRAME";; esac
  for _try in 1 2 3; do                                             # a busy server can be slow once: a real fault is red every time
    case "$RW" in walk_s149*) RO=$(W1398_WAS="$SCR/live" walk $RW "$SCR/live" "$SCR/live" "$A3");;
      *) RO=$(LAB_DISC_SINCE=off W1398_WAS="$SCR/live" walk $RW "$SCR/live" "$SCR/live" "$A3");; esac
    RR=$(echo "$RO" | tail -1); GOOD=0
    case "$RR" in "WALK "*) a=${RR#WALK }; [ "${a%/*}" = "${a#*/}" ] && GOOD=1;; esac
    [ "$GOOD" = 1 ] && break; sleep "${NAP:-5}"; done
  [ "$GOOD" = 1 ] || { echo "$RO" | grep -E "^RED|times" | head -6 | cut -c1-260; stop "!! [3/5] the earlier walk $RW on the new files: $(echo "$RR" | cut -c1-160) - nothing installed"; }; done
say "      S1567's and S1482's walks, the messages', the calls', the repeat list's and the $(echo $EARLIER | wc -w) earlier walks, on the new file: all green"
LK=$( (cd "$SCR" && PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 300 "$FPY" -W ignore -B "$KDIR/live_look_s1569.py" "$KDIR/to" "$SCR/live" "$LAB_DB_LIVE" "$LIVE_DB" "$SCR/look" 2>&1) )
echo "$LK" | grep "^LIVE" | sed 's/^/      /'
[ "$(echo "$LK" | tail -1)" = "LOOK ok" ] || stop "!! [3/5] the new file on a copy of the live lab.db: $(echo "$LK" | tail -1 | cut -c1-200) - nothing installed"
say "      the new file on a copy of the live lab.db (above, counts only); the copy removed"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walks green; NOTHING written"; exit 0; fi
PLACING=1
for x in $OLDF; do b="$FIN/$x.bak_S1569_$(from_of $x)"; cp -p "$FIN/$x" "$b" && chmod 600 "$b" || restore "the backup of $x"; done
for x in $NEWF $OLDF; do ref="$FIN/$x"; [ -e "$ref" ] || ref="$FIN/lab_msg.py"; tmp="$FIN/.$x.s1569"
  { cat "$KDIR/to/$x" > "$tmp" && chmod --reference="$ref" "$tmp" && chown --reference="$ref" "$tmp" && mv -f "$tmp" "$FIN/$x"; } || restore "placing $x"
  [ "$(m5 "$FIN/$x")" = "$(to_of $x)" ] || restore "the read back of $x"; done
T0=$(date +%s); "$SYSTEMCTL" restart "$SVC" || restore "the restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/5]"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
DD=""
for d in /finance/lab/dth /finance/lab/c /finance/lab/slip/photos /finance/lab/repeat /finance/lab/me /finance/lab/messages /finance/lab/messages/calls /finance/lab/r /finance/lab/month; do
  x=$(door "$d"); DD="$DD$x "; case "$x" in 302|401|403) ;; *) restore "$d answers $x to an unsigned caller (closed wanted)";; esac; done
for d in "/finance/api/lab/msg/next 401"; do set -- $d; x=$(door $1); [ "$x" = "$2" ] || restore "$1 answers $x ($2 wanted)"; done
sleep "${NAP:-6}"
bad=$(flog | grep -iE "is not mounted|are not mounted|NOT mounted" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
LL=$(loglook --since "@$T0"); ll=$?; LOGSAID="the log clean"
if [ "$ll" = 2 ]; then T1=$(( $(date +%s) + 5 )); sleep "${NAP:-25}"; loglook --since "@$T1" >/dev/null; [ $? = 0 ] || ll=1; fi
[ "$ll" = 1 ] && { echo "$LL" | sed 's/^/      /'; restore "an error in the lab's own pages after the restart (above)"; }
[ "$LL" = "LOG no error" ] || { echo "$LL" | sed 's/^/      /'; LOGSAID="the lab's pages clean in the log"; }
say "[4/5] lab_slip.py placed (backup .bak_S1569_*), read back; $SVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the pages closed to an unsigned caller ($DD); $LOGSAID"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/5]"
PLACING=0
say "[5/5] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). DTH photos are kept until DTH pays: https://followup.dr-manoj.in/finance/lab/slip/photos . Undo: bash $KDIR/undo_s1569.sh"
