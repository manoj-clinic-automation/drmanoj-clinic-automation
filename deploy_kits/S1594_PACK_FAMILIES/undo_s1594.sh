#!/bin/bash
# undo_s1594.sh -- S1594_PACK_FAMILIES back out: the three files from their backups; every name-list row S1594 wrote (the four seeded
# families and any family asked since, answered or not) deleted, so the old same_items reads exactly what it read before.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
for p in med_names.py:e25d6543 data_doctor.py:915265c6 order_flow.py:da01b3a6; do f=${p%%:*}; h=${p##*:}; B="$ROOT/finance/$f.bak_S1594_$h"
  [ -s "$B" ] && \cp -p "$B" "$ROOT/finance/$f" && echo "$f restored ($(md5sum "$ROOT/finance/$f" | cut -c1-8))"; done
(cd /tmp && "$VPY" -c "
import sqlite3, sys
c = sqlite3.connect(sys.argv[1], timeout=60)
n = c.execute(\"DELETE FROM med_name WHERE kind='marg' AND why LIKE '%\\\"kit\\\": \\\"S1594_PACK_FAMILIES\\\"%'\").rowcount
c.commit(); print('name-list rows of S1594 deleted: %d' % n)" "$ROOT/finance/finance.db")
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
