#!/bin/bash
# undo_s1814.sh -- S1814_SLIP_DISCOUNT_AFTER taken back: parchi_desk.py from its backup, slip_discount.py moved aside, clinic-finance restarted.
# Discounts already written stay (they are slip_adjust's ordinary rows); what still waits is approved on "Chhoot / Radd manzoori" as before.
set -u
ROOT="${ROOT:-/root}"; F="$ROOT/finance"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; KDIR="$(cd "$(dirname "$0")" && pwd)"; R=0
f=parchi_desk.py; p=559a0773; h="$(md5sum "$F/$f" | cut -c1-8)"; t="$(awk -v f="finance/$f" '$2==f{print substr($1,1,8)}' "$KDIR/TO_PINS.md5")"; b="$F/$f.bak_S1814_$p"
if [ "$h" = "$p" ]; then echo "$f is already $p"
elif [ "$h" != "$t" ]; then echo "!! $f is $h, a later kit is on top - not undone. Tell Claude."; R=1
elif [ "$(md5sum "$b" 2>/dev/null | cut -c1-8)" != "$p" ]; then echo "!! the backup of $f is not right - not undone"; R=1
else \cp "$b" "$F/.$f.s1814" && chmod --reference="$F/$f" "$F/.$f.s1814" && { chown --reference="$F/$f" "$F/.$f.s1814" 2>/dev/null; mv -f "$F/.$f.s1814" "$F/$f"; }; echo "$f at $(md5sum "$F/$f" | cut -c1-8)"; fi
[ $R = 0 ] && [ -f "$F/slip_discount.py" ] && mv -f "$F/slip_discount.py" "$F/slip_discount.py.removed_S1814" && echo "slip_discount.py moved aside"
"$SYSTEMCTL" restart clinic-finance || R=1
[ $R = 0 ] && echo "S1814 undone $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST')"; exit $R
