#!/bin/bash
# undo_s1567.sh -- S1567_SLIP_PHOTO_COLLECT: lab_slip.py back from its backup, finance restarted. The photos the collectors took stay until their day and are then deleted
# as every slip; the column collect_id stays (the old file does not read it). Nothing else was changed by the kit.
set -u
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
B="$FIN/lab_slip.py.bak_S1567_c6140e96"
if [ -f "$B" ]; then cp -p "$B" "$FIN/lab_slip.py" && echo "lab_slip.py back to $(md5sum "$FIN/lab_slip.py" | cut -c1-8)"; else echo "no backup of lab_slip.py: left as it is"; fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
