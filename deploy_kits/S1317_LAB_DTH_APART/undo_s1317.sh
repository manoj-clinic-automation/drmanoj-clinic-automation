#!/bin/bash
# undo_s1317.sh -- puts S1317_LAB_DTH_APART back: lab_door.py (3ea3b99c), lab_reader.py (2a280baf) and lab_keys.txt
# (without the DTH laptop's key) from their backups; clinic-finance restarted. /root/labdata/dth/ is left as it is.
set -u
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for p in "$FIN/lab_door.py.bak_S1317_3ea3b99c $FIN/lab_door.py" "$LAB/lab_reader.py.bak_S1317_2a280baf $LAB/lab_reader.py" \
         "$LAB/lab_keys.txt.bak_S1317 $LAB/lab_keys.txt"; do set -- $p
  if [ -f "$1" ]; then cp -p "$1" "$2" && echo "$(basename "$2") put back ($(md5sum "$2" | cut -c1-8))"
  else echo "!! no backup $1 -- $(basename "$2") left as it is"; fi; done
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
