#!/bin/bash
# undo_s1206.sh -- S1206_KIT8_FOLDINS taken back: purchase_app.py back to df991880 and scan_register.py back to 1af48543 from their
# backups, clinic-finance restarted. Nothing else was written by the kit (no table, no setting).
set -u
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
for x in "purchase_app.py df991880" "scan_register.py 1af48543"; do n="${x%% *}"; p="${x#* }"; B="$ROOT/finance/$n.bak_S1206_$p"
  [ -f "$B" ] && \cp -p "$B" "$ROOT/finance/$n" && echo "$n back at $(md5sum "$ROOT/finance/$n" | cut -c1-8)"; done
[ "${NORESTART:-0}" = 1 ] || { "$SYSTEMCTL" restart clinic-finance && echo "clinic-finance restarted"; }
echo "S1206 undone $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST')"
