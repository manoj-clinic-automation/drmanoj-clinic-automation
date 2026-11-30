#!/bin/bash
# undo_s1007.sh · kit S1007_BILLWISE_STATEMENT -- the four files back from their .bak_S1007_* copies, purchase_statement.py moved aside,
# finance restarted. Refused when a later kit has changed a file since (it is not at S1007's TO pin).
# The bws_* tables stay: the old files never read them. A softer off: the setting bws.on = 0 (no page, no card, no gate) -- no undo needed;
# bws.gate = 0 keeps the screens but lets the lock go on without step 1.
set -u
KIT="S1007_BILLWISE_STATEMENT"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
FILES=("finance/porders.py daf6f92b" "finance/purchase_app.py 9a5d5cd7" "finance/scan_register.py 60969945" "finance/amir_day.py 164dbceb")
NEWF="finance/purchase_statement.py"; STAMP="$(date +%Y%m%d_%H%M%S)"
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
for e in "${FILES[@]}" "$NEWF x"; do n="${e%% *}"; cur=$(m5 "$ROOT/$n"); [ -z "$cur" ] && [ "$n" = "$NEWF" ] && continue
  [ "$cur" = "$(to_of "$n")" ] || { echo "!! $ROOT/$n is $(echo "$cur" | cut -c1-8), not S1007's -- a later change. STOP, nothing undone. Tell Claude."; exit 1; }; done
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; [ -f "$ROOT/$n.bak_S1007_$fr" ] && [ "$(m5 "$ROOT/$n.bak_S1007_$fr" | cut -c1-8)" = "$fr" ] || { echo "!! the backup of $n is missing - STOP, nothing undone. Tell Claude."; exit 1; }; done
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; T="$ROOT/$(dirname "$n")/.$(basename "$n").u1007"
  \cp -p "$ROOT/$n.bak_S1007_$fr" "$T" && mv -f "$T" "$ROOT/$n" || { echo "!! could not put back $n - send a photo of this screen to Claude."; exit 1; }; done
[ -f "$ROOT/$NEWF" ] && mv -f "$ROOT/$NEWF" "$ROOT/$NEWF.removed_S1007_$STAMP"
"$SYSTEMCTL" restart "$FSVC"
h1=$(wait200 "$FIN_PORT" /finance/healthz)
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; echo "   $n $(m5 "$ROOT/$n" | cut -c1-8) (expected $fr)"; done
[ "$h1" = 200 ] || { echo "!! UNDONE but finance $h1 - send a photo of this screen to Claude."; exit 1; }
echo "$KIT: UNDONE (finance $h1; the purchase check, the lock, Amir's card and the orders page as before)"
