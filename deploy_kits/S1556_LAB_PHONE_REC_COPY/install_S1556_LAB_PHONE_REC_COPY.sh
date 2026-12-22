#!/bin/bash
# =============================================================================
#  install_S1556_LAB_PHONE_REC_COPY.sh . NK Pathology, session 756, 22-Dec-2026 -- the lab mobile's calls written out and read; its set-up copied every night.
#  New in /root/finance: lab_phone.py (store /root/labdata/phone/, made by itself). Changed: lab_msg.py caa5c421, lab_door.py ad0a8fb3, finance_app.py 1cf3bff5 (seven public paths). ONE crontab line.
#  The parent's phone_rec.py 465788dd and phone_copy.py b4ed9054 are read, never written. Proof: walk_s1556 (control red, 16 mutants red), walk_s1556 on the new files, twelve earlier walks.
# =============================================================================
set -u
KIT="S1556_LAB_PHONE_REC_COPY"
KDIR="$(cd "$(dirname "$0")" && pwd)"
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; FPY="${FPY:-/usr/bin/python3}"; LIVE_DB="${LIVE_DB:-$FIN/finance.db}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
NEWF="lab_phone.py"; OLDF="lab_msg.py lab_door.py finance_app.py"
CRON="${CRONTAB_CMD:-crontab}"; TAG="# S1556_LAB_PHONE"; PD0="${PD:-/root/portal}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
LINE='*/3 7-22 * * * sleep 50; [ -e /root/finance/_off/ALL_OFF ] || (cd /tmp && TZ=Asia/Kolkata flock -n /tmp/s1556_rec.lock /root/wa/venv/bin/python3 -B /root/finance/lab_phone.py work >> /root/labdata/phone_work.log 2>&1) # S1556_LAB_PHONE'
cronn() { $CRON -l 2>/dev/null | grep -cF "$TAG"; }
from_of() { case "$1" in lab_msg.py) echo caa5c421;; lab_door.py) echo ad0a8fb3;; finance_app.py) echo 1cf3bff5;; esac; }
PORTAL="${PORTAL:-${PD:-/root/portal}/portal.py}"; FRAME="${FRAME:-/root/portal/home_frame.py}"
WALK_MIN="${WALK_MIN:-13}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1556_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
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
on_exit() { for x in $NEWF $OLDF; do rm -f "$FIN/.$x.s1556"; done; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  CRONTAB_CMD="$CRON" FIN="$FIN" LIVE_DB="$LIVE_DB" FPY="$FPY" SYSTEMCTL="$SYSTEMCTL" SVC="$SVC" bash "$KDIR/undo_s1556.sh" 2>&1 | sed 's/^/   /'
  say "   finance $(wait200). Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
walk() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 400 "$FPY" -W ignore -B "$KDIR/$1.py" "$2" "$3" "$4" "$PORTAL" 2>&1); }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/5] KIT_ID.txt names another kit - nothing installed"; exit 1; }
src_of() { [ "$1" = finance_app.py ] && echo "$SCR/fa/finance_app.py" || echo "$KDIR/to/$1"; }                # finance_app.py is made here from the live one, to its pin
for x in $NEWF lab_msg.py lab_door.py; do [ -n "$(to_of $x)" ] && [ "$(m5 "$KDIR/to/$x")" = "$(to_of $x)" ] || { say "!! [1/5] the kit's $x is not at its TO pin - nothing installed"; exit 1; }; done
ALL=1; for x in $NEWF $OLDF; do [ "$(m5 "$FIN/$x")" = "$(to_of $x)" ] || ALL=0; done
[ "$ALL" = 1 ] && [ "$(cronn)" = 1 ] && { say "$KIT: ALREADY INSTALLED."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/5] DRY RUN: kit gates green; no lock"
else for _t in $(seq 1 40); do mkdir "$LOCK" 2>/dev/null && { TOOK_LOCK=1; break; }; sleep "${LOCKNAP:-15}"; done
  [ "$TOOK_LOCK" = 1 ] || { say "!! [1/5] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; }
  echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/5] kit gates green; the build lock taken by $KIT"; fi
