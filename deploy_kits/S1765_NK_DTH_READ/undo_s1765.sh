#!/bin/bash
# undo_s1765.sh -- S1765_NK_DTH_READ back out: lab_dthread.py from its backup, clinic-finance restarted.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
B="$ROOT/finance/lab_dthread.py.bak_S1765_e04c8c9d"
[ -s "$B" ] && \cp -p "$B" "$ROOT/finance/lab_dthread.py" && echo "finance/lab_dthread.py restored ($(md5sum "$ROOT/finance/lab_dthread.py" | cut -c1-8))"
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
