#!/bin/bash
# undo_s1603.sh -- S1603_ORDER_RULES_CLEAN back out: order_rules.py from its backup (the live file of 25-Dec, 1371589b), clinic-finance
# restarted. The cron's next tick (every ten minutes) and the K-C shadow (09:12) run the old file again by themselves. Rows the new file
# wrote meanwhile (the day's list, its notes) stay: they are in the shape both files write. The setting row order.families stays (unread).
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
B="$ROOT/finance/order_rules.py.bak_S1603_1371589b"
[ -s "$B" ] && \cp -p "$B" "$ROOT/finance/order_rules.py" && echo "order_rules.py restored ($(md5sum "$ROOT/finance/order_rules.py" | cut -c1-8))"
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
