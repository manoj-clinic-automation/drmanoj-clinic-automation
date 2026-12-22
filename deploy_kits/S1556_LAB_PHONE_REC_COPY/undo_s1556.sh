#!/bin/bash
# undo_s1556.sh -- finance_app.py, lab_door.py and lab_msg.py back to what S1556 found, lab_phone.py and the crontab line taken away, finance restarted.
# What has come in stays in /root/labdata/phone and lab.db (lab_rec, lab_phone_copy).
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"; CRON="${CRONTAB_CMD:-crontab}"; TAG="# S1556_LAB_PHONE"
if [ "$($CRON -l 2>/dev/null | grep -cF "$TAG")" -gt 0 ]; then T=$(mktemp); $CRON -l | grep -vF "$TAG" > "$T" && [ -s "$T" ] && $CRON "$T" && echo "the crontab line is out"; rm -f "$T"; fi
for pr in "finance_app.py 1cf3bff5" "lab_door.py ad0a8fb3" "lab_msg.py caa5c421"; do set -- $pr; b="$FIN/$1.bak_S1556_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then cat "$b" > "$FIN/$1" && echo "$1 back to $(md5sum "$FIN/$1" | cut -c1-8)"; else echo "no S1556 backup of $1 - left as it is"; fi; done
if grep -q lab_phone "$FIN/lab_door.py"; then echo "lab_door.py still reads lab_phone - the new file left"; else rm -f "$FIN/lab_phone.py"; echo "lab_phone.py taken away"; fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
