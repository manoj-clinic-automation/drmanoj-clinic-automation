#!/bin/bash
# =============================================================================
#  install_S1723_LAB_COSTS_IN_FORCE.sh . NK Pathology, session 818, 29-Dec-2026 -- the costs the purchase bills prove, in force (his word 20:37): see README.md.
#  /root/finance/lab_master.py 589650eb and /root/finance/lab_test_costs.py 9b1aaa8b -> TO_PINS. lab.db: m_cost rows (via S1723) and the closed months frozen
#  again; lab.db backed up first (the backup API). No crontab change. Restarts clinic-finance.
#  Proof: walk_s1723 (control: the live files, red).
# =============================================================================
set -u
KIT="S1723_LAB_COSTS_IN_FORCE"
KDIR="$(cd "$(dirname "$0")" && pwd)"
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; FPY="${FPY:-/usr/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
FILES="lab_master.py:589650eb lab_test_costs.py:9b1aaa8b"; DOORPIN=963d2788
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1723_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:8106/finance/healthz"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 20 -w '%{http_code}' "http://127.0.0.1:8106$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$SVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
flogcat() { if [ -n "${LOGCAT_CMD:-}" ]; then $LOGCAT_CMD "$@"; else journalctl -u "$SVC" -o cat --no-pager "$@" 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$FIN/.lab_master.py.s1723" "$FIN/.lab_test_costs.py.s1723"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  FIN="$FIN" LAB="$LAB" FPY="$FPY" SYSTEMCTL="$SYSTEMCTL" SVC="$SVC" bash "$KDIR/undo_s1723.sh" 2>&1 | sed 's/^/   /'
  say "   finance $(wait200). Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
pyw() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout "${WT:-600}" "$FPY" -W ignore -B "$@" 2>&1); }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/5] KIT_ID.txt names another kit - nothing installed"; exit 1; }
same=0
for x in $FILES; do f="${x%%:*}"
  [ -n "$(to_of $f)" ] && [ "$(m5 "$KDIR/to/$f")" = "$(to_of $f)" ] || { say "!! [1/5] the kit's $f is not at its TO pin - nothing installed"; exit 1; }
  [ "$(m5 "$FIN/$f")" = "$(to_of $f)" ] && same=$((same+1)); done
[ "$same" = 2 ] && { say "$KIT: ALREADY INSTALLED."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/5] DRY RUN: kit gates green; no lock"
else for _t in $(seq 1 40); do mkdir "$LOCK" 2>/dev/null && { TOOK_LOCK=1; break; }; sleep "${LOCKNAP:-15}"; done
  [ "$TOOK_LOCK" = 1 ] || { say "!! [1/5] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; }
  echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/5] kit gates green; the build lock taken by $KIT"; fi
for x in $FILES; do f="${x%%:*}"; p="${x##*:}"
  [ "$(m5 "$FIN/$f" | cut -c1-8)" = "$p" ] || stop "!! [2/5] $FIN/$f is $(m5 "$FIN/$f" | cut -c1-8), not $p - STOP, nothing installed. Tell Claude."
  [ "$(m5 "$KDIR/was/$f")" = "$(m5 "$FIN/$f")" ] || stop "!! [2/5] the kit's was/$f is not the live file - nothing installed"; done
for p in "lab_door.py $DOORPIN" "lab_test_list.py b37addbd" "lab_volumes.py 027e8e6e" "lab_costs.py 5e31e50d" "lab_masters_page.py 3952da61" "lab_journey.py 3afc44ab" "lab_journey_web.py 3d36bd33" \
         "lab_month.py c9a23030" "lab_staff.py e750b91a" "lab_owner.py b552f431" "lab_discharge.py b5f8acd0" "lab_look.py ad4af587"; do set -- $p
  [ "$(m5 "$FIN/$1" | cut -c1-8)" = "$2" ] || stop "!! [2/5] $FIN/$1 is not at $2 - STOP, nothing installed. Tell Claude."; done
