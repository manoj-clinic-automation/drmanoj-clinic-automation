#!/bin/bash
# undo_s1718.sh -- S1718_SHAVEZ_DTHPAY_LINK taken back: shavez_home.py back to b6a41bad, finance restarted.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
b="$FIN/shavez_home.py.bak_S1718_b6a41bad"
if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = b6a41bad ]; then cat "$b" > "$FIN/shavez_home.py" && echo "shavez_home.py back to b6a41bad"
else echo "no S1718 backup of shavez_home.py - left as it is ($(md5sum "$FIN/shavez_home.py" | cut -c1-8))"; fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
