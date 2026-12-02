#!/bin/bash
# undo_s1073.sh -- puts order_flow.py back from its .bak_S1073_f6de053c, removes stock_list_page.py; restarts finance.
set -u
ROOT="${ROOT:-/root}"; FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
b="$ROOT/finance/order_flow.py.bak_S1073_f6de053c"
[ -f "$b" ] && \cp -p "$b" "$ROOT/finance/order_flow.py" && echo "restored finance/order_flow.py (f6de053c)" || echo "!! no backup $b"
rm -f "$ROOT/finance/stock_list_page.py" && echo "removed finance/stock_list_page.py"
"$SYSTEMCTL" restart "$FSVC" && echo "S1073 UNDONE -- $FSVC restarted"
