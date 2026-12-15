#!/bin/bash
# undo_s1349.sh -- S1349_ORDER_RECEPTION_CARD back out: porders_s454.py from its backup (c02556f8).
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
B="$ROOT/finance/porders_s454.py.bak_S1349_c02556f8"
[ -s "$B" ] && \cp -p "$B" "$ROOT/finance/porders_s454.py" && echo "porders_s454.py restored ($(md5sum "$ROOT/finance/porders_s454.py" | cut -c1-8))"
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
