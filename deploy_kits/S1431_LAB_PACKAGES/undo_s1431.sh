#!/bin/bash
# undo_s1431.sh -- puts lab_masters_page.py back from its S1431 backup and restarts the service.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
p="$FIN/lab_masters_page.py"; b="$p.bak_S1431_c2df4c56"
if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = c2df4c56 ]; then cat "$b" > "$p" && echo "lab_masters_page.py back to $(md5sum "$p" | cut -c1-8)"; else echo "no S1431 backup - left as it is ($(md5sum "$p" | cut -c1-8))"; fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
