#!/bin/bash
# undo_s1078.sh -- puts month_read.py back from its .bak_S1078_cd7db9eb; restarts finance. Nothing to undo in the database.
set -u
ROOT="${ROOT:-/root}"; FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
b="$ROOT/finance/month_read.py.bak_S1078_cd7db9eb"
[ -f "$b" ] && \cp -p "$b" "$ROOT/finance/month_read.py" && echo "restored finance/month_read.py (cd7db9eb)" || echo "!! no backup $b"
"$SYSTEMCTL" restart "$FSVC" && echo "S1078 UNDONE -- $FSVC restarted"
