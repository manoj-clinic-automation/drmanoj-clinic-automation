#!/bin/bash
# undo_s1807.sh -- S1807_NO_PUNCH_CONFIRM taken back: both files from their backups, the register restarted. What staff confirmed stays recorded, unread.
set -u
ROOT="${ROOT:-/root}"; RD="$ROOT/staff_register"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; KDIR="$(cd "$(dirname "$0")" && pwd)"; R=0
for x in no_punch.py:3f1e2a26 salary_month.py:3e7e0f46; do f="${x%%:*}"; p="${x##*:}"; h="$(md5sum "$RD/$f" | cut -c1-8)"; t="$(awk -v f="staff_register/$f" '$2==f{print substr($1,1,8)}' "$KDIR/TO_PINS.md5")"
  if [ "$h" = "$p" ]; then echo "$f is already $p"; continue; fi
  if [ "$h" != "$t" ]; then echo "!! $f is $h, a later kit is on top - not undone. Tell Claude."; R=1; continue; fi
  b="$RD/$f.bak_S1807_$p"; [ "$(md5sum "$b" 2>/dev/null | cut -c1-8)" = "$p" ] || { echo "!! the backup of $f is not right - not undone"; R=1; continue; }
  \cp "$b" "$RD/.$f.s1807" && chmod --reference="$RD/$f" "$RD/.$f.s1807" && { chown --reference="$RD/$f" "$RD/.$f.s1807" 2>/dev/null; mv -f "$RD/.$f.s1807" "$RD/$f"; }
  echo "$f at $(md5sum "$RD/$f" | cut -c1-8)"; done
"$SYSTEMCTL" restart staff-register || R=1
[ $R = 0 ] && echo "S1807 undone $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST')"; exit $R
