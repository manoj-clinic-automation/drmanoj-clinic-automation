#!/bin/bash
# undo_s1635.sh -- S1635_NK_RECEIPT_FROM: stk_give.py and stk_history.py back to S1634's from their backups, the scan app restarted.
#   The setting stationery.give_from.<item> stays (S1634's files do not read it).
set -u
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; ASVC="${ASVC:-assetapp}"; AD="$ROOT/assetapp"
HF="$AD/stk_history.py"; GF="$AD/stk_give.py"
[ -f "$HF.bak_S1635_bec4501c" ] && [ -f "$GF.bak_S1635_0e785536" ] || { echo "!! no backups - nothing changed"; exit 1; }
\cp -p "$HF.bak_S1635_bec4501c" "$HF" && \cp -p "$GF.bak_S1635_0e785536" "$GF" && [ "$(md5sum "$HF" | cut -d' ' -f1)" = "bec4501c4fc9670ecfce03c0a9a26ccf" ] && [ "$(md5sum "$GF" | cut -d' ' -f1)" = "0e7855360aaf88e6cf89f0d55460a032" ] || { echo "!! the backups did not go back"; exit 1; }
"$SYSTEMCTL" restart "$ASVC"
echo "S1635 UNDONE: stk_history.py bec4501c, stk_give.py 0e785536, $ASVC restarted"
