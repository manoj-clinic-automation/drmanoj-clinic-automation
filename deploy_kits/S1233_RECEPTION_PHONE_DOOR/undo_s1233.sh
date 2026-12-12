#!/bin/bash
# undo_s1233.sh -- S1233_RECEPTION_PHONE_DOOR taken back: /root/finance/supplier_msg.py back to 3740f4a8 from its backup, clinic-finance
# restarted. The kit wrote no table and no setting; messages already queued through the door stay on the phone's road.
# Lighter: setting supplier_msg.ext_on = 0 shuts the door without a file change.
set -u
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
B="$ROOT/finance/supplier_msg.py.bak_S1233_3740f4a8"
[ -f "$B" ] && \cp -p "$B" "$ROOT/finance/supplier_msg.py" && echo "supplier_msg.py back at $(md5sum "$ROOT/finance/supplier_msg.py" | cut -c1-8)"
[ "${NORESTART:-0}" = 1 ] || { "$SYSTEMCTL" restart clinic-finance && echo "clinic-finance restarted"; }
echo "S1233 undone $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST')"
