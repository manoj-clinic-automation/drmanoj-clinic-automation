#!/bin/bash
# undo_s1017.sh · kit S1017_RETURNS_PICKED -- the six files back from their .bak_S1017_* copies, finance and the scan app restarted. Refused
# when a later kit has changed a file since (it is not at S1017's TO pin). Part 2's columns of preturn, its settings and any s740_own row of
# source 'slip' stay: the old files read them as before (an own row of source 'slip' then shows as an owner's return on S740's lists).
# A softer off for the month rule alone: the setting preturn.month_rule = A (S740's hold back, no restart).
set -u
KIT="S1017_RETURNS_PICKED"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"
FILES=("finance/purchase_return.py 5357922d" "finance/scan_register.py f1c09a41" "finance/amir_day.py 1a12d412" "finance/purchase_app.py 4d6caf98"
       "finance/voucher_scan.py 9c5ff7ef" "assetapp/claude_reader.py 12c9d6c8")
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
mkdir "$LOCK" 2>/dev/null || { echo "!! another build holds the lock $LOCK - nothing undone. Run it again in five minutes."; exit 3; }
echo "$KIT undo $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; trap 'rm -f "$LOCK/owner"; rmdir "$LOCK" 2>/dev/null' EXIT
for e in "${FILES[@]}"; do n="${e%% *}"; cur=$(m5 "$ROOT/$n")
  [ "$cur" = "$(to_of "$n")" ] || { echo "!! $ROOT/$n is $(echo "$cur" | cut -c1-8), not S1017's -- a later change. STOP, nothing undone. Tell Claude."; exit 1; }; done
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; [ -f "$ROOT/$n.bak_S1017_$fr" ] && [ "$(m5 "$ROOT/$n.bak_S1017_$fr" | cut -c1-8)" = "$fr" ] || { echo "!! the backup of $n is missing - STOP, nothing undone. Tell Claude."; exit 1; }; done
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; T="$ROOT/$(dirname "$n")/.$(basename "$n").u1017"
  \cp -p "$ROOT/$n.bak_S1017_$fr" "$T" && mv -f "$T" "$ROOT/$n" || { echo "!! could not put back $n - send a photo of this screen to Claude."; exit 1; }; done
"$SYSTEMCTL" restart "$FSVC"; "$SYSTEMCTL" restart "$ASVC"
h1=$(wait200 "$FIN_PORT" /finance/healthz); h2=$(wait200 "$A_PORT" /healthz)
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; echo "   $n $(m5 "$ROOT/$n" | cut -c1-8) (expected $fr)"; done
[ "$h1" = 200 ] && [ "$h2" = 200 ] || { echo "!! UNDONE but finance $h1 / scan app $h2 - send a photo of this screen to Claude."; exit 1; }
echo "$KIT: UNDONE (finance $h1, scan app $h2; part 1 of the returns as before)"
