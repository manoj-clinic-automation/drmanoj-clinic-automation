#!/bin/bash
# =============================================================================
#  install_S1196_LAB_TEST_DESC.sh . kit S1196 (08-Dec-2026, NK Pathology session 660).
#   The discharge page's visits show test NAMES where Labmate's test table has them: /root/finance/lab_discharge.py
#   468d10d1 (S1194) -> TO, test_names() only -- the code column found by the visits' own codes; the name ONLY from a
#   description column (Labmate's 'name' column is a FONT; S1196 RED at [5/6] on it). A code not met stays a code.
#   + clinic-finance restarted once.
#   lab_door.py and lab_k2.py are NOT touched (they must already be at S1194's TO).
#  [3/6] = the walk on a made-up lab.db in Labmate's own test_master shape (19 checks) + the control (8 mutants red).
#  [5/6] = the installed page and Excel from the LIVE lab.db, every figure against the database; no name a font and at
#          least a quarter of the visits' codes named; then the test tables' shape is printed for the next step (counts,
#          headings, test codes and test names only -- never a patient name).
#  One line (keeps running if the window closes; its output also in /root/deploy/S1196_install.log):
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1196kit && \cp -rp /root/deploy/repo/deploy_kits/S1196_LAB_TEST_DESC /tmp/s1196kit && : > /root/deploy/S1196_install.log && (setsid nohup bash /tmp/s1196kit/install_S1196_LAB_TEST_DESC.sh > /root/deploy/S1196_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1196_install.log)
# =============================================================================
set -u
KIT="S1196_LAB_TEST_DESC"
KDIR="$(cd "$(dirname "$0")" && pwd)"
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; FPY="${FPY:-/usr/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
FROM="468d10d1"; F="$FIN/lab_discharge.py"; BAK="$FIN/lab_discharge.py.bak_S1196_$FROM"
WALK_MIN="${WALK_MIN:-19}"; CONTROL_MIN="${CONTROL_MIN:-8}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1196_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:8106/finance/healthz"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 20 -w '%{http_code}' -H "X-Finance-Cron: $TOK" "http://127.0.0.1:8106$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$SVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$FIN/.lab_discharge.py.s1196"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  FIN="$FIN" SYSTEMCTL="$SYSTEMCTL" SVC="$SVC" bash "$KDIR/undo_s1196.sh" 2>&1 | sed 's/^/   /'
  say "   finance $(wait200). Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
walk() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 300 "$FPY" -u -W ignore -B "$KDIR/walk_s1196.py" "$KDIR/to" ${1:-} 2>&1); }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for f in lab_discharge.py lab_door.py lab_k2.py; do d=finance; [ "$f" = lab_k2.py ] && d=labdata
  [ "$(m5 "$KDIR/to/$f")" = "$(to_of "$d/$f")" ] || { say "!! [1/6] the kit's $f is not at its TO pin - nothing installed"; exit 1; }; done
[ "$(m5 "$F")" = "$(to_of finance/lab_discharge.py)" ] && { say "$KIT: ALREADY INSTALLED."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
[ "$(m5 "$F" | cut -c1-8)" = "$FROM" ] || stop "!! [2/6] $F is $(m5 "$F" | cut -c1-8), not $FROM - STOP, nothing installed. Tell Claude."
[ "$(m5 "$FIN/lab_door.py")" = "$(to_of finance/lab_door.py)" ] || stop "!! [2/6] lab_door.py is not at S1194's TO - STOP, nothing installed. Tell Claude."
[ "$(m5 "$LAB/lab_k2.py")" = "$(to_of labdata/lab_k2.py)" ] || stop "!! [2/6] lab_k2.py is not at S1194's TO - STOP, nothing installed. Tell Claude."
[ -s "$LAB/lab.db" ] || stop "!! [2/6] $LAB/lab.db is not there - STOP, nothing installed. Tell Claude."
TOK=$("$SYSTEMCTL" show -p Environment "$SVC" 2>/dev/null | tr ' ' '\n' | sed -n 's/^FINANCE_CRON_TOKEN=//p')
[ -n "$TOK" ] || [ -n "${DOOR_CMD:-}" ] || stop "!! [2/6] the finance service's cron token could not be read - nothing installed. Tell Claude."
f0=$(hz); [ "$f0" = 200 ] || stop "!! [2/6] finance answers $f0 before the install - nothing installed"
for f in to/lab_discharge.py walk_s1196.py live_s1196.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$FPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile - nothing installed"; done
say "[2/6] lab_discharge.py at $FROM; lab_door.py and lab_k2.py at S1194's TO; lab.db there; finance $f0; the kit compiles"
nred=0; W0=""; for m in noowner billno paid k2count lmonly codecol namefirst rw; do R=$(walk $m | tail -1); W0="$W0 $m:${R#WALK }"
  case "$R" in "WALK "*) a=${R#WALK }; [ "${a%%/*}" != "${a#*/}" ] && nred=$((nred+1)) || true;; *) nred=$((nred+1));; esac; done
[ "$nred" -ge "$CONTROL_MIN" ] || stop "!! [3/6] the control: only $nred of 8 mutants went red ($W0) - nothing installed"
W1=$(walk); R1=$(echo "$W1" | tail -1)
case "$R1" in "WALK "*) a=${R1#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ] || { echo "$W1" | grep -E "^RED" | head -8 | cut -c1-260; stop "!! [3/6] the walk: $R1 - nothing installed"; };;
  *) echo "$W1" | tail -4 | cut -c1-220; stop "!! [3/6] the walk did not finish: $R1 - nothing installed";; esac
say "[3/6] the walk on a made-up lab.db (Labmate's test_master shape, font decoys): $R1; the control: $nred of 8 mutants red"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
PLACING=1
cp -p "$F" "$BAK" || restore "the backup"
{ cat "$KDIR/to/lab_discharge.py" > "$FIN/.lab_discharge.py.s1196" && chmod 644 "$FIN/.lab_discharge.py.s1196" && mv -f "$FIN/.lab_discharge.py.s1196" "$F"; } || restore "placing lab_discharge.py"
[ "$(m5 "$F")" = "$(to_of finance/lab_discharge.py)" ] || restore "the read back of lab_discharge.py"
T0=$(date +%s); "$SYSTEMCTL" restart "$SVC" || restore "the restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
d1=$(door /finance/lab/discharge); d2=$(door /finance/lab/discharge.xlsx)
[ "$d1" = 403 ] && [ "$d2" = 403 ] || restore "the page answers $d1 / the Excel $d2 to an unsigned caller (403 wanted)"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback|S1194 discharge page is not mounted|lab_door NOT mounted" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
say "[4/6] lab_discharge.py placed (backup .bak_S1196_$FROM), read back; $SVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the page and the Excel mounted and closed ($d1/$d2); the log clean"
L5=$(cd /tmp && PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 600 "$FPY" -W ignore -B "$KDIR/live_s1196.py" "$FIN" "$LAB/lab.db" 2>&1); rc=$?
echo "$L5" | cut -c1-300
[ $rc = 0 ] || restore "the live read: $(echo "$L5" | tail -1 | cut -c1-160)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
say "[5/6] the installed page and Excel from the live lab.db: every figure equal; the test names found"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1196.sh"
