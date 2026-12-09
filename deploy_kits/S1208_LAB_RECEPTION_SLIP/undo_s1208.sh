#!/bin/bash
# undo_s1208.sh -- puts S1208_LAB_RECEPTION_SLIP back: lab_door.py (2d63e1ec) and lab_staff.py (3bc49ce0) from their
# backups; lab_reception.py removed; clinic-finance restarted. The table lab_reception (the staff's entries) and the
# setting lab.reception.on are KEPT -- harmless without the page. S1207 (the reader) is not undone here.
set -u
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for p in "lab_door.py 2d63e1ec" "lab_staff.py 3bc49ce0"; do set -- $p
  B="$FIN/$1.bak_S1208_$2"; if [ -f "$B" ]; then cp -p "$B" "$FIN/$1" && echo "$1 put back ($(md5sum "$FIN/$1" | cut -c1-8))"
  else echo "!! no backup $B -- $1 left as it is"; fi; done
rm -f "$FIN/lab_reception.py" && echo "lab_reception.py removed"
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
