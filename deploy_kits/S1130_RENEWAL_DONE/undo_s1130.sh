#!/bin/bash
# undo_s1130.sh · kit S1130_RENEWAL_DONE -- renewals_one.py back from renewals_one.py.bak_S1130_a0b155f1 (S890); the scan app restarted.
# The two tables S1130 made (renewal_done, renewal_paper) and the paper files under uploads/renewals stay -- the old file never reads them;
# every Done already tapped stands (its rows were closed and opened by renew_item, as 'Mark renewed' does). Refused when a later kit has
# changed renewals_one.py since.
set -u
KIT="S1130_RENEWAL_DONE"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; APY="${APY:-/usr/bin/python3}"
FILES=("assetapp/renewals_one.py a0b155f1")
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
mkdir "$LOCK" 2>/dev/null || { echo "!! another build holds the lock $LOCK - nothing undone. Run it again in five minutes."; exit 3; }
echo "$KIT undo $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; trap 'rm -f "$LOCK/owner"; rmdir "$LOCK" 2>/dev/null' EXIT
for e in "${FILES[@]}"; do n="${e%% *}"; cur=$(m5 "$ROOT/$n")
  [ "$cur" = "$(to_of "$n")" ] || { echo "!! $ROOT/$n is $(echo "$cur" | cut -c1-8), not S1130's -- a later change. STOP, nothing undone. Tell Claude."; exit 1; }; done
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; [ -f "$ROOT/$n.bak_S1130_$fr" ] && [ "$(m5 "$ROOT/$n.bak_S1130_$fr" | cut -c1-8)" = "$fr" ] || { echo "!! the backup of $n is missing - STOP, nothing undone. Tell Claude."; exit 1; }; done
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; T="$ROOT/$(dirname "$n")/.$(basename "$n").u1130"
  \cp -p "$ROOT/$n.bak_S1130_$fr" "$T" && mv -f "$T" "$ROOT/$n" || { echo "!! could not put back $n - send a photo of this screen to Claude."; exit 1; }; done
"$SYSTEMCTL" restart "$ASVC"
h2=$(wait200 "$A_PORT" /healthz)
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; echo "   $n $(m5 "$ROOT/$n" | cut -c1-8) (expected $fr)"; done
[ "$h2" = 200 ] || { echo "!! UNDONE but scan app $h2 - send a photo of this screen to Claude."; exit 1; }
echo "$KIT: UNDONE (scan app $h2)"
