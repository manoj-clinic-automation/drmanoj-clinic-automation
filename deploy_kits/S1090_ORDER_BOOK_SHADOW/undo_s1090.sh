#!/bin/bash
# undo_s1090.sh · kit S1090_ORDER_BOOK_SHADOW -- the two crontab lines out; data_doctor.py back to its S1089 bytes; order_book.py set aside as
# order_book.py.undone_S1090 (its own three tables stay; nothing reads them). Refused when either file has changed since.
set -u
KIT="S1090_ORDER_BOOK_SHADOW"; TAG="# S1090_ORDER_BOOK"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; CRONTAB="${CRONTAB:-crontab}"; NB="$ROOT/finance/order_book.py"; DD="$ROOT/finance/data_doctor.py"
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
TOB="$(awk '$2=="finance/order_book.py"{print $1}' "$KDIR/TO_PINS.md5")"; TOD="$(awk '$2=="finance/data_doctor.py"{print $1}' "$KDIR/TO_PINS.md5")"
FRD="$(awk '$2=="finance/data_doctor.py"{print $1}' "$KDIR/FROM_PINS.md5")"; BAK="$DD.bak_S1090_${FRD:0:8}"
if [ ! -f "$NB" ] && [ "$(m5 "$DD")" = "$FRD" ] && [ "$("$CRONTAB" -l 2>/dev/null | grep -c -F -- "$TAG")" = 0 ]; then echo "$KIT: nothing to undo"; exit 0; fi
[ "$(m5 "$NB")" = "$TOB" ] && [ "$(m5 "$DD")" = "$TOD" ] || { echo "!! order_book.py / data_doctor.py are not S1090's -- a later change. STOP, nothing undone. Tell Claude."; exit 1; }
[ "$(m5 "$BAK")" = "$FRD" ] || { echo "!! the backup $BAK is not there or not S1089's - nothing undone. Tell Claude."; exit 1; }
T=$(mktemp); "$CRONTAB" -l > "$T" 2>/dev/null && [ -s "$T" ] || { echo "!! the crontab could not be read - nothing undone."; rm -f "$T"; exit 1; }
grep -v -F -- "$TAG" "$T" > "$T.want"; "$CRONTAB" - < "$T.want" || { echo "!! the crontab could not be written - nothing undone."; exit 1; }
\cp -p "$BAK" "$DD"; mv -f "$NB" "$NB.undone_S1090"; rm -f "$T" "$T.want"
echo "   crontab $TAG lines: $("$CRONTAB" -l 2>/dev/null | grep -c -F -- "$TAG") · data_doctor.py $(m5 "$DD" | cut -c1-8) · order_book.py $( [ -f "$NB" ] && echo 'STILL THERE' || echo 'set aside')"
echo "$KIT: UNDONE"
