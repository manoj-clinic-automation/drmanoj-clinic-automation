#!/bin/bash
# pass_s1106.sh · kit S1106_PAPER_KIND -- THE HEAL of the papers already read, its own line, run after the install's [5/6] list is on
# the board. The database is copied first (assets.db.bak_S1106_pass_<time>). Then: every paper the reader read as an estimate or a
# quotation, with no kind of its own and no person's decision, gets doc_kind 'estimate' ('Estimate' on the pharmacy lane); every paper
# off the pharmacy lane with a Marg dealer's name and no bill number is read again -- it moves to Pharmacy as a Summary only when the
# recogniser says it is a dealer's month summary. Audited ('S1106 heal'). A second run changes nothing. Undo: bash undo_s1106.sh
#   bash /tmp/s1106kit/pass_s1106.sh
set -u
KIT="S1106_PAPER_KIND"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; APY="${APY:-/usr/bin/python3}"; ADB="${ADB:-$ROOT/assetapp/assets.db}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
[ "$(m5 "$ROOT/assetapp/asset_register.py")" = "$(to_of assetapp/asset_register.py)" ] || { echo "!! $KIT is not installed (asset_register.py) - nothing run. Tell Claude."; exit 1; }
mkdir "$LOCK" 2>/dev/null || { echo "!! another build holds the lock $LOCK - nothing run. Run it again in five minutes."; exit 3; }
echo "$KIT pass $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; trap 'rm -f "$LOCK/owner"; rmdir "$LOCK" 2>/dev/null' EXIT
BK="$ADB.bak_S1106_pass_$(date +%Y%m%d_%H%M%S)"
(cd /tmp && "$APY" -B -W ignore - "$ADB" "$BK" <<'PYEOF'
import sqlite3, sys
s = sqlite3.connect("file:%s?mode=ro" % sys.argv[1], uri=True, timeout=30)
d = sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()
print("copy made")
PYEOF
) | grep -q "copy made" || { echo "!! could not copy the database first - nothing run"; exit 1; }
echo "[1/2] the database copied: $(basename "$BK")"
OUT=$(cd /tmp && SHARED_LIB_DIR="$ROOT/shared" ASSETS_DB="$ADB" ASSETS_UPLOADS="$ROOT/assetapp/uploads" FINANCE_DB_FOR_SCANS="$ROOT/finance/finance.db" "$APY" -B -W ignore - "$ROOT/assetapp" <<'PYEOF' 2>&1 | grep '^S1106 ' | tail -1
import sys
sys.path.insert(0, sys.argv[1])
import asset_register as ar
r = ar.s1106_heal(apply=True, budget=20)
print("S1106 heal: estimates marked %d (%s) . summaries read again %d (%s) . moved to Pharmacy as a summary %d (%s)" % (
    len(r["estimates"]), " ".join(r["estimates"]) or "-", len(r["summaries"]), " ".join(r["summaries"]) or "-",
    len(r["moved"]), " ".join(r["moved"]) or "-"))
PYEOF
)
case "$OUT" in "S1106 heal:"*) ;; *) echo "!! the heal did not finish: $OUT -- the copy is $BK. Send a photo of this screen to Claude."; exit 1;; esac
echo "[2/2] $OUT"
echo "$KIT: HEAL DONE $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash $KDIR/undo_s1106.sh"
