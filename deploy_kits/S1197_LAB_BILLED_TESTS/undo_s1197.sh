#!/bin/bash
# undo_s1197.sh -- lab_discharge.py back from its S1197 backup (S1196's 70715951); lab_reader.py back from its S1197
# backup (f9a8af93) AND lab.db's bill_tests back to five columns with booked_rule removed, both under the reader's
# own lock (the S1193 reader cannot insert into six columns); clinic-finance restarted (NORESTART=1 skips it).
KDIR="$(cd "$(dirname "$0")" && pwd)"
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; RPY="${RPY:-$LAB/rvenv/bin/python3}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
B="$FIN/lab_discharge.py.bak_S1197_70715951"; [ -s "$B" ] && cp -p "$B" "$FIN/lab_discharge.py" && echo "lab_discharge.py put back (S1196)"
B="$LAB/lab_reader.py.bak_S1197_f9a8af93"
if [ -s "$B" ]; then "$RPY" -B "$KDIR/undo_db_s1197.py" "$LAB/lab.db" "$LAB/.reader.lock" "$B" "$LAB/lab_reader.py"
else "$RPY" -B "$KDIR/undo_db_s1197.py" "$LAB/lab.db" "$LAB/.reader.lock"; fi
if [ "${NORESTART:-0}" != 1 ]; then "$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"; fi
echo "undo done"
