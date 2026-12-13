#!/bin/bash
# undo_s1261.sh -- puts S1261 back: the new file moved aside (never deleted), the two setting rows S1261 wrote removed.
set -u
ROOT="${ROOT:-/root}"; LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
F="$ROOT/finance/reception_phone_queue.py"
if [ -e "$F" ]; then mv -f "$F" "$F.removed_S1261_$(TZ=Asia/Kolkata date +%Y%m%d_%H%M%S)" && echo "reception_phone_queue.py moved aside"; else echo "reception_phone_queue.py not there"; fi
(cd /tmp && "$VPY" -W ignore -B -c "
import sqlite3, sys
c = sqlite3.connect(sys.argv[1], timeout=30)
n = c.execute(\"DELETE FROM setting WHERE key IN ('supplier_msg.local_kinds','supplier_msg.local_callers') AND note LIKE 'S1261:%'\").rowcount
c.commit(); c.close(); print('setting rows removed:', n)" "$LIVE_DB")
echo "S1261 undone $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST')"
