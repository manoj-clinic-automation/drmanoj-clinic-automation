#!/bin/bash
# undo_s1777.sh -- S1777_NK_DTH_TREE back out: the three files from their backups, lab_dthtree.py set aside, clinic-finance restarted. What was entered stays in lab.db; cases marked cash / not
#   Ayushman / part of another stay are then unpaid again on the older pages.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
for x in lab_dthsum.py:91dcfd79 lab_dthpay.py:d12d6428 lab_discharge.py:b5f8acd0; do f=${x%%:*}; B="$ROOT/finance/$f.bak_S1777_${x##*:}"
  [ -s "$B" ] && \cp -p "$B" "$ROOT/finance/$f" && echo "finance/$f restored ($(md5sum "$ROOT/finance/$f" | cut -c1-8))"; done
[ -e "$ROOT/finance/lab_dthtree.py" ] && mv -f "$ROOT/finance/lab_dthtree.py" "$ROOT/finance/lab_dthtree.py.off_S1777" && echo "finance/lab_dthtree.py set aside"
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
