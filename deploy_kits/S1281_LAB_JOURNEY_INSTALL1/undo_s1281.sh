#!/bin/bash
# undo_s1281.sh -- puts install 1 of the NK lab journey (S1281-S1284) back: lab_door.py (95fb7a8b) from its backup;
# lab_journey.py and lab_journey_web.py moved aside (.undone_S1281); the crontab line # S1281_LAB_JOURNEY taken out;
# clinic-finance restarted. The journey's tables in lab.db are KEPT (harmless without the pages; the entries stay as
# a record). The switch lab.journey.on is set to 0 if it is there.
set -u
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"; CRONTAB="${CRONTAB:-crontab}"
TAG="# S1281_LAB_JOURNEY"; FDB="${FDB:-$FIN/finance.db}"
B="$FIN/lab_door.py.bak_S1281_95fb7a8b"
if [ -f "$B" ]; then cp -p "$B" "$FIN/lab_door.py" && echo "lab_door.py put back ($(md5sum "$FIN/lab_door.py" | cut -c1-8))"
else echo "!! no backup $B -- lab_door.py left as it is"; fi
for x in lab_journey.py lab_journey_web.py; do [ -f "$FIN/$x" ] && mv -f "$FIN/$x" "$FIN/$x.undone_S1281" && echo "$x moved aside"; done
CT="$(mktemp)"
if "$CRONTAB" -l > "$CT" 2>/dev/null && grep -q -F -- "$TAG" "$CT"; then
  grep -v -F -- "$TAG" "$CT" > "$CT.new"; "$CRONTAB" - < "$CT.new" && echo "crontab line $TAG taken out"; fi
rm -f "$CT" "$CT.new"
[ -s "$FDB" ] && python3 - "$FDB" <<'PY' 2>/dev/null
import sqlite3, sys
f = sqlite3.connect(sys.argv[1], timeout=30)
n = f.execute("UPDATE setting SET value='0' WHERE key='lab.journey.on'").rowcount
f.commit()
print("lab.journey.on set to 0" if n else "lab.journey.on was not set")
PY
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
