#!/bin/bash
# undo_s1415.sh -- kit S1415 taken back: each file back to the installer's backup (only while it is still S1415's); the scan app restarted.
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; ASVC="${ASVC:-assetapp}"
I="$KDIR/install_S1415_AMC_FROM_PAPER.sh"; pin() { grep -m1 "^$1=" "$I" | grep -oE "$2=\"[0-9a-f]{32}" | head -1 | cut -d'"' -f2; }
back() { if [ "$(md5sum "$1" | cut -d' ' -f1)" = "$3" ] && [ -f "$1.bak_S1415_${2:0:8}" ]; then \cp -p "$1.bak_S1415_${2:0:8}" "$1" && echo "$(basename "$1") back to ${2:0:8}"
  else echo "$(basename "$1") left as it is ($(md5sum "$1" | cut -c1-8)): a later change, or already back"; fi; }
back "$ROOT/assetapp/asset_machine.py" "$(pin FROM FROM)" "$(pin FROM ' TO')"
back "$ROOT/assetapp/rm.py" "$(pin XFROM XFROM)" "$(pin XFROM XTO)"
"$SYSTEMCTL" restart "$ASVC" && echo "UNDONE ($ASVC restarted)"
