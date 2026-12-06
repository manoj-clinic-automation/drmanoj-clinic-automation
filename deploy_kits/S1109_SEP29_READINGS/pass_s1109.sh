#!/bin/bash
# pass_s1109.sh · kit S1109_SEP29_READINGS -- THE 29-SEP PASS, its own line, run after the install's [5/6] list is on the board.
# The database is copied first (assets.db.bak_S1109_pass_<time>). Then, in the batch B-0060..B-0101: every line whose name is only a
# number or a lone code ("3096065", "1.00", "33BRC-06") taken out of bill_items AND the stored reading; B-0086 read again by the app's own
# reader (one Claude call; its lines replaced by the reading, or simply gone if it still cannot name them) under Marg's spelling of the
# supplier; B-0100 to the Clinic lane as a draft -- on the owner's sorting desk (his word 00:47 06-Dec). Every row kept in
# s1109_before.json beside the database; audited ('S1109 (plan K3)'). A second run changes nothing. Undo: bash undo_s1109.sh
#   bash /tmp/s1109kit/pass_s1109.sh
set -u
KIT="S1109_SEP29_READINGS"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; APY="${APY:-/usr/bin/python3}"; ADB="${ADB:-$ROOT/assetapp/assets.db}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
[ "$(m5 "$ROOT/assetapp/asset_register.py")" = "$(to_of assetapp/asset_register.py)" ] || { echo "!! $KIT is not installed (asset_register.py) - nothing run. Tell Claude."; exit 1; }
mkdir "$LOCK" 2>/dev/null || { echo "!! another build holds the lock $LOCK - nothing run. Run it again in five minutes."; exit 3; }
echo "$KIT pass $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; trap 'rm -f "$LOCK/owner"; rmdir "$LOCK" 2>/dev/null' EXIT
BK="$ADB.bak_S1109_pass_$(date +%Y%m%d_%H%M%S)"
(cd /tmp && "$APY" -B -W ignore - "$ADB" "$BK" <<'PYEOF'
import sqlite3, sys
s = sqlite3.connect("file:%s?mode=ro" % sys.argv[1], uri=True, timeout=30)
d = sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()
print("copy made")
PYEOF
) | grep -q "copy made" || { echo "!! could not copy the database first - nothing run"; exit 1; }
echo "[1/2] the database copied: $(basename "$BK")"
OUT=$(cd /tmp && SHARED_LIB_DIR="$ROOT/shared" ASSETS_DB="$ADB" ASSETS_UPLOADS="$ROOT/assetapp/uploads" FINANCE_DB_FOR_SCANS="$ROOT/finance/finance.db" "$APY" -B -W ignore - "$ROOT/assetapp" "$ROOT/finance/finance.db" <<'PYEOF' 2>&1 | grep '^S1109 ' | tail -1
import sys
sys.path.insert(0, sys.argv[1])
import asset_register as ar
r = ar.s1109_pass("apply", reread=True, fin_db=sys.argv[2])
print("S1109 pass: junk lines %d . changes %d . B-0086: %s; %s . B-0100: %s" % (len(r["lines"]), r["changed"], r["gunina"], r["reread"], r["desk"]))
PYEOF
)
case "$OUT" in "S1109 pass:"*) ;; *) echo "!! the pass did not finish: $OUT -- the copy is $BK. Send a photo of this screen to Claude."; exit 1;; esac
echo "[2/2] $OUT"
echo "$KIT: PASS DONE $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash $KDIR/undo_s1109.sh"
