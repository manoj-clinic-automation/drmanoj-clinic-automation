#!/bin/bash
# undo_s1005.sh · kit S1005_SYSTEM_ORDER_SCREENS -- the six files back from their .bak_S1005_* copies, order_today.py moved aside,
# the crontab line out, finance + portal restarted. Refused when a later kit has changed a file since (it is not at S1005's TO pin).
# The tables order_sysfinal / order_sysorder_push / order_sysorder_act stay: the old files never read them.
# A softer off: the setting sysorder.on = 0 (nothing drawn, every door 409) -- no undo needed.
set -u
KIT="S1005_SYSTEM_ORDER_SCREENS"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; PPORT="${PPORT:-8099}"; PSVC="${PSVC:-clinic-portal}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; CRONTAB="${CRONTAB:-crontab}"
FILES=("finance/order_flow.py 0ee59a55" "finance/darpan_kal.py 52b55b93" "finance/darpan_kal.html be840dbf"
       "finance/finance_ui/finance_approvals.html a1a855bb" "finance/sanjeevni_approvals.py e194c0bb" "portal/portal.py 4bb0b96a")
NEWF="finance/order_today.py"; STAMP="$(date +%Y%m%d_%H%M%S)"
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
for e in "${FILES[@]}" "$NEWF x"; do n="${e%% *}"; cur=$(m5 "$ROOT/$n"); [ -z "$cur" ] && [ "$n" = "$NEWF" ] && continue
  [ "$cur" = "$(to_of "$n")" ] || { echo "!! $ROOT/$n is $(echo "$cur" | cut -c1-8), not S1005's -- a later change. STOP, nothing undone. Tell Claude."; exit 1; }; done
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; [ -f "$ROOT/$n.bak_S1005_$fr" ] && [ "$(m5 "$ROOT/$n.bak_S1005_$fr" | cut -c1-8)" = "$fr" ] || { echo "!! the backup of $n is missing - STOP, nothing undone. Tell Claude."; exit 1; }; done
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; T="$ROOT/$(dirname "$n")/.$(basename "$n").u1005"
  \cp -p "$ROOT/$n.bak_S1005_$fr" "$T" && mv -f "$T" "$ROOT/$n" || { echo "!! could not put back $n - send a photo of this screen to Claude."; exit 1; }; done
[ -f "$ROOT/$NEWF" ] && mv -f "$ROOT/$NEWF" "$ROOT/$NEWF.removed_S1005_$STAMP"
"$CRONTAB" -l 2>/dev/null | grep -v '# S1005_ORDER_PUSH' | "$CRONTAB" -
"$SYSTEMCTL" restart "$FSVC"; "$SYSTEMCTL" restart "$PSVC"
h1=$(wait200 "$FIN_PORT" /finance/healthz); h2=$(wait200 "$PPORT" /portal/health)
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; echo "   $n $(m5 "$ROOT/$n" | cut -c1-8) (expected $fr)"; done
[ "$h1" = 200 ] && [ "$h2" = 200 ] || { echo "!! UNDONE but finance $h1, portal $h2 - send a photo of this screen to Claude."; exit 1; }
echo "$KIT: UNDONE (finance $h1, portal $h2; his page, Darpan's tab, the Hub and the portal as before; the crontab line out)"
