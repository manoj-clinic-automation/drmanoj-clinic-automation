#!/bin/bash
# undo_s1297.sh -- puts S1297_LAB_ESTIMATE back: lab_journey_web.py (39f83a89) and lab_masters_page.py (21c52f6a) from
# their backups; the MKA sets it wrote (lab_answer via 'S1297', still standing) marked undone; clinic-finance restarted.
set -u
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; FPY="${FPY:-/usr/bin/python3}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for p in "lab_journey_web.py 39f83a89" "lab_masters_page.py 21c52f6a"; do set -- $p
  B="$FIN/$1.bak_S1297_$2"; if [ -f "$B" ]; then cp -p "$B" "$FIN/$1" && echo "$1 put back ($(md5sum "$FIN/$1" | cut -c1-8))"
  else echo "!! no backup $B -- $1 left as it is"; fi; done
"$FPY" -c "import sqlite3,sys;c=sqlite3.connect(sys.argv[1]);n=c.execute(\"UPDATE lab_answer SET status='undone' WHERE via='S1297' AND status IS NULL\").rowcount;c.commit();print('the MKA sets: %d rows marked undone'%n)" "$LAB/lab.db"
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
