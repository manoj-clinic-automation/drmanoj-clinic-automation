#!/bin/bash
# undo_s1643.sh -- S1643_LAB_URINE_LATER taken back: lab_door.py back to 7b09ea92, lab_urine_later.py taken off, the crontab line
# '# S1643_LAB_URINE_LATER' removed, finance restarted. lab.db's table lab_urine_wait stays (nothing reads it then); a DTH entry made by the
# tap stays an ordinary DTH entry. Labmate was never written.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"; MARK="# S1643_LAB_URINE_LATER"
cr_read() { if [ -n "${CRONTAB_FILE:-}" ]; then cat "$CRONTAB_FILE" 2>/dev/null; else crontab -l 2>/dev/null; fi; }
cr_write() { if [ -n "${CRONTAB_FILE:-}" ]; then cat > "$CRONTAB_FILE"; else crontab -; fi; }
b="$FIN/lab_door.py.bak_S1643_7b09ea92"
if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = 7b09ea92 ]; then cat "$b" > "$FIN/lab_door.py" && echo "lab_door.py back to 7b09ea92"
else echo "no S1643 backup of lab_door.py - left as it is ($(md5sum "$FIN/lab_door.py" | cut -c1-8))"; fi
if [ -f "$FIN/lab_urine_later.py" ]; then mv -f "$FIN/lab_urine_later.py" "$FIN/lab_urine_later.py.off_S1643" && chmod 600 "$FIN/lab_urine_later.py.off_S1643" \
  && echo "lab_urine_later.py taken off (kept as lab_urine_later.py.off_S1643)"; fi
CUR="$(cr_read)"
if echo "$CUR" | grep -qF "$MARK"; then echo "$CUR" | grep -vF "$MARK" | cr_write && echo "the crontab line $MARK removed"; else echo "no crontab line $MARK"; fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
