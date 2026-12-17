#!/bin/bash
# undo_s1436.sh -- S1436_BILL_LINES back out: three files from their backups, bill_lines.py removed. No table or setting was made.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
for p in "provisional_s781.py:bf3f051b" "amir_day.py:d36c4a33" "amir_visit.py:79a7c872"; do f=${p%%:*}; h=${p##*:}; B="$ROOT/finance/$f.bak_S1436_$h"
  [ -s "$B" ] && \cp -p "$B" "$ROOT/finance/$f" && echo "$f restored ($(md5sum "$ROOT/finance/$f" | cut -c1-8))"; done
grep -q "KIT = \"S1436_BILL_LINES\"" "$ROOT/finance/bill_lines.py" 2>/dev/null && rm -f "$ROOT/finance/bill_lines.py" && echo "bill_lines.py removed"
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
