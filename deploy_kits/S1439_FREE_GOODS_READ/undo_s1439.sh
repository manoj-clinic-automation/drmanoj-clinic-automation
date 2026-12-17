#!/bin/bash
# undo_s1439.sh -- S1439_FREE_GOODS_READ back out: three files from their backups, claude_free_pass.py removed. The free goods already read stay
# in the readings (the older page shows them too).
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
for p in "assetapp/claude_reader.py:fea4045f" "finance/bill_lines.py:0d705151" "finance/provisional_s781.py:f1a8742a"; do f=${p%%:*}; h=${p##*:}; B="$ROOT/$f.bak_S1439_$h"
  [ -s "$B" ] && \cp -p "$B" "$ROOT/$f" && echo "$f restored ($(md5sum "$ROOT/$f" | cut -c1-8))"; done
grep -q "S1439_FREE_GOODS_READ" "$ROOT/assetapp/claude_free_pass.py" 2>/dev/null && rm -f "$ROOT/assetapp/claude_free_pass.py" && echo "claude_free_pass.py removed"
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart assetapp; $SYSTEMCTL restart clinic-finance && echo "assetapp and clinic-finance restarted"; }
