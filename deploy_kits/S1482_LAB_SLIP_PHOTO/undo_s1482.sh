#!/bin/bash
# undo_s1482.sh -- lab_door.py back (163a5ad0), lab_slip.py and its crontab line away, the photos deleted, finance restarted. The table lab_slip stays (who and when only).
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"; CRON="${CRONTAB_CMD:-crontab}"; TAG="# S1482_LAB_SLIP_PURGE"
b="$FIN/lab_door.py.bak_S1482_163a5ad0"
if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = 163a5ad0 ]; then cat "$b" > "$FIN/lab_door.py" && echo "lab_door.py back to $(md5sum "$FIN/lab_door.py" | cut -c1-8)"; else echo "no S1482 backup of lab_door.py - left as it is"; fi
if ! grep -q '"lab_slip"' "$FIN/lab_door.py"; then rm -f "$FIN/lab_slip.py" && echo "lab_slip.py removed"; fi
if [ -d "$LAB/slips" ]; then n=$(find "$LAB/slips" -maxdepth 1 -type f -name '*.jpg' | wc -l); find "$LAB/slips" -maxdepth 1 -type f -name '*.jpg' -delete; rmdir "$LAB/slips" 2>/dev/null; echo "$n slip photos deleted"; fi
"${FPY:-/usr/bin/python3}" - "$LAB/lab.db" <<'PY'
import datetime, sqlite3, sys
c = sqlite3.connect(sys.argv[1], timeout=30)
if c.execute("SELECT 1 FROM sqlite_master WHERE name='lab_slip'").fetchone():
    c.execute("UPDATE lab_slip SET gone_at=?, gone_why='undo' WHERE gone_at IS NULL", (datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),))
    c.commit()
PY
t=$(mktemp /tmp/s1482_cron.XXXXXX)
if $CRON -l 2>/dev/null | grep -qF "$TAG"; then $CRON -l 2>/dev/null | grep -vF "$TAG" > "$t"; [ -s "$t" ] && $CRON "$t" && echo "the crontab line removed"; fi
rm -f "$t" "$LAB"/cache/bk/*.pkl
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
