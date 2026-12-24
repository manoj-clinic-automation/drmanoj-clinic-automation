#!/bin/bash
# undo_s1599.sh -- S1599_SHORT_PAGE_WORDS back out: order_short.py from its backup.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
B="$ROOT/finance/order_short.py.bak_S1599_4240289b"
[ -s "$B" ] && \cp -p "$B" "$ROOT/finance/order_short.py" && echo "order_short.py restored ($(md5sum "$ROOT/finance/order_short.py" | cut -c1-8))"
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
