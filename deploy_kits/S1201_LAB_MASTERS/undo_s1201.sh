#!/bin/bash
# undo_s1201.sh -- puts S1201_LAB_MASTERS back: lab_door.py from its backup (4c0e64e7); lab_masters_page.py, lab_masters.py
# and masters/masters_sources.json removed; the crontab line # S1201_LAB_MASTERS removed; the loader's own tables
# (lm_master, lm_master_meta) dropped from lab.db. The answers saved on the page (lab_answer rows m_*) are KEPT -- they
# are his. The setting lab.masters.logins is kept (harmless without the page). Restarts clinic-finance.
set -u
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
CRONTAB="${CRONTAB:-crontab}"; FPY="${FPY:-/usr/bin/python3}"
BAK="$FIN/lab_door.py.bak_S1201_4c0e64e7"
if [ -f "$BAK" ]; then cp -p "$BAK" "$FIN/lab_door.py" && echo "lab_door.py put back ($(md5sum "$FIN/lab_door.py" | cut -c1-8))"
else echo "!! no backup $BAK -- lab_door.py left as it is"; fi
rm -f "$FIN/lab_masters_page.py" "$LAB/lab_masters.py" "$LAB/masters/masters_sources.json" && echo "the page, the loader and the sources removed"
CT=$("$CRONTAB" -l 2>/dev/null)
if echo "$CT" | grep -q '# S1201_LAB_MASTERS'; then echo "$CT" | grep -v '# S1201_LAB_MASTERS' | "$CRONTAB" - && echo "crontab line removed ($(echo "$CT" | grep -vc '# S1201_LAB_MASTERS') other lines kept)"; else echo "no crontab line to remove"; fi
"$FPY" - "$LAB/lab.db" <<'PY'
import sqlite3, sys
c = sqlite3.connect(sys.argv[1], timeout=30)
c.execute("PRAGMA busy_timeout=30000")
c.execute("DROP TABLE IF EXISTS lm_master")
c.execute("DROP TABLE IF EXISTS lm_master_meta")
c.commit()
print("lab.db: lm_master, lm_master_meta dropped")
PY
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
