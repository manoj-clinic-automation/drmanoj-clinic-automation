#!/bin/bash
# undo_s1815.sh -- S1815_SLIP_DESK_FOLD taken back: parchi_desk.py from its backup, clinic-finance restarted.
set -u
ROOT="${ROOT:-/root}"; F="$ROOT/finance"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; KDIR="$(cd "$(dirname "$0")" && pwd)"; R=0
f=parchi_desk.py; p=a07c5bfa; h="$(md5sum "$F/$f" | cut -c1-8)"; t="$(awk -v f="finance/$f" '$2==f{print substr($1,1,8)}' "$KDIR/TO_PINS.md5")"; b="$F/$f.bak_S1815_$p"
if [ "$h" = "$p" ]; then echo "$f is already $p"
elif [ "$h" != "$t" ]; then echo "!! $f is $h, a later kit is on top - not undone. Tell Claude."; R=1
elif [ "$(md5sum "$b" 2>/dev/null | cut -c1-8)" != "$p" ]; then echo "!! the backup of $f is not right - not undone"; R=1
else \cp "$b" "$F/.$f.s1815" && chmod --reference="$F/$f" "$F/.$f.s1815" && { chown --reference="$F/$f" "$F/.$f.s1815" 2>/dev/null; mv -f "$F/.$f.s1815" "$F/$f"; }; echo "$f at $(md5sum "$F/$f" | cut -c1-8)"; fi
"$SYSTEMCTL" restart clinic-finance || R=1
[ $R = 0 ] && echo "S1815 undone $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST')"; exit $R
