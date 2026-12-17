#!/bin/bash
# =============================================================================
#  install_S1432_LAB_TEST_MASTER.sh . NK Pathology, session 730, 17-Dec-2026 -- his 'yes' 01:08 on the drawing (canvas 5f4e36d2, boards PackRates
#   and PackRatesPhone).
#   NEW  /root/finance/lab_master.py + lab_test_list.py: 'Tests and packages', one page at /finance/lab/rates and /finance/lab/packages -- every test
#        with its rate, sample and report time; every package beside them, its MRP the total of the rates.
#   /root/finance/lab_door.py: one line of MOUNTS. One data step: the confirmed packages' MRPs written once (lab.db, lab_answer, each with its old value).
#  No setting, grant or cron line changes. Labmate is never written.
# =============================================================================
set -u
KIT="S1432_LAB_TEST_MASTER"
KDIR="$(cd "$(dirname "$0")" && pwd)"
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; FPY="${FPY:-/usr/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
FILES="lab_test_list.py lab_master.py lab_door.py"
at() { echo "$FIN/$1"; }
from_of() { case "$1" in lab_door.py) echo e5ca54c6;; *) echo new;; esac; }
WALK_MIN="${WALK_MIN:-13}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1432_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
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
on_exit() { rm -f "$FIN"/.lab_*.py.s1432; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  LAB="$LAB" FIN="$FIN" SYSTEMCTL="$SYSTEMCTL" SVC="$SVC" bash "$KDIR/undo_s1432.sh" 2>&1 | sed 's/^/   /'
  say "   finance $(wait200). Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
walk() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 400 "$FPY" -W ignore -B "$KDIR/$1.py" "$2" "$3" "$KDIR/agent/lab_agent.py" 2>&1); }
look() { rm -rf "$SCR/copy"; mkdir -p "$SCR/copy" && chmod 700 "$SCR/copy"; (cd /tmp && PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 400 "$FPY" -W ignore -B "$KDIR/live_look.py" "$1" "$FIN" "$LAB" "$SCR/copy" 2>&1 | grep -E "^LOOK|Error" | tail -1); rm -rf "${SCR:?}/copy"; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/5] KIT_ID.txt names another kit - nothing installed"; exit 1; }
n_in=0
for f in $FILES; do
  [ "$(m5 "$KDIR/to/$f")" = "$(to_of $f)" ] || { say "!! [1/5] the kit's $f is not at its TO pin - nothing installed"; exit 1; }
  [ "$(m5 "$(at $f)")" = "$(to_of $f)" ] && n_in=$((n_in+1)); done
[ "$n_in" = 3 ] && { say "$KIT: ALREADY INSTALLED."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/5] DRY RUN: kit gates green; no lock"
else for _t in $(seq 1 40); do mkdir "$LOCK" 2>/dev/null && { TOOK_LOCK=1; break; }; sleep "${LOCKNAP:-15}"; done
  [ "$TOOK_LOCK" = 1 ] || { say "!! [1/5] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; }
  echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/5] kit gates green; the build lock taken by $KIT"; fi
for f in $FILES; do
  if [ "$(from_of $f)" = new ]; then [ ! -e "$(at $f)" ] || stop "!! [2/5] $(at $f) is already there and is not this kit's - STOP, nothing installed. Tell Claude."; continue; fi
  [ "$(m5 "$(at $f)" | cut -c1-8)" = "$(from_of $f)" ] || stop "!! [2/5] $(at $f) is $(m5 "$(at $f)" | cut -c1-8), not $(from_of $f) - STOP, nothing installed. Tell Claude."
  [ "$(m5 "$KDIR/was/$f")" = "$(m5 "$(at $f)")" ] || stop "!! [2/5] the kit's was/$f is not the live file - nothing installed"; done
