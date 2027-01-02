#!/bin/bash
# =============================================================================
#  install_S1813_NK_DTH_EXCEL_LABPC.sh . kit S1813 (02-Jan-2027, NK Pathology, session 829) . the month's DTH Excel for the lab PC, read-only, by its own signed door.
#  Only after Dr Manoj's word. Three files changed; restarts clinic-finance once.   From the phone:  publish S1813
#  Undo: bash /root/deploy/repo/deploy_kits/S1813_NK_DTH_EXCEL_LABPC/undo_s1813.sh
# =============================================================================
KIT="S1813_NK_DTH_EXCEL_LABPC"; WALK="walk_s1813.py"; CONTROL_RED_MIN=7
FILES="finance/lab_dthxl.py finance/lab_dthpay.py finance/finance_app.py"
declare -A FROMS=([finance/lab_dthxl.py]=78b36ee2 [finance/lab_dthpay.py]=7dff2be8 [finance/finance_app.py]=b30413d4)
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FIN="$ROOT/finance"; REG="$ROOT/staff_register"; APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; LIVE_DB="${LIVE_DB:-$FIN/finance.db}"; LAB="${LAB:-$ROOT/labdata}"; ASSETS_DB="${ASSETS_DB:-$ROOT/assetapp/assets.db}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVCS=(clinic-finance)
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1813_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else for s in "${SVCS[@]}"; do journalctl -u "$s" --since "@$T0" --no-pager 2>/dev/null; done; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
restart() { for s in "${SVCS[@]}"; do "$SYSTEMCTL" restart "$s" || return 1; done; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { for f in $FILES; do rm -f "$ROOT/$f.s1813"; done; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
at_from() { if [ "${FROMS[$1]}" = absent ]; then [ ! -e "$ROOT/$1" ]; else [ "$(m5 "$ROOT/$1" | cut -c1-8)" = "${FROMS[$1]}" ]; fi; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  ROOT="$ROOT" NORESTART=1 bash "$KDIR/undo_s1813.sh" 2>&1 | sed 's/^/   /'
  restart || true
  local back=1; for f in $FILES; do at_from "$f" || back=0; done
  say "   all files $( [ $back = 1 ] && echo back || echo 'NOT BACK'); restarted: finance $(wait200 8106 /finance/healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { (cd /tmp && "$APY" -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null 2>&1); [ -s "$2" ]; }
layout() { mkdir -p "$1/finance_ui" "$1/spine"; \cp -p "$FIN"/*.py "$FIN"/*.json "$FIN"/*.html "$FIN"/*.sql "$1/" 2>/dev/null; \cp -p "$FIN"/spine/*.py "$FIN"/spine/*.json "$1/spine/" 2>/dev/null; rm -rf "$1/_off" "$1/_cache"; }
wk() { (cd /tmp && env -i PATH="$PATH" HOME="$HOME" TMPDIR="$SCR" TZ=Asia/Kolkata PYTHONIOENCODING=utf-8 PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" PYTHONPYCACHEPREFIX="$SCR/pyc" PYTHONHASHSEED=0 \
         nice -n 10 timeout 300 "$APY" -W ignore -B "$KDIR/$1" "$2" "$SCR/live" 2>&1); }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/5] KIT_ID.txt names another kit - nothing installed"; exit 1; }
ALL=1; for f in $FILES; do [ "$(m5 "$ROOT/$f")" = "$(to_pin "$f")" ] || ALL=0; done
[ "$ALL" = 1 ] && { say "$KIT: ALREADY INSTALLED - the files at their TO pins."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/5] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/5] kit gates green; the build lock taken by $KIT"
else say "!! [1/5] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for f in $FILES; do
  if [ "${FROMS[$f]}" = absent ]; then [ ! -e "$ROOT/$f" ] || stop "!! [2/5] $ROOT/$f is there already and is not this kit's - STOP, nothing installed. Tell Claude."
  else at_from "$f" || stop "!! [2/5] $f is $(m5 "$ROOT/$f" | cut -c1-8), not ${FROMS[$f]} - changed after this kit was built. STOP, nothing installed. Tell Claude."; fi
done
mkdir -p "$SCR/new" && "$APY" -B "$KDIR/make_s1813.py" "$FIN" "$SCR/new" || stop "!! [2/5] the files could not be made from the live ones - nothing installed"
for f in $FILES; do [ "$(m5 "$SCR/new/$(basename "$f")")" = "$(to_pin "$f")" ] || stop "!! [2/5] the made $f is not at its TO pin - nothing installed"; done
for f in $FILES; do case "$f" in *.html) continue;; esac; for P in "$APY" "$VPY"; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$P" -W ignore -m py_compile "$SCR/new/$(basename "$f")" || stop "!! [2/5] $f does not compile on $P - nothing installed"; done; done
[ -s "$LIVE_DB" ] && [ -s "$FIN/expense_feed.py" ] && [ -s "$ASSETS_DB" ] && [ -s "$LAB/lab.db" ] || stop "!! [2/5] finance.db, lab.db, assets.db or the expense feed is not there - nothing installed. Tell Claude."
say "[2/5] the live files read at their pins; the kit compiles on both pythons"
layout "$SCR/live"; \cp -p "$LAB"/*.py "$SCR/live/" 2>/dev/null; true
say "[3/5] the walk: the real pages on made-up data, as every login (nothing live is touched) ..."
wk "$WALK" "$SCR/new" > "$SCR/wn.txt" & wk "$WALK" "$SCR/live" > "$SCR/wo.txt" & wk walk_s1809.py "$SCR/new" > "$SCR/d1.txt" & wk walk_s1643.py "$SCR/new" > "$SCR/rn.txt" & wk walk_s1643.py "$SCR/live" > "$SCR/ro.txt" & wait
R1=$(grep "^WALK" "$SCR/wn.txt" | tail -1); R0=$(grep -c "^RED" "$SCR/wo.txt"); G1=$(grep "^WALK" "$SCR/rn.txt" | tail -1); G0=$(grep "^WALK" "$SCR/ro.txt" | tail -1)
[ "$R1" = "WALK 7/7" ] && [ "$R0" -ge "$CONTROL_RED_MIN" ] && [ -n "$G1" ] && [ "$G1" = "$G0" ] && grep -q "^WALK 7/7" "$SCR/d1.txt" || { grep -hE "^RED|Error" "$SCR/wn.txt" "$SCR/rn.txt" | head -6 | cut -c1-240; stop "!! [3/5] the walk: $R1, control reds $R0, walk_s1643 new ${G1:-none}, live ${G0:-none} - nothing installed. Send a photo of this screen to Claude."; }
say "[3/5] the lab PC's Excel: $R1 green, the live files $R0 red (the control); walk_s1643 $G1, the same as the live file; the owner's Excel as before"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
f0=$(hz 8106 /finance/healthz); [ "$f0" = 200 ] || stop "!! [4/5] before the install finance $f0 - nothing installed"
BK="$LIVE_DB.bak_S1813_$STAMP"; copydb "$LIVE_DB" "$BK" && chmod 600 "$BK" || stop "!! [4/5] could not back up finance.db - nothing placed"
LBK="$LAB/lab.db.bak_S1813_$STAMP"; copydb "$LAB/lab.db" "$LBK" && chmod 600 "$LBK" || stop "!! [4/5] could not back up lab.db - nothing placed"
for f in $FILES; do
  FR="${FROMS[$f]}"; REF="$ROOT/$f"; [ "$FR" = absent ] && REF="$FIN/expense_feed.py"
  [ "$FR" = absent ] || { \cp -p "$ROOT/$f" "$ROOT/$f.bak_S1813_$FR" && [ "$(m5 "$ROOT/$f.bak_S1813_$FR" | cut -c1-8)" = "$FR" ]; } || stop "!! [4/5] could not back up $f - nothing placed"
  { cat "$SCR/new/$(basename "$f")" > "$ROOT/$f.s1813" && chmod --reference="$REF" "$ROOT/$f.s1813" && chown --reference="$REF" "$ROOT/$f.s1813" && [ "$(m5 "$ROOT/$f.s1813")" = "$(to_pin "$f")" ]; } || stop "!! [4/5] could not stage $f - nothing placed"
done
PLACING=1
for f in $FILES; do mv -f "$ROOT/$f.s1813" "$ROOT/$f" || restore "the rename of $f"; [ "$(m5 "$ROOT/$f")" = "$(to_pin "$f")" ] || restore "the read back of $f"; done
T0=$(date +%s); restart || restore "a restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/5]"
c1=$(wait200 8106 /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback|(lab_door|lab_dthdis|lab_dthpay|lab_dthxl).*(NOT mounted|not read)" | head -3)
[ -z "$bad" ] || restore "a service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/5]"
for x in "8106 /finance/lab/dth" "8106 /finance/lab/dth/discharge" "8106 /finance/lab/subah/discharge"; do
  set -- $x; h=$(hz "$1" "$2"); case "$h" in 200|000|5*) restore "$2 answers $h to a visitor";; esac; done
h=$(curl -s -m 20 -X POST "http://127.0.0.1:${PORT:-8106}/finance/api/lab/dthxl" -d x 2>/dev/null); [ -n "${HEALTH_CMD:-}" ] || case "$h" in *NOT_YOU*) :;; *) restore "the lab PC's door does not answer as it should";; esac
PLACING=0
say "[4/5] three files placed (backups .bak_S1813_<old pin>), read back; finance $c1; the log clean; the doors refuse a visitor"
say "[5/5] backups: $BK · $LBK"
say "$KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Look: https://followup.dr-manoj.in/finance/lab/dthpay . Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1813.sh"
