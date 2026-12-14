#!/bin/bash
# undo_s1322.sh -- takes S1322_LAB_BHAWNA_FEED back: lab_door.py (28f82c65) from its backup, lab_bhawna.py moved aside
# (lab_bhawna.py.off_S1322); clinic-finance restarted. Her home's lab tile then says 'Lab data coming'. lab.db's own two
# tables (lab_crit_call, lab_rep_check) are left as they are.
set -u
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
B="$FIN/lab_door.py.bak_S1322_28f82c65"
if [ -f "$B" ]; then cp -p "$B" "$FIN/lab_door.py" && echo "lab_door.py put back ($(md5sum "$FIN/lab_door.py" | cut -c1-8))"
else echo "!! no backup $B -- lab_door.py left as it is"; fi
[ -f "$FIN/lab_bhawna.py" ] && mv -f "$FIN/lab_bhawna.py" "$FIN/lab_bhawna.py.off_S1322" && echo "lab_bhawna.py moved aside"
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
