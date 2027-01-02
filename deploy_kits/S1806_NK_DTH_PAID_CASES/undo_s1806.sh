#!/bin/bash
# undo_s1806.sh -- S1806_NK_DTH_PAID_CASES back out: the three files from their backups, clinic-finance restarted. What was tapped stays.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; F="$ROOT/finance"
for p in lab_collect.py:fc5179f0 lab_correct.py:f335a505 lab_dthfix.py:bca8767e; do n=${p%%:*}; B="$F/$n.bak_S1806_${p##*:}"; [ -s "$B" ] && \cp -p "$B" "$F/$n" && echo "finance/$n restored ($(md5sum "$F/$n" | cut -c1-8))"; done
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
