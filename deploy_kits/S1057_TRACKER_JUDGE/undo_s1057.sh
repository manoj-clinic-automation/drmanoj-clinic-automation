#!/bin/bash
# undo_s1057.sh -- puts order_flow.py and order_sheet.py back from their .bak_S1057_* and removes order_judge.py; restarts finance.
set -u
ROOT="${ROOT:-/root}"; FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
for p in "finance/order_flow.py 2fa61006" "finance/order_sheet.py 5f1dfdab"; do n="${p%% *}"; fr="${p#* }"; b="$ROOT/$n.bak_S1057_$fr"
  [ -f "$b" ] && \cp -p "$b" "$ROOT/$n" && echo "restored $n ($fr)" || echo "!! no backup $b"; done
rm -f "$ROOT/finance/order_judge.py" && echo "removed finance/order_judge.py"
"$SYSTEMCTL" restart "$FSVC" && echo "S1057 UNDONE -- $FSVC restarted"
