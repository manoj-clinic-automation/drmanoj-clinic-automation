#!/bin/bash
# =============================================================================
#  install_S1366_CASH_CARD_OWNER_FOR_HER.sh · kit S1366 (15-Dec-2026, Sanjeevni session 703) · his 12:14 IST: "I tap for her in Sanjeevni
#   Hub, need this tap here also". The 'Sanjeevni cash' card (his command console, Kal ka hisaab) now gives the OWNER a Save on a day Darpan
#   gave to Dr Bhawna -- as the Hub does; 'Not received' stays hers alone. The server is not changed: api/log already lets the owner name
#   either doctor (S1 below proves it on a copy of today's database).
#   finance/darpan_cash_card.js   3d90ca1d -> TO : two lines (canSave for the owner; Not received only for the receiver) + a header note.
#  Served from disk by send_file on every request: no restart. The card's behaviour was walked offline in jsdom (walk_s1366.js 10/10; the old
#  file 6/10; mutants m1-m3 each a case of its own) -- the box may have no node, so here: the file gates + the server proof.
#  One line (keeps running if the window closes; its output also in /root/deploy/S1366_install.log):
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1366kit && \cp -rp /root/deploy/repo/deploy_kits/S1366_CASH_CARD_OWNER_FOR_HER /tmp/s1366kit && : > /root/deploy/S1366_install.log && (setsid nohup bash /tmp/s1366kit/install_S1366_CASH_CARD_OWNER_FOR_HER.sh > /root/deploy/S1366_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1366_install.log)
#  Undo: bash /root/deploy/repo/deploy_kits/S1366_CASH_CARD_OWNER_FOR_HER/undo_s1366.sh
# =============================================================================
set -u
KIT="S1366_CASH_CARD_OWNER_FOR_HER"; FILE="darpan_cash_card.js"; FROM=3d90ca1d
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"; ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1366_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_pin() { awk -v f="finance/$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$ROOT/finance/.$FILE.s1366"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  ROOT="$ROOT" bash "$KDIR/undo_s1366.sh" 2>&1 | sed 's/^/   /'
  say "   $FILE $( [ "$(m5 "$ROOT/finance/$FILE" | cut -c1-8)" = $FROM ] && echo back || echo 'NOT BACK'). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { (cd /tmp && "$APY" -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null 2>&1); [ -s "$2" ]; }
pyr() { (cd /tmp && PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata ORDER_PUSH_STUB="$SCR/push_stub.jsonl" \
         timeout 600 "$APY" -u -W ignore -B "$@" 2>&1); }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
[ "$(m5 "$KDIR/to/$FILE")" = "$(to_pin "$FILE")" ] || { say "!! [1/6] the kit's $FILE is not at its TO pin - nothing installed"; exit 1; }
if [ "$(m5 "$ROOT/finance/$FILE")" = "$(to_pin "$FILE")" ]; then say "$KIT: ALREADY INSTALLED - $FILE at its TO pin."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
[ "$(m5 "$ROOT/finance/$FILE" | cut -c1-8)" = "$FROM" ] || stop "!! [2/6] $FILE is $(m5 "$ROOT/finance/$FILE" | cut -c1-8), not $FROM - changed after this kit was built. STOP, nothing installed. Tell Claude."
PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$KDIR/walk_s1366_server.py" || stop "!! [2/6] the server proof does not compile - nothing installed"
say "[2/6] $FILE read at its pin"
grep -q "var canSave = d.handed_to === mine || owner;" "$KDIR/to/$FILE" && grep -q "(nr || d.handed_to !== mine ? '' :" "$KDIR/to/$FILE" || stop "!! [3/6] the kit's file lacks its two lines - nothing installed"
grep -q "var canSave = d.handed_to === mine || owner;" "$ROOT/finance/$FILE" && stop "!! [3/6] the control: the live file already has the line - nothing installed"
copydb "$LIVE_DB" "$SCR/w.db" || stop "!! [3/6] no copy of finance.db - nothing installed"
WS=$(pyr "$KDIR/walk_s1366_server.py" "$ROOT/finance" "$SCR/w.db"); rm -f "$SCR/w.db"
echo "$WS" | grep -q "^WALK 3/3 GREEN" || { echo "$WS" | grep -E "^RED|Traceback|Error" | head -4 | cut -c1-200; stop "!! [3/6] the server proof is not green - nothing installed. Send a photo of this screen to Claude."; }
say "[3/6] the file's two lines in place, the live file without them (the control); the server proof on a copy of today's database 3/3 green"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the server proof green; NOTHING written"; exit 0; fi
\cp -p "$ROOT/finance/$FILE" "$ROOT/finance/$FILE.bak_S1366_$FROM" && [ "$(m5 "$ROOT/finance/$FILE.bak_S1366_$FROM" | cut -c1-8)" = "$FROM" ] || stop "!! [4/6] could not back up $FILE - nothing placed"
STG="$ROOT/finance/.$FILE.s1366"; REF="$ROOT/finance/$FILE"
{ cat "$KDIR/to/$FILE" > "$STG" && chmod --reference="$REF" "$STG" 2>/dev/null; chown --reference="$REF" "$STG" 2>/dev/null; [ "$(m5 "$STG")" = "$(to_pin "$FILE")" ]; } || stop "!! [4/6] could not stage $FILE - nothing placed"
PLACING=1
mv -f "$STG" "$ROOT/finance/$FILE" || restore "the rename of $FILE"; [ "$(m5 "$ROOT/finance/$FILE")" = "$(to_pin "$FILE")" ] || restore "the read back of $FILE"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(hz 8106 /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1"
say "[4/6] $FILE placed (backup .bak_S1366_$FROM) and read back at its TO pin; finance $c1; no restart needed (served from disk)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
say "[5/6] the card reads the new file at its next load (the console and Kal ka hisaab)"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1366.sh"
