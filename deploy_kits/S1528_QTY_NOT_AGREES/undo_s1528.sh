#!/bin/bash
# undo_s1528.sh -- S1528_QTY_NOT_AGREES back out: bill_lines.py from its backup (a quantity that differs with the money agreeing reads 'Agrees' again).
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
B="$ROOT/finance/bill_lines.py.bak_S1528_dc9b5486"
[ -s "$B" ] && \cp -p "$B" "$ROOT/finance/bill_lines.py" && echo "bill_lines.py restored ($(md5sum "$ROOT/finance/bill_lines.py" | cut -c1-8))"
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
