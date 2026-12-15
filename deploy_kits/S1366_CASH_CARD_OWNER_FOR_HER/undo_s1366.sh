#!/bin/bash
# undo_s1366.sh -- S1366_CASH_CARD_OWNER_FOR_HER back out: darpan_cash_card.js from its backup (3d90ca1d). No restart needed.
ROOT="${ROOT:-/root}"
B="$ROOT/finance/darpan_cash_card.js.bak_S1366_3d90ca1d"
[ -s "$B" ] && \cp -p "$B" "$ROOT/finance/darpan_cash_card.js" && echo "darpan_cash_card.js restored ($(md5sum "$ROOT/finance/darpan_cash_card.js" | cut -c1-8))"
