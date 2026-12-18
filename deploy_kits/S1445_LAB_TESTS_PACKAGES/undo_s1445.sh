#!/bin/bash
# undo_s1445.sh -- marks the rows S1445's data step added as undone (the rates and packages read as before), puts lab_door.py back, takes the three new files away,
# restarts the service. What was saved on the new page afterwards stays in the record.
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; FPY="${FPY:-/usr/bin/python3}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
[ -f "$FIN/lab_master.py" ] && [ -f "$FIN/lab_test_list.py" ] && (cd /tmp && PYTHONDONTWRITEBYTECODE=1 LAB_DB="$LAB/lab.db" LAB_HOME="$LAB" LAB_MASTERS_SRC="${LAB_MASTERS_SRC:-$LAB/masters/masters_sources.json}" "$FPY" -W ignore -B "$FIN/lab_master.py" unseed 2>&1 | tail -1)
p="$FIN/lab_door.py"; b="$p.bak_S1445_750c6259"
if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = 750c6259 ]; then cat "$b" > "$p" && echo "lab_door.py back to $(md5sum "$p" | cut -c1-8)"; else echo "no S1445 backup of lab_door.py - left as it is ($(md5sum "$p" | cut -c1-8))"; fi
[ "$(md5sum "$p" | cut -c1-8)" = 750c6259 ] && rm -f "$FIN/lab_master.py" "$FIN/lab_costs.py" "$FIN/lab_test_list.py" && echo "the three new files taken away"
rm -f "$LAB"/cache/bk/*.pkl
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