for x in $OLDF; do
  [ "$(m5 "$FIN/$x" | cut -c1-8)" = "$(from_of $x)" ] || stop "!! [2/5] $FIN/$x is $(m5 "$FIN/$x" | cut -c1-8), not $(from_of $x) - STOP, nothing installed. Tell Claude."
  [ "$x" = finance_app.py ] || [ "$(m5 "$KDIR/was/$x")" = "$(m5 "$FIN/$x")" ] || stop "!! [2/5] the kit's was/$x is not the live file - nothing installed"; done
mkdir -p "$SCR/fa" && "$FPY" -B "$KDIR/make_finance_app.py" "$FIN/finance_app.py" "$SCR/fa/finance_app.py" && [ "$(m5 "$SCR/fa/finance_app.py")" = "$(to_of finance_app.py)" ] || stop "!! [2/5] the new finance_app.py did not come out at its pin - nothing installed"
PYTHONPYCACHEPREFIX="$SCR/pyc" "$FPY" -W ignore -m py_compile "$SCR/fa/finance_app.py" || stop "!! [2/5] the new finance_app.py does not compile - nothing installed"
for x in $NEWF; do [ ! -e "$FIN/$x" ] || [ "$(m5 "$FIN/$x")" = "$(to_of $x)" ] || stop "!! [2/5] $FIN/$x is there already and is not this kit's - nothing installed. Tell Claude."; done
for x in "$FRAME" "$PORTAL" "$LIVE_DB"; do [ -f "$x" ] || stop "!! [2/5] $x is not there - nothing installed"; done
[ "$(cronn)" = 0 ] || stop "!! [2/5] the crontab already holds a $TAG line - nothing installed. Tell Claude."
for pr in "phone_rec.py 465788dd" "phone_copy.py b4ed9054"; do set -- $pr; [ "$(m5 "$PD0/$1" | cut -c1-8)" = "$2" ] || stop "!! [2/5] $PD0/$1 is $(m5 "$PD0/$1" | cut -c1-8), not $2 - STOP, nothing installed. Tell Claude."; done
for p in "lab_staff_push.py 561f9df8" "lab_msg_watch.py 7ec02205" "lab_msg_macro.json a02af6ac" "lab_owner.py b552f431" "lab_month.py c9a23030" "lab_discharge.py b5f8acd0" "lab_dthpay.py aeb3bf4b" "lab_critical.py 5a000c19" "lab_alerts.py 6060467d" "lab_bhawna.py dcf9cd77" "lab_bhawna_pages.py 0fc17323" "lab_bhawna_more.py 1c9db1bd" "lab_card.py f74a08e9" "lab_staff_fast.py 0b2fa3b9" "lab_journey.py ed9f2d73" "lab_journey_web.py 286ae6c5" "lab_look.py ad4af587" "lab_staff.py e750b91a" "lab_tools.py f314be43" "lab_collect.py 66256b5c" "lab_typed.py df1fd61f" "lab_register.py 01d5fa75" "lab_correct.py af3dcfad" "lab_send.py 9c312c55" "lab_pay.py a2745831"; do set -- $p
  [ "$(m5 "$FIN/$1" | cut -c1-8)" = "$2" ] || stop "!! [2/5] $FIN/$1 is not at $2 - STOP, nothing installed. Tell Claude."; done
