#!/bin/bash
# undo_s1416.sh -- puts lab_critical.py, lab_bhawna.py and lab_reader.py back from their S1416 backups and restarts finance.
# The table lm_units and the units put back stay (they are right); lm_results is rewritten by every copy from the lab.
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for p in "$FIN/lab_critical.py 821450ca" "$FIN/lab_bhawna.py 0a911df4" "$LAB/lab_reader.py f62a924a"; do set -- $p
  b="$1.bak_S1416_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then \cp -p "$b" "$1" && echo "$(basename $1) back to $(md5sum "$1" | cut -c1-8)"; else echo "no S1416 backup of $(basename $1) - left as it is ($(md5sum "$1" | cut -c1-8))"; fi
done
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
