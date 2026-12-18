#!/bin/bash
# undo_s1475.sh -- S1475_DARPAN_LIST_HIDDEN back out: the two files from their backups, orderwatch.box as it was.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; VPY="${VPY:-/root/wa/venv/bin/python3}"; LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
for p in "darpan_book.py:f5698ccf" "darpan_kal.html:91f91486"; do f=${p%%:*}; h=${p##*:}; B="$ROOT/finance/$f.bak_S1475_$h"
  [ -s "$B" ] && \cp -p "$B" "$ROOT/finance/$f" && echo "$f restored ($(md5sum "$ROOT/finance/$f" | cut -c1-8))"; done
"$VPY" -B - "$LIVE_DB" <<'PY'
import sqlite3, sys
c = sqlite3.connect(sys.argv[1], timeout=60)
r = c.execute("SELECT value FROM setting WHERE key='s1475.was'").fetchone()
if r:
    c.execute("UPDATE setting SET value=? WHERE key='orderwatch.box'", (r[0],)); c.execute("DELETE FROM setting WHERE key='s1475.was'"); c.commit()
    print("orderwatch.box back to %s" % r[0])
PY
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
