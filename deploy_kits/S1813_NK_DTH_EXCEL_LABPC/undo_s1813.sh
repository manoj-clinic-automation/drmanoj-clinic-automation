#!/bin/bash
# undo_s1813.sh -- S1813_NK_DTH_EXCEL_LABPC back out: the three files from their backups, clinic-finance restarted. What was tapped stays.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; F="$ROOT/finance"
for p in lab_dthxl.py:78b36ee2 lab_dthpay.py:7dff2be8 finance_app.py:b30413d4; do n=${p%%:*}; B="$F/$n.bak_S1813_${p##*:}"; [ -s "$B" ] && \cp -p "$B" "$F/$n" && echo "finance/$n restored ($(md5sum "$F/$n" | cut -c1-8))"; done
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
