#!/bin/bash
# undo_s1766.sh -- S1766_NK_DTH_SOURCES back out: lab_dthread.py from its backup, clinic-finance restarted.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
B="$ROOT/finance/lab_dthread.py.bak_S1766_05ccd447"
[ -s "$B" ] && \cp -p "$B" "$ROOT/finance/lab_dthread.py" && echo "finance/lab_dthread.py restored ($(md5sum "$ROOT/finance/lab_dthread.py" | cut -c1-8))"
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