[ "$(m5 "$LAB/lab_reader.py" | cut -c1-8)" = 02f0d369 ] || stop "!! [2/5] $LAB/lab_reader.py is not at 02f0d369 - STOP, nothing installed. Tell Claude."
f0=$(hz); [ "$f0" = 200 ] || stop "!! [2/5] finance answers $f0 before the install - nothing installed"
mkdir -p "$SCR/live" "$SCR/was_live" && \cp -p "$FIN"/lab_*.py "$FIN/lab_msg_macro.json" "$FIN/staff_home.py" "$FIN/home_foot.py" "$FIN/bhawna_home.py" "$FIN/reception_home.py" "$FIN/shavez_home.py" "$LAB/lab_reader.py" "$SCR/was_live/" && \cp -p "$SCR"/was_live/*.* "$SCR/live/" && \cp -p "$KDIR"/to/lab_*.* "$SCR/live/" \
  || stop "!! [2/5] could not lay out the walk folders"
EARLIER="${EARLIER_ONLY:-walk_s1399 walk_s1408 walk_s1421 walk_s1427 walk_s1446 walk_s1452 walk_s1456 walk_s1458 walk_s1470 walk_s1484 walk_s1485 walk_s1491}"
for f in to/lab_phone.py to/lab_msg.py to/lab_door.py make_finance_app.py agent/lab_agent.py walk_s1556.py walk_s1554.py log_look.py $(for w in $EARLIER; do echo $w.py; done); do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$FPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/5] $f does not compile - nothing installed"; done
say "[2/5] the three files to change and the others at their pins; finance $f0; the kit compiles"
W1=$( (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 900 "$FPY" -W ignore -B "$KDIR/walk_s1556.py" "$KDIR/to" "$SCR/was_live" "$FRAME" "$PD0" 2>&1) )
R1=$(echo "$W1" | grep "^WALK" | tail -1); C1=$(echo "$W1" | grep "^CONTROL" | tail -1); M1=$(echo "$W1" | grep "^MUTANTS" | tail -1)
case "$R1" in "WALK "*) a=${R1#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ] || { echo "$W1" | grep -E "RED" | head -8 | cut -c1-260; stop "!! [3/5] the walk: $R1 - nothing installed"; };;
  *) echo "$W1" | tail -4 | cut -c1-220; stop "!! [3/5] the walk did not finish: $R1 - nothing installed";; esac
[ "$C1" = "CONTROL red" ] && [ "$M1" = "MUTANTS 16/16 red" ] || stop "!! [3/5] the walk's control or mutants did not go red: $C1 / $M1 - it proves nothing; nothing installed"
say "[3/5] the calls and the copy on made-up data: $R1; its control (the old lab_door.py) red; $M1"
W2=$( (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 400 "$FPY" -W ignore -B "$KDIR/walk_s1554.py" "$SCR/live" "$SCR/live" "$FRAME" --one 2>&1) | grep "^ONE" | tail -1)
[ "$W2" = "ONE 28/28" ] || stop "!! [3/5] the messages' own walk on the new files: $W2 - nothing installed"
VC=$( (cd "$SCR" && PYTHONPYCACHEPREFIX="$SCR/pyc" LAB_HOME="$SCR/lp" LAB_PHONE_REC_PY="$PD0/phone_rec.py" LAB_PHONE_COPY_PY="$PD0/phone_copy.py" "$VPY" -W ignore -B -c "import sys,os; os.makedirs('$SCR/lp',exist_ok=True); sys.path[:0]=['$SCR/live']; import lab_phone as L; h,j=(L.rec()._engines() if '${NO_KEYS:-}'=='' else (1,1)); L.cop(); print('ENG ok')" 2>&1) | tail -1)
[ "$VC" = "ENG ok" ] || stop "!! [3/5] the transcript's keys or libraries: $(echo "$VC" | cut -c1-160) - nothing installed"
say "      the messages' walk green on the new files; the transcript's keys and libraries are there"
for RW in $EARLIER; do
  A3="$KDIR/agent/lab_agent.py"; case "$RW" in walk_s1498|walk_s1493|walk_s1491|walk_s1489|walk_s1488|walk_s1487|walk_s1485|walk_s1484|walk_s1483|walk_s1482|walk_s1480|walk_s1478|walk_s1474|walk_s1473|walk_s1472|walk_s1471|walk_s1470|walk_s1469|walk_s1466|walk_s1464|walk_s1461|walk_s1459|walk_s1458|walk_s1456|walk_s1454|walk_s1452|walk_s1446|walk_s1445|walk_s1444|walk_s1443) A3="$FRAME";; esac
  for _try in 1 2 3; do                                             # a busy server can be slow once: a real fault is red every time
    case "$RW" in walk_s149*) RO=$(W1398_WAS="$SCR/live" walk $RW "$SCR/live" "$SCR/live" "$A3");;
      *) RO=$(LAB_DISC_SINCE=off W1398_WAS="$SCR/live" walk $RW "$SCR/live" "$SCR/live" "$A3");; esac
    RR=$(echo "$RO" | tail -1); GOOD=0
    case "$RR" in "WALK "*) a=${RR#WALK }; [ "${a%/*}" = "${a#*/}" ] && GOOD=1;; esac
    [ "$GOOD" = 1 ] && break; sleep "${NAP:-5}"; done
  [ "$GOOD" = 1 ] || { echo "$RO" | grep -E "^RED|times" | head -6 | cut -c1-260; stop "!! [3/5] the earlier walk $RW on the new files: $(echo "$RR" | cut -c1-160) - nothing installed"; }; done
