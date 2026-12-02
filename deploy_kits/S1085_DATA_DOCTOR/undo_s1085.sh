#!/bin/bash
# undo_s1085.sh · kit S1085_DATA_DOCTOR -- the crontab line out, data_doctor.py set aside as data_doctor.py.undone_S1085 (its own two tables stay;
# nothing reads them). Refused when the file has changed since.
set -u
KIT="S1085_DATA_DOCTOR"; TAG="# S1085_DATA_DOCTOR"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; CRONTAB="${CRONTAB:-crontab}"; F="$ROOT/finance/data_doctor.py"
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
TO="$(awk '$2=="finance/data_doctor.py"{print $1}' "$KDIR/TO_PINS.md5")"
[ "$(m5 "$F")" = "$TO" ] || { echo "!! $F is not S1085's -- a later change. STOP, nothing undone. Tell Claude."; exit 1; }
T=$(mktemp); "$CRONTAB" -l > "$T" 2>/dev/null && [ -s "$T" ] || { echo "!! the crontab could not be read - nothing undone."; rm -f "$T"; exit 1; }
grep -v -F -- "$TAG" "$T" > "$T.want"; "$CRONTAB" - < "$T.want" || { echo "!! the crontab could not be written - nothing undone."; exit 1; }
mv -f "$F" "$F.undone_S1085"; rm -f "$T" "$T.want"
echo "   crontab $TAG lines: $("$CRONTAB" -l 2>/dev/null | grep -c -F -- "$TAG") · data_doctor.py $( [ -f "$F" ] && echo 'STILL THERE' || echo 'set aside')"
echo "$KIT: UNDONE"
