#!/bin/bash
# undo_s1114.sh · kit S1114_READER_UNSURE_RENAME -- order_track.py / bill_name.py back from their .bak_S1114_* copies, then
# clinic-finance restarted. Refused when a file has changed since.
set -u
KIT="S1114_READER_UNSURE_RENAME"; KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"
FILES=("finance/order_track.py f6a46aec" "finance/bill_name.py 5ece2a07")
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
n_back=0; for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"; [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] && n_back=$((n_back+1)); done
if [ "$n_back" = 2 ]; then echo "$KIT: nothing to undo"; exit 0; fi
for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"
  [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] || { echo "!! $ROOT/$n is neither S1114's nor the old one -- a later change. STOP, nothing undone. Tell Claude."; exit 1; }
  [ -f "$ROOT/$n.bak_S1114_$p" ] || { echo "!! $ROOT/$n.bak_S1114_$p is missing - STOP, nothing undone. Tell Claude."; exit 1; }; done
for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"; \cp -p "$ROOT/$n.bak_S1114_$p" "$ROOT/$n"; echo "   $n $( [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] && echo "back at $p" || echo 'NOT BACK')"; done
"${SYSTEMCTL:-systemctl}" restart clinic-finance && echo "   clinic-finance restarted"
echo "$KIT: UNDONE"
