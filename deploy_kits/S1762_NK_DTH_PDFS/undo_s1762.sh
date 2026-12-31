#!/bin/bash
# undo_s1762.sh -- S1762_NK_DTH_PDFS back out: the two files from their backups, lab_dthpdf.py away, clinic-finance restarted.
# The table dthpay_in (the PDFs added) stays in lab.db: nothing reads it once the files are back.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
for p in finance/lab_dthpay.py:aeb3bf4b finance/lab_door.py:e5ca4205; do
  f=${p%%:*}; B="$ROOT/$f.bak_S1762_${p##*:}"
  [ -s "$B" ] && \cp -p "$B" "$ROOT/$f" && echo "$f restored ($(md5sum "$ROOT/$f" | cut -c1-8))"; done
rm -f "$ROOT/finance/lab_dthpdf.py" && echo "finance/lab_dthpdf.py taken away"
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
