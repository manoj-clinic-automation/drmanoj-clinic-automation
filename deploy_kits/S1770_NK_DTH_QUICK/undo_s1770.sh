#!/bin/bash
# undo_s1770.sh -- S1770_NK_DTH_QUICK back out: lab_dthlook.py from its backup, clinic-finance restarted. The answers and the row numbers stay in lab.db.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
B="$ROOT/finance/lab_dthlook.py.bak_S1770_6f008433"
[ -s "$B" ] && \cp -p "$B" "$ROOT/finance/lab_dthlook.py" && echo "finance/lab_dthlook.py restored ($(md5sum "$ROOT/finance/lab_dthlook.py" | cut -c1-8))"
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
