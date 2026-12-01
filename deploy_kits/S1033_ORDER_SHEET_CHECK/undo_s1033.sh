#!/bin/bash
# undo_s1033.sh · kit S1033_ORDER_SHEET_CHECK -- the seven files back from their .bak_S1033_* copies, order_sheetcheck.py removed, finance
# restarted. Refused when a later kit has changed a file since (it is not at S1033's TO pin). The tables and the four s1033.* settings stay
# (read by nothing once the files are back). After an undo: a line Darpan held to its dealer's day and a waiting extra-order line show on
# reception's cards again at once; the extras already put on the cards stay there (they are S778 add-in rows).
set -u
KIT="S1033_ORDER_SHEET_CHECK"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
FILES=("finance/order_sheet.py bfc33ae8" "finance/order_d1053.py 239e0fda" "finance/order_today.py 8a5aeb8d" "finance/order_road.py b739c780"
       "finance/darpan_kal.py 8ae6e0b5" "finance/darpan_kal.html 475afff9" "finance/porders_s454.py 25d9767d" "finance/order_sheetcheck.py NEW")
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
for e in "${FILES[@]}"; do n="${e%% *}"; cur=$(m5 "$ROOT/$n")
  [ "$cur" = "$(to_of "$n")" ] || { echo "!! $ROOT/$n is $(echo "$cur" | cut -c1-8), not S1033's -- a later change. STOP, nothing undone. Tell Claude."; exit 1; }; done
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; [ "$fr" = NEW ] && continue; B="$ROOT/$n.bak_S1033_$fr"
  [ -f "$B" ] && [ "$(m5 "$B" | cut -c1-8)" = "$fr" ] || { echo "!! the backup of $n is missing - STOP, nothing undone. Tell Claude."; exit 1; }; done
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"
  if [ "$fr" = NEW ]; then rm -f "$ROOT/$n"; continue; fi
  T="$ROOT/$(dirname "$n")/.$(basename "$n").u1033"
  \cp -p "$ROOT/$n.bak_S1033_$fr" "$T" && mv -f "$T" "$ROOT/$n" || { echo "!! could not put back $n - send a photo of this screen to Claude."; exit 1; }; done
"$SYSTEMCTL" restart "$FSVC"
h1=$(wait200 "$FIN_PORT" /finance/healthz)
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; echo "   $n $( [ -e "$ROOT/$n" ] && m5 "$ROOT/$n" | cut -c1-8 || echo gone) (expected $( [ "$fr" = NEW ] && echo gone || echo "$fr"))"; done
[ "$h1" = 200 ] || { echo "!! UNDONE but finance $h1 - send a photo of this screen to Claude."; exit 1; }
echo "$KIT: UNDONE (finance $h1; Darpan's tab and his page as after S1027)"
