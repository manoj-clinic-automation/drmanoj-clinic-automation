#!/bin/bash
# undo_s1444.sh -- puts lab_bhawna_pages.py back from its S1444 backup and restarts the service.
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
p="$FIN/lab_bhawna_pages.py"; b="$p.bak_S1444_5502b281"
if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = 5502b281 ]; then cat "$b" > "$p" && echo "lab_bhawna_pages.py back to $(md5sum "$p" | cut -c1-8)"; else echo "no S1444 backup - left as it is ($(md5sum "$p" | cut -c1-8))"; fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
