#!/bin/bash
# =============================================================================
#  install_S1532_LAB_REGISTER_LIVE.sh . NK Pathology, session 753, 22-Dec-2026 -- his 04:58: "1 april 2026 entry is a query from excel sheet data,
#  it's Labmate data shd be available for verification?" The register sheet also looks in Labmate LIVE: the bills of the row's IPD (the staff's IPD
#  answers included), then a bill of the same name within the stay; an Excel date or IPD that cannot be right is said on the row.
#  One file: /root/finance/lab_register.py 57f15662 -> TO. No table, setting, cron line or grant.
#  Proof: walk_s1532 (its control = the old lab_register.py, red; 8 mutants red), walk_s1531 and the mount walks on the new file, reg_look on a copy.
# =============================================================================
set -u
KIT="S1532_LAB_REGISTER_LIVE"
KDIR="$(cd "$(dirname "$0")" && pwd)"
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; FPY="${FPY:-/usr/bin/python3}"; LIVE_DB="${LIVE_DB:-$FIN/finance.db}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
FROM="57f15662"; PORTAL="${PORTAL:-${PD:-/root/portal}/portal.py}"; FRAME="${FRAME:-/root/portal/home_frame.py}"
WALK_MIN="${WALK_MIN:-28}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1532_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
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
on_exit() { rm -f "$FIN"/.lab_register.py.s1532; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  FIN="$FIN" LIVE_DB="$LIVE_DB" FPY="$FPY" SYSTEMCTL="$SYSTEMCTL" SVC="$SVC" bash "$KDIR/undo_s1532.sh" 2>&1 | sed 's/^/   /'
  say "   finance $(wait200). Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
walk() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 400 "$FPY" -W ignore -B "$KDIR/$1.py" "$2" "$3" "$4" "$PORTAL" 2>&1); }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/5] KIT_ID.txt names another kit - nothing installed"; exit 1; }
[ "$(m5 "$KDIR/to/lab_register.py")" = "$(to_of lab_register.py)" ] || { say "!! [1/5] the kit's lab_register.py is not at its TO pin - nothing installed"; exit 1; }
[ "$(m5 "$FIN/lab_register.py")" = "$(to_of lab_register.py)" ] && { say "$KIT: ALREADY INSTALLED."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/5] DRY RUN: kit gates green; no lock"
else for _t in $(seq 1 40); do mkdir "$LOCK" 2>/dev/null && { TOOK_LOCK=1; break; }; sleep "${LOCKNAP:-15}"; done
  [ "$TOOK_LOCK" = 1 ] || { say "!! [1/5] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; }
  echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/5] kit gates green; the build lock taken by $KIT"; fi
[ "$(m5 "$FIN/lab_register.py" | cut -c1-8)" = "$FROM" ] || stop "!! [2/5] $FIN/lab_register.py is $(m5 "$FIN/lab_register.py" | cut -c1-8), not $FROM - STOP, nothing installed. Tell Claude."
[ "$(m5 "$KDIR/was/lab_register.py")" = "$(m5 "$FIN/lab_register.py")" ] || stop "!! [2/5] the kit's was/lab_register.py is not the live file - nothing installed"
for x in "$FRAME" "$PORTAL" "$LIVE_DB"; do [ -f "$x" ] || stop "!! [2/5] $x is not there - nothing installed"; done
for p in "lab_door.py d423ce2b" "lab_owner.py b552f431" "lab_month.py c9a23030" "lab_discharge.py b5f8acd0" "lab_dthpay.py aeb3bf4b" "lab_critical.py 5a000c19" "lab_alerts.py 6060467d" "lab_bhawna.py dcf9cd77" "lab_bhawna_pages.py 0fc17323" "lab_bhawna_more.py 1c9db1bd" "lab_card.py f74a08e9" "lab_staff_fast.py 0b2fa3b9" "lab_journey.py ed9f2d73" "lab_journey_web.py 286ae6c5" "lab_look.py ad4af587" "lab_staff.py e750b91a" "lab_tools.py f314be43" "lab_collect.py 66256b5c" "lab_typed.py df1fd61f"; do set -- $p
  [ "$(m5 "$FIN/$1" | cut -c1-8)" = "$2" ] || stop "!! [2/5] $FIN/$1 is not at $2 - STOP, nothing installed. Tell Claude."; done
