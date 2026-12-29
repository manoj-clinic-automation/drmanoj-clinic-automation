#!/bin/bash
# undo_s1715.sh -- S1715_REVENUE_TILES back out: portal.py (5eb6d834) from its backup, clinic-portal restarted. Nothing else was changed.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
B="$ROOT/portal/portal.py.bak_S1715_5eb6d834"
[ -s "$B" ] && \cp -p "$B" "$ROOT/portal/portal.py" && echo "portal.py restored ($(md5sum "$ROOT/portal/portal.py" | cut -c1-8))"
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-portal && echo "clinic-portal restarted"; }
