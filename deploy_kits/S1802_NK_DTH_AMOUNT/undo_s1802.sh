#!/bin/bash
# undo_s1802.sh -- S1802_NK_DTH_AMOUNT back out: lab_collect.py from its backup, clinic-finance restarted.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; B="$ROOT/finance/lab_collect.py.bak_S1802_2f8dff00"
[ -s "$B" ] && \cp -p "$B" "$ROOT/finance/lab_collect.py" && echo "finance/lab_collect.py restored ($(md5sum "$ROOT/finance/lab_collect.py" | cut -c1-8))"
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