f0=$(hz); [ "$f0" = 200 ] || stop "!! [2/5] finance answers $f0 before the install - nothing installed"
mkdir -p "$SCR/live" "$SCR/new" && \cp -p "$FIN"/lab_*.py "$FIN/lab_msg_macro.json" "$FIN/staff_home.py" "$FIN/home_foot.py" "$FIN/bhawna_home.py" "$FIN/reception_home.py" \
  "$FIN/shavez_home.py" "$SCR/live/" && \cp -p "$SCR"/live/* "$SCR/new/" && \cp -p "$KDIR"/to/*.py "$SCR/new/" || stop "!! [2/5] could not lay out the walk folder"
for f in to/lab_master.py to/lab_test_costs.py apply_s1723.py walk_s1723.py log_look.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$FPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/5] $f does not compile - nothing installed"; done
say "[2/5] lab_master.py, lab_test_costs.py and the lab files it stands on at their pins; finance $f0; the kit compiles"
W1=$(pyw "$KDIR/walk_s1723.py" "$SCR/new" "$SCR/live")
R1=$(echo "$W1" | grep "^WALK" | tail -1); C1=$(echo "$W1" | grep "^CONTROL" | tail -1 | cut -d' ' -f1-2)
[ "$R1" = "WALK 84/84" ] || { echo "$W1" | grep -E "RED" | head -8 | cut -c1-260; stop "!! [3/5] the walk: $R1 - nothing installed"; }
[ "$C1" = "CONTROL red" ] || stop "!! [3/5] the walk's control did not go red: $C1 - it proves nothing, nothing installed"
say "[3/5] the costs put in force on made-up data: $R1; its control (the live files) red"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walks green; NOTHING written"; exit 0; fi
PLACING=1
DBB="$LAB/lab.db.bak_S1723_$STAMP"
(cd /tmp && "$FPY" -B -c "import sqlite3,sys; a=sqlite3.connect('file:%s?mode=ro'%sys.argv[1],uri=True); b=sqlite3.connect(sys.argv[2]); a.backup(b); print(b.execute('PRAGMA quick_check').fetchone()[0])" "$LAB/lab.db" "$DBB" 2>&1 | grep -qx ok) \
  && chmod 600 "$DBB" || restore "the backup of lab.db"
for x in $FILES; do f="${x%%:*}"; p="${x##*:}"
  b="$FIN/$f.bak_S1723_$p"; cp -p "$FIN/$f" "$b" && chmod 600 "$b" || restore "the backup of $f"; done
for x in $FILES; do f="${x%%:*}"; tmp="$FIN/.$f.s1723"
  { cat "$KDIR/to/$f" > "$tmp" && chmod --reference="$FIN/$f" "$tmp" && chown --reference="$FIN/$f" "$tmp" && mv -f "$tmp" "$FIN/$f"; } || restore "placing $f"
  [ "$(m5 "$FIN/$f")" = "$(to_of $f)" ] || restore "the read back of $f"; done
T0=$(date +%s); "$SYSTEMCTL" restart "$SVC" || restore "the restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/5]"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
DD=""
for d in /finance/lab/tests /finance/lab/tests/costs /finance/lab/volumes /finance/lab/volumes/api/state /finance/lab/volumes/xlsx; do
  x=$(door "$d"); DD="$DD$x "; case "$x" in 302|401|403) ;; *) restore "$d answers $x to an unsigned caller (closed wanted)";; esac; done
sleep "${NAP:-6}"
bad=$(flog | grep -iE "is not mounted|are not mounted|NOT mounted" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
LL=$(flogcat --since "@$T0" | "$FPY" -B "$KDIR/log_look.py"); ll=$?; LOGSAID="the log clean"
[ "$ll" = 1 ] && { echo "$LL" | sed 's/^/      /'; restore "an error in the lab's own pages after the restart (above)"; }
[ "$LL" = "LOG no error" ] || { echo "$LL" | sed 's/^/      /'; LOGSAID="the lab's pages clean in the log"; }
say "[4/5] the two files placed (backups .bak_S1723_*, $DBB), read back; $SVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the pages closed to an unsigned caller ($DD); $LOGSAID"
ap() { (cd /tmp && LAB_DB="$LAB/lab.db" TZ=Asia/Kolkata timeout "${WT:-600}" "$FPY" -W ignore -B "$KDIR/apply_s1723.py" "$FIN" "$1" 2>&1); }
B0=$(ap show | head -1); AP=$(ap apply | tail -1)
echo "$AP" | grep -q "^APPLIED 29 rows, 15 tests" || restore "the costs: $(echo "$AP" | cut -c1-200)"
say "[5/5] $AP"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red after the costs"
FZ=$(cd /tmp && TZ=Asia/Kolkata timeout "${WT:-600}" "$FPY" -W ignore -B "$FIN/lab_volumes.py" refreeze "$KIT: costs from the purchase bills" 2>&1 | tail -1)
echo "$FZ" | grep -q "^20.*frozen again" || restore "the closed months frozen again: $(echo "$FZ" | cut -c1-200)"
echo "$FZ" >> "$LAB/volumes.log"
B1=$(ap show | head -1); echo "$B1" | grep -q "^REAGENTS" || restore "the figures read back: $(echo "$B1" | cut -c1-200)"
say "      before: $B0"; say "      after:  $B1"
PLACING=0
say "[5/5] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash $KDIR/undo_s1723.sh"
