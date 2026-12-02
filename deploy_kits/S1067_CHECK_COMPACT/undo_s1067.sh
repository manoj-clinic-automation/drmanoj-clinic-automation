#!/bin/bash
# undo_s1067.sh -- puts order_flow.py back from its .bak_S1067_43176007, removes purchase_check_page.py; restarts finance.
set -u
ROOT="${ROOT:-/root}"; FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
b="$ROOT/finance/order_flow.py.bak_S1067_43176007"
[ -f "$b" ] && \cp -p "$b" "$ROOT/finance/order_flow.py" && echo "restored finance/order_flow.py (43176007)" || echo "!! no backup $b"
rm -f "$ROOT/finance/purchase_check_page.py" && echo "removed finance/purchase_check_page.py"
"$SYSTEMCTL" restart "$FSVC" && echo "S1067 UNDONE -- $FSVC restarted"
