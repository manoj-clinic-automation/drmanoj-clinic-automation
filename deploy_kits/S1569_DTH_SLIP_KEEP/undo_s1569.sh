#!/bin/bash
# undo_s1569.sh -- S1569_DTH_SLIP_KEEP: lab_slip.py back from its backup (S1567's), finance restarted. DTH photos then go by the days, as every slip, at the next
# purge. Nothing else was changed by the kit.
set -u
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
B="$FIN/lab_slip.py.bak_S1569_ca3d72d4"
if [ -f "$B" ]; then cp -p "$B" "$FIN/lab_slip.py" && echo "lab_slip.py back to $(md5sum "$FIN/lab_slip.py" | cut -c1-8)"; else echo "no backup of lab_slip.py: left as it is"; fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
