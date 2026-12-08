#!/bin/bash
# undo_s1200.sh -- S1200_SUMMARY_MISREAD taken back: scan_register.py back to 2cc89def from its backup, summary.misread_rule 0, clinic-finance
# restarted. Nothing else was written by the kit.
set -u
ROOT="${ROOT:-/root}"; VPY="${VPY:-/root/wa/venv/bin/python3}"; LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
B="$ROOT/finance/scan_register.py.bak_S1200_2cc89def"
[ -f "$B" ] && \cp -p "$B" "$ROOT/finance/scan_register.py" && echo "scan_register.py back at $(md5sum "$ROOT/finance/scan_register.py" | cut -c1-8)"
cd /tmp && "$VPY" -c "
import sqlite3, sys
c = sqlite3.connect(sys.argv[1], timeout=30)
c.execute(\"INSERT OR REPLACE INTO setting (key, value, note) VALUES ('summary.misread_rule', '0', 'S1200 undone')\"); c.commit()
print('summary.misread_rule 0')" "$LIVE_DB"
[ "${NORESTART:-0}" = 1 ] || { "$SYSTEMCTL" restart clinic-finance && echo "clinic-finance restarted"; }
echo "S1200 undone $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST')"
