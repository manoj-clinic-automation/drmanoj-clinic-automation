#!/bin/bash
# undo_s1432.sh -- puts lab_door.py back from its S1432 backup, takes the two new files out, sets aside the MRPs the installer wrote, restarts.
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; FPY="${FPY:-/usr/bin/python3}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
p="$FIN/lab_door.py"; b="$p.bak_S1432_e5ca54c6"
if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = e5ca54c6 ]; then cat "$b" > "$p" && echo "lab_door.py back to $(md5sum "$p" | cut -c1-8)"; else echo "no S1432 backup - left as it is ($(md5sum "$p" | cut -c1-8))"; fi
for f in lab_master.py lab_test_list.py; do [ -f "$FIN/$f" ] && mv -f "$FIN/$f" "$FIN/$f.out_S1432" && echo "$f taken out"; done
"$FPY" - "$LAB/lab.db" <<'PY'
import sqlite3, sys
c = sqlite3.connect(sys.argv[1], timeout=30)
if c.execute("SELECT 1 FROM sqlite_master WHERE name='lab_answer'").fetchone():
    print("MRPs set aside:", c.execute("UPDATE lab_answer SET status='undone' WHERE status IS NULL AND note LIKE 'S1432_LAB_TEST_MASTER:%'").rowcount)
    c.commit()
PY
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
