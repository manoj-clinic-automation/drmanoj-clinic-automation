#!/bin/bash
# undo_s991.sh -- puts purchase_app.py back to its file before S991 (12d7516b) and every line S991 moved back where it was (s991_fix
# rows marked undone). The table s991_fix stays: the old file never reads it.
set -u; ROOT="${ROOT:-/root}"; FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; KDIR="$(cd "$(dirname "$0")" && pwd)"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; FIN_PORT="${FIN_PORT:-8106}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
fhz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD /finance/healthz; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$FIN_PORT/finance/healthz"; fi; }
mkdir "$LOCK" 2>/dev/null || { echo "!! another build holds the lock $LOCK - nothing changed. Run it again in five minutes."; exit 3; }
echo "undo_s991 $(date '+%F %T')" > "$LOCK/owner"; trap 'rm -f "$LOCK/owner"; rmdir "$LOCK" 2>/dev/null' EXIT
n="finance/purchase_app.py"; fr="12d7516b43e2b3d2d07a68b055ce6adc"; f="$ROOT/$n"; b="$f.bak_S991_${fr:0:8}"
to=$(awk -v f="$n" '$2==f{print $1}' "$KDIR/TO_PINS.md5")
if [ "$(m5 "$f")" = "$fr" ]; then echo "   $n is already the old file (${fr:0:8})"
else
  [ "$(m5 "$f")" = "$to" ] || { echo "!! $n is $(m5 "$f" | cut -c1-8), not this kit's ${to:0:8} - a later kit changed it; NOT undone. Tell Claude."; exit 1; }
  [ "$(m5 "$b")" = "$fr" ] || { echo "!! the backup $b is missing or not the old file - nothing changed. Tell Claude."; exit 1; }
  \cp -p "$b" "$f"; echo "   $n back to $(m5 "$f" | cut -c1-8)"
fi
"$SYSTEMCTL" restart "$FSVC" || { echo "!! restart failed - send a photo of this screen to Claude."; exit 1; }
LB=$(cd /tmp && ASSETS_DB=/nonexistent/s991_assets.db timeout 300 "$VPY" -W ignore -B "$KDIR/live_s991.py" undo "$ROOT/finance" "$LIVE_DB" 2>&1 | tail -1)
h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(fhz); [ "$h" = 200 ] && break; done
case "$LB" in "S991 ok=1 "*) ;; *) echo "!! file put back, finance healthz $h, but the line was NOT put back - LINE NOT PUT BACK ($LB) - send a photo of this screen to Claude."; exit 1;; esac
[ "$h" = 200 ] && echo "S991 UNDONE - $FSVC restarted, finance healthz 200; $LB" || { echo "!! file put back ($LB) but finance healthz $h - send a photo of this screen to Claude."; exit 1; }
