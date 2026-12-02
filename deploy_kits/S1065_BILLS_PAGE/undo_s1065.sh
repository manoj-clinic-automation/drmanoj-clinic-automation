#!/bin/bash
# undo_s1065.sh -- puts order_flow.py back from its .bak_S1065_e25a9c66, removes purchase_bills_page.py; restarts finance.
set -u
ROOT="${ROOT:-/root}"; FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
b="$ROOT/finance/order_flow.py.bak_S1065_e25a9c66"
[ -f "$b" ] && \cp -p "$b" "$ROOT/finance/order_flow.py" && echo "restored finance/order_flow.py (e25a9c66)" || echo "!! no backup $b"
rm -f "$ROOT/finance/purchase_bills_page.py" && echo "removed finance/purchase_bills_page.py"
"$SYSTEMCTL" restart "$FSVC" && echo "S1065 UNDONE -- $FSVC restarted"
