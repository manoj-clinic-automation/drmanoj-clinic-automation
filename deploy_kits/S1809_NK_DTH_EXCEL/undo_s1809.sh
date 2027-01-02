#!/bin/bash
# undo_s1809.sh -- S1809_NK_DTH_EXCEL back out: lab_dthpay.py from its backup, the new one away, clinic-finance restarted.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; F="$ROOT/finance"
for p in lab_dthpay.py:0d38a5e6; do n=${p%%:*}; B="$F/$n.bak_S1809_${p##*:}"; [ -s "$B" ] && \cp -p "$B" "$F/$n" && echo "finance/$n restored ($(md5sum "$F/$n" | cut -c1-8))"; done
[ -e "$F/lab_dthxl.py" ] && mv -f "$F/lab_dthxl.py" "$F/lab_dthxl.py.out_S1809" && echo "finance/lab_dthxl.py taken out"
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
