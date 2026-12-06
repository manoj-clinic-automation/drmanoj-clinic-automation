#!/bin/bash
# undo_s1117.sh · kit S1117_LEARN_GATE -- item_check.py back from its .bak_S1117_* copy, then clinic-finance restarted.
# Refused when the file has changed since.
set -u
KIT="S1117_LEARN_GATE"; KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"
FILES=("finance/item_check.py 2d1b98e3")
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
n_back=0; for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"; [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] && n_back=$((n_back+1)); done
if [ "$n_back" = 1 ]; then echo "$KIT: nothing to undo"; exit 0; fi
for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"
  [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || { echo "!! $ROOT/$n is neither S1117's nor the old one -- a later change. STOP, nothing undone. Tell Claude."; exit 1; }
  [ -f "$ROOT/$n.bak_S1117_$p" ] || { echo "!! $ROOT/$n.bak_S1117_$p is missing - STOP, nothing undone. Tell Claude."; exit 1; }; done
for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"; \cp -p "$ROOT/$n.bak_S1117_$p" "$ROOT/$n"; echo "   $n $( [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] && echo "back at $p" || echo 'NOT BACK')"; done
"${SYSTEMCTL:-systemctl}" restart clinic-finance && echo "   clinic-finance restarted"
echo "$KIT: UNDONE"
