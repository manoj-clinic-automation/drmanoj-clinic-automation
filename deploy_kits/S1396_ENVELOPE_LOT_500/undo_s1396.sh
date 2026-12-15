#!/bin/bash
# undo_s1396.sh -- kit S1396 taken back: each file back to the installer's backup (only while it is still S1396's); both services restarted.
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; ASVC="${ASVC:-assetapp}"; FSVC="${FSVC:-clinic-finance}"
I="$KDIR/install_S1396_ENVELOPE_LOT_500.sh"; pin() { grep -m1 "^$1=" "$I" | grep -oE "$2=\"[0-9a-f]{32}" | head -1 | cut -d'"' -f2; }
back() { if [ "$(md5sum "$1" | cut -d' ' -f1)" = "$3" ] && [ -f "$1.bak_S1396_${2:0:8}" ]; then \cp -p "$1.bak_S1396_${2:0:8}" "$1" && echo "$(basename "$1") back to ${2:0:8}"
  else echo "$(basename "$1") left as it is ($(md5sum "$1" | cut -c1-8)): a later change, or already back"; fi; }
back "$ROOT/assetapp/stationery.py" "$(pin FROM FROM)" "$(pin FROM ' TO')"
back "$ROOT/finance/xray_order.py" "$(pin XFROM XFROM)" "$(pin XFROM XTO)"
"$SYSTEMCTL" restart "$ASVC" && "$SYSTEMCTL" restart "$FSVC" && echo "UNDONE (both services restarted)"
