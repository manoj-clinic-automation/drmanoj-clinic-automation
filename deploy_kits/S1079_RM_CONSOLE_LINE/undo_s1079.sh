#!/bin/bash
# undo_s1079.sh -- puts owner_console.py back from its .bak_S1079_fe3a608b (read back), restarts finance. Nothing to undo in any database.
set -u
ROOT="${ROOT:-/root}"; FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
b="$ROOT/finance/owner_console.py.bak_S1079_fe3a608b"
[ -f "$b" ] || { echo "!! no backup $b - nothing changed"; exit 1; }
\cp -p "$b" "$ROOT/finance/owner_console.py" && [ "$(md5sum "$ROOT/finance/owner_console.py" | cut -c1-8)" = fe3a608b ] || { echo "!! the restore did not read back as fe3a608b - tell Claude"; exit 1; }
echo "restored finance/owner_console.py (fe3a608b)"
"$SYSTEMCTL" restart "$FSVC" && echo "S1079 UNDONE -- $FSVC restarted"
