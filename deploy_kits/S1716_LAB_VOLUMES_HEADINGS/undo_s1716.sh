#!/bin/bash
# undo_s1716.sh -- S1716_LAB_VOLUMES_HEADINGS taken back: lab_volumes.py back to S1714's 15fe4283, finance restarted, the closed months frozen again
# by that file (the headings counted again, as before).
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; FPY="${FPY:-/usr/bin/python3}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
b="$FIN/lab_volumes.py.bak_S1716_15fe4283"
if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = 15fe4283 ]; then cat "$b" > "$FIN/lab_volumes.py" && echo "lab_volumes.py back to 15fe4283"
else echo "no S1716 backup of lab_volumes.py - left as it is ($(md5sum "$FIN/lab_volumes.py" | cut -c1-8))"; exit 1; fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
(cd /tmp && TZ=Asia/Kolkata "$FPY" -W ignore -B "$FIN/lab_volumes.py" freeze >/dev/null 2>&1)
(cd /tmp && TZ=Asia/Kolkata "$FPY" -W ignore -B -c "
import sys; sys.path.insert(0, sys.argv[1]); import lab_volumes as V
n = [V.freeze(m, 'undo_s1716', 'S1716 taken back') for m in V.months() if V.closed(m)]
print('the closed months frozen again by the S1714 file: %d' % len(n))" "$FIN" 2>&1 | tail -1)
