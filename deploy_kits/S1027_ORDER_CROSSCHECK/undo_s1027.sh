#!/bin/bash
# undo_s1027.sh · kit S1027_ORDER_CROSSCHECK -- the settings back (only the values S1027 set that nobody changed since; audited), the six
# files back from their .bak_S1027_* copies, order_road.py removed, finance restarted. Refused while today's OK is in (reception's cards
# would lose Darpan's list) and when a later kit has changed a file since (it is not at S1027's TO pin). The table order_day_road stays
# (read by nothing once the files are back).
set -u
KIT="S1027_ORDER_CROSSCHECK"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
VPY="${VPY:-/root/wa/venv/bin/python3}"; LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
FILES=("finance/order_sheet.py c2d599d3" "finance/order_d1053.py 9d65cf0a" "finance/order_today.py 34a09f4e" "finance/darpan_kal.py 9c0941a9"
       "finance/darpan_kal.html fa6743d3" "finance/order_rules.py f7ed7113" "finance/order_road.py NEW")
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
for e in "${FILES[@]}"; do n="${e%% *}"; cur=$(m5 "$ROOT/$n")
  [ "$cur" = "$(to_of "$n")" ] || { echo "!! $ROOT/$n is $(echo "$cur" | cut -c1-8), not S1027's -- a later change. STOP, nothing undone. Tell Claude."; exit 1; }; done
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; [ "$fr" = NEW ] && continue; B="$ROOT/$n.bak_S1027_$fr"
  [ -f "$B" ] && [ "$(m5 "$B" | cut -c1-8)" = "$fr" ] || { echo "!! the backup of $n is missing - STOP, nothing undone. Tell Claude."; exit 1; }; done
U=$(cd "$ROOT/finance" && PYTHONDONTWRITEBYTECODE=1 ORDER_PUSH_NONE=1 timeout 300 "$VPY" -W ignore -B "$KDIR/s1027_tool.py" unset "$LIVE_DB" 2>&1 | tail -1)
case "$U" in "S1027 unset: "*) echo "   $U";; *) echo "!! $U - STOP, files untouched."; exit 1;; esac
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"
  if [ "$fr" = NEW ]; then rm -f "$ROOT/$n"; continue; fi
  T="$ROOT/$(dirname "$n")/.$(basename "$n").u1027"
  \cp -p "$ROOT/$n.bak_S1027_$fr" "$T" && mv -f "$T" "$ROOT/$n" || { echo "!! could not put back $n - send a photo of this screen to Claude."; exit 1; }; done
"$SYSTEMCTL" restart "$FSVC"
h1=$(wait200 "$FIN_PORT" /finance/healthz)
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; echo "   $n $( [ -e "$ROOT/$n" ] && m5 "$ROOT/$n" | cut -c1-8 || echo gone) (expected $( [ "$fr" = NEW ] && echo gone || echo "$fr"))"; done
[ "$h1" = 200 ] || { echo "!! UNDONE but finance $h1 - send a photo of this screen to Claude."; exit 1; }
echo "$KIT: UNDONE (finance $h1; the system's order is a comparison again, Darpan's Orthotic card back)"
