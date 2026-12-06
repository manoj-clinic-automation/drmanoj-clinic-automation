#!/bin/bash
# undo_s1129.sh · kit S1129_DARPAN_ONE_READER -- darpan_book.py / darpan_kal.html back from their .bak_S1129_* copies (S1127's), then
# clinic-finance restarted. Refused when a file has changed since.
set -u
KIT="S1129_DARPAN_ONE_READER"; KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"
FILES=("finance/darpan_book.py 85ba27e7" "finance/darpan_kal.html 2d39b1d3")
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
n_back=0; for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"; [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] && n_back=$((n_back+1)); done
if [ "$n_back" = 2 ]; then echo "$KIT: nothing to undo"; exit 0; fi
for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"
  [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || { echo "!! $ROOT/$n is not S1129's -- a later change. STOP, nothing undone. Tell Claude."; exit 1; }
  [ -f "$ROOT/$n.bak_S1129_$p" ] || { echo "!! $ROOT/$n.bak_S1129_$p is missing - STOP, nothing undone. Tell Claude."; exit 1; }; done
for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"; \cp -p "$ROOT/$n.bak_S1129_$p" "$ROOT/$n"; echo "   $n $( [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] && echo "back at $p" || echo 'NOT BACK')"; done
"${SYSTEMCTL:-systemctl}" restart clinic-finance && echo "   clinic-finance restarted"
echo "$KIT: UNDONE"
