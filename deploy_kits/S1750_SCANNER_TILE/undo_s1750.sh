#!/bin/bash
# undo_s1750.sh -- S1750_SCANNER_TILE back out: portal.py from its backup, the portal restarted. Nothing else was written.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
B="$ROOT/portal/portal.py.bak_S1750_b35e981f"
[ -s "$B" ] || { echo "!! the backup is missing - nothing done"; exit 1; }
\cp -p "$B" "$ROOT/portal/portal.py" && echo "portal/portal.py restored ($(md5sum "$ROOT/portal/portal.py" | cut -c1-8), expected b35e981f)"
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-portal && echo "clinic-portal restarted"; }
