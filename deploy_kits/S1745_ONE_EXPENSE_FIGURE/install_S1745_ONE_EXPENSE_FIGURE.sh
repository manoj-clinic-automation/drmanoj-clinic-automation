#!/bin/bash
# =============================================================================
#  install_S1745_ONE_EXPENSE_FIGURE.sh . kit S1745 (30-Dec-2026, the parent, session 828) . D1768, his 11:06 'one source for all expense data'.
#   The X-ray's expenses on the console's month view and on the X-ray page's costs are the expense table's own rows, the same as on Net profit
#   (F-2545: the X-ray page no longer waits for the Scan App in the browser); the Group board says to which day the shop's cash and UPI run.
#  Files: finance/xray_place.py, month_read.py, month_page.html, group_revenue.py. No table, no crontab line, no data step.
#  About a minute; restarts clinic-finance once.
#  One word from the phone:  publish S1745   (DRY=1 before bash: gates and walk only.)
#  Undo: bash /root/deploy/repo/deploy_kits/S1745_ONE_EXPENSE_FIGURE/undo_s1745.sh   (before S1743's undo, if both are to go)
# =============================================================================
KIT="S1745_ONE_EXPENSE_FIGURE"; WALK="walk_s1745.py"; CONTROL_RED_MIN=9
FILES="finance/xray_place.py finance/month_read.py finance/month_page.html finance/group_revenue.py"
declare -A FROMS=([finance/xray_place.py]=84bea742 [finance/month_read.py]=d712b5e7 [finance/month_page.html]=06b0999b [finance/group_revenue.py]=4899b6da)
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FIN="$ROOT/finance"; REG="$ROOT/staff_register"; APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; LIVE_DB="${LIVE_DB:-$FIN/finance.db}"; REG_DB="${REG_DB:-$REG/staff_register.db}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVCS=(clinic-finance)
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1745_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else for s in "${SVCS[@]}"; do journalctl -u "$s" --since "@$T0" --no-pager 2>/dev/null; done; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
restart() { for s in "${SVCS[@]}"; do "$SYSTEMCTL" restart "$s" || return 1; done; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { for f in $FILES; do rm -f "$ROOT/$f.s1745"; done; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
at_from() { if [ "${FROMS[$1]}" = absent ]; then [ ! -e "$ROOT/$1" ]; else [ "$(m5 "$ROOT/$1" | cut -c1-8)" = "${FROMS[$1]}" ]; fi; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  ROOT="$ROOT" NORESTART=1 bash "$KDIR/undo_s1745.sh" 2>&1 | sed 's/^/   /'
  restart || true
  local back=1; for f in $FILES; do at_from "$f" || back=0; done
  say "   all files $( [ $back = 1 ] && echo back || echo 'NOT BACK'); restarted: finance $(wait200 8106 /finance/healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { (cd /tmp && "$APY" -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null 2>&1); [ -s "$2" ]; }
layout() { mkdir -p "$1/finance_ui" "$1/spine"; \cp -p "$FIN"/*.py "$FIN"/*.json "$FIN"/*.html "$FIN"/*.sql "$1/" 2>/dev/null; \cp -p "$FIN"/spine/*.py "$FIN"/spine/*.json "$1/spine/" 2>/dev/null; rm -rf "$1/_off" "$1/_cache"; }
pyr() { (cd /tmp && env -i PATH="$PATH" HOME="$HOME" TMPDIR="$SCR" TZ=Asia/Kolkata PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" PYTHONPYCACHEPREFIX="$SCR/pyc" PYTHONHASHSEED=0 \
         FIN="$1" DB="$2" TMP="$1/_t" HTML="$1/month_page.html" nice -n 10 timeout 400 "$APY" -u -W ignore -B "$KDIR/$WALK" 2>&1); }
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
[ -s "$LIVE_DB" ] && [ -s "$FIN/expense_feed.py" ] || stop "!! [2/5] finance.db or the expense feed is not there - nothing installed. Tell Claude."
say "[2/5] the live files read at their pins; the kit compiles on both pythons"
copydb "$LIVE_DB" "$SCR/w.db" && \cp -p "$SCR/w.db" "$SCR/c.db" || stop "!! [3/5] no copy of finance.db - nothing installed"
layout "$SCR/ctl"; layout "$SCR/new"; for f in $FILES; do \cp -p "$KDIR/to/$(basename "$f")" "$SCR/new/"; done
say "[3/5] the walk: the real pages on a copy (nothing live is touched) ..."
WN=$(pyr "$SCR/new" "$SCR/w.db"); WO=$(pyr "$SCR/ctl" "$SCR/c.db"); RN=$(reds "$WN"); RO=$(reds "$WO")
[ "${RN:-x}" = 0 ] || { echo "$WN" | grep -E "^RED|Traceback|Error" | head -8 | cut -c1-240; stop "!! [3/5] the walk on the new files: ${RN:-?} check(s) red - nothing installed. Send a photo of this screen to Claude."; }
[ "${RO:-0}" -ge "$CONTROL_RED_MIN" ] || stop "!! [3/5] the control: the live files fail ${RO:-?} checks (at least $CONTROL_RED_MIN expected) - nothing installed"
say "[3/5] the walk: new $(echo "$WN" | grep ' of [0-9]* green' | awk '{print $1"/"$3}') green, the live files $RO red (the control)"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
f0=$(hz 8106 /finance/healthz); [ "$f0" = 200 ] || stop "!! [4/5] before the install finance $f0 - nothing installed"
for f in $FILES; do
  FR="${FROMS[$f]}"; REF="$ROOT/$f"
  \cp -p "$ROOT/$f" "$ROOT/$f.bak_S1745_$FR" && [ "$(m5 "$ROOT/$f.bak_S1745_$FR" | cut -c1-8)" = "$FR" ] || stop "!! [4/5] could not back up $f - nothing placed"
  { cat "$KDIR/to/$(basename "$f")" > "$ROOT/$f.s1745" && chmod --reference="$REF" "$ROOT/$f.s1745" && chown --reference="$REF" "$ROOT/$f.s1745" && [ "$(m5 "$ROOT/$f.s1745")" = "$(to_pin "$f")" ]; } || stop "!! [4/5] could not stage $f - nothing placed"
done
PLACING=1
for f in $FILES; do mv -f "$ROOT/$f.s1745" "$ROOT/$f" || restore "the rename of $f"; [ "$(m5 "$ROOT/$f")" = "$(to_pin "$f")" ] || restore "the read back of $f"; done
T0=$(date +%s); restart || restore "a restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/5]"
c1=$(wait200 8106 /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback|S1745:|(group_revenue|xray_film|xray_place|owner_console) .*NOT mounted" | head -3)
[ -z "$bad" ] || restore "a service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/5]"
for x in "8106 /finance/group" "8106 /finance/slips/xray" "8106 /finance/console" "8106 /finance/console/api/month"; do
  set -- $x; h=$(hz "$1" "$2"); case "$h" in 200|404|000|5*) restore "$2 answers $h to a visitor";; esac; done
PLACING=0
say "[4/5] four files placed (backups .bak_S1745_<old pin>), read back; finance $c1; the log clean; the doors refuse a visitor"
say "[5/5] no data step: the pages read the table as it stands"
say "$KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). X-ray costs: https://followup.dr-manoj.in/finance/slips/xray?tab=costs . Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1745.sh"
