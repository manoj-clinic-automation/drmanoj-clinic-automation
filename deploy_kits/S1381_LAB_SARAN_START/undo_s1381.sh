#!/bin/bash
# undo_s1381.sh -- puts lab_centre.py (6d9706e2, S1350) back from its S1381 backup (START 2026-01 again), removes the
# setting lab.saran.start, restarts finance.
FIN="${FIN:-/root/finance}"; FPY="${FPY:-/usr/bin/python3}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
b=$(ls -t "$FIN"/lab_centre.py.bak_S1381_* 2>/dev/null | head -1)
if [ -n "$b" ]; then \cp -p "$b" "$FIN/lab_centre.py" && echo "lab_centre.py back to $(md5sum "$FIN/lab_centre.py" | cut -c1-8)"; else echo "no S1381 backup of lab_centre.py - left as it is"; fi
"$FPY" -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1], timeout=60); c.execute(\"DELETE FROM setting WHERE key='lab.saran.start'\"); c.commit(); print('setting lab.saran.start removed')" "$FIN/finance.db"
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
