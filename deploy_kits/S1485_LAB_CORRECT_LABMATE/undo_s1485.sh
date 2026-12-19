#!/bin/bash
# undo_s1485.sh -- the eight files back, the new one away, finance restarted. The small table lab_fix stays (nothing else reads it); entries reception corrected meanwhile stay corrected.
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for x in "lab_door.py bd23cc3c" "lab_journey.py 1119ab83" "lab_journey_web.py bf9811a4" "lab_bhawna_pages.py 7c3d590f" "lab_bhawna_more.py 7ec71fc5" "lab_owner.py 80f9a8b3" "lab_activity.py 52573a40" "lab_staff_push.py 4747f00a"; do set -- $x
  b="$FIN/$1.bak_S1485_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then cat "$b" > "$FIN/$1" && echo "$1 back to $(md5sum "$FIN/$1" | cut -c1-8)"; else echo "no S1485 backup of $1 - left as it is"; fi; done
grep -q '"lab_correct"' "$FIN/lab_door.py" || rm -f "$FIN/lab_correct.py"
rm -f "$LAB"/cache/bk/*.pkl
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
