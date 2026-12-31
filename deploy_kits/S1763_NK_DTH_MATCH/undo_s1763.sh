#!/bin/bash
# undo_s1763.sh -- S1763_NK_DTH_MATCH back out: lab_dthpdf.py from its backup, lab_dthread.py away, clinic-finance restarted.
# Statements already confirmed stay as they are (they stand in lab_dthpay's own tables); dthpay_read stays, nothing reads it then.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
B="$ROOT/finance/lab_dthpdf.py.bak_S1763_3e0d8cea"
[ -s "$B" ] && \cp -p "$B" "$ROOT/finance/lab_dthpdf.py" && echo "finance/lab_dthpdf.py restored ($(md5sum "$ROOT/finance/lab_dthpdf.py" | cut -c1-8))"
rm -f "$ROOT/finance/lab_dthread.py" && echo "finance/lab_dthread.py taken away"
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
