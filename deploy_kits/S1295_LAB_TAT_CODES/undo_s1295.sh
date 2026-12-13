#!/bin/bash
# undo_s1295.sh -- puts S1295_LAB_TAT_CODES back: lab_journey.py (03738b34) and lab_masters_page.py (df5d370c) from their
# backups; the first map's rows (lab_answer via 'S1295', still standing) marked undone; clinic-finance restarted.
set -u
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; FPY="${FPY:-/usr/bin/python3}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for p in "lab_journey.py 03738b34" "lab_masters_page.py df5d370c"; do set -- $p
  B="$FIN/$1.bak_S1295_$2"; if [ -f "$B" ]; then cp -p "$B" "$FIN/$1" && echo "$1 put back ($(md5sum "$FIN/$1" | cut -c1-8))"
  else echo "!! no backup $B -- $1 left as it is"; fi; done
"$FPY" -c "import sqlite3,sys;c=sqlite3.connect(sys.argv[1]);n=c.execute(\"UPDATE lab_answer SET status='undone' WHERE via='S1295' AND status IS NULL\").rowcount;c.commit();print('the first map: %d rows marked undone'%n)" "$LAB/lab.db"
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
