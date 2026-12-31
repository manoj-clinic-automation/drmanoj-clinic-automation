#!/bin/bash
# undo_s1773.sh -- S1773_NK_DTH_ONEVIEW back out: lab_dthpay.py and lab_dthpdf.py from their backups, lab_dthsum.py set aside, clinic-finance restarted. What was confirmed stays in lab.db.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
for x in lab_dthpay.py:381b7277 lab_dthpdf.py:ea3f98f0; do f=${x%%:*}; B="$ROOT/finance/$f.bak_S1773_${x##*:}"
  [ -s "$B" ] && \cp -p "$B" "$ROOT/finance/$f" && echo "finance/$f restored ($(md5sum "$ROOT/finance/$f" | cut -c1-8))"; done
[ -e "$ROOT/finance/lab_dthsum.py" ] && mv -f "$ROOT/finance/lab_dthsum.py" "$ROOT/finance/lab_dthsum.py.off_S1773" && echo "finance/lab_dthsum.py set aside"
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
