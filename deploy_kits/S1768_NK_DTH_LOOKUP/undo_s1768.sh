#!/bin/bash
# undo_s1768.sh -- S1768_NK_DTH_LOOKUP back out: lab_dthread.py from its backup, clinic-finance restarted.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
B="$ROOT/finance/lab_dthread.py.bak_S1768_00c892fe"
[ -s "$B" ] && \cp -p "$B" "$ROOT/finance/lab_dthread.py" && echo "finance/lab_dthread.py restored ($(md5sum "$ROOT/finance/lab_dthread.py" | cut -c1-8))"
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
