#!/bin/bash
# undo_s1061.sh -- puts order_flow.py back from its .bak_S1061_a4c13324 (S1060's TO); restarts finance.
set -u
ROOT="${ROOT:-/root}"; FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
b="$ROOT/finance/order_flow.py.bak_S1061_a4c13324"
[ -f "$b" ] && \cp -p "$b" "$ROOT/finance/order_flow.py" && echo "restored finance/order_flow.py (a4c13324)" || echo "!! no backup $b"
"$SYSTEMCTL" restart "$FSVC" && echo "S1061 UNDONE -- $FSVC restarted"
