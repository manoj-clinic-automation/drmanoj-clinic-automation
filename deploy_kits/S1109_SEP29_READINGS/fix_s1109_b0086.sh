#!/bin/bash
# fix_s1109_b0086.sh · kit S1109_SEP29_READINGS -- after the pass: B-0086's re-reading named its two lines "unreadable" (the reader
# could not name them), so, as plan K3 says, they are taken out (bill_items and the stored reading), audited, and recorded as one more
# run in s1109_before.json -- undo_s1109.sh still puts the paper back exactly as it was before the pass. Only B-0086, only lines named
# exactly "unreadable"; a second run changes nothing. The database is copied first.
#   bash /tmp/s1109kit/fix_s1109_b0086.sh
set -u
KIT="S1109_SEP29_READINGS"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; APY="${APY:-/usr/bin/python3}"; ADB="${ADB:-$ROOT/assetapp/assets.db}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
TO="$(awk '$2=="assetapp/asset_register.py"{print $1}' "$KDIR/TO_PINS.md5")"
[ "$(m5 "$ROOT/assetapp/asset_register.py")" = "$TO" ] || { echo "!! $KIT is not the live file - nothing run. Tell Claude."; exit 1; }
mkdir "$LOCK" 2>/dev/null || { echo "!! another build holds the lock $LOCK - nothing run. Run it again in five minutes."; exit 3; }
echo "$KIT fix $(date '+%F %T')" > "$LOCK/owner"; trap 'rm -f "$LOCK/owner"; rmdir "$LOCK" 2>/dev/null' EXIT
BK="$ADB.bak_S1109_fix_$(date +%Y%m%d_%H%M%S)"
(cd /tmp && "$APY" -B -W ignore - "$ADB" "$BK" <<'PYEOF'
import sqlite3, sys
s = sqlite3.connect("file:%s?mode=ro" % sys.argv[1], uri=True, timeout=30); d = sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()
print("copy made")
PYEOF
) | grep -q "copy made" || { echo "!! could not copy the database first - nothing run"; exit 1; }
OUT=$(cd /tmp && SHARED_LIB_DIR="$ROOT/shared" ASSETS_DB="$ADB" ASSETS_UPLOADS="$ROOT/assetapp/uploads" "$APY" -B -W ignore - "$ROOT/assetapp" <<'PYEOF' 2>&1 | grep '^S1109 ' | tail -1
import sys, json
sys.path.insert(0, sys.argv[1])
import asset_register as ar
d = ar._s1106_db()
try:
    b = d.execute("SELECT * FROM bills WHERE stamp_no='B-0086'").fetchone()
    if b is None:
        print("S1109 fix: B-0086 not found -- nothing done"); sys.exit(0)
    bad = lambda s: str(s or "").strip().lower() == "unreadable"
    rows = [dict(r) for r in d.execute("SELECT * FROM bill_items WHERE bill_id=? ORDER BY id", (b["id"],)).fetchall() if bad(r["item_name"])]
    rrow, data = ar._s1109_reading(d, b["id"])
    nread = len([it for it in ((data or {}).get("items") or []) if bad(ar._s1109_name(it))])
    if not rows and not nread:
        print("S1109 fix: nothing to take out (B-0086 has no 'unreadable' line)"); sys.exit(0)
    run = dict(at=ar._now_ist(), items=rows, readings={}, vendor={}, lane={}, new_items=[])
    for r in rows:
        d.execute("DELETE FROM bill_items WHERE id=?", (r["id"],))
    if nread:
        run["readings"][str(b["id"])] = dict(rrow)
        data["items"] = [it for it in data["items"] if not bad(ar._s1109_name(it))]
        d.execute("UPDATE claude_reading SET data=? WHERE bill_id=?", (json.dumps(data, ensure_ascii=False), b["id"]))
    ar._s1106_audit(d, b["id"], "s1109_line_removed", {"store": "items+reading", "lines": len(rows), "reading_lines": nread,
                    "why": "the reader could not name them (plan K3)"}, who=ar.S1109_WHO)
    ar._s1109_log_add(run)
    d.commit()
    left = d.execute("SELECT COUNT(*) FROM bill_items WHERE bill_id=?", (b["id"],)).fetchone()[0]
    print("S1109 fix: B-0086 'unreadable' lines out: items %d . reading %d . items left %d" % (len(rows), nread, left))
finally:
    d.close()
PYEOF
)
case "$OUT" in "S1109 fix:"*) echo "$OUT";; *) echo "!! the fix did not finish: $OUT -- the copy is $BK. Send a photo of this screen to Claude."; exit 1;; esac
echo "$KIT: FIX DONE $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo (the whole pass and this fix): bash $KDIR/undo_s1109.sh"
