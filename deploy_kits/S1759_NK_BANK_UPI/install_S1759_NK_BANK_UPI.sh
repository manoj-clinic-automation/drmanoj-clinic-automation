#!/bin/bash
# =============================================================================
#  install_S1759_NK_BANK_UPI.sh . kit S1759 (31-Dec-2026, NK Pathology, session 829) . his word 09:23, 31-Dec: "Update all our systems and records with this bank UPI".
#   A month's UPI on NK's pages is the bank's figure; what reception entered stands beside it. A payment counted twice in December (3,360) is counted once.
#  Files: finance/lab_bankupi.py (new), finance/lab_month.py, finance/lab_dashboard.py, finance/lab_journey_web.py. Data: NK's own new table lab_bank_day in finance.db (274 day totals).
#  About four minutes; restarts clinic-finance once.   One word from the phone:  publish S1759   (DRY=1 before bash: gates and walk only.)
#  Undo: bash /root/deploy/repo/deploy_kits/S1759_NK_BANK_UPI/undo_s1759.sh
# =============================================================================
KIT="S1759_NK_BANK_UPI"; WALK="walk_s1759.py"; CONTROL_RED_MIN=15
FILES="finance/lab_bankupi.py finance/lab_month.py finance/lab_dashboard.py finance/lab_journey_web.py"
declare -A FROMS=([finance/lab_bankupi.py]=absent [finance/lab_month.py]=0f05408a [finance/lab_dashboard.py]=bea03340 [finance/lab_journey_web.py]=54da6f2d)
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FIN="$ROOT/finance"; REG="$ROOT/staff_register"; APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; LIVE_DB="${LIVE_DB:-$FIN/finance.db}"; LAB="${LAB:-$ROOT/labdata}"; ASSETS_DB="${ASSETS_DB:-$ROOT/assetapp/assets.db}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVCS=(clinic-finance)
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1759_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else for s in "${SVCS[@]}"; do journalctl -u "$s" --since "@$T0" --no-pager 2>/dev/null; done; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
restart() { for s in "${SVCS[@]}"; do "$SYSTEMCTL" restart "$s" || return 1; done; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { for f in $FILES; do rm -f "$ROOT/$f.s1759"; done; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
at_from() { if [ "${FROMS[$1]}" = absent ]; then [ ! -e "$ROOT/$1" ]; else [ "$(m5 "$ROOT/$1" | cut -c1-8)" = "${FROMS[$1]}" ]; fi; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  ROOT="$ROOT" NORESTART=1 bash "$KDIR/undo_s1759.sh" 2>&1 | sed 's/^/   /'
  restart || true
  local back=1; for f in $FILES; do at_from "$f" || back=0; done
  say "   all files $( [ $back = 1 ] && echo back || echo 'NOT BACK'); restarted: finance $(wait200 8106 /finance/healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { (cd /tmp && "$APY" -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null 2>&1); [ -s "$2" ]; }
layout() { mkdir -p "$1/finance_ui" "$1/spine"; \cp -p "$FIN"/*.py "$FIN"/*.json "$FIN"/*.html "$FIN"/*.sql "$1/" 2>/dev/null; \cp -p "$FIN"/spine/*.py "$FIN"/spine/*.json "$1/spine/" 2>/dev/null; rm -rf "$1/_off" "$1/_cache"; }
pyr() { (cd /tmp && env -i PATH="$PATH" HOME="$HOME" TMPDIR="$SCR" TZ=Asia/Kolkata PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" PYTHONPYCACHEPREFIX="$SCR/pyc" PYTHONHASHSEED=0 \
         FIN="$1" DB="$2" LABDB="$1/_t/l.db" ASSETS="$1/_t/a.db" TMP="$1/_t" STMT="$KDIR/statement_days.txt" nice -n 10 timeout 400 "$APY" -u -W ignore -B "$KDIR/$WALK" 2>&1); }
reds() { echo "$1" | awk '/ of [0-9]+ green/{print $3-$1}' | tail -1; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/5] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for f in $FILES; do [ "$(m5 "$KDIR/to/$(basename "$f")")" = "$(to_pin "$f")" ] || { say "!! [1/5] the kit's $f is not at its TO pin - nothing installed"; exit 1; }; done
ALL=1; for f in $FILES; do [ "$(m5 "$ROOT/$f")" = "$(to_pin "$f")" ] || ALL=0; done
[ "$ALL" = 1 ] && { say "$KIT: ALREADY INSTALLED - all four files at their TO pins."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/5] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/5] kit gates green; the build lock taken by $KIT"
else say "!! [1/5] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for f in $FILES; do
  if [ "${FROMS[$f]}" = absent ]; then [ ! -e "$ROOT/$f" ] || stop "!! [2/5] $ROOT/$f is there already and is not this kit's - STOP, nothing installed. Tell Claude."
  else at_from "$f" || stop "!! [2/5] $f is $(m5 "$ROOT/$f" | cut -c1-8), not ${FROMS[$f]} - changed after this kit was built. STOP, nothing installed. Tell Claude."; fi
done
for f in $FILES; do case "$f" in *.html) continue;; esac; for P in "$APY" "$VPY"; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$P" -W ignore -m py_compile "$KDIR/to/$(basename "$f")" || stop "!! [2/5] $f does not compile on $P - nothing installed"; done; done
[ "$(m5 "$FIN/expense_feed.py" | cut -c1-8)$(m5 "$FIN/group_revenue.py" | cut -c1-8)$(m5 "$FIN/lab_journey.py" | cut -c1-8)" = 8d62ae1e8b72a74e3afc44ab ] || stop "!! [2/5] expense_feed.py, group_revenue.py or lab_journey.py changed after this kit was built - nothing installed. Tell Claude."
[ -s "$LIVE_DB" ] && [ -s "$FIN/expense_feed.py" ] && [ -s "$ASSETS_DB" ] && [ -s "$LAB/lab.db" ] || stop "!! [2/5] finance.db, lab.db, assets.db or the expense feed is not there - nothing installed. Tell Claude."
say "[2/5] the live files read at their pins; the kit compiles on both pythons"
copydb "$LIVE_DB" "$SCR/w.db" && \cp -p "$SCR/w.db" "$SCR/c.db" || stop "!! [3/5] no copy of finance.db - nothing installed"
layout "$SCR/ctl"; layout "$SCR/new"; for f in $FILES; do \cp -p "$KDIR/to/$(basename "$f")" "$SCR/new/"; done
for v in ctl new; do mkdir -p "$SCR/$v/_t/home/cache" "$SCR/$v/_t/home/dth"; \cp -rp "$LAB/cache/month" "$SCR/$v/_t/home/cache/" 2>/dev/null
  copydb "$LAB/lab.db" "$SCR/$v/_t/l.db" && copydb "$ASSETS_DB" "$SCR/$v/_t/a.db" || stop "!! [3/5] no copy of lab.db or assets.db - nothing installed"
  [ -s "$LAB/dth/lab.db" ] && copydb "$LAB/dth/lab.db" "$SCR/$v/_t/home/dth/lab.db"; done
say "[3/5] the walk: the real pages on a copy (nothing live is touched) ..."
pyr "$SCR/new" "$SCR/w.db" > "$SCR/wn.txt" & pyr "$SCR/ctl" "$SCR/c.db" > "$SCR/wo.txt" & wait; WN=$(cat "$SCR/wn.txt"); WO=$(cat "$SCR/wo.txt"); RN=$(reds "$WN"); RO=$(reds "$WO")
[ "${RN:-x}" = 0 ] || { echo "$WN" | grep -E "^RED|Traceback|Error" | head -8 | cut -c1-240; stop "!! [3/5] the walk on the new files: ${RN:-?} check(s) red - nothing installed. Send a photo of this screen to Claude."; }
[ "${RO:-0}" -ge "$CONTROL_RED_MIN" ] || stop "!! [3/5] the control: the live files fail ${RO:-?} checks (at least $CONTROL_RED_MIN expected) - nothing installed"
say "[3/5] the walk: new $(echo "$WN" | grep ' of [0-9]* green' | awk '{print $1"/"$3}') green, the live files $RO red (the control)"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
f0=$(hz 8106 /finance/healthz); [ "$f0" = 200 ] || stop "!! [4/5] before the install finance $f0 - nothing installed"
BK="$LIVE_DB.bak_S1759_$STAMP"; copydb "$LIVE_DB" "$BK" && chmod 600 "$BK" || stop "!! [4/5] could not back up finance.db - nothing placed"
LBK="$LAB/lab.db.bak_S1759_$STAMP"; copydb "$LAB/lab.db" "$LBK" && chmod 600 "$LBK" || stop "!! [4/5] could not back up lab.db - nothing placed"
for f in $FILES; do
  FR="${FROMS[$f]}"; REF="$ROOT/$f"; [ "$FR" = absent ] && REF="$FIN/expense_feed.py"
  [ "$FR" = absent ] || { \cp -p "$ROOT/$f" "$ROOT/$f.bak_S1759_$FR" && [ "$(m5 "$ROOT/$f.bak_S1759_$FR" | cut -c1-8)" = "$FR" ]; } || stop "!! [4/5] could not back up $f - nothing placed"
  { cat "$KDIR/to/$(basename "$f")" > "$ROOT/$f.s1759" && chmod --reference="$REF" "$ROOT/$f.s1759" && chown --reference="$REF" "$ROOT/$f.s1759" && [ "$(m5 "$ROOT/$f.s1759")" = "$(to_pin "$f")" ]; } || stop "!! [4/5] could not stage $f - nothing placed"
done
PLACING=1
for f in $FILES; do mv -f "$ROOT/$f.s1759" "$ROOT/$f" || restore "the rename of $f"; [ "$(m5 "$ROOT/$f")" = "$(to_pin "$f")" ] || restore "the read back of $f"; done
LD=$(cd /tmp && PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -B "$FIN/lab_bankupi.py" load "$KDIR/statement_days.txt" "$LIVE_DB" 2>&1) || restore "the statement's day totals: $(echo "$LD" | tail -1 | cut -c1-120)"
N=$(cd /tmp && "$APY" -c "import sqlite3,sys; print('%d %d' % sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True).execute('SELECT COUNT(*), SUM(amount_p) FROM lab_bank_day').fetchone())" "$LIVE_DB" 2>&1)
[ "$N" = "274 78402200" ] || restore "the read back of the day totals: $N"
T0=$(date +%s); restart || restore "a restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/5]"
c1=$(wait200 8106 /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback|(group_revenue|lab_month|lab_expense|lab_door|lab_dashboard|lab_bankupi).*(NOT mounted|not read)" | head -3)
[ -z "$bad" ] || restore "a service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/5]"
for x in "8106 /finance/lab/month/dashboard" "8106 /finance/lab/me" "8106 /finance/group" "8106 /finance/group/profit" "8106 /finance/lab/month"; do
  set -- $x; h=$(hz "$1" "$2"); case "$h" in 200|000|5*) restore "$2 answers $h to a visitor";; esac; done
PLACING=0
say "[4/5] four files placed; $LD; (backups .bak_S1759_<old pin>), read back; finance $c1; the log clean; the doors refuse a visitor"
say "[5/5] backups: $BK · $LBK"
say "$KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Look: https://followup.dr-manoj.in/finance/lab/month/dashboard . Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1759.sh"
