#!/bin/bash
# undo_s1345.sh -- puts lab_journey_web.py (bf5fcb6e, S1343) back from its S1345 backup, puts the two finance settings back as
# they were before S1345 (lab.balance.readers, lab.staff.logins) and restarts finance. Nothing else changed.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"; FPY="${FPY:-/usr/bin/python3}"
KD="$(cd "$(dirname "$0")" && pwd)"
b=$(ls -t "$FIN"/lab_journey_web.py.bak_S1345_* 2>/dev/null | head -1)
[ -n "$b" ] || { echo "no S1345 backup - nothing to undo"; exit 1; }
\cp -p "$b" "$FIN/lab_journey_web.py" && echo "lab_journey_web.py back to $(md5sum "$FIN/lab_journey_web.py" | cut -c1-8)"
"$FPY" "$KD/settings_s1345.py" undo "$FIN/finance.db" "$FIN/.s1345_settings_before.json"
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
