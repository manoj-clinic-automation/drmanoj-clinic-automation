#!/bin/bash
# undo_s1452.sh -- puts the eight changed files back as they were, takes lab_tools.py and lab_home_rule.py away, restarts the two services. What was booked stays in the record;
# a home collection that still waits for a yes is put back as an open booking, so nobody is lost.
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; PD="${PD:-/root/portal}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"; PSVC="${PSVC:-clinic-portal}"; FPY="${FPY:-/usr/bin/python3}"
for x in "$FIN/lab_door.py d9f6fc78" "$FIN/lab_bhawna_pages.py 5832a51e" "$FIN/lab_bhawna_more.py 96161558" "$FIN/lab_master.py e9c1d6e4" "$FIN/lab_alerts.py 5eaef7a4" "$FIN/lab_due.py 0cf3e0fb" "$FIN/home_foot.py 855b6728" "$PD/portal.py c5ba9e2a"; do set -- $x
  b="$1.bak_S1452_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then cat "$b" > "$1" && echo "$(basename "$1") back to $(md5sum "$1" | cut -c1-8)"; else echo "no S1452 backup of $(basename "$1") - left as it is ($(md5sum "$1" | cut -c1-8))"; fi; done
[ "$(md5sum "$FIN/lab_door.py" | cut -c1-8)" = d9f6fc78 ] && rm -f "$FIN/lab_tools.py" "$FIN/lab_home_rule.py" && echo "lab_tools.py and lab_home_rule.py taken away"
"$FPY" -c "
import sqlite3, sys
c = sqlite3.connect(sys.argv[1], timeout=30)
n = c.execute(\"UPDATE lab_booking SET state='open' WHERE state='ask'\").rowcount if c.execute(\"SELECT 1 FROM sqlite_master WHERE name='lab_booking'\").fetchone() else 0
c.commit()
print('bookings waiting for a yes, now open: %d' % n)" "$LAB/lab.db"
"$SYSTEMCTL" restart "$SVC" && "$SYSTEMCTL" restart "$PSVC" && echo "$SVC and $PSVC restarted"
