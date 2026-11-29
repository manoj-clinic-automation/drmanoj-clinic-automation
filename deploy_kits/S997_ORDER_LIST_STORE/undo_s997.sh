#!/bin/bash
# undo_s997.sh -- puts order_rules.py (c7e335f3) and order_track.py (aa39daf7) back to their files before S997. The tables
# order_optional and order_proposal_edit and the setting order.s997 stay: the old files never read them, and order_proposal itself was
# never altered. (To switch S997 off without the files: order.s997=0.)
set -u; ROOT="${ROOT:-/root}"; FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; KDIR="$(cd "$(dirname "$0")" && pwd)"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; FIN_PORT="${FIN_PORT:-8106}"
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
fhz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD /finance/healthz; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$FIN_PORT/finance/healthz"; fi; }
mkdir "$LOCK" 2>/dev/null || { echo "!! another build holds the lock $LOCK - nothing changed. Run it again in five minutes."; exit 3; }
echo "undo_s997 $(date '+%F %T')" > "$LOCK/owner"; trap 'rm -f "$LOCK/owner"; rmdir "$LOCK" 2>/dev/null' EXIT
FILES=("finance/order_rules.py c7e335f36f2f682ea6638831df29b964" "finance/order_track.py aa39daf7dac0c02f1a9099ce00bf09ab")
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; f="$ROOT/$n"; b="$f.bak_S997_${fr:0:8}"
  to=$(awk -v f="$n" '$2==f{print $1}' "$KDIR/TO_PINS.md5")
  if [ "$(m5 "$f")" != "$fr" ]; then
    [ "$(m5 "$f")" = "$to" ] || { echo "!! $n is $(m5 "$f" | cut -c1-8), not this kit's ${to:0:8} - a later kit changed it; NOTHING undone. Tell Claude."; exit 1; }
    [ "$(m5 "$b")" = "$fr" ] || { echo "!! the backup $b is missing or not the old file - NOTHING undone. Tell Claude."; exit 1; }
  fi; done
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; f="$ROOT/$n"; b="$f.bak_S997_${fr:0:8}"
  if [ "$(m5 "$f")" = "$fr" ]; then echo "   $n is already the old file (${fr:0:8})"
  else t="$(dirname "$f")/.$(basename "$f").s997u"; { \cp -p "$b" "$t" && mv -f "$t" "$f"; } || { rm -f "$t"; echo "!! could not put $n back - send a photo of this screen to Claude."; exit 1; }
    echo "   $n back to $(m5 "$f" | cut -c1-8)"; fi; done
"$SYSTEMCTL" restart "$FSVC" || { echo "!! restart failed - send a photo of this screen to Claude."; exit 1; }
h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(fhz); [ "$h" = 200 ] && break; done
[ "$h" = 200 ] && echo "S997 UNDONE - $FSVC restarted, finance healthz 200" || { echo "!! files put back but finance healthz $h - send a photo of this screen to Claude."; exit 1; }
