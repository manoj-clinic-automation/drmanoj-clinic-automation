#!/bin/bash
# undo_s1107.sh · kit S1107_BILL_NAME_MAP -- item_check.py / item_name.py / names_learn.py back from their .bak_S1107_* copies;
# bill_name.py set aside as bill_name.py.undone_S1107. The map's six new columns, the seen table and any name learnt meanwhile stay
# (the old code reads round them; a wrong learnt name is struck on his page as before). Refused when a file has changed since.
set -u
KIT="S1107_BILL_NAME_MAP"; KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"
FILES=("finance/item_check.py d3527b1f" "finance/item_name.py 8cf1987d" "finance/names_learn.py a66bac35"); NEWF="finance/bill_name.py"
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
n_back=0; for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"; [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] && n_back=$((n_back+1)); done
if [ "$n_back" = 3 ] && [ ! -f "$ROOT/$NEWF" ]; then echo "$KIT: nothing to undo"; exit 0; fi
for r in "${FILES[@]}" "$NEWF x"; do n="${r%% *}"; p="${r#* }"
  [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] || { echo "!! $ROOT/$n is neither S1107's nor the old one -- a later change. STOP, nothing undone. Tell Claude."; exit 1; }
  [ "$n" = "$NEWF" ] || [ -f "$ROOT/$n.bak_S1107_$p" ] || { echo "!! $ROOT/$n.bak_S1107_$p is missing - STOP, nothing undone. Tell Claude."; exit 1; }; done
for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"; \cp -p "$ROOT/$n.bak_S1107_$p" "$ROOT/$n"; echo "   $n $( [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] && echo "back at $p" || echo 'NOT BACK')"; done
[ -f "$ROOT/$NEWF" ] && mv -f "$ROOT/$NEWF" "$ROOT/$NEWF.undone_S1107"
echo "   bill_name.py $( [ -f "$ROOT/$NEWF" ] && echo 'STILL THERE' || echo 'set aside')"
echo "$KIT: UNDONE"
