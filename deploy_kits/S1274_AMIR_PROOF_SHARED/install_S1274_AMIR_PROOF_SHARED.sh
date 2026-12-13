#!/bin/bash
# =============================================================================
#  install_S1274_AMIR_PROOF_SHARED.sh · kit S1274 (13-Dec-2026, Sanjeevni session 687) · his word 16:01 IST (Amir's pages fast) · S1266's second half
#   With S1266 live, Amir's pages still took ~4 s once per worker every 5 minutes: the spine proof table his stage needs (stock_app._s524_table)
#   is kept inside one gunicorn worker for 300 s. Now the SAME entries (same key, same 300 s) are kept in S1266's side file for both workers,
#   and the 2-minute warmer refreshes them through a read-only amir_stage. No new cron line; nothing in finance.db changes.
#   finance/stock_app.py           636b6148 -> TO : one block appended (S1266 must be installed).
#   finance/report_warm_s1266.py   14633879 -> TO : also calls stock_app.s1274_warm.
#  [3/6] = the walk (7 cases over copies of the live finance.db and spine) on the new files and the old ones (the control); five mutants, each red.
#  One line (keeps running if the window closes; its output also in /root/deploy/S1274_install.log):
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1274kit && \cp -rp /root/deploy/repo/deploy_kits/S1274_AMIR_PROOF_SHARED /tmp/s1274kit && : > /root/deploy/S1274_install.log && (setsid nohup bash /tmp/s1274kit/install_S1274_AMIR_PROOF_SHARED.sh > /root/deploy/S1274_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1274_install.log)
#  (DRY=1 before bash: every gate, the walk, the control and the mutants on copies; NOTHING written.)
#  Switch: touch /root/finance/_off/S1274_OFF -> the old per-worker cache.  Undo: bash /root/deploy/repo/deploy_kits/S1274_AMIR_PROOF_SHARED/undo_s1274.sh
# =============================================================================
set -u
KIT="S1274_AMIR_PROOF_SHARED"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"; LIVE_SPINE="${LIVE_SPINE:-$ROOT/finance/spine/spine.db}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVCS=(clinic-finance)
FILES=(stock_app.py report_warm_s1266.py)
declare -A FROM=([stock_app.py]=636b6148 [report_warm_s1266.py]=14633879)
CONTROL_RED_MIN="${CONTROL_RED_MIN:-3}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1274_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_pin() { awk -v f="finance/$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else for s in "${SVCS[@]}"; do journalctl -u "$s" --since "@$T0" --no-pager 2>/dev/null; done; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
restart() { for s in "${SVCS[@]}"; do "$SYSTEMCTL" restart "$s" || return 1; done; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { for f in "${FILES[@]}"; do rm -f "$ROOT/finance/.$f.s1274"; done; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  ROOT="$ROOT" SYSTEMCTL="$SYSTEMCTL" NORESTART=1 bash "$KDIR/undo_s1274.sh" 2>&1 | sed 's/^/   /'
  restart || true
  say "   stock_app.py $( [ "$(m5 "$ROOT/finance/stock_app.py" | cut -c1-8)" = 636b6148 ] && echo back || echo 'NOT BACK') . report_warm_s1266.py $( [ "$(m5 "$ROOT/finance/report_warm_s1266.py" | cut -c1-8)" = 14633879 ] && echo back || echo 'NOT BACK'); restarted: finance $(wait200 8106 /finance/healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { (cd /tmp && "$APY" -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null 2>&1); [ -s "$2" ]; }
layout() { mkdir -p "$1"; \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.json "$ROOT"/finance/*.html "$1/" 2>/dev/null; rm -rf "$1/_off" "$1/_cache"; }
pyr() { (cd /tmp && PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" PYTHONHASHSEED=0 TZ=Asia/Kolkata WALK_SKIP_P8=1 \
         ORDER_PUSH_STUB="$SCR/push_stub.jsonl" timeout 900 "$APY" -u -W ignore -B "$@" 2>&1); }
walk() { pyr "$KDIR/walk_s1274.py" "$1" "$SCR/w.db" "$SCR/spine.db"; }
reds() { echo "$1" | awk '/^WALK /{split($2,a,"/"); print a[2]-a[1]}' | tail -1; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for f in "${FILES[@]}"; do [ "$(m5 "$KDIR/to/$f")" = "$(to_pin "$f")" ] || { say "!! [1/6] the kit's $f is not at its TO pin - nothing installed"; exit 1; }; done
all=1; for f in "${FILES[@]}"; do [ "$(m5 "$ROOT/finance/$f")" = "$(to_pin "$f")" ] || all=0; done
if [ "$all" = 1 ]; then say "$KIT: ALREADY INSTALLED - both files at their TO pins."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for f in "${FILES[@]}"; do
  [ -s "$ROOT/finance/$f" ] || stop "!! [2/6] $ROOT/finance/$f is not there (is S1266 installed?) - STOP, nothing installed."
  [ "$(m5 "$ROOT/finance/$f" | cut -c1-8)" = "${FROM[$f]}" ] || stop "!! [2/6] $f is $(m5 "$ROOT/finance/$f" | cut -c1-8), not ${FROM[$f]} - changed after this kit was built. STOP, nothing installed. Tell Claude."
done
for f in to/stock_app.py to/report_warm_s1266.py walk_s1274.py mutate_s1274.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $APY - nothing installed"; done
[ -s "$LIVE_DB" ] || stop "!! [2/6] finance.db is not there - nothing installed. Tell Claude."
[ -s "$LIVE_SPINE" ] || stop "!! [2/6] the spine ($LIVE_SPINE) is not there - nothing installed. Tell Claude."
say "[2/6] the two files read at their pins (S1266 in place); the kit compiles on $APY"
layout "$SCR/old"; layout "$SCR/new"; for f in "${FILES[@]}"; do \cp -p "$KDIR/to/$f" "$SCR/new/"; done
copydb "$LIVE_DB" "$SCR/w.db" || stop "!! [3/6] no copy of finance.db - nothing installed"
copydb "$LIVE_SPINE" "$SCR/spine.db" || stop "!! [3/6] no copy of the spine - nothing installed"
WN=$(walk "$SCR/new"); WO=$(walk "$SCR/old")
RN=$(reds "$WN"); RO=$(reds "$WO")
[ "${RN:-x}" = 0 ] || { echo "$WN" | grep -E "^RED|Traceback|Error" | head -6 | cut -c1-220; stop "!! [3/6] the walk on the new files: ${RN:-?} case(s) red - nothing installed. Send a photo of this screen to Claude."; }
[ "${RO:-0}" -ge "$CONTROL_RED_MIN" ] || stop "!! [3/6] the control: the old files fail ${RO:-?} cases (at least $CONTROL_RED_MIN expected) - nothing installed"
MR=""; nred=0; NMUT=0; mkdir -p "$SCR/mut"; pyr "$KDIR/mutate_s1274.py" "$KDIR/to/stock_app.py" "$SCR/mut" >/dev/null || stop "!! [3/6] the mutants could not be made - nothing installed"
for m in ${MUTS:-m1_no_ttl m2_no_switch m3_no_guard m4_no_refresh m5_one_key}; do NMUT=$((NMUT+1)); rm -rf "${SCR:?}/m"; \cp -rp "$SCR/new" "$SCR/m"; \cp -p "$SCR/mut/$m.py" "$SCR/m/stock_app.py"
  F=$(reds "$(walk "$SCR/m")"); MR="$MR ${m%%_*}:$F"; [ "${F:-0}" -ge 1 ] && nred=$((nred+1)); rm -rf "${SCR:?}/m"; done
[ "$nred" = "$NMUT" ] || stop "!! [3/6] the control: only $nred of $NMUT mutants went red ($MR) - nothing installed"
rm -f "$SCR/w.db" "$SCR/spine.db"
say "[3/6] the walk: new $(echo "$WN" | awk '/^WALK /{print $2}' | tail -1) green, the old files $RO red (the control); mutants$MR all red"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk, the control and the mutants green; NOTHING written"; exit 0; fi
f0=$(hz 8106 /finance/healthz); [ "$f0" = 200 ] || stop "!! [4/6] before the install finance $f0 - nothing installed"
for f in "${FILES[@]}"; do
  \cp -p "$ROOT/finance/$f" "$ROOT/finance/$f.bak_S1274_${FROM[$f]}" && [ "$(m5 "$ROOT/finance/$f.bak_S1274_${FROM[$f]}" | cut -c1-8)" = "${FROM[$f]}" ] || stop "!! [4/6] could not back up $f - nothing placed"
done
for f in "${FILES[@]}"; do STG="$ROOT/finance/.$f.s1274"; REF="$ROOT/finance/$f"
  { cat "$KDIR/to/$f" > "$STG" && chmod --reference="$REF" "$STG" 2>/dev/null; chown --reference="$REF" "$STG" 2>/dev/null; [ "$(m5 "$STG")" = "$(to_pin "$f")" ]; } || stop "!! [4/6] could not stage $f - nothing placed"
done
PLACING=1
for f in report_warm_s1266.py stock_app.py; do mv -f "$ROOT/finance/.$f.s1274" "$ROOT/finance/$f" || restore "the rename of $f"; [ "$(m5 "$ROOT/finance/$f")" = "$(to_pin "$f")" ] || restore "the read back of $f"; done
T0=$(date +%s); restart || restore "a restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200 8106 /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback" | head -3)
[ -z "$bad" ] || restore "a service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/6] two files placed (backups .bak_S1274_*), read back at their TO pins; clinic-finance restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
WR=$( (cd "$ROOT/finance" && TZ=Asia/Kolkata FINANCE_DB="$LIVE_DB" timeout 300 "$APY" -B "$ROOT/finance/report_warm_s1266.py" 2>&1); echo "EXIT $?")
echo "$WR" | grep -q "^EXIT 0" || restore "the warmer's first run: $(echo "$WR" | head -1 | cut -c1-120)"
PR=$( (cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$APY" -W ignore -B -c "
import sqlite3, stock_app as SA
n = [0]; o = SA._s524_table
def c(*a, **k):
    n[0] += 1; return o(*a, **k)
SA._s524_table = c
con = sqlite3.connect('file:$LIVE_DB?mode=ro', uri=True); con.row_factory = sqlite3.Row
root = int(con.execute('SELECT MAX(count_id) FROM stock_voucher_line').fetchone()[0])
why = ''
try:
    SA.amir_stage(con, root)
except Exception as e:
    why = ' (stage stopped on the read-only copy: %s)' % str(e)[:60]
print('PROOF', 'OK' if n[0] == 0 else 'RED', 'spine tables built=%d%s' % (n[0], why))" 2>&1) )
echo "$PR" | grep -q "^PROOF OK" || restore "a fresh process did not read the shared proofs: $(echo "$PR" | tail -1 | cut -c1-120)"
say "[5/6] the warmer's first run: $(echo "$WR" | grep -v '^EXIT' | tail -1 | cut -c21-120)$( [ -z "$(echo "$WR" | grep -v '^EXIT')" ] && echo 'fresh'); a fresh process reads the shared proofs: $(echo "$PR" | grep '^PROOF' | cut -d' ' -f3-)"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1274.sh"
