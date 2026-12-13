#!/bin/bash
# undo_s1253.sh -- puts purchase_app.py (48a5fa7f) and scan_ask.py (92bec0a2) back from their backups, moves scan_gayab.py aside
# (scan_gayab.py.off_S1253; its two tables stay, unread), then restarts clinic-finance. The cleared 'second scan' marks are not put back
# (they were wrong).
set -u; ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; ok=1
for p in purchase_app.py:48a5fa7f scan_ask.py:92bec0a2; do f="${p%%:*}"; h="${p##*:}"; B="$ROOT/finance/$f.bak_S1253_$h"
  if [ -s "$B" ]; then \cp -p "$B" "$ROOT/finance/$f" && echo "$f put back at $(md5sum "$ROOT/finance/$f" | cut -c1-8)"; else echo "!! no backup $B"; ok=0; fi
done
[ -e "$ROOT/finance/scan_gayab.py" ] && mv -f "$ROOT/finance/scan_gayab.py" "$ROOT/finance/scan_gayab.py.off_S1253" && echo "scan_gayab.py moved aside"
[ "${NORESTART:-0}" = 1 ] || { "$SYSTEMCTL" restart clinic-finance && echo "clinic-finance restarted"; }
[ "$ok" = 1 ]
