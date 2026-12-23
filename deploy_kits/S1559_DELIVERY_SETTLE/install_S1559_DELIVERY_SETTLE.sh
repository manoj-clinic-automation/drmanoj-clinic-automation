#!/bin/bash
# =============================================================================
#  install_S1559_DELIVERY_SETTLE.sh . kit S1559 (23-Dec-2026, Sanjeevni session 751) . plan V2 kit 9 . his "Yes, build" 07:01 IST on the
#   mock-up https://claude.ai/artifact/5mUMZ4vTxdujqrPs6dnTMa (Devanagari v2); F-2364; S752's six medicines.
#   A medicine come short or not at all is settled by the system: a plain typing error closes; one not supplied joins S1179's re-order by
#   the engine; one its dealer missed twice running is asked of Darpan (फिर मंगाओ / अभी नहीं) on his order tab; the after-OK card in
#   Devanagari with what happened; his page /finance/porders/s454/short and its line under 'For your information'; the Old orders word
#   'goods came' corrected where the medicine never came.
#  Files of /root/finance: order_short.py . look_first.py . darpan_kal.html . order_sheet.py . porders_s454.py . owner_book.py (one block
#   appended to each; the html one script before </body>).
#  One word from the phone:  publish S1559   (DRY=1 before bash: gates and walk only.)
#  Undo: bash /root/deploy/repo/deploy_kits/S1559_DELIVERY_SETTLE/undo_s1559.sh   (or the switch alone: setting settle.on 0)
# =============================================================================
KIT="S1559_DELIVERY_SETTLE"; FILES="order_short.py look_first.py darpan_kal.html order_sheet.py porders_s454.py owner_book.py"
WALK="walk_s1559.py"; MUTATE="mutate_s1559.py"
CONTROL_RED_MIN="${CONTROL_RED_MIN:-12}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
declare -A FROMS=([order_short.py]=e996662a [look_first.py]=0a819661 [darpan_kal.html]=79bacdcd [order_sheet.py]=f3756258
                  [porders_s454.py]=a2a8e715 [owner_book.py]=7671f75b)
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-$VPY}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"; LIVE_SPINE="${LIVE_SPINE:-$ROOT/finance/spine/spine.db}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVCS=(clinic-finance)
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1559_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_pin() { awk -v f="finance/$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else for s in "${SVCS[@]}"; do journalctl -u "$s" --since "@$T0" --no-pager 2>/dev/null; done; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
restart() { for s in "${SVCS[@]}"; do "$SYSTEMCTL" restart "$s" || return 1; done; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { for f in $FILES; do rm -f "$ROOT/finance/.$f.s1559"; done; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
at_from() { local f=$1; [ "$(m5 "$ROOT/finance/$f" | cut -c1-8)" = "${FROMS[$f]}" ]; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  ROOT="$ROOT" SYSTEMCTL="$SYSTEMCTL" NORESTART=1 bash "$KDIR/undo_s1559.sh" 2>&1 | sed 's/^/   /'
  restart || true
  local back=1; for f in $FILES; do at_from "$f" || back=0; done
  say "   all files $( [ $back = 1 ] && echo back || echo 'NOT BACK'); restarted: finance $(wait200 8106 /finance/healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { (cd /tmp && "$APY" -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null 2>&1); [ -s "$2" ]; }
layout() { mkdir -p "$1"; \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.json "$ROOT"/finance/*.html "$ROOT"/finance/*.sql "$1/" 2>/dev/null; [ -d "$ROOT/finance/finance_ui" ] && \cp -rp "$ROOT/finance/finance_ui" "$1/"; rm -rf "$1/_off" "$1/_cache"
  mkdir -p "$1/spine"; \cp -p "$ROOT"/finance/spine/*.py "$ROOT"/finance/spine/*.json "$1/spine/" 2>/dev/null; ln -s "$SCR/spine.db" "$1/spine/spine.db"; }
pyr() { (cd /tmp && PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" PYTHONHASHSEED=0 TZ=Asia/Kolkata \
         SPINE_DB="$SCR/spine.db" ORDER_PUSH_STUB="$SCR/push_stub.jsonl" OWNER_NOTICE_STUB="$SCR/notice_stub.txt" nice -n 10 timeout 1500 "$APY" -u -W ignore -B "$@" 2>&1); }
reds() { echo "$1" | awk '/^WALK /{split($2,a,"/"); print a[2]-a[1]}' | tail -1; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for f in $FILES; do [ "$(m5 "$KDIR/to/$f")" = "$(to_pin "$f")" ] || { say "!! [1/6] the kit's $f is not at its TO pin - nothing installed"; exit 1; }; done
ALL=1; for f in $FILES; do [ "$(m5 "$ROOT/finance/$f")" = "$(to_pin "$f")" ] || ALL=0; done
[ "$ALL" = 1 ] && { say "$KIT: ALREADY INSTALLED - every file at its TO pin."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for f in $FILES; do
  [ -s "$ROOT/finance/$f" ] || stop "!! [2/6] $ROOT/finance/$f is not there - STOP, nothing installed."
  at_from "$f" || stop "!! [2/6] $f is $(m5 "$ROOT/finance/$f" | cut -c1-8), not ${FROMS[$f]} - changed after this kit was built. STOP, nothing installed. Tell Claude."
done
for f in to/order_short.py to/look_first.py to/order_sheet.py to/porders_s454.py to/owner_book.py "$WALK" "$MUTATE"; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $APY - nothing installed"; done
[ -s "$LIVE_DB" ] || stop "!! [2/6] finance.db is not there - nothing installed. Tell Claude."
say "[2/6] the six live files read at their pins; the kit compiles on $APY"
copydb "$LIVE_DB" "$SCR/w.db" || stop "!! [3/6] no copy of finance.db - nothing installed"
copydb "$LIVE_SPINE" "$SCR/spine.db" || touch "$SCR/spine.db"
layout "$SCR/ctl"; layout "$SCR/new"; for f in $FILES; do \cp -p "$KDIR/to/$f" "$SCR/new/"; done
say "[3/6] the walk is running on copies of today's data (under a minute; nothing is touched yet) ..."
WN=$(pyr "$KDIR/$WALK" "$SCR/new" "$SCR/ctl" "$SCR/w.db"); WO=$(pyr "$KDIR/$WALK" "$SCR/ctl" "$SCR/ctl" "$SCR/w.db")
RN=$(reds "$WN"); RO=$(reds "$WO")
[ "${RN:-x}" = 0 ] || { echo "$WN" | grep -E "^RED|Traceback|Error" | head -8 | cut -c1-220; stop "!! [3/6] the walk on the new files: ${RN:-?} check(s) red - nothing installed. Send a photo of this screen to Claude."; }
[ "${RO:-0}" -ge "$CONTROL_RED_MIN" ] || stop "!! [3/6] the control: the old files fail ${RO:-?} checks (at least $CONTROL_RED_MIN expected) - nothing installed"
say "[3/6] the walk: new $(echo "$WN" | awk '/^WALK /{print $2}' | tail -1) green, the old files $RO red (the control)"
echo "$WN" | grep -E "^ok  (W16|W17|W3 ) " | cut -c5-200
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
f0=$(hz 8106 /finance/healthz); [ "$f0" = 200 ] || stop "!! [4/6] before the install finance $f0 - nothing installed"
for f in $FILES; do
  \cp -p "$ROOT/finance/$f" "$ROOT/finance/$f.bak_S1559_${FROMS[$f]}" && [ "$(m5 "$ROOT/finance/$f.bak_S1559_${FROMS[$f]}" | cut -c1-8)" = "${FROMS[$f]}" ] || stop "!! [4/6] could not back up $f - nothing placed"
  STG="$ROOT/finance/.$f.s1559"
  { cat "$KDIR/to/$f" > "$STG" && chmod --reference="$ROOT/finance/$f" "$STG" 2>/dev/null; chown --reference="$ROOT/finance/$f" "$STG" 2>/dev/null; [ "$(m5 "$STG")" = "$(to_pin "$f")" ]; } || stop "!! [4/6] could not stage $f - nothing placed"
done
PLACING=1
for f in $FILES; do mv -f "$ROOT/finance/.$f.s1559" "$ROOT/finance/$f" || restore "the rename of $f"; [ "$(m5 "$ROOT/finance/$f")" = "$(to_pin "$f")" ] || restore "the read back of $f"; done
T0=$(date +%s); restart || restore "a restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200 8106 /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback" | head -3)
[ -z "$bad" ] || restore "a service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/6] the files placed (backups .bak_S1559_*), read back at their TO pins; clinic-finance restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
d1=$(hz 8106 /finance/porders/s454/short); d2=$(hz 8106 /finance/darpan/kal/api/order/look)
case "$d1" in 404|000|5*) restore "his new page answers $d1";; esac
case "$d2" in 404|000|5*) restore "Darpan's look door answers $d2";; esac
RD=$(cd "$ROOT/finance" && FINANCE_DB="$LIVE_DB" TZ=Asia/Kolkata PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" PYTHONPYCACHEPREFIX="$SCR/pyc" "$VPY" -B -W ignore -c "
import sqlite3, order_short as SH
c = sqlite3.connect('$LIVE_DB', timeout=30); c.row_factory = sqlite3.Row
SH.s1559_ensure(c)
print('READ settle.on %s . settle.since %s . the table there %s' % (SH.setting(c, 'settle.on'), SH.setting(c, 'settle.since'),
      bool(c.execute(\"SELECT 1 FROM sqlite_master WHERE name='order_short_settle'\").fetchone())))
" 2>&1 | grep '^READ' | tail -1)
echo "$RD" | grep -q "^READ settle.on 1 . settle.since 2026-12-01 . the table there True" || restore "the read in place: $(echo "$RD" | cut -c1-120)"
PLACING=0
rm -f "$SCR/w.db"
say "[5/6] ${RD#READ } . his page answers $d1 and Darpan's door $d2 to a visitor with no login; the first pass of the settle runs within 5 minutes (order_flow_due)"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1559.sh"
