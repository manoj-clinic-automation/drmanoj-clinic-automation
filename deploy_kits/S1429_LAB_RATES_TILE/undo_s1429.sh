#!/bin/bash
# undo_s1429.sh -- puts portal.py and lab_masters_page.py back from their S1429 backups and restarts the two services.
FIN="${FIN:-/root/finance}"; PD="${PD:-/root/portal}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"; PSVC="${PSVC:-clinic-portal}"
for p in "$FIN/lab_masters_page.py b8d30b5e" "$PD/portal.py 3c08a9a3"; do set -- $p
  b="$1.bak_S1429_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then cat "$b" > "$1" && echo "$(basename "$1") back to $(md5sum "$1" | cut -c1-8)"; else echo "no S1429 backup of $(basename "$1") - left as it is ($(md5sum "$1" | cut -c1-8))"; fi
done
"$SYSTEMCTL" restart "$SVC" && "$SYSTEMCTL" restart "$PSVC" && echo "$SVC and $PSVC restarted"