for p in "lab_bhawna.py be5fe277" "lab_masters_page.py 8c07fb39" "lab_finder.py 33944a30" "lab_journey.py 63c9fafb" "lab_journey_web.py e974c0f2" "lab_critical.py b6ce552d" "lab_activity.py 9fcf07f5" "lab_staff.py 8a26f7d6" "lab_collect.py 66256b5c" "staff_home.py 81e571f3" "lab_alerts.py 5eaef7a4" "lab_centre.py 3b25b5d3" "lab_discharge.py 7b1c5a63" "lab_due.py 0cf3e0fb" "lab_fast.py 0102bda6" "lab_html_fix.py 563f8aac" "lab_look.py ad4af587" "lab_reception.py 843257c6" "lab_staff_fast.py 0b2fa3b9" "lab_staff_push.py 4747f00a"; do set -- $p
  [ "$(m5 "$FIN/$1" | cut -c1-8)" = "$2" ] || stop "!! [2/5] $FIN/$1 is not at $2 - STOP, nothing installed. Tell Claude."; done
[ "$(m5 "$LAB/lab_reader.py" | cut -c1-8)" = de9d69b8 ] || stop "!! [2/5] $LAB/lab_reader.py is not at de9d69b8 (S1416) - STOP, nothing installed. Tell Claude."
f0=$(hz); [ "$f0" = 200 ] || stop "!! [2/5] finance answers $f0 before the install - nothing installed"
mkdir -p "$SCR/live" "$SCR/was_live" && \cp -p "$FIN"/lab_*.py "$SCR/was_live/" && \cp -p "$FIN"/lab_*.py "$FIN/staff_home.py" "$LAB/lab_reader.py" "$SCR/live/" && \cp -p "$LAB/lab_reader.py" "$SCR/was_live/" && \cp -p "$KDIR"/to/*.py "$SCR/live/" \
  || stop "!! [2/5] could not lay out the walk folders"
EARLIER="${EARLIER_ONLY:-walk_s1427 walk_s1408 walk_s1302 walk_s1301 walk_s1297 walk_s1295 walk_s1293}"
for f in to/lab_master.py to/lab_test_list.py to/lab_door.py agent/lab_agent.py live_look.py log_look.py walk_s1432.py $(for w in $EARLIER; do echo $w.py; done); do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$FPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/5] $f does not compile - nothing installed"; done
NEED=$(( $(du -k "$LAB/lab.db" 2>/dev/null | awk '{print $1}') * 2 + 200000 )); FREE=$(df -Pk "$SCR" | awk 'NR==2{print $4}')
[ "${FREE:-0}" -gt "$NEED" ] || stop "!! [2/5] not enough room in $SCR for a copy of the lab's database - nothing installed. Tell Claude."
say "[2/5] the 21 lab files at their pins; finance $f0; the kit compiles"
walk9() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 400 "$FPY" -W ignore -B "$KDIR/walk_s1432.py" "$1" "$SCR/was_live" 2>&1); }
W1=$(walk9 "$KDIR/to"); R1=$(echo "$W1" | tail -1)
case "$R1" in "WALK "*) a=${R1#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ] || { echo "$W1" | grep -E "RED" | head -8 | cut -c1-260; stop "!! [3/5] the walk: $R1 - nothing installed"; };;
  *) echo "$W1" | tail -4 | cut -c1-220; stop "!! [3/5] the walk did not finish: $R1 - nothing installed";; esac
W0=$(walk9 "$KDIR/was")
echo "$W0" | grep -q "^RED *A1 " && echo "$W0" | grep -q "^RED *A4 " && echo "$W0" | grep -q "^RED *A13 " || stop "!! [3/5] the walk is not red on the OLD files ($(echo "$W0" | tail -1 | cut -c1-120)) - it proves nothing; nothing installed"
say "[3/5] the walk on made-up databases: $R1 (the old files: $(echo "$W0" | tail -1) )"
for RW in $EARLIER; do
  for _try in 1 2 3; do                                             # a busy server can be slow once: a real fault is red every time
    RO=$(W1398_WAS="$SCR/live" walk $RW "$SCR/live" "$SCR/live"); RR=$(echo "$RO" | tail -1); GOOD=0
    case "$RR" in "WALK "*) a=${RR#WALK }; [ "${a%/*}" = "${a#*/}" ] && GOOD=1;; esac
    [ "$GOOD" = 1 ] && break; sleep "${NAP:-5}"; done
  [ "$GOOD" = 1 ] || { echo "$RO" | grep -E "^RED|times" | head -6 | cut -c1-260; stop "!! [3/5] the earlier walk $RW on the new files: $(echo "$RR" | cut -c1-160) - nothing installed"; }; done
