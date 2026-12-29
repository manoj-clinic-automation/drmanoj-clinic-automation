#!/bin/bash
# undo_s1711.sh -- S1711_LAB_IPD_SERIES_JUMP taken back: lab_ipdseq.py back to S1710's c7601964, finance restarted.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"; b="$FIN/lab_ipdseq.py.bak_S1711_c7601964"
if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = c7601964 ]; then cat "$b" > "$FIN/lab_ipdseq.py" && echo "lab_ipdseq.py back to c7601964"
else echo "no S1711 backup - left as it is ($(md5sum "$FIN/lab_ipdseq.py" | cut -c1-8))"; fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
