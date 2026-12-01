#!/bin/bash
# undo_s1037.sh · kit S1037_BWS_BANNER -- purchase_statement.py back from its .bak_S1037_* copy, finance restarted. Refused after a later change.
set -u
KIT="S1037_BWS_BANNER"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
n="finance/purchase_statement.py"; fr="0c0db85e"
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
[ "$(m5 "$ROOT/$n")" = "$(awk -v f="$n" '$2==f{print $1}' "$KDIR/TO_PINS.md5")" ] || { echo "!! $ROOT/$n is not S1037's -- a later change. STOP, nothing undone. Tell Claude."; exit 1; }
B="$ROOT/$n.bak_S1037_$fr"; [ -f "$B" ] && [ "$(m5 "$B" | cut -c1-8)" = "$fr" ] || { echo "!! the backup is missing - STOP, nothing undone. Tell Claude."; exit 1; }
T="$ROOT/finance/.purchase_statement.py.u1037"; \cp -p "$B" "$T" && mv -f "$T" "$ROOT/$n" || { echo "!! could not put it back - send a photo of this screen to Claude."; exit 1; }
"$SYSTEMCTL" restart "$FSVC"; h1=$(wait200 "$FIN_PORT" /finance/healthz)
[ "$h1" = 200 ] || { echo "!! UNDONE but finance $h1 - send a photo of this screen to Claude."; exit 1; }
echo "$KIT: UNDONE (finance $h1)"
