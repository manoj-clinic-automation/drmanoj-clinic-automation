#!/bin/bash
# undo_s1083.sh · kit S1083_BILL_FLAG_NO_GATE -- both files back from their .bak_S1083_* copies; finance restarted. Refused when a later
# kit has changed a file since. Nothing in the database to put back.
set -u
KIT="S1083_BILL_FLAG_NO_GATE"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVCS=(clinic-finance)
FILES=("finance/order_road.py e0f1ea9c" "finance/order_d1053_msg.py 302c239f" "finance/porders_s454.py bd31046a" "finance/darpan_kal.html 55b9bf0f")
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
for e in "${FILES[@]}"; do n="${e%% *}"; cur=$(m5 "$ROOT/$n")
  [ "$cur" = "$(to_of "$n")" ] || { echo "!! $ROOT/$n is $(echo "$cur" | cut -c1-8), not S1083's -- a later change. STOP, nothing undone. Tell Claude."; exit 1; }; done
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; B="$ROOT/$n.bak_S1083_$fr"
  [ -f "$B" ] && [ "$(m5 "$B" | cut -c1-8)" = "$fr" ] || { echo "!! the backup of $n is missing - STOP, nothing undone. Tell Claude."; exit 1; }; done
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; T="$ROOT/$(dirname "$n")/.$(basename "$n").u1083"
  \cp -p "$ROOT/$n.bak_S1083_$fr" "$T" && mv -f "$T" "$ROOT/$n" || { echo "!! could not put back $n - send a photo of this screen to Claude."; exit 1; }; done
for s in "${SVCS[@]}"; do "$SYSTEMCTL" restart "$s"; done
h1=$(wait200 8106 /finance/healthz)
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; echo "   $n $(m5 "$ROOT/$n" | cut -c1-8) (expected $fr)"; done
[ "$h1" = 200 ] || { echo "!! UNDONE but finance $h1 - send a photo of this screen to Claude."; exit 1; }
echo "$KIT: UNDONE (finance $h1)"
