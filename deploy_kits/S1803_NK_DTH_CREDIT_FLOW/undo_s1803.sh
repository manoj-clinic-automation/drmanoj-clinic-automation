#!/bin/bash
# undo_s1803.sh -- S1803_NK_DTH_CREDIT_FLOW back out: the three files from their backups, the new one away, clinic-finance restarted. What was tapped stays.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; F="$ROOT/finance"
for p in lab_collect.py:0ec4b09e lab_correct.py:af3dcfad lab_dthdis.py:ea099f40; do n=${p%%:*}; B="$F/$n.bak_S1803_${p##*:}"; [ -s "$B" ] && \cp -p "$B" "$F/$n" && echo "finance/$n restored ($(md5sum "$F/$n" | cut -c1-8))"; done
[ -e "$F/lab_dthfix.py" ] && mv -f "$F/lab_dthfix.py" "$F/lab_dthfix.py.out_S1803" && echo "finance/lab_dthfix.py taken out"
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
