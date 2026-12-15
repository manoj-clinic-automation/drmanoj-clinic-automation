#!/bin/bash
# undo_s1370.sh -- S1370_DARPAN_PENDING_DAYS back out: darpan_kal.py and darpan_kal.html from their backups. No table was made.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
for p in "darpan_kal.py:f6a51dc1" "darpan_kal.html:51d43115"; do f=${p%%:*}; h=${p##*:}; B="$ROOT/finance/$f.bak_S1370_$h"
  [ -s "$B" ] && \cp -p "$B" "$ROOT/finance/$f" && echo "$f restored ($(md5sum "$ROOT/finance/$f" | cut -c1-8))"; done
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
