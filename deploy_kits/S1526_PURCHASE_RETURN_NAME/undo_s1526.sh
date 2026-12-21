#!/bin/bash
# undo_s1526.sh -- S1526_PURCHASE_RETURN_NAME back out: porders_s454.py from its backup (the old words 'Dealer ka credit note').
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
B="$ROOT/finance/porders_s454.py.bak_S1526_b3d43857"
[ -s "$B" ] && \cp -p "$B" "$ROOT/finance/porders_s454.py" && echo "porders_s454.py restored ($(md5sum "$ROOT/finance/porders_s454.py" | cut -c1-8))"
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
