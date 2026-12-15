#!/bin/bash
# =============================================================================
#  install_S1374_ORDER_PAGES_FAST.sh · kit S1374 (15-Dec-2026, Sanjeevni session 714) · his 17:11 "start all": the order tab and the Purchase
#   orders pages open quickly. Same screens, same figures, same lines billed -- only the repeated reading is gone.
#   porders.py        86bf84c0 -> TO : detect_supplies keeps its reading context until something is written (was: afresh for every line).
#   record_judges.py  ec037f18 -> TO : the scan repair's plan (read only) reads the names and bills once.
#   stock_figure.py   e3a4fde4 -> TO : norm / _bill / _clip20 fold one spelling once per process.
#   stock_watch.py    9c1a2b26 -> TO : pad_norm / supkey the same.
#   darpan_book.py    5aa54716 -> TO : the order tab reads the pace and the purchases without working out every medicine's shelf figure.
#  [3/6] = the walk over a copy of the live finance.db, assets.db and spine.db: four scenes (as it is; 120 lines un-billed; twin orders; the
#  switch off), each on the old and the new files with the clock stopped -- every table and every page byte the same, far less reading; and
#  the old files against themselves (the control), red on the speed checks. Eight mutants each red offline (mutate_s1374.py). 3 to 6 minutes.
#  Off: /root/finance/_off/S1374_OFF -- the reading as before.
#  One line (keeps running if the window closes; its output also in /root/deploy/S1374_install.log):
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1374kit && \cp -rp /root/deploy/repo/deploy_kits/S1374_ORDER_PAGES_FAST /tmp/s1374kit && : > /root/deploy/S1374_install.log && (setsid nohup bash /tmp/s1374kit/install_S1374_ORDER_PAGES_FAST.sh > /root/deploy/S1374_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1374_install.log)
#  (DRY=1 before bash: every gate, the walk and the control on copies; NOTHING written.)
#  Undo: bash /root/deploy/repo/deploy_kits/S1374_ORDER_PAGES_FAST/undo_s1374.sh
# =============================================================================
KIT="S1374_ORDER_PAGES_FAST"; FILES="stock_figure.py stock_watch.py record_judges.py porders.py darpan_book.py"; WALK="walk_s1374.py"; MUTATE="mutate_s1374.py"
CONTROL_RED_MIN="${CONTROL_RED_MIN:-3}"
declare -A FROMS=([porders.py]=86bf84c0 [record_judges.py]=ec037f18 [stock_figure.py]=e3a4fde4 [stock_watch.py]=9c1a2b26 [darpan_book.py]=5aa54716)
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"; LIVE_SPINE="${LIVE_SPINE:-$ROOT/finance/spine/spine.db}"; LIVE_ASSETS="${LIVE_ASSETS:-$ROOT/assetapp/assets.db}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVCS=(clinic-finance)
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1374_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_pin() { awk -v f="finance/$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else for s in "${SVCS[@]}"; do journalctl -u "$s" --since "@$T0" --no-pager 2>/dev/null; done; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
restart() { for s in "${SVCS[@]}"; do "$SYSTEMCTL" restart "$s" || return 1; done; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { for f in $FILES; do rm -f "$ROOT/finance/.$f.s1374"; done; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  ROOT="$ROOT" SYSTEMCTL="$SYSTEMCTL" NORESTART=1 bash "$KDIR/undo_s1374.sh" 2>&1 | sed 's/^/   /'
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
         ORDER_PUSH_STUB="$SCR/push_stub.jsonl" OWNER_NOTICE_STUB="$SCR/notice_stub.txt" ASSETS_DB="$SCR/assets.db" WALK_KEEP="$SCR/keep" timeout 1200 "$APY" -u -W ignore -B "$@" 2>&1); }
reds() { echo "$1" | awk '/^WALK /{split($2,a,"/"); print a[2]-a[1]}' | tail -1; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for f in $FILES; do [ "$(m5 "$KDIR/to/$f")" = "$(to_pin "$f")" ] || { say "!! [1/6] the kit's $f is not at its TO pin - nothing installed"; exit 1; }; done
ALL=1; for f in $FILES; do [ "$(m5 "$ROOT/finance/$f")" = "$(to_pin "$f")" ] || ALL=0; done
[ "$ALL" = 1 ] && { say "$KIT: ALREADY INSTALLED - all five files at their TO pins."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for f in $FILES; do
  if [ "${FROMS[$f]}" = absent ]; then [ -e "$ROOT/finance/$f" ] && stop "!! [2/6] $ROOT/finance/$f is already there (this kit makes it new) - STOP, nothing installed. Tell Claude."; continue; fi
  [ -s "$ROOT/finance/$f" ] || stop "!! [2/6] $ROOT/finance/$f is not there - STOP, nothing installed."
  [ "$(m5 "$ROOT/finance/$f" | cut -c1-8)" = "${FROMS[$f]}" ] || stop "!! [2/6] $f is $(m5 "$ROOT/finance/$f" | cut -c1-8), not ${FROMS[$f]} - changed after this kit was built. STOP, nothing installed. Tell Claude."
done
for f in to/stock_figure.py to/stock_watch.py to/record_judges.py to/porders.py to/darpan_book.py "$WALK" "$MUTATE"; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $APY - nothing installed"; done
[ -s "$LIVE_DB" ] || stop "!! [2/6] finance.db is not there - nothing installed. Tell Claude."
[ -s "$LIVE_SPINE" ] || stop "!! [2/6] spine.db is not there - nothing installed. Tell Claude."
say "[2/6] the five live files read at their pins; the kit compiles on $APY"
copydb "$LIVE_DB" "$SCR/w.db" || stop "!! [3/6] no copy of finance.db - nothing installed"
copydb "$LIVE_SPINE" "$SCR/spine.db" || stop "!! [3/6] no copy of spine.db - nothing installed"
[ -s "$LIVE_ASSETS" ] && { copydb "$LIVE_ASSETS" "$SCR/assets.db" || stop "!! [3/6] no copy of assets.db - nothing installed"; }
layout "$SCR/old"; layout "$SCR/new"; for f in $FILES; do \cp -p "$KDIR/to/$f" "$SCR/new/"; done; \cp -rp "$SCR/old" "$SCR/ctl"; mkdir -p "$SCR/keep"
say "[3/6] the walk is running on copies (3 to 6 minutes; nothing is touched yet) ..."
export SCENES="${WALK_SCENES:-asis unbilled twins off}"; WN=$(pyr "$KDIR/$WALK" "$SCR/new" "$SCR/old" "$SCR/w.db" "$SCR/spine.db"); export SCENES=asis; WO=$(pyr "$KDIR/$WALK" "$SCR/ctl" "$SCR/old" "$SCR/w.db" "$SCR/spine.db")
RN=$(reds "$WN"); RO=$(reds "$WO")
[ "${RN:-x}" = 0 ] || { echo "$WN" | grep -E "^RED|Traceback|Error" | head -8 | cut -c1-220; stop "!! [3/6] the walk on the new files: ${RN:-?} check(s) red - nothing installed. Send a photo of this screen to Claude."; }
[ "${RO:-0}" -ge "$CONTROL_RED_MIN" ] || stop "!! [3/6] the control: the old files fail ${RO:-?} checks (at least $CONTROL_RED_MIN expected) - nothing installed"
rm -f "$SCR/w.db" "$SCR/assets.db"
say "[3/6] the walk: new $(echo "$WN" | awk '/^WALK /{print $2}' | tail -1) green, the old files $RO red (the control); $(echo "$WN" | grep "the pass reads" | sed "s/^OK *//" | cut -c1-90)"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
f0=$(hz 8106 /finance/healthz); [ "$f0" = 200 ] || stop "!! [4/6] before the install finance $f0 - nothing installed"
for f in $FILES; do
  if [ "${FROMS[$f]}" != absent ]; then \cp -p "$ROOT/finance/$f" "$ROOT/finance/$f.bak_S1374_${FROMS[$f]}" && [ "$(m5 "$ROOT/finance/$f.bak_S1374_${FROMS[$f]}" | cut -c1-8)" = "${FROMS[$f]}" ] || stop "!! [4/6] could not back up $f - nothing placed"; REF="$ROOT/finance/$f"; else REF="$ROOT/finance/porders.py"; fi
  STG="$ROOT/finance/.$f.s1374"
  { cat "$KDIR/to/$f" > "$STG" && chmod --reference="$REF" "$STG" 2>/dev/null; chown --reference="$REF" "$STG" 2>/dev/null; [ "$(m5 "$STG")" = "$(to_pin "$f")" ]; } || stop "!! [4/6] could not stage $f - nothing placed"
done
PLACING=1
for f in $FILES; do mv -f "$ROOT/finance/.$f.s1374" "$ROOT/finance/$f" || restore "the rename of $f"; [ "$(m5 "$ROOT/finance/$f")" = "$(to_pin "$f")" ] || restore "the read back of $f"; done
T0=$(date +%s); restart || restore "a restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200 8106 /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback" | head -3)
[ -z "$bad" ] || restore "a service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/6] the five files placed (backups .bak_S1374_*), read back at their TO pins; clinic-finance restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
LR=$( (cd "$ROOT/finance" && PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -B -c "
import porders as P, darpan_book as B, record_judges, stock_figure as SF, stock_watch as SW
print('LOADED', callable(getattr(P, '_S1374Ctx', None)), callable(getattr(B, 's1374_inputs', None)), hasattr(SF.norm, '__wrapped__') and hasattr(SW.pad_norm, '__wrapped__'))" 2>&1) )
echo "$LR" | grep -q "^LOADED True True True" || restore "the placed modules do not load: $(echo "$LR" | tail -1 | cut -c1-120)"
PLACING=0
say "[5/6] the five placed files load with S1374"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1374.sh"
