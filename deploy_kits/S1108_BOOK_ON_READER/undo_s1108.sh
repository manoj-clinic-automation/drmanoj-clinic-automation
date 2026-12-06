#!/bin/bash
# undo_s1108.sh · kit S1108_BOOK_ON_READER -- order_book.py / bill_name.py back from their .bak_S1108_* copies; the book rebuilds itself
# at its next 10-minute run. Refused when a file has changed since.
set -u
KIT="S1108_BOOK_ON_READER"; KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"
FILES=("finance/order_book.py f6b68487" "finance/bill_name.py d8472c8f")
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
n_back=0; for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"; [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] && n_back=$((n_back+1)); done
if [ "$n_back" = 2 ]; then echo "$KIT: nothing to undo"; exit 0; fi
for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"
  [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] || { echo "!! $ROOT/$n is neither S1108's nor the old one -- a later change. STOP, nothing undone. Tell Claude."; exit 1; }
  [ -f "$ROOT/$n.bak_S1108_$p" ] || { echo "!! $ROOT/$n.bak_S1108_$p is missing - STOP, nothing undone. Tell Claude."; exit 1; }; done
for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"; \cp -p "$ROOT/$n.bak_S1108_$p" "$ROOT/$n"; echo "   $n $( [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] && echo "back at $p" || echo 'NOT BACK')"; done
echo "$KIT: UNDONE"
