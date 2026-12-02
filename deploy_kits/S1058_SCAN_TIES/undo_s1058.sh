#!/bin/bash
# undo_s1058.sh -- puts order_judge.py, order_flow.py and purchase_app.py back from their .bak_S1058_*; restarts finance.
set -u
ROOT="${ROOT:-/root}"; FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
for p in "finance/order_judge.py f0cd16c8" "finance/order_flow.py 8cfe1e45" "finance/purchase_app.py 93d87921"; do n="${p%% *}"; fr="${p#* }"; b="$ROOT/$n.bak_S1058_$fr"
  [ -f "$b" ] && \cp -p "$b" "$ROOT/$n" && echo "restored $n ($fr)" || echo "!! no backup $b"; done
"$SYSTEMCTL" restart "$FSVC" && echo "S1058 UNDONE -- $FSVC restarted (the scan states the pass wrote are rewritten by its next run)"
