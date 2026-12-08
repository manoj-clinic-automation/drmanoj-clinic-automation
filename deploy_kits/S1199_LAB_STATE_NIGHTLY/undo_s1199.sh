#!/bin/bash
# undo_s1199.sh -- clinic_state_backup.py back from its S1199 backup (the parent's 2edb6793); the two crontab lines out
# (# S1199_LAB_STATE, # S1199_DRILL); lab_state_export.py and drill_s1199.sh moved aside (.removed_S1199). The state copy
# /root/labdata/state/lab_state.db is LEFT (unread once undone). Run after 02:30 IST, never during the night's backups.
SB="${SB:-/root/state_backup}"; LAB="${LAB:-/root/labdata}"; CRONTAB="${CRONTAB:-crontab}"; BK="${BK:-/root/s1199_backup}"
b=$(ls -1t "$BK"/clinic_state_backup.py.bak_S1199_* 2>/dev/null | head -1)
[ -n "$b" ] && \cp -p "$b" "$SB/clinic_state_backup.py" && echo "clinic_state_backup.py put back ($(md5sum "$SB/clinic_state_backup.py" | cut -c1-8))"
"$CRONTAB" -l 2>/dev/null | grep -v -F -e "# S1199_LAB_STATE" -e "# S1199_DRILL" | "$CRONTAB" - && echo "crontab lines out"
for f in lab_state_export.py drill_s1199.sh; do [ -e "$LAB/$f" ] && mv -f "$LAB/$f" "$LAB/$f.removed_S1199" && echo "$f moved aside"; done
echo "undo done"
