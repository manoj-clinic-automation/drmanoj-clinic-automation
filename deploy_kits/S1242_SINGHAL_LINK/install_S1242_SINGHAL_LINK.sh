#!/bin/bash
# =============================================================================
#  install_S1242_SINGHAL_LINK.sh · kit S1242 (12-Dec-2026, Sanjeevni session 680) · his 'ok go ahead' 21:02 IST
#   Marg spells the dealer SINGHAL AGENCIES; his phone-book record (with its number and bank details) is SHINGHAL AGENCIES. The order
#   card reads the phone book by Marg's spelling, so it found no number ('no number' on reception's card, 12-Dec). This kit adds ONE row
#   to the owner's own link list purchase_vendor_alias (S263's table: a name on Marg's bill -> the name of the record), exactly as
#   KEDAR PHARMACEUTICAL -> KEDAR PHARMA. NO code file changes; no restart. His record is not touched.
#  [3/6] = the walk (13 cases over a copy of the live finance.db): the kit's row green; no row (the control) and two wrong rows red.
#  One line (keeps running if the window closes; its output also in /root/deploy/S1242_install.log):
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1242kit && \cp -rp /root/deploy/repo/deploy_kits/S1242_SINGHAL_LINK /tmp/s1242kit && : > /root/deploy/S1242_install.log && (setsid nohup bash /tmp/s1242kit/install_S1242_SINGHAL_LINK.sh > /root/deploy/S1242_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1242_install.log)
#  (DRY=1 before bash: every gate and the walks on copies; NOTHING written.)
# =============================================================================
set -u
KIT="S1242_SINGHAL_LINK"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
CONTROL_RED_MIN="${CONTROL_RED_MIN:-6}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1242_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
BEFORE="${BEFORE_FILE:-$ROOT/deploy/S1242_alias_before_$STAMP.txt}"
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - taking the row away"
  ROOT="$ROOT" VPY="$VPY" LIVE_DB="$LIVE_DB" bash "$KDIR/undo_s1242.sh" 2>&1 | sed 's/^/   /'
  say "   Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { (cd /tmp && "$VPY" -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null 2>&1); [ -s "$2" ]; }
