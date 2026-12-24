#!/bin/bash
# =============================================================================
#  install_S1597_BOOK_READS_FAMILY.sh . kit S1597 (24-Dec-2026, Sanjeevni session 762) . S760_RESTART_PLAN kit B (F-2132's book half).
#   The order book reads a pack family (med_names, S1594): a Marg bill of one pack is the arrival of the dealer's order of another pack of
#   the same medicine, counted in tablets -- ONKET DT ordered 12-12, ONKET DT 15T billed 11-12: "came as ONKET DT 15T (new pack) on bill
#   1339 11-12", no longer "not supplied". Its own pack first; the rest of a bill goes back in its own strips. Setting book.families
#   ('0' = the book as before). The book's write-back (S1501) then writes that line at the next tick, as for any bill.
#  File of /root/finance: order_book.py (one block at its end). No data step.
#  One word from the phone:  publish S1597   (DRY=1 before bash: gates and walk only.)
#  Undo: bash /root/deploy/repo/deploy_kits/S1597_BOOK_READS_FAMILY/undo_s1597.sh
# =============================================================================
KIT="S1597_BOOK_READS_FAMILY"; FILES="order_book.py"
WALK="walk_s1597.py"; MUTATE="mutate_s1597.py"
CONTROL_RED_MIN="${CONTROL_RED_MIN:-3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
declare -A FROMS=([order_book.py]=b260cb9e)
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-$VPY}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVCS=(clinic-finance)
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1597_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_pin() { awk -v f="finance/$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else for s in "${SVCS[@]}"; do journalctl -u "$s" --since "@$T0" --no-pager 2>/dev/null; done; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
restart() { for s in "${SVCS[@]}"; do "$SYSTEMCTL" restart "$s" || return 1; done; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { for f in $FILES; do rm -f "$ROOT/finance/.$f.s1597"; done; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
at_from() { [ "$(m5 "$ROOT/finance/$1" | cut -c1-8)" = "${FROMS[$1]}" ]; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  ROOT="$ROOT" SYSTEMCTL="$SYSTEMCTL" NORESTART=1 bash "$KDIR/undo_s1597.sh" 2>&1 | sed 's/^/   /'
  restart || true
  local back=1; for f in $FILES; do at_from "$f" || back=0; done
  say "   all files $( [ $back = 1 ] && echo back || echo 'NOT BACK'); restarted: finance $(wait200 8106 /finance/healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { (cd /tmp && "$APY" -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null 2>&1); [ -s "$2" ]; }
layout() { mkdir -p "$1"; \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.json "$ROOT"/finance/*.html "$1/" 2>/dev/null; rm -rf "$1/_off" "$1/_cache"; }
pyr() { (cd /tmp && PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" PYTHONHASHSEED=0 TZ=Asia/Kolkata \
         nice -n 10 timeout 1500 "$APY" -u -W ignore -B "$@" 2>&1); }
reds() { echo "$1" | awk '/^WALK /{split($2,a,"/"); print a[2]-a[1]}' | tail -1; }
fin() { (cd "$ROOT/finance" && FINANCE_DB="$LIVE_DB" TZ=Asia/Kolkata PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" PYTHONPYCACHEPREFIX="$SCR/pyc" "$VPY" -B -W ignore "$@" 2>&1); }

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
for f in to/order_book.py "$WALK" "$MUTATE"; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $APY - nothing installed"; done
[ -s "$LIVE_DB" ] || stop "!! [2/6] finance.db is not there - nothing installed. Tell Claude."
say "[2/6] the live files read at their pins; the kit compiles on $APY"
copydb "$LIVE_DB" "$SCR/w.db" || stop "!! [3/6] no copy of finance.db - nothing installed"
layout "$SCR/ctl"; layout "$SCR/new"; for f in $FILES; do \cp -p "$KDIR/to/$f" "$SCR/new/"; done
say "[3/6] the walk is running on copies of today's data (about a minute; nothing is touched yet) ..."
WN=$(pyr "$KDIR/$WALK" "$SCR/new" "$SCR/ctl" "$SCR/w.db"); WO=$(pyr "$KDIR/$WALK" "$SCR/ctl" "$SCR/ctl" "$SCR/w.db")
RN=$(reds "$WN"); RO=$(reds "$WO")
[ "${RN:-x}" = 0 ] || { echo "$WN" | grep -E "^RED|Traceback|Error" | head -8 | cut -c1-220; stop "!! [3/6] the walk on the new files: ${RN:-?} check(s) red - nothing installed. Send a photo of this screen to Claude."; }
[ "${RO:-0}" -ge "$CONTROL_RED_MIN" ] || stop "!! [3/6] the control: the old files fail ${RO:-?} checks (at least $CONTROL_RED_MIN expected) - nothing installed"
say "[3/6] the walk: new $(echo "$WN" | awk '/^WALK /{print $2}' | tail -1) green, the old files $RO red (the control)"
echo "$WN" | grep -E "^ok  W1 " | cut -c1-200
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
f0=$(hz 8106 /finance/healthz); [ "$f0" = 200 ] || stop "!! [4/6] before the install finance $f0 - nothing installed"
for f in $FILES; do
  \cp -p "$ROOT/finance/$f" "$ROOT/finance/$f.bak_S1597_${FROMS[$f]}" && [ "$(m5 "$ROOT/finance/$f.bak_S1597_${FROMS[$f]}" | cut -c1-8)" = "${FROMS[$f]}" ] || stop "!! [4/6] could not back up $f - nothing placed"
  STG="$ROOT/finance/.$f.s1597"
  { cat "$KDIR/to/$f" > "$STG" && chmod --reference="$ROOT/finance/$f" "$STG" 2>/dev/null; chown --reference="$ROOT/finance/$f" "$STG" 2>/dev/null; [ "$(m5 "$STG")" = "$(to_pin "$f")" ]; } || stop "!! [4/6] could not stage $f - nothing placed"
done
PLACING=1
for f in $FILES; do mv -f "$ROOT/finance/.$f.s1597" "$ROOT/finance/$f" || restore "the rename of $f"; [ "$(m5 "$ROOT/finance/$f")" = "$(to_pin "$f")" ] || restore "the read back of $f"; done
T0=$(date +%s); restart || restore "a restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200 8106 /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback" | head -3)
[ -z "$bad" ] || restore "a service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/6] order_book.py placed (backup .bak_S1597_b260cb9e), read back at its TO pin; clinic-finance restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
d1=$(hz 8106 /finance/porders)
case "$d1" in 404|000|5*) restore "the purchase orders page answers $d1";; esac
RD=$(fin -c "
import sqlite3, order_book as OB
c = sqlite3.connect('file:$LIVE_DB?mode=ro', uri=True, timeout=30)
B = OB.build(c)
fam = [l for l in B['lines'] if ' (new pack) on bill ' in str(l['reason']) or ' (older pack) on bill ' in str(l['reason'])]
nr = B['counts'].get('no_reason', 0)
print('READ the book built in place: %d lines . %d read a family bill (%s) . lines with no reason %d' % (len(B['lines']), len(fam),
      '; '.join('%s: %s' % (l['item'], l['reason']) for l in fam if l['item'] == 'ONKET DT')[:200] or '-', nr))
" | grep '^READ' | tail -1)
echo "$RD" | grep -q "^READ the book built in place: .* lines with no reason 0" || restore "the read in place: $(echo "$RD" | cut -c1-160)"
echo "$RD" | grep -q "ONKET DT: came as ONKET DT 15T (new pack)" || restore "the read in place: ONKET DT of 12-12 does not read came as the new pack"
PLACING=0
rm -f "$SCR/w.db"
say "[5/6] ${RD#READ } . the purchase orders page answers $d1 to a visitor with no login"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1597.sh"