say "      the $(echo $EARLIER | wc -w) earlier lab walks on the new files: all green"
L1=$(look "$SCR/live")
case "$L1" in "LOOK ok;"*) ;; *) stop "!! [3/5] the new files on a copy of the live data: $(echo "$L1" | cut -c1-300) - nothing installed";; esac
say "      on a copy of the live lab.db:${L1#LOOK ok;}"
rep() { (cd /tmp && LAB_DB="$LAB/lab.db" LAB_HOME="$LAB" LAB_MASTERS_SRC="${LAB_MASTERS_SRC:-$LAB/masters/masters_sources.json}" FIN_DB="${FIN_DB:-$FIN/finance.db}" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 120 "$FPY" -W ignore -B "$1/lab_master.py" ${2:-} 2>&1 | tail -1); }
M1=$(rep "$SCR/live")
case "$M1" in "MASTER tests "*) ;; *) stop "!! [3/5] the new list on the live data (read only): $(echo "$M1" | cut -c1-300) - nothing installed";; esac
say "      $M1"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walks green; NOTHING written"; exit 0; fi
PLACING=1
for f in $FILES; do [ "$(from_of $f)" = new ] && continue; cp -p "$(at $f)" "$(at $f).bak_S1432_$(from_of $f)" && chmod 600 "$(at $f).bak_S1432_$(from_of $f)" || restore "the backup of $f"; done
for f in $FILES; do
  tmp="$(dirname "$(at $f)")/.$f.s1432"; ref="$FIN/lab_masters_page.py"
  { cat "$KDIR/to/$f" > "$tmp" && chmod --reference="$ref" "$tmp" && chown --reference="$ref" "$tmp" && mv -f "$tmp" "$(at $f)"; } || restore "placing $f"
  [ "$(m5 "$(at $f)")" = "$(to_of $f)" ] || restore "the read back of $f"; done
T0=$(date +%s); "$SYSTEMCTL" restart "$SVC" || restore "the restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/5]"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
DD=""
for d in /finance/lab/alerts /finance/lab/desk /finance/lab/subah /finance/lab/api/bhawna_home /finance/lab/activity /finance/lab/activity/table /finance/lab/api/staff_home /finance/lab/pending /finance/lab/r /finance/lab/r/reports /finance/lab/statement /finance/lab/api/reception_card /finance/lab/balances /finance/lab/discharge /finance/lab/masters /finance/lab/test /finance/lab/r/estimate /finance/lab/rates /finance/lab/packages; do
  x=$(door $d); DD="$DD$x "; case "$x" in 302|401|403) ;; *) restore "$d answers $x to an unsigned caller (closed wanted)";; esac; done
sleep "${NAP:-6}"
bad=$(flog | grep -iE "is not mounted|are not mounted|NOT mounted" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
LL=$(loglook --since "@$T0"); ll=$?; LOGSAID="the log clean"
if [ "$ll" = 2 ]; then T1=$(( $(date +%s) + 5 )); sleep "${NAP:-25}"; loglook --since "@$T1" >/dev/null; [ $? = 0 ] || ll=1; fi
[ "$ll" = 1 ] && { echo "$LL" | sed 's/^/      /'; restore "an error in the lab's own pages after the restart (above)"; }
[ "$LL" = "LOG no error" ] || { echo "$LL" | sed 's/^/      /'; LOGSAID="the lab's pages clean in the log"; }
say "[4/5] the three files placed (backup .bak_S1432_*), read back; $SVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the lab pages closed to an unsigned caller ($DD); $LOGSAID"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/5]"
Y=$(rep "$FIN" sync); case "$Y" in "SYNC "*) ;; *) restore "the MRPs: $(echo "$Y" | cut -c1-200)";; esac
say "      the MRP of ${Y#SYNC } packages is now the total of their tests' rates"
say "[5/5] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1432.sh"
