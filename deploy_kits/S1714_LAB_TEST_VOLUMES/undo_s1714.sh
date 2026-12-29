#!/bin/bash
# undo_s1714.sh -- S1714_LAB_TEST_VOLUMES taken back: lab_door.py back to 178b28ea, lab_volumes.py taken off, its crontab line out, its two tables
# (lab_vol_month, lab_vol_note -- counts only, made by this kit) dropped from lab.db, finance restarted.
# Quicker without a restart: touch /root/labdata/_off/VOLUMES_OFF (the nightly and the two links stop; the page stays, read-only).
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; FPY="${FPY:-/usr/bin/python3}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
MARK="# S1714_LAB_TEST_VOLUMES"
cr_read() { if [ -n "${CRONTAB_FILE:-}" ]; then cat "$CRONTAB_FILE" 2>/dev/null; else crontab -l 2>/dev/null; fi; }
cr_write() { if [ -n "${CRONTAB_FILE:-}" ]; then cat > "$CRONTAB_FILE"; else crontab -; fi; }
b="$FIN/lab_door.py.bak_S1714_178b28ea"
if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = 178b28ea ]; then cat "$b" > "$FIN/lab_door.py" && echo "lab_door.py back to 178b28ea"
else echo "no S1714 backup of lab_door.py - left as it is ($(md5sum "$FIN/lab_door.py" | cut -c1-8))"; fi
if [ -f "$FIN/lab_volumes.py" ]; then mv -f "$FIN/lab_volumes.py" "$FIN/lab_volumes.py.off_S1714" && chmod 600 "$FIN/lab_volumes.py.off_S1714" \
  && echo "lab_volumes.py taken off (kept as lab_volumes.py.off_S1714)"; fi
CUR="$(cr_read)"
if echo "$CUR" | grep -qF "$MARK"; then echo "$CUR" | grep -vF "$MARK" | cr_write && echo "the crontab line $MARK removed"; else echo "no crontab line $MARK"; fi
DB="${LAB_DB:-$LAB/lab.db}"
if [ -f "$DB" ]; then (cd /tmp && "$FPY" -B -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1], timeout=30); c.execute('DROP TABLE IF EXISTS lab_vol_month'); c.execute('DROP TABLE IF EXISTS lab_vol_note'); c.commit(); print('lab_vol_month and lab_vol_note dropped from', sys.argv[1])" "$DB"); fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
