#!/bin/bash
# undo_s1070.sh -- puts order_flow.py back from its .bak_S1070_f7fd7f3c, removes purchase_orders_page.py; restarts finance.
set -u
ROOT="${ROOT:-/root}"; FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
b="$ROOT/finance/order_flow.py.bak_S1070_f7fd7f3c"
[ -f "$b" ] && \cp -p "$b" "$ROOT/finance/order_flow.py" && echo "restored finance/order_flow.py (f7fd7f3c)" || echo "!! no backup $b"
rm -f "$ROOT/finance/purchase_orders_page.py" && echo "removed finance/purchase_orders_page.py"
"$SYSTEMCTL" restart "$FSVC" && echo "S1070 UNDONE -- $FSVC restarted"
