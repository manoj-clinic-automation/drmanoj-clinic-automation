#!/bin/bash
# undo_s1531.sh -- S1531_LAB_REGISTER_SHEET back out: lab_door.py back to bf72352b, lab_register.py set aside, lab.staff.register_per_day as it was,
# finance restarted. The answers given on the sheet stay in lab_answer (the morning list reads them as its own).
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"; FPY="${FPY:-/usr/bin/python3}"; LIVE_DB="${LIVE_DB:-$FIN/finance.db}"
b="$FIN/lab_door.py.bak_S1531_bf72352b"
if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = bf72352b ]; then cat "$b" > "$FIN/lab_door.py" && echo "lab_door.py back to $(md5sum "$FIN/lab_door.py" | cut -c1-8)"; else echo "no S1531 backup of lab_door.py - left as it is"; fi
[ -f "$FIN/lab_register.py" ] && mv -f "$FIN/lab_register.py" "$FIN/lab_register.py.off_S1531_$(date +%Y%m%d_%H%M%S)" && echo "lab_register.py set aside"
"$FPY" -B - "$LIVE_DB" <<'PY'
import sqlite3, sys
c = sqlite3.connect(sys.argv[1], timeout=60)
r = c.execute("SELECT value FROM setting WHERE key='s1531.was'").fetchone()
if r:
    if r[0]:
        c.execute("UPDATE setting SET value=? WHERE key='lab.staff.register_per_day'", (r[0],))
    else:
        c.execute("DELETE FROM setting WHERE key='lab.staff.register_per_day'")
    c.execute("DELETE FROM setting WHERE key='s1531.was'")
    c.commit()
    print("lab.staff.register_per_day back to %s" % (r[0] or "(none)"))
PY
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
