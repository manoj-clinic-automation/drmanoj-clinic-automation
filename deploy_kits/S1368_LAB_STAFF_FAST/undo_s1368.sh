#!/bin/bash
# undo_s1368.sh -- puts lab_door.py (630c0e37, S1363) back from its S1368 backup, removes lab_staff_fast.py, its kept copy
# (/root/labdata/cache/staff) and the crontab's # S1368_LAB_STAFF_FAST line, puts lab.staff.logins and lab.offtime.logins
# back to the values kept in /root/deploy/S1368_settings_before.json, restarts finance.
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
CRON="${CRONTAB_CMD:-crontab}"; DEPLOY="${DEPLOY:-/root/deploy}"; FPY="${FPY:-/usr/bin/python3}"
TAG="# S1368_LAB_STAFF_FAST"
b=$(ls -t "$FIN"/lab_door.py.bak_S1368_* 2>/dev/null | head -1)
if [ -n "$b" ]; then \cp -p "$b" "$FIN/lab_door.py" && echo "lab_door.py back to $(md5sum "$FIN/lab_door.py" | cut -c1-8)"; else echo "no S1368 backup of lab_door.py - left as it is"; fi
[ -e "$FIN/lab_staff_fast.py" ] && rm -f "$FIN/lab_staff_fast.py" && echo "lab_staff_fast.py removed"
[ -d "$LAB/cache/staff" ] && rm -rf "$LAB/cache/staff" && echo "the kept copy removed"
if $CRON -l 2>/dev/null | grep -qF "$TAG"; then $CRON -l 2>/dev/null | grep -vF "$TAG" > /tmp/s1368_cron_undo.txt && $CRON /tmp/s1368_cron_undo.txt && echo "cron line removed"; rm -f /tmp/s1368_cron_undo.txt; fi
if [ -f "$DEPLOY/S1368_settings_before.json" ]; then
  "$FPY" - "$FIN/finance.db" "$DEPLOY/S1368_settings_before.json" <<'PYEOF'
import json, sqlite3, sys
c = sqlite3.connect(sys.argv[1], timeout=30)
for k, v in json.load(open(sys.argv[2])).items():
    if v is None:
        c.execute("DELETE FROM setting WHERE key=?", (k,))
    else:
        c.execute("UPDATE setting SET value=? WHERE key=?", (v, k))
    print("%s back to %s" % (k, v))
c.commit()
PYEOF
  mv -f "$DEPLOY/S1368_settings_before.json" "$DEPLOY/S1368_settings_before.json.used_$(date +%Y%m%d_%H%M%S)"
fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
