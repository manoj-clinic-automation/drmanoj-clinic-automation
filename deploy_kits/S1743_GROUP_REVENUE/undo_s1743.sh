#!/bin/bash
# undo_s1743.sh -- S1743_GROUP_REVENUE back out: both files from their backups (Net profit, S1741's page, stays), both services restarted. Nothing else was written.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
for p in finance/group_revenue.py:8e3b888d portal/portal.py:ed1de263; do
  f=${p%%:*}; B="$ROOT/$f.bak_S1743_${p##*:}"
  [ -s "$B" ] && \cp -p "$B" "$ROOT/$f" && echo "$f restored ($(md5sum "$ROOT/$f" | cut -c1-8))"; done
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && $SYSTEMCTL restart clinic-portal && echo "clinic-finance and clinic-portal restarted"; }
