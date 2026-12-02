#!/bin/bash
# undo_s1060.sh -- puts order_flow.py back from its .bak_S1060_6549936c (S1058's TO); restarts finance.
set -u
ROOT="${ROOT:-/root}"; FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
b="$ROOT/finance/order_flow.py.bak_S1060_6549936c"
[ -f "$b" ] && \cp -p "$b" "$ROOT/finance/order_flow.py" && echo "restored finance/order_flow.py (6549936c)" || echo "!! no backup $b"
"$SYSTEMCTL" restart "$FSVC" && echo "S1060 UNDONE -- $FSVC restarted"
