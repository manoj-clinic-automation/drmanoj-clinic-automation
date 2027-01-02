#!/bin/bash
# undo_s1812.sh -- S1812_NK_LAB_LIST_SETTLED back out: lab_correct.py from its backup, clinic-finance restarted. What was tapped stays.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; F="$ROOT/finance"
for p in lab_correct.py:d45fe253; do n=${p%%:*}; B="$F/$n.bak_S1812_${p##*:}"; [ -s "$B" ] && \cp -p "$B" "$F/$n" && echo "finance/$n restored ($(md5sum "$F/$n" | cut -c1-8))"; done
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
