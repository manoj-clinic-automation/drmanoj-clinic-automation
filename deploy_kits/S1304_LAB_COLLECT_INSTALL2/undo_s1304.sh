#!/bin/bash
# undo_s1304.sh -- puts install 2 (S1304 . S1305 . S1306) back: lab_door.py (e4bd4209) from its backup; lab_collect.py
# moved aside (.off_S1304); clinic-finance restarted. lab.db's lab_collect table (if any rows) is kept, unused.
set -u
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
B="$FIN/lab_door.py.bak_S1304_e4bd4209"
if [ -f "$B" ]; then cp -p "$B" "$FIN/lab_door.py" && echo "lab_door.py put back ($(md5sum "$FIN/lab_door.py" | cut -c1-8))"
else echo "!! no backup $B -- lab_door.py left as it is"; fi
[ -f "$FIN/lab_collect.py" ] && mv -f "$FIN/lab_collect.py" "$FIN/lab_collect.py.off_S1304" && echo "lab_collect.py moved aside"
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
