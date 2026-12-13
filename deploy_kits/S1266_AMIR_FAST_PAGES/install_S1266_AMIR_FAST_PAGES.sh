#!/bin/bash
# =============================================================================
#  install_S1266_AMIR_FAST_PAGES.sh · kit S1266 (13-Dec-2026, Sanjeevni session 687) · his word 16:01 IST ("if Amir's issue can be fixed, go ahead")
#   Amir's pages (his day steps and his stock board) took 6-11 s on a cold hit and 0.5-0.8 s warm: the stock-check report they need was
#   rebuilt inside each of the two gunicorn workers, every 10 min and after every Marg feed. Now the SAME report (same function, same rules:
#   its input stamp, 600 s at most) is kept in one side file both workers share, and a 2-minute warmer (08:00-21:58) builds it before he asks.
#   finance/stock_app.py           5d83a852 -> TO : one block appended (_report_cached shared; s1266_warm).
#   finance/report_warm_s1266.py   NEW            : the warmer (reads finance.db READ-ONLY).
#   crontab                        + one line tagged # S1266_AMIR_FAST_PAGES.
#   side file /root/finance/_cache/report_cache_s1266.db (a cache; deleting it is always safe).
#  [3/6] = the walk (10 cases over a copy of the live finance.db) on the new file and on the old one (the control); five mutants, each red.
#  One line (keeps running if the window closes; its output also in /root/deploy/S1266_install.log):
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1266kit && \cp -rp /root/deploy/repo/deploy_kits/S1266_AMIR_FAST_PAGES /tmp/s1266kit && : > /root/deploy/S1266_install.log && (setsid nohup bash /tmp/s1266kit/install_S1266_AMIR_FAST_PAGES.sh > /root/deploy/S1266_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1266_install.log)
#  (DRY=1 before bash: every gate, the walk, the control and the mutants on copies; NOTHING written.)
#  Switch: touch /root/finance/_off/S1266_OFF -> the old road exactly.  Undo: bash /root/deploy/repo/deploy_kits/S1266_AMIR_FAST_PAGES/undo_s1266.sh
# =============================================================================
set -u
KIT="S1266_AMIR_FAST_PAGES"; TAG="# S1266_AMIR_FAST_PAGES"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVCS=(clinic-finance); CRON="${CRONTAB_CMD:-crontab}"
FROM_SA=5d83a852
CONTROL_RED_MIN="${CONTROL_RED_MIN:-5}"
LINE="*/2 8-21 * * * [ -e $ROOT/finance/_off/ALL_OFF ] || (cd $ROOT/finance && TZ=Asia/Kolkata FINANCE_DB=$LIVE_DB flock -n /tmp/s1266_warm.lock $APY -B $ROOT/finance/report_warm_s1266.py >> $ROOT/finance/logs/report_warm_s1266.log 2>&1) $TAG"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1266_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
CRONB="$ROOT/deploy/crontab_before_S1266_$STAMP.txt"
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_pin() { awk -v f="finance/$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else for s in "${SVCS[@]}"; do journalctl -u "$s" --since "@$T0" --no-pager 2>/dev/null; done; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
restart() { for s in "${SVCS[@]}"; do "$SYSTEMCTL" restart "$s" || return 1; done; }
cronn() { $CRON -l 2>/dev/null | grep -cF "$TAG"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$ROOT/finance/.stock_app.py.s1266" "$ROOT/finance/.report_warm_s1266.py.s1266"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  ROOT="$ROOT" SYSTEMCTL="$SYSTEMCTL" CRONTAB_CMD="$CRON" NORESTART=1 bash "$KDIR/undo_s1266.sh" 2>&1 | sed 's/^/   /'
  restart || true
  say "   stock_app.py $( [ "$(m5 "$ROOT/finance/stock_app.py" | cut -c1-8)" = $FROM_SA ] && echo back || echo 'NOT BACK') . warmer $( [ -e "$ROOT/finance/report_warm_s1266.py" ] && echo 'STILL THERE' || echo gone) . cron line $(cronn); restarted: finance $(wait200 8106 /finance/healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { (cd /tmp && "$APY" -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null 2>&1); [ -s "$2" ]; }
layout() { mkdir -p "$1"; \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.json "$ROOT"/finance/*.html "$1/" 2>/dev/null; rm -rf "$1/_off" "$1/_cache"; }
pyr() { (cd /tmp && PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" PYTHONHASHSEED=0 TZ=Asia/Kolkata WALK_SKIP_C9=1 \
         ORDER_PUSH_STUB="$SCR/push_stub.jsonl" timeout 900 "$APY" -u -W ignore -B "$@" 2>&1); }
walk() { \cp -p "$SCR/w.db" "$SCR/w_$(basename "$1").db" && pyr "$KDIR/walk_s1266.py" "$1" "$SCR/w_$(basename "$1").db"; rm -f "$SCR/w_$(basename "$1").db"; }
reds() { echo "$1" | awk '/^WALK /{split($2,a,"/"); print a[2]-a[1]}' | tail -1; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for f in stock_app.py report_warm_s1266.py; do [ "$(m5 "$KDIR/to/$f")" = "$(to_pin "$f")" ] || { say "!! [1/6] the kit's $f is not at its TO pin - nothing installed"; exit 1; }; done
if [ "$(m5 "$ROOT/finance/stock_app.py")" = "$(to_pin stock_app.py)" ] && [ "$(m5 "$ROOT/finance/report_warm_s1266.py")" = "$(to_pin report_warm_s1266.py)" ] && [ "$(cronn)" = 1 ]; then
  say "$KIT: ALREADY INSTALLED - both files at their TO pins and the cron line in place."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
[ -s "$ROOT/finance/stock_app.py" ] || stop "!! [2/6] $ROOT/finance/stock_app.py is not there - STOP, nothing installed."
[ "$(m5 "$ROOT/finance/stock_app.py" | cut -c1-8)" = "$FROM_SA" ] || stop "!! [2/6] stock_app.py is $(m5 "$ROOT/finance/stock_app.py" | cut -c1-8), not $FROM_SA - changed after this kit was built. STOP, nothing installed. Tell Claude."
[ -e "$ROOT/finance/report_warm_s1266.py" ] && stop "!! [2/6] report_warm_s1266.py is already there but not at its pin - STOP, nothing installed. Tell Claude."
[ "$(cronn)" = 0 ] || stop "!! [2/6] the crontab already holds a $TAG line - STOP, nothing installed. Tell Claude."
for f in to/stock_app.py to/report_warm_s1266.py walk_s1266.py mutate_s1266.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $APY - nothing installed"; done
[ -s "$LIVE_DB" ] || stop "!! [2/6] finance.db is not there - nothing installed. Tell Claude."
say "[2/6] stock_app.py read at its pin; no warmer, no cron line yet; the kit compiles on $APY"
layout "$SCR/old"; layout "$SCR/new"; \cp -p "$KDIR/to/stock_app.py" "$KDIR/to/report_warm_s1266.py" "$SCR/new/"
copydb "$LIVE_DB" "$SCR/w.db" || stop "!! [3/6] no copy of finance.db - nothing installed"
if [ -s "$ROOT/finance/spine/spine.db" ]; then copydb "$ROOT/finance/spine/spine.db" "$SCR/spine.db" || stop "!! [3/6] no copy of the spine - nothing installed"; export SPINE_DB="$SCR/spine.db"; fi
WN=$(walk "$SCR/new"); WO=$(walk "$SCR/old")
RN=$(reds "$WN"); RO=$(reds "$WO")
[ "${RN:-x}" = 0 ] || { echo "$WN" | grep -E "^RED|Traceback|Error" | head -6 | cut -c1-220; stop "!! [3/6] the walk on the new file: ${RN:-?} case(s) red - nothing installed. Send a photo of this screen to Claude."; }
[ "${RO:-0}" -ge "$CONTROL_RED_MIN" ] || stop "!! [3/6] the control: the old file fails ${RO:-?} cases (at least $CONTROL_RED_MIN expected) - nothing installed"
MR=""; nred=0; NMUT=0; mkdir -p "$SCR/mut"; pyr "$KDIR/mutate_s1266.py" "$KDIR/to/stock_app.py" "$SCR/mut" >/dev/null || stop "!! [3/6] the mutants could not be made - nothing installed"
for m in m1_no_stamp m2_no_ttl m3_no_switch m4_no_guard m5_no_root; do NMUT=$((NMUT+1)); rm -rf "${SCR:?}/m"; \cp -rp "$SCR/new" "$SCR/m"; \cp -p "$SCR/mut/$m.py" "$SCR/m/stock_app.py"
  F=$(reds "$(walk "$SCR/m")"); MR="$MR ${m%%_*}:$F"; [ "${F:-0}" -ge 1 ] && nred=$((nred+1)); rm -rf "${SCR:?}/m"; done
[ "$nred" = "$NMUT" ] || stop "!! [3/6] the control: only $nred of $NMUT mutants went red ($MR) - nothing installed"
rm -f "$SCR/w.db"
say "[3/6] the walk: new $(echo "$WN" | awk '/^WALK /{print $2}' | tail -1) green, the old file $RO red (the control); mutants$MR all red"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk, the control and the mutants green; NOTHING written"; exit 0; fi
f0=$(hz 8106 /finance/healthz); [ "$f0" = 200 ] || stop "!! [4/6] before the install finance $f0 - nothing installed"
\cp -p "$ROOT/finance/stock_app.py" "$ROOT/finance/stock_app.py.bak_S1266_$FROM_SA" && [ "$(m5 "$ROOT/finance/stock_app.py.bak_S1266_$FROM_SA" | cut -c1-8)" = "$FROM_SA" ] || stop "!! [4/6] could not back up stock_app.py - nothing placed"
$CRON -l > "$CRONB" 2>/dev/null; [ -s "$CRONB" ] || stop "!! [4/6] could not save the crontab - nothing placed"
REF="$ROOT/finance/stock_app.py"
for f in stock_app.py report_warm_s1266.py; do STG="$ROOT/finance/.$f.s1266"
  { cat "$KDIR/to/$f" > "$STG" && chmod --reference="$REF" "$STG" 2>/dev/null; chown --reference="$REF" "$STG" 2>/dev/null; [ "$(m5 "$STG")" = "$(to_pin "$f")" ]; } || stop "!! [4/6] could not stage $f - nothing placed"
done
mkdir -p "$ROOT/finance/_cache" "$ROOT/finance/logs" || stop "!! [4/6] could not make the cache folder - nothing placed"
PLACING=1
for f in report_warm_s1266.py stock_app.py; do mv -f "$ROOT/finance/.$f.s1266" "$ROOT/finance/$f" || restore "the rename of $f"; [ "$(m5 "$ROOT/finance/$f")" = "$(to_pin "$f")" ] || restore "the read back of $f"; done
T0=$(date +%s); restart || restore "a restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200 8106 /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback" | head -3)
[ -z "$bad" ] || restore "a service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/6] stock_app.py placed (backup .bak_S1266_$FROM_SA) and the warmer placed, both read back at their TO pins; clinic-finance restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the log clean"
{ grep -vF "$TAG" "$CRONB"; echo "$LINE"; } > "$SCR/cron.new" && $CRON "$SCR/cron.new" && [ "$(cronn)" = 1 ] || restore "the cron line"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
WR=$( (cd "$ROOT/finance" && TZ=Asia/Kolkata FINANCE_DB="$LIVE_DB" timeout 300 "$APY" -B "$ROOT/finance/report_warm_s1266.py" 2>&1); echo "EXIT $?")
echo "$WR" | grep -q "^EXIT 0" || restore "the warmer's first run: $(echo "$WR" | head -1 | cut -c1-120)"
PR=$( (cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$APY" -W ignore -B -c "
import sqlite3, time, stock_app as SA
n = [0]; o = SA._report_cached_before_s1266
def c(con, cid):
    n[0] += 1; return o(con, cid)
SA._report_cached_before_s1266 = c
con = sqlite3.connect('file:$LIVE_DB?mode=ro', uri=True); con.row_factory = sqlite3.Row
root = int(con.execute('SELECT MAX(count_id) FROM stock_voucher_line').fetchone()[0])
t = time.time(); d = SA._report_cached(con, root); s = time.time() - t
print('PROOF', 'OK' if (d is not None and n[0] == 0) else 'RED', 'builds=%d secs=%.2f' % (n[0], s))" 2>&1) )
echo "$PR" | grep -q "^PROOF OK" || restore "a fresh process did not read the shared report: $(echo "$PR" | tail -1 | cut -c1-120)"
say "[5/6] the cron line in place (crontab saved $CRONB); the warmer's first run: $(echo "$WR" | grep -v '^EXIT' | tail -1 | cut -c21-90)$( [ -z "$(echo "$WR" | grep -v '^EXIT')" ] && echo 'fresh'); a fresh process reads the shared report: $(echo "$PR" | grep '^PROOF' | cut -d' ' -f3-)"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1266.sh"
