#!/bin/bash
# undo_s984.sh -- puts Darpan's card back to its S982 files (1bc7c7df / 679643d8). Writes nothing to the database.
set -u; ROOT="${ROOT:-/root}"; FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; KDIR="$(cd "$(dirname "$0")" && pwd)"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; FIN_PORT="${FIN_PORT:-8106}"
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
fhz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD /finance/healthz; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$FIN_PORT/finance/healthz"; fi; }
mkdir "$LOCK" 2>/dev/null || { echo "!! another build holds the lock $LOCK - nothing changed. Run it again in five minutes."; exit 3; }
echo "undo_s984 $(date '+%F %T')" > "$LOCK/owner"; trap 'rm -f "$LOCK/owner"; rmdir "$LOCK" 2>/dev/null' EXIT
P=("finance/darpan_app.py 1bc7c7df4b689268d197226f1d1a2a1c" "finance/darpan_card.html 679643d8a8f99465213a4843c2da00f1")
TODO=()
for e in "${P[@]}"; do n="${e% *}"; fr="${e#* }"; f="$ROOT/$n"; b="$f.bak_S984_${fr:0:8}"
  to=$(awk -v f="$n" '$2==f{print $1}' "$KDIR/TO_PINS.md5")
  if [ "$(m5 "$f")" = "$fr" ]; then echo "   $n is already the old file (${fr:0:8})"; continue; fi
  [ "$(m5 "$f")" = "$to" ] || { echo "!! $n is $(m5 "$f" | cut -c1-8), not this kit's ${to:0:8} - a later kit changed it; NOT undone. Tell Claude."; exit 1; }
  [ "$(m5 "$b")" = "$fr" ] || { echo "!! the backup $b is missing or not the old file - nothing changed. Tell Claude."; exit 1; }
  TODO+=("$e"); done
[ "${#TODO[@]}" -gt 0 ] || { echo "S984 already undone - nothing changed."; exit 0; }
for e in "${TODO[@]}"; do n="${e% *}"; fr="${e#* }"; \cp -p "$ROOT/$n.bak_S984_${fr:0:8}" "$ROOT/$n"; echo "   $n back to $(m5 "$ROOT/$n" | cut -c1-8)"; done
"$SYSTEMCTL" restart "$FSVC" || { echo "!! restart failed - send a photo of this screen to Claude."; exit 1; }
h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(fhz); [ "$h" = 200 ] && break; done
[ "$h" = 200 ] && echo "S984 UNDONE - $FSVC restarted, finance healthz 200." || { echo "!! files put back but finance healthz $h - send a photo of this screen to Claude."; exit 1; }
