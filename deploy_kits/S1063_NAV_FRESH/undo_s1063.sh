#!/bin/bash
# undo_s1063.sh -- puts order_flow.py back from its .bak_S1063_d4ccbc30 (S1061's TO); restarts finance.
set -u
ROOT="${ROOT:-/root}"; FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
b="$ROOT/finance/order_flow.py.bak_S1063_d4ccbc30"
[ -f "$b" ] && \cp -p "$b" "$ROOT/finance/order_flow.py" && echo "restored finance/order_flow.py (d4ccbc30)" || echo "!! no backup $b"
"$SYSTEMCTL" restart "$FSVC" && echo "S1063 UNDONE -- $FSVC restarted"
