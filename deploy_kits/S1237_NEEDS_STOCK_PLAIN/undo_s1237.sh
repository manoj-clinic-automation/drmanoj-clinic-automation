#!/bin/bash
# undo_s1237.sh -- puts sanjeevni_approvals.py back at cb654722 from its backup, then restarts clinic-finance.
set -u; ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
B="$ROOT/finance/sanjeevni_approvals.py.bak_S1237_cb654722"
[ -s "$B" ] || { echo "!! no backup $B"; exit 1; }
\cp -p "$B" "$ROOT/finance/sanjeevni_approvals.py" && echo "sanjeevni_approvals.py put back at $(md5sum "$ROOT/finance/sanjeevni_approvals.py" | cut -c1-8)"
[ "${NORESTART:-0}" = 1 ] || { "$SYSTEMCTL" restart clinic-finance && echo "clinic-finance restarted"; }
