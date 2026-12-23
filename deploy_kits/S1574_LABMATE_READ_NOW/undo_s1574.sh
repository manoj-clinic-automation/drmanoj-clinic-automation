#!/bin/bash
# undo_s1574.sh -- lab_labmate.py back to a6038f08 (S1573), lab_masters_now.py taken away, the cron line '# S1201_LAB_MASTERS' back to S1201's, finance restarted.
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; CRONTAB="${CRONTAB:-crontab}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"; RPY="${RPY:-$LAB/rvenv/bin/python3}"
OLDCRON="25 */6 * * * cd $LAB && $RPY -B $LAB/lab_masters.py load >> $LAB/masters/load.log 2>&1 # S1201_LAB_MASTERS"
b="$FIN/lab_labmate.py.bak_S1574_a6038f08"
if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = a6038f08 ]; then cat "$b" > "$FIN/lab_labmate.py" && echo "lab_labmate.py back to $(md5sum "$FIN/lab_labmate.py" | cut -c1-8)"; else echo "no S1574 backup of lab_labmate.py - left as it is"; fi
[ -f "$LAB/lab_masters_now.py" ] && mv -f "$LAB/lab_masters_now.py" "$LAB/lab_masters_now.py.undone_S1574" && echo "lab_masters_now.py taken away (kept as lab_masters_now.py.undone_S1574)"
T=$(mktemp) && "$CRONTAB" -l > "$T.now" 2>/dev/null && { grep -v '# S1201_LAB_MASTERS' "$T.now"; echo "$OLDCRON"; } > "$T" && "$CRONTAB" "$T" && echo "the cron line back to every 6 hours (lab_masters.py load)"; rm -f "$T" "$T.now"
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
