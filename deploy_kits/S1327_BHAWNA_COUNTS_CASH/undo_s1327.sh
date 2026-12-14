#!/bin/bash
# undo_s1327.sh -- S1327_BHAWNA_COUNTS_CASH back out: darpan_kal.py and darpan_kal.html from their backups. The side table darpan_kal_s1327
# stays (harmless; read by nothing once the old file is back).
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
for p in "darpan_kal.py:ad7ea70a" "darpan_kal.html:6857d462"; do f=${p%%:*}; h=${p##*:}; B="$ROOT/finance/$f.bak_S1327_$h"
  [ -s "$B" ] && \cp -p "$B" "$ROOT/finance/$f" && echo "$f restored ($(md5sum "$ROOT/finance/$f" | cut -c1-8))"; done
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