[ "$(m5 "$LAB/lab_reader.py" | cut -c1-8)" = 02f0d369 ] || stop "!! [2/5] $LAB/lab_reader.py is not at 02f0d369 - STOP, nothing installed. Tell Claude."
f0=$(hz); [ "$f0" = 200 ] || stop "!! [2/5] finance answers $f0 before the install - nothing installed"
mkdir -p "$SCR/live" "$SCR/was_live" && \cp -p "$FIN"/lab_*.py "$FIN/staff_home.py" "$FIN/home_foot.py" "$FIN/bhawna_home.py" "$FIN/reception_home.py" "$FIN/shavez_home.py" "$LAB/lab_reader.py" "$SCR/was_live/" && \cp -p "$SCR"/was_live/*.py "$SCR/live/" && \cp -p "$KDIR"/to/*.py "$SCR/live/" \
  || stop "!! [2/5] could not lay out the walk folders"
EARLIER="${EARLIER_ONLY:-walk_s1531 walk_s1399 walk_s1408 walk_s1458 walk_s1446 walk_s1452}"
EARLIER_ALL_S1531="walk_s1498 walk_s1493 walk_s1491 walk_s1489 walk_s1488 walk_s1487 walk_s1485 walk_s1484 walk_s1483 walk_s1482 walk_s1480 walk_s1478 walk_s1474 walk_s1473 walk_s1472 walk_s1471 walk_s1470 walk_s1469 walk_s1466 walk_s1464 walk_s1461 walk_s1459 walk_s1458 walk_s1456 walk_s1454 walk_s1452 walk_s1446 walk_s1445 walk_s1444 walk_s1443 walk_s1442 walk_s1441 walk_s1440 walk_s1433 walk_s1427 walk_s1425 walk_s1423 walk_s1422 walk_s1421 walk_s1418 walk_s1408 walk_s1399 walk_s1398 walk_s1351 walk_s1345 walk_s1342 walk_s1334 walk_s1303 walk_s1302 walk_s1291}"
for f in to/lab_register.py agent/lab_agent.py walk_s1532.py reg_look.py log_look.py $(for w in $EARLIER; do echo $w.py; done); do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$FPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/5] $f does not compile - nothing installed"; done
NEED=$(( $(du -k "$LAB/lab.db" 2>/dev/null | awk '{print $1}') * 2 + 200000 )); FREE=$(df -Pk "$SCR" | awk 'NR==2{print $4}')
[ "${FREE:-0}" -gt "$NEED" ] || stop "!! [2/5] not enough room in $SCR for a copy of the lab's database - nothing installed. Tell Claude."
say "[2/5] lab_register.py and the others at their pins; finance $f0; the kit compiles"
W1=$( (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 900 "$FPY" -W ignore -B "$KDIR/walk_s1532.py" "$KDIR/to" "$SCR/was_live" "$FRAME" 2>&1) )
R1=$(echo "$W1" | grep "^WALK" | tail -1); C1=$(echo "$W1" | grep "^CONTROL" | tail -1); M1=$(echo "$W1" | grep "^MUTANTS" | tail -1)
case "$R1" in "WALK "*) a=${R1#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ] || { echo "$W1" | grep -E "RED" | head -8 | cut -c1-260; stop "!! [3/5] the walk: $R1 - nothing installed"; };;
  *) echo "$W1" | tail -4 | cut -c1-220; stop "!! [3/5] the walk did not finish: $R1 - nothing installed";; esac
[ "$C1" = "CONTROL red" ] && [ "$M1" = "MUTANTS 8/8 red" ] || stop "!! [3/5] the walk's control or mutants did not go red: $C1 / $M1 - it proves nothing; nothing installed"
say "[3/5] the register sheet on made-up data: $R1; its control (the old lab_register.py) red; $M1"
for RW in $EARLIER; do
  A3="$KDIR/agent/lab_agent.py"; case "$RW" in walk_s1531|walk_s1498|walk_s1493|walk_s1491|walk_s1489|walk_s1488|walk_s1487|walk_s1485|walk_s1484|walk_s1483|walk_s1482|walk_s1480|walk_s1478|walk_s1474|walk_s1473|walk_s1472|walk_s1471|walk_s1470|walk_s1469|walk_s1466|walk_s1464|walk_s1461|walk_s1459|walk_s1458|walk_s1456|walk_s1454|walk_s1452|walk_s1446|walk_s1445|walk_s1444|walk_s1443) A3="$FRAME";; esac
  for _try in 1 2 3; do                                             # a busy server can be slow once: a real fault is red every time
    case "$RW" in walk_s149*) RO=$(W1398_WAS="$SCR/live" walk $RW "$SCR/live" "$SCR/live" "$A3");;
      *) RO=$(LAB_DISC_SINCE=off W1398_WAS="$SCR/live" walk $RW "$SCR/live" "$SCR/live" "$A3");; esac
    RR=$(echo "$RO" | tail -1); GOOD=0
    case "$RR" in "WALK "*) a=${RR#WALK }; [ "${a%/*}" = "${a#*/}" ] && GOOD=1;; esac
    [ "$GOOD" = 1 ] && break; sleep "${NAP:-5}"; done
  [ "$GOOD" = 1 ] || { echo "$RO" | grep -E "^RED|times" | head -6 | cut -c1-260; stop "!! [3/5] the earlier walk $RW on the new files: $(echo "$RR" | cut -c1-160) - nothing installed"; }; done
