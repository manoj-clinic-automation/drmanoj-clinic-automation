#!/bin/bash
# undo_s1816.sh -- S1816_DESK_MONEY_ALWAYS taken back: the two files from their backups, clinic-finance restarted.
set -u
ROOT="${ROOT:-/root}"; F="$ROOT/finance"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; KDIR="$(cd "$(dirname "$0")" && pwd)"; R=0
for f in desk_place.py parchi_desk.py; do
p="$(awk -v f="finance/$f" '$2==f{print $1}' "$KDIR/FROM_PINS.md5")"; t="$(awk -v f="finance/$f" '$2==f{print substr($1,1,8)}' "$KDIR/TO_PINS.md5")"; h="$(md5sum "$F/$f" | cut -c1-8)"; b="$F/$f.bak_S1816_$p"
if [ "$h" = "$p" ]; then echo "$f is already $p"
elif [ "$h" != "$t" ]; then echo "!! $f is $h, a later kit is on top - not undone. Tell Claude."; R=1
elif [ "$(md5sum "$b" 2>/dev/null | cut -c1-8)" != "$p" ]; then echo "!! the backup of $f is not right - not undone"; R=1
else \cp "$b" "$F/.$f.s1816" && chmod --reference="$F/$f" "$F/.$f.s1816" && { chown --reference="$F/$f" "$F/.$f.s1816" 2>/dev/null; mv -f "$F/.$f.s1816" "$F/$f"; }; echo "$f at $(md5sum "$F/$f" | cut -c1-8)"; fi
done
"$SYSTEMCTL" restart clinic-finance || R=1
[ $R = 0 ] && echo "S1816 undone $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST')"; exit $R
