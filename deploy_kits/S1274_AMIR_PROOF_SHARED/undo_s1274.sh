#!/bin/bash
# undo_s1274.sh -- S1274_AMIR_PROOF_SHARED back out: stock_app.py and report_warm_s1266.py from their backups (S1266 stays); the shared proofs cleared.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
for f in stock_app.py:636b6148 report_warm_s1266.py:14633879; do n=${f%%:*}; p=${f##*:}; B="$ROOT/finance/$n.bak_S1274_$p"
  [ -s "$B" ] && \cp -p "$B" "$ROOT/finance/$n" && echo "$n restored ($(md5sum "$ROOT/finance/$n" | cut -c1-8))"; done
[ -s "$ROOT/finance/_cache/report_cache_s1266.db" ] && python3 -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1]); c.execute('DROP TABLE IF EXISTS pc'); c.commit()" "$ROOT/finance/_cache/report_cache_s1266.db" 2>/dev/null && echo "shared proofs cleared"
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