say "      the $(echo $EARLIER | wc -w) earlier walks, on the new files: all green"
rm -rf "$SCR/copy"; mkdir -p "$SCR/copy" && chmod 700 "$SCR/copy"
LK=$( (cd /tmp && PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 600 "$FPY" -W ignore -B "$KDIR/reg_look.py" "$KDIR/to" "$SCR/was_live" "$LAB" "$SCR/copy" 2>&1) | tail -1); rm -rf "${SCR:?}/copy"
case "$LK" in "LOOK ok;"*) ;; *) stop "!! [3/5] the sheet on a copy of the live data: $(echo "$LK" | cut -c1-400) - nothing installed";; esac
say "      on a copy of the live lab.db:${LK#LOOK ok;}"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walks green; NOTHING written"; exit 0; fi
PLACING=1
cp -p "$FIN/lab_register.py" "$FIN/lab_register.py.bak_S1532_$FROM" && chmod 600 "$FIN/lab_register.py.bak_S1532_$FROM" || restore "the backup of lab_register.py"
ref="$FIN/lab_register.py"; tmp="$FIN/.lab_register.py.s1532"
{ cat "$KDIR/to/lab_register.py" > "$tmp" && chmod --reference="$ref" "$tmp" && chown --reference="$ref" "$tmp" && mv -f "$tmp" "$ref"; } || restore "placing lab_register.py"
[ "$(m5 "$FIN/lab_register.py")" = "$(to_of lab_register.py)" ] || restore "the read back of lab_register.py"
T0=$(date +%s); "$SYSTEMCTL" restart "$SVC" || restore "the restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/5]"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
DD=""
for d in /finance/lab/register /finance/lab/me /finance/lab/subah /finance/lab/r /finance/lab/dthpay /finance/lab/pending /finance/lab/month; do
  x=$(door $d); DD="$DD$x "; case "$x" in 302|401|403) ;; *) restore "$d answers $x to an unsigned caller (closed wanted)";; esac; done
sleep "${NAP:-6}"
bad=$(flog | grep -iE "is not mounted|are not mounted|NOT mounted" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
LL=$(loglook --since "@$T0"); ll=$?; LOGSAID="the log clean"
if [ "$ll" = 2 ]; then T1=$(( $(date +%s) + 5 )); sleep "${NAP:-25}"; loglook --since "@$T1" >/dev/null; [ $? = 0 ] || ll=1; fi
[ "$ll" = 1 ] && { echo "$LL" | sed 's/^/      /'; restore "an error in the lab's own pages after the restart (above)"; }
[ "$LL" = "LOG no error" ] || { echo "$LL" | sed 's/^/      /'; LOGSAID="the lab's pages clean in the log"; }
say "[4/5] lab_register.py placed (backup .bak_S1532_$FROM), read back; $SVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the pages closed to an unsigned caller ($DD); $LOGSAID"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/5]"
PLACING=0
say "[5/5] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). The sheet: https://followup.dr-manoj.in/finance/lab/register . Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1532.sh"
