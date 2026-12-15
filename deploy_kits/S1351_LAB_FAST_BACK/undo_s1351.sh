#!/bin/bash
# undo_s1351.sh -- puts lab_door.py (4d516bdb, S1350) and lab_alerts.py (4e72e86c, S1348) back from their S1351 backups,
# removes lab_fast.py and its cache folder /root/labdata/cache/bk, restarts finance.
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for f in lab_door.py lab_alerts.py; do
  b=$(ls -t "$FIN"/$f.bak_S1351_* 2>/dev/null | head -1)
  if [ -n "$b" ]; then \cp -p "$b" "$FIN/$f" && echo "$f back to $(md5sum "$FIN/$f" | cut -c1-8)"; else echo "no S1351 backup of $f - left as it is"; fi
done
[ -e "$FIN/lab_fast.py" ] && rm -f "$FIN/lab_fast.py" && echo "lab_fast.py removed"
[ -d "$LAB/cache/bk" ] && rm -rf "$LAB/cache/bk" && echo "the cache folder removed"
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
