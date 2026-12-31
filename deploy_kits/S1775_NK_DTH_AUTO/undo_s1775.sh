#!/bin/bash
# undo_s1775.sh -- S1775_NK_DTH_AUTO back out: the four files from their backups, lab_dthauto.py set aside, clinic-finance restarted. What was confirmed and answered stays in lab.db.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
for x in lab_dthsum.py:de373db7 lab_dthread.py:95cbf535 lab_dthpay.py:df8428c9 lab_dthpdf.py:2bd092af; do f=${x%%:*}; B="$ROOT/finance/$f.bak_S1775_${x##*:}"
  [ -s "$B" ] && \cp -p "$B" "$ROOT/finance/$f" && echo "finance/$f restored ($(md5sum "$ROOT/finance/$f" | cut -c1-8))"; done
[ -e "$ROOT/finance/lab_dthauto.py" ] && mv -f "$ROOT/finance/lab_dthauto.py" "$ROOT/finance/lab_dthauto.py.off_S1775" && echo "finance/lab_dthauto.py set aside"
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
