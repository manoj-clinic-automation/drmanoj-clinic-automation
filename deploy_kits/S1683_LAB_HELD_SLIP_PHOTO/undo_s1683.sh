#!/bin/bash
# undo_s1683.sh -- S1683_LAB_HELD_SLIP_PHOTO taken back: lab_slip.py back to a42b4ec1, finance restarted. Photos already sent to an on-its-way entry stay
# (lab_slip.collect_id rows; the old file shows them on the card the same way once the sample comes).
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
b="$FIN/lab_slip.py.bak_S1683_a42b4ec1"
if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = a42b4ec1 ]; then cat "$b" > "$FIN/lab_slip.py" && echo "lab_slip.py back to a42b4ec1"
else echo "no S1683 backup of lab_slip.py - left as it is ($(md5sum "$FIN/lab_slip.py" | cut -c1-8))"; fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
