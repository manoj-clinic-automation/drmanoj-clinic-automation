#!/bin/bash
# pass_s1101.sh · kit S1101_ONE_DUP_RULE -- THE ONE-TIME PASS, its own line, run only after the Sanjeevni chat has read the list the
# install's [5/6] printed. The database is copied first (assets.db.bak_S1101_pass_<time>); the pass re-judges by the one rule the open
# twin questions, the ambers and the server's own set-asides of the last 90 days: a question of two papers answered 'different', an
# amber of two papers cleared, a paper the server set aside that the rule calls a second paper put back. Nothing a person decided is
# touched; nothing new is set aside. Audited ('s1101_pass' in bill_audit). A second run changes nothing. Undo: bash undo_s1101.sh
#   bash /tmp/s1101kit/pass_s1101.sh
set -u
KIT="S1101_ONE_DUP_RULE"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; APY="${APY:-/usr/bin/python3}"; ADB="${ADB:-$ROOT/assetapp/assets.db}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
[ "$(m5 "$ROOT/shared/scan_checks_s441.py")" = "$(to_of shared/scan_checks_s441.py)" ] || { echo "!! $KIT is not installed (scan_checks_s441.py) - nothing run. Tell Claude."; exit 1; }
mkdir "$LOCK" 2>/dev/null || { echo "!! another build holds the lock $LOCK - nothing run. Run it again in five minutes."; exit 3; }
echo "$KIT pass $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; trap 'rm -f "$LOCK/owner"; rmdir "$LOCK" 2>/dev/null' EXIT
BK="$ADB.bak_S1101_pass_$(date +%Y%m%d_%H%M%S)"
(cd /tmp && "$APY" -B -W ignore - "$ADB" "$BK" <<'PYEOF'
import sqlite3, sys
s = sqlite3.connect("file:%s?mode=ro" % sys.argv[1], uri=True, timeout=30)
d = sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()
print("copy made")
PYEOF
) | grep -q "copy made" || { echo "!! could not copy the database first - nothing run"; exit 1; }
echo "[1/2] the database copied: $(basename "$BK")"
OUT=$(cd /tmp && PYTHONDONTWRITEBYTECODE=1 "$APY" -B -W ignore "$ROOT/shared/scan_checks_s441.py" s1101 apply "$ADB" 2>&1 | tail -1)
case "$OUT" in "S1101 apply:"*) ;; *) echo "!! the pass did not finish: $OUT -- the copy is $BK. Send a photo of this screen to Claude."; exit 1;; esac
echo "[2/2] $OUT"
echo "$KIT: PASS DONE $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash $KDIR/undo_s1101.sh"