pyr() { (cd /tmp && PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" PYTHONHASHSEED=0 TZ=Asia/Kolkata timeout 600 "$VPY" -u -W ignore -B "$@" 2>&1); }
walk() { \cp -p "$SCR/w.db" "$SCR/w_$1.db" && pyr "$KDIR/walk_s1242.py" "$SCR/fin" "$SCR/w_$1.db" "$1"; rm -f "$SCR/w_$1.db"; }
q() { (cd /tmp && "$VPY" -c "
import sqlite3, sys
c = sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True)
r = c.execute(\"SELECT register_norm, COALESCE(who,'') FROM purchase_vendor_alias WHERE bill_norm='SINGHAL AGENCIES'\").fetchall()
print('ROWS', len(r), r[0][0] if r else '-', 'S1242' if r and 'S1242' in r[0][1] else '-')
" "$LIVE_DB" 2>&1); }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
[ -s "$LIVE_DB" ] || { say "!! [1/6] finance.db is not there - nothing installed. Tell Claude."; exit 1; }
NOW=$(q); echo "$NOW" | grep -q "^ROWS " || { say "!! [1/6] the link list could not be read: $(echo "$NOW" | tail -1 | cut -c1-120) - nothing installed"; exit 1; }
if echo "$NOW" | grep -q "^ROWS 1 SHINGHAL AGENCIES S1242"; then say "$KIT: ALREADY INSTALLED - the SINGHAL link row is there."; exit 0; fi
echo "$NOW" | grep -q "^ROWS 0 " || { say "!! [1/6] a SINGHAL link row of another hand is already there ($NOW) - nothing installed. Tell Claude."; exit 1; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for p in "$APY" "$VPY"; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$p" -W ignore -m py_compile "$KDIR/walk_s1242.py" || stop "!! [2/6] the walk does not compile on $p - nothing installed"; done
mkdir -p "$SCR/fin" && \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.json "$SCR/fin/" 2>/dev/null
say "[2/6] no SINGHAL link row yet; the walk compiles on both pythons; the live code copied for the walk"
copydb "$LIVE_DB" "$SCR/w.db" || stop "!! [3/6] no copy of finance.db - nothing installed"
WN=$(walk kit); FN=$(echo "$WN" | awk '/^FAILS /{print $2}' | tail -1)
[ "${FN:-x}" = 0 ] || { echo "$WN" | grep -E "^FAIL|Traceback|Error" | head -8 | cut -c1-220; stop "!! [3/6] the walk with the kit's row: ${FN:-?} case(s) red - nothing installed. Send a photo of this screen to Claude."; }
FO=$(walk none | awk '/^FAILS /{print $2}' | tail -1)
[ "${FO:-0}" -ge "$CONTROL_RED_MIN" ] || stop "!! [3/6] the control: no row fails ${FO:-?} cases (at least $CONTROL_RED_MIN expected) - nothing installed"
MR=""; nred=0; for m in m1 m2; do F=$(walk $m | awk '/^FAILS /{print $2}' | tail -1); MR="$MR $m:$F"; [ "${F:-0}" -ge 1 ] && nred=$((nred+1)); done
[ "$nred" = 2 ] || stop "!! [3/6] only $nred of 2 wrong rows went red ($MR) - nothing installed"
rm -f "$SCR/w.db"
say "[3/6] the walk: $(echo "$WN" | awk '/^WALK /{print $2}') green with the row; no row (the control) $FO red; wrong rows$MR red"
echo "$WN" | grep -E "on the copy" | sed 's/^ */      /' | cut -c1-200
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walks green; NOTHING written"; exit 0; fi
f0=$(hz 8106 /finance/healthz); [ "$f0" = 200 ] || stop "!! [4/6] before the install finance $f0 - nothing installed"
(cd /tmp && "$VPY" -c "
import sqlite3, sys
c = sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True)
for r in c.execute('SELECT bill_norm, register_norm, who, at FROM purchase_vendor_alias ORDER BY bill_norm'): print('|'.join(str(x) for x in r))
" "$LIVE_DB" > "$BEFORE" 2>&1) && [ -s "$BEFORE" ] || stop "!! [4/6] could not keep the link list as it was - nothing placed"
PLACING=1
P=$( (cd /tmp && "$VPY" -c "
import sqlite3, sys
c = sqlite3.connect(sys.argv[1], timeout=30)
c.execute('BEGIN IMMEDIATE')
if c.execute(\"SELECT 1 FROM purchase_vendor_alias WHERE bill_norm='SINGHAL AGENCIES'\").fetchone():
    c.rollback(); print('THERE'); sys.exit(0)
c.execute(\"INSERT INTO purchase_vendor_alias (bill_norm, register_norm, who, at) VALUES ('SINGHAL AGENCIES', 'SHINGHAL AGENCIES', \"
          \"'owner (S1242, 12-Dec-2026: his phone-book record SHINGHAL is Marg''s SINGHAL)', strftime('%Y-%m-%dT%H:%M:%S','now','+5 hours','+30 minutes'))\")
c.commit(); print('PLACED')
" "$LIVE_DB" 2>&1) )
echo "$P" | grep -q "^PLACED" || { PLACING=0; stop "!! [4/6] the row was not written ($(echo "$P" | tail -1 | cut -c1-120)) - nothing placed"; }
echo "$(q)" | grep -q "^ROWS 1 SHINGHAL AGENCIES S1242" || restore "the read back"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(hz 8106 /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the row"
say "[4/6] the link row written and read back (the list as it was kept in $BEFORE); finance $c1; no restart needed"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
LR=$( (cd "$ROOT/finance" && PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" PYTHONPYCACHEPREFIX="$SCR/pyc" FINANCE_DB="$LIVE_DB" "$VPY" -W ignore -B -c "
import sqlite3, sys
import purchase_app as pa, order_sheet as OS
c = sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); c.row_factory = sqlite3.Row
a, b = pa._wa_digits(pa.book_number(c, 'SINGHAL AGENCIES', 'order')), pa._wa_digits(pa.book_number(c, 'SHINGHAL AGENCIES', 'order'))
k = OS.book_card(c, 'SINGHAL AGENCIES')
print('LIVE', 'OK' if (a and a == b and pa._wa_digits(k[1]) == b) else 'RED')
" "$LIVE_DB" 2>&1) )
echo "$LR" | grep -q "^LIVE OK" || restore "the live read: $(echo "$LR" | tail -1 | cut -c1-120)"
say "[5/6] the live phone book: SINGHAL AGENCIES now answers with his record's call and WhatsApp-order number"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1242.sh"