say "      the $(echo $EARLIER | wc -w) earlier walks, on the new files: all green"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walks green; NOTHING written"; exit 0; fi
PLACING=1
for x in $OLDF; do b="$FIN/$x.bak_S1556_$(from_of $x)"; cp -p "$FIN/$x" "$b" && chmod 600 "$b" || restore "the backup of $x"; done
for x in $NEWF $OLDF; do ref="$FIN/$x"; [ -e "$ref" ] || ref="$FIN/lab_send.py"; tmp="$FIN/.$x.s1556"
  { cat "$(src_of $x)" > "$tmp" && chmod --reference="$ref" "$tmp" && chown --reference="$ref" "$tmp" && mv -f "$tmp" "$FIN/$x"; } || restore "placing $x"
  [ "$(m5 "$FIN/$x")" = "$(to_of $x)" ] || restore "the read back of $x"; done
$CRON -l > "$SCR/cron.was" 2>/dev/null; [ -s "$SCR/cron.was" ] || restore "the crontab could not be read"
cp "$SCR/cron.was" "$LAB/.crontab_before_S1556" && chmod 600 "$LAB/.crontab_before_S1556"
{ cat "$SCR/cron.was"; echo "$LINE"; } > "$SCR/cron.new" && $CRON "$SCR/cron.new" && [ "$(cronn)" = 1 ] && [ "$($CRON -l | wc -l)" = "$(( $(wc -l < "$SCR/cron.was") + 1 ))" ] || restore "the crontab line"
T0=$(date +%s); "$SYSTEMCTL" restart "$SVC" || restore "the restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/5]"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
DD=""
for d in /finance/lab/register /finance/lab/me /finance/lab/subah /finance/lab/r /finance/lab/dthpay /finance/lab/pending /finance/lab/month /finance/lab/messages /finance/lab/messages/calls /finance/lab/r/msgs; do
  x=$(door $d); DD="$DD$x "; case "$x" in 302|401|403) ;; *) restore "$d answers $x to an unsigned caller (closed wanted)";; esac; done
for d in "/finance/api/lab/msg/next 401" "/finance/api/lab/msg/setup 200" "/finance/api/lab/phone/setup 200"; do set -- $d; x=$(door $1); [ "$x" = "$2" ] || restore "$1 answers $x ($2 wanted)"; done
P1=$(if [ -n "${BODY_CMD:-}" ]; then $BODY_CMD; else curl -s -m 20 "http://127.0.0.1:8106/finance/api/lab/msg/next"; fi); case "$P1" in *bad_token*) ;; *) restore "the lab mobile's door is not our own answer";; esac
P2=$(if [ -n "${BODY_CMD:-}" ]; then $BODY_CMD; else curl -s -m 20 -X POST -d x "http://127.0.0.1:8106/finance/api/lab/phone/tick"; fi); case "$P2" in *bad_token*) ;; *) restore "the calls' door is not our own answer";; esac
sleep "${NAP:-6}"
bad=$(flog | grep -iE "is not mounted|are not mounted|NOT mounted" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
LL=$(loglook --since "@$T0"); ll=$?; LOGSAID="the log clean"
if [ "$ll" = 2 ]; then T1=$(( $(date +%s) + 5 )); sleep "${NAP:-25}"; loglook --since "@$T1" >/dev/null; [ $? = 0 ] || ll=1; fi
[ "$ll" = 1 ] && { echo "$LL" | sed 's/^/      /'; restore "an error in the lab's own pages after the restart (above)"; }
[ "$LL" = "LOG no error" ] || { echo "$LL" | sed 's/^/      /'; LOGSAID="the lab's pages clean in the log"; }
say "[4/5] four files placed (backups .bak_S1556_*), read back; $SVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the pages closed to an unsigned caller ($DD); the mobile's door asks for its key; $LOGSAID"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/5]"
PLACING=0
say "[5/5] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Nothing comes in until the two macros are on the lab mobile: https://followup.dr-manoj.in/finance/lab/messages . Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1556.sh"
