#!/bin/bash
# undo_s994.sh -- puts order_rules.py back to its file before S994 (21e7cbee). The settings rows S994 brought stay: the old file never
# reads them. (To switch the fixes off without the file: order.s994=0.)
set -u; ROOT="${ROOT:-/root}"; FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; KDIR="$(cd "$(dirname "$0")" && pwd)"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; FIN_PORT="${FIN_PORT:-8106}"
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
fhz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD /finance/healthz; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$FIN_PORT/finance/healthz"; fi; }
mkdir "$LOCK" 2>/dev/null || { echo "!! another build holds the lock $LOCK - nothing changed. Run it again in five minutes."; exit 3; }
echo "undo_s994 $(date '+%F %T')" > "$LOCK/owner"; trap 'rm -f "$LOCK/owner"; rmdir "$LOCK" 2>/dev/null' EXIT
n="finance/order_rules.py"; fr="21e7cbee2041fd3aea0024f49a7d7f7a"; f="$ROOT/$n"; b="$f.bak_S994_${fr:0:8}"
to=$(awk -v f="$n" '$2==f{print $1}' "$KDIR/TO_PINS.md5")
if [ "$(m5 "$f")" = "$fr" ]; then echo "   $n is already the old file (${fr:0:8})"
else
  [ "$(m5 "$f")" = "$to" ] || { echo "!! $n is $(m5 "$f" | cut -c1-8), not this kit's ${to:0:8} - a later kit changed it; NOT undone. Tell Claude."; exit 1; }
  [ "$(m5 "$b")" = "$fr" ] || { echo "!! the backup $b is missing or not the old file - nothing changed. Tell Claude."; exit 1; }
  \cp -p "$b" "$f"; echo "   $n back to $(m5 "$f" | cut -c1-8)"
fi
"$SYSTEMCTL" restart "$FSVC" || { echo "!! restart failed - send a photo of this screen to Claude."; exit 1; }
h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(fhz); [ "$h" = 200 ] && break; done
[ "$h" = 200 ] && echo "S994 UNDONE - $FSVC restarted, finance healthz 200" || { echo "!! file put back but finance healthz $h - send a photo of this screen to Claude."; exit 1; }
