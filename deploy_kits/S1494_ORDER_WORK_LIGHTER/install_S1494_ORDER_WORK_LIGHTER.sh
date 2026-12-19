#!/bin/bash
# =============================================================================
#  install_S1494_ORDER_WORK_LIGHTER.sh . kit S1494 (19-Dec-2026, Sanjeevni session 718) . his word 17:37
#   Darpan's order page shows its last reading at once and makes it again behind . the ten-minute order job works first and writes last .
#   the order pages no longer write their settings on every read . the five-minute job stops at once when nothing has changed.
#  Files of /root/finance: darpan_book . med_names . shelf_figure . order_sheet . order_flow_due . order_short (.py) and NEW work_seen.py.
#  Nothing anyone sees changes. One word from the phone:  publish S1494      (DRY=1 before bash: gates, walk and control on copies only.)
#  Undo: bash /root/deploy/repo/deploy_kits/S1494_ORDER_WORK_LIGHTER/undo_s1494.sh
# =============================================================================
KIT="S1494_ORDER_WORK_LIGHTER"; FILES="work_seen.py darpan_book.py med_names.py shelf_figure.py order_sheet.py order_flow_due.py order_short.py"; WALK="walk_s1494.py"; MUTATE="mutate_s1494.py"
CONTROL_RED_MIN="${CONTROL_RED_MIN:-5}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
declare -A FROMS=([darpan_book.py]=ab08775d [med_names.py]=a7439e3f [shelf_figure.py]=ae61397a [order_sheet.py]=f64d0ce0 [order_flow_due.py]=92195c20 [order_short.py]=3e7224dd [work_seen.py]=absent)
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-$VPY}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"; LIVE_SPINE="${LIVE_SPINE:-$ROOT/finance/spine/spine.db}"; LIVE_ASSETS="${LIVE_ASSETS:-$ROOT/assetapp/assets.db}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVCS=(clinic-finance)
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1494_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_pin() { awk -v f="finance/$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else for s in "${SVCS[@]}"; do journalctl -u "$s" --since "@$T0" --no-pager 2>/dev/null; done; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
restart() { for s in "${SVCS[@]}"; do "$SYSTEMCTL" restart "$s" || return 1; done; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { for f in $FILES; do rm -f "$ROOT/finance/.$f.s1494"; done; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  ROOT="$ROOT" SYSTEMCTL="$SYSTEMCTL" NORESTART=1 bash "$KDIR/undo_s1494.sh" 2>&1 | sed 's/^/   /'
  restart || true
  local back=1; for f in $FILES; do if [ "${FROMS[$f]}" = absent ]; then [ -e "$ROOT/finance/$f" ] && back=0; else [ "$(m5 "$ROOT/finance/$f" | cut -c1-8)" = "${FROMS[$f]}" ] || back=0; fi; done
  say "   all files $( [ $back = 1 ] && echo back || echo 'NOT BACK'); restarted: finance $(wait200 8106 /finance/healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { (cd /tmp && "$APY" -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null 2>&1); [ -s "$2" ]; }
layout() { mkdir -p "$1"; \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.json "$ROOT"/finance/*.html "$ROOT"/finance/*.sql "$1/" 2>/dev/null; [ -d "$ROOT/finance/finance_ui" ] && \cp -rp "$ROOT/finance/finance_ui" "$1/"; rm -rf "$1/_off" "$1/_cache"
  mkdir -p "$1/spine"; \cp -p "$ROOT"/finance/spine/*.py "$ROOT"/finance/spine/*.json "$1/spine/" 2>/dev/null; ln -s "$SCR/spine.db" "$1/spine/spine.db"; }
pyr() { (cd /tmp && PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" PYTHONHASHSEED=0 TZ=Asia/Kolkata \
         ORDER_PUSH_STUB="$SCR/push_stub.jsonl" OWNER_NOTICE_STUB="$SCR/notice_stub.txt" ASSETS_DB="$SCR/assets.db" WALK_KEEP="$SCR/keep" nice -n 10 timeout 1500 "$APY" -u -W ignore -B "$@" 2>&1); }
reds() { echo "$1" | awk '/^WALK /{split($2,a,"/"); print a[2]-a[1]}' | tail -1; }
credz() { echo "$1" | grep -cE "^RED W([4-9]|1[0-7]) "; }                       # the control runs the page and the reading parts only

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for f in $FILES; do [ "$(m5 "$KDIR/to/$f")" = "$(to_pin "$f")" ] || { say "!! [1/6] the kit's $f is not at its TO pin - nothing installed"; exit 1; }; done
ALL=1; for f in $FILES; do [ "$(m5 "$ROOT/finance/$f")" = "$(to_pin "$f")" ] || ALL=0; done
[ "$ALL" = 1 ] && { say "$KIT: ALREADY INSTALLED - all files at their TO pins."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for f in $FILES; do
  if [ "${FROMS[$f]}" = absent ]; then [ -e "$ROOT/finance/$f" ] && stop "!! [2/6] $ROOT/finance/$f is already there (this kit makes it new) - STOP, nothing installed. Tell Claude."; continue; fi
  [ -s "$ROOT/finance/$f" ] || stop "!! [2/6] $ROOT/finance/$f is not there - STOP, nothing installed."
  [ "$(m5 "$ROOT/finance/$f" | cut -c1-8)" = "${FROMS[$f]}" ] || stop "!! [2/6] $f is $(m5 "$ROOT/finance/$f" | cut -c1-8), not ${FROMS[$f]} - changed after this kit was built. STOP, nothing installed. Tell Claude."
done
for f in $(for x in $FILES; do echo to/$x; done) "$WALK" "$MUTATE"; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $APY - nothing installed"; done
[ -s "$LIVE_DB" ] || stop "!! [2/6] finance.db is not there - nothing installed. Tell Claude."
[ -s "$LIVE_SPINE" ] || stop "!! [2/6] spine.db is not there - nothing installed. Tell Claude."
say "[2/6] the live files read at their pins; the kit compiles on $APY"
copydb "$LIVE_DB" "$SCR/w.db" || stop "!! [3/6] no copy of finance.db - nothing installed"
copydb "$LIVE_SPINE" "$SCR/spine.db" || stop "!! [3/6] no copy of spine.db - nothing installed"
copydb "$LIVE_ASSETS" "$SCR/assets.db" || stop "!! [3/6] no copy of assets.db - nothing installed"
layout "$SCR/old"; layout "$SCR/new"; for f in $FILES; do \cp -p "$KDIR/to/$f" "$SCR/new/"; done; mv "$SCR/old" "$SCR/ctl"; mkdir -p "$SCR/keep"
say "[3/6] the walk is running on copies (three to six minutes; nothing is touched yet) ..."
WN=$(pyr "$KDIR/$WALK" "$SCR/new" "$SCR/ctl" "$SCR/w.db" "$SCR/spine.db"); WO=$(W_PARTS="behind ensure" pyr "$KDIR/$WALK" "$SCR/ctl" "$SCR/ctl" "$SCR/w.db" "$SCR/spine.db")
RN=$(reds "$WN"); RO=$(credz "$WO")
[ "${RN:-x}" = 0 ] || { echo "$WN" | grep -E "^RED|Traceback|Error" | head -8 | cut -c1-220; stop "!! [3/6] the walk on the new files: ${RN:-?} check(s) red - nothing installed. Send a photo of this screen to Claude."; }
[ "${RO:-0}" -ge "$CONTROL_RED_MIN" ] || stop "!! [3/6] the control: the old files fail ${RO:-?} checks (at least $CONTROL_RED_MIN expected) - nothing installed"
rm -f "$SCR/assets.db"
say "[3/6] the walk: new $(echo "$WN" | awk '/^WALK /{print $2}' | tail -1) green, the old files $RO red of those 14 (the control)"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
cpu() { (cd "$ROOT/finance" && FINANCE_DB="$LIVE_DB" TZ=Asia/Kolkata PYTHONPYCACHEPREFIX="$SCR/pyc" flock -w 60 "${DUE_LOCK:-/tmp/s1080_due.lock}" "$VPY" -B -c "
import resource, subprocess, sys
subprocess.run([sys.executable, '-B', 'order_flow_due.py', 'write'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
r = resource.getrusage(resource.RUSAGE_CHILDREN); print('%.1f' % (r.ru_utime + r.ru_stime))"); }
C0=$(cpu)
f0=$(hz 8106 /finance/healthz); [ "$f0" = 200 ] || stop "!! [4/6] before the install finance $f0 - nothing installed"
for f in $FILES; do
  if [ "${FROMS[$f]}" != absent ]; then \cp -p "$ROOT/finance/$f" "$ROOT/finance/$f.bak_S1494_${FROMS[$f]}" && [ "$(m5 "$ROOT/finance/$f.bak_S1494_${FROMS[$f]}" | cut -c1-8)" = "${FROMS[$f]}" ] || stop "!! [4/6] could not back up $f - nothing placed"; REF="$ROOT/finance/$f"; else REF="$ROOT/finance/darpan_kal.py"; fi
  STG="$ROOT/finance/.$f.s1494"
  { cat "$KDIR/to/$f" > "$STG" && chmod --reference="$REF" "$STG" 2>/dev/null; chown --reference="$REF" "$STG" 2>/dev/null; [ "$(m5 "$STG")" = "$(to_pin "$f")" ]; } || stop "!! [4/6] could not stage $f - nothing placed"
done
PLACING=1
for f in $FILES; do mv -f "$ROOT/finance/.$f.s1494" "$ROOT/finance/$f" || restore "the rename of $f"; [ "$(m5 "$ROOT/finance/$f")" = "$(to_pin "$f")" ] || restore "the read back of $f"; done
T0=$(date +%s); restart || restore "a restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200 8106 /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback" | head -3)
[ -z "$bad" ] || restore "a service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/6] the files placed (backups .bak_S1494_*), read back at their TO pins; clinic-finance restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
C1=$(cpu); C2=$(cpu)
RD=$("$VPY" -B -c "import sqlite3,sys; c=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); print('READ %d counts . kept %s' % (c.execute('SELECT COUNT(*) FROM order_flow_due').fetchone()[0], ','.join(r[0] for r in c.execute('SELECT name FROM order_work_seen ORDER BY name'))))" "$LIVE_DB" 2>&1 | tail -1 | cut -c1-200)
echo "$RD" | grep -q "^READ [2-9] counts . kept .*order_flow_due" || restore "the five-minute job in place: $(echo "$RD" | cut -c1-120)"
PLACING=0
rm -f "$SCR/w.db"
say "[5/6] the five-minute job, seconds of processor: before $C0 . first run $C1 . with nothing changed $C2 -- ${RD#READ }"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1494.sh"
