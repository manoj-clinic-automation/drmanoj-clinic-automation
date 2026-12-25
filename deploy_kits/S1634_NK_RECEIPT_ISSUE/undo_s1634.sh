#!/bin/bash
# undo_s1634.sh -- S1634_NK_RECEIPT_ISSUE: stk_numbers.py and stk_history.py back to S1633's from their backups, stk_give.py set aside, the scan app
#   restarted. The table stk_book_issue stays (the books given stay recorded; nothing reads them once stk_give.py is off).
set -u
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; ASVC="${ASVC:-assetapp}"; AD="$ROOT/assetapp"
SN="$AD/stk_numbers.py"; HF="$AD/stk_history.py"; GF="$AD/stk_give.py"
[ -f "$SN.bak_S1634_8bae7a3b" ] && [ -f "$HF.bak_S1634_c4d58065" ] || { echo "!! no backups - nothing changed"; exit 1; }
\cp -p "$SN.bak_S1634_8bae7a3b" "$SN" && \cp -p "$HF.bak_S1634_c4d58065" "$HF" && [ "$(md5sum "$SN" | cut -d' ' -f1)" = "8bae7a3b314ca54551a7ef68338e8f35" ] && [ "$(md5sum "$HF" | cut -d' ' -f1)" = "c4d58065356225f7c05c3d5359493726" ] || { echo "!! the backups did not go back"; exit 1; }
[ -e "$GF" ] && mv -f "$GF" "$GF.off_S1634_$(date +%Y%m%d_%H%M%S)"
"$SYSTEMCTL" restart "$ASVC"
echo "S1634 UNDONE: stk_numbers.py 8bae7a3b, stk_history.py c4d58065, stk_give.py off, $ASVC restarted"
