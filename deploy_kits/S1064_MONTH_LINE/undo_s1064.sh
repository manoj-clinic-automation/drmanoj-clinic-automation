#!/bin/bash
# undo_s1064.sh -- puts order_flow.py and order_d1053_msg.py back from their .bak_S1064_*, removes purchase_month_line.py; restarts finance.
set -u
ROOT="${ROOT:-/root}"; FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
for p in "finance/order_flow.py 66eb1fcb" "finance/order_d1053_msg.py d06f8bc4"; do n="${p%% *}"; fr="${p#* }"; b="$ROOT/$n.bak_S1064_$fr"
  [ -f "$b" ] && \cp -p "$b" "$ROOT/$n" && echo "restored $n ($fr)" || echo "!! no backup $b"; done
rm -f "$ROOT/finance/purchase_month_line.py" && echo "removed finance/purchase_month_line.py"
"$SYSTEMCTL" restart "$FSVC" && echo "S1064 UNDONE -- $FSVC restarted"
