#!/bin/bash
# =============================================================================
#  install_S1589_OT_STORE_NAMES2.sh · kit S1589 (24-Dec-2026, Scan App session 763) · his 06:37 answers on the names left open
#   A second one-time DATA fix in /root/assetapp/assets.db (ots_item: names with the generic, master links, four double lines switched
#   off with their kit lines re-pointed, Raninz / Patopan split, Gloves ortho No.7.5 added). No code changed, nothing restarted.
#   Every row touched is kept first in /root/assetapp/s1589_names_backup.json; undo puts them back.
#  (DRY=1 before bash: NOTHING written to the live store -- the fix is tried on a copy only.)
# =============================================================================
set -u
KIT="S1589_OT_STORE_NAMES2"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
DB="${ASSETS_DB_LIVE:-$ROOT/assetapp/assets.db}"; FIN="${FIN_DB_LIVE:-$ROOT/finance/finance.db}"
BK="$ROOT/assetapp/s1589_names_backup.json"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1589_inst_$STAMP"; TOOK_LOCK=0
say() { echo "$@"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
trap 'say "!! interrupted"; release_lock; exit 1' HUP INT TERM
stop() { say "$1"; release_lock; exit 1; }
apy() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 900 "$APY" -u -W ignore -B "$@" 2>&1); }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/4] SUMS.md5 gate failed - kit corrupt, nothing done"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/4] KIT_ID.txt names another kit - nothing done"; exit 1; }
if [ -e "$BK" ]; then say "$KIT: ALREADY INSTALLED (the backup $BK is there)"; exit 0; fi
[ -e "$ROOT/assetapp/s1588_names_backup.json" ] || { say "!! [1/4] S1588 (the first name fix) is not installed - install it first. Nothing done."; exit 1; }
[ -f "$DB" ] || { say "!! [1/4] $DB is not there - nothing done"; exit 1; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing done"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/4] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/4] kit gates green; the build lock taken by $KIT"
else say "!! [1/4] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing done. Run it again in five minutes."; exit 3; fi
WK=$(apy "$KDIR/walk_s1589.py" --live "$ROOT/assetapp" --files "$KDIR" --mode kit); FK=$(echo "$WK" | awk '/^FAILS /{print $2}' | tail -1)
[ "${FK:-x}" = 0 ] || { echo "$WK" | grep -E "^FAIL|Traceback|Error" | head -8 | cut -c1-220; stop "!! [2/4] the walk: ${FK:-?} red - nothing done. Send a photo of this screen to Claude."; }
say "[2/4] the walk on a made-up store: $(echo "$WK" | awk '/^FAILS /{print $4}' | tail -1) green"
"$APY" - "$DB" "$SCR/copy.db" <<'PY' || stop "!! [3/4] could not copy the store to try it - nothing done"
import sqlite3, sys
s = sqlite3.connect("file:%s?mode=ro" % sys.argv[1], uri=True); d = sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()
PY
OUT=$(apy "$KDIR/s1589_names.py" apply "$SCR/copy.db" "$FIN" "$KDIR/ops_s1589.tsv" "$SCR/copy_backup.json")
echo "$OUT" | grep -q "^APPLIED" || { echo "$OUT" | tail -5; stop "!! [3/4] the fix did not go through on a copy - nothing done. Send a photo of this screen to Claude."; }
say "[3/4] on a copy of today's store: $(echo "$OUT" | grep '^APPLIED')"; echo "$OUT" | grep "^SKIP" | head -10
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: NOTHING written to the live store"; exit 0; fi
OUT=$(apy "$KDIR/s1589_names.py" apply "$DB" "$FIN" "$KDIR/ops_s1589.tsv" "$BK")
echo "$OUT" | grep -q "^APPLIED" || { echo "$OUT" | tail -5; stop "!! [4/4] the fix on the live store did not go through. Send a photo of this screen to Claude."; }
AFTER=$(apy "$KDIR/s1589_names.py" dry "$DB" "$FIN" "$KDIR/ops_s1589.tsv" | grep "^PLAN")
say "[4/4] $(echo "$OUT" | grep '^APPLIED') -- read back: $AFTER"
say "$KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash $KDIR/undo_s1589.sh"
