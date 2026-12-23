#!/bin/bash
# undo_s1558.sh -- S1558_LAB_REPEAT_LIST: lab_door.py back from its backup, lab_repeat.py taken out (kept beside as .removed_S1558), finance restarted. Nothing else was changed by the kit.
set -u
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
B="$FIN/lab_door.py.bak_S1558_907a05e6"
if [ -f "$B" ]; then cp -p "$B" "$FIN/lab_door.py" && echo "lab_door.py back to $(md5sum "$FIN/lab_door.py" | cut -c1-8)"; else echo "no backup of lab_door.py: left as it is"; fi
[ -f "$FIN/lab_repeat.py" ] && mv -f "$FIN/lab_repeat.py" "$FIN/lab_repeat.py.removed_S1558" && echo "lab_repeat.py set aside"
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
