#!/bin/bash
# undo_s1102.sh · kit S1102_ORDER_DAY_WATCH -- the crontab line out; darpan_kal.py / .html back from their .bak_S1102_* copies;
# order_day_watch.py set aside as order_day_watch.py.undone_S1102 (its table order_day_watch and four settings stay; nothing reads them);
# finance restarted. Refused when a later kit has changed a file since.
set -u
KIT="S1102_ORDER_DAY_WATCH"; TAG="# S1102_ORDER_DAY_WATCH"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; CRONTAB="${CRONTAB:-crontab}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVCS=(clinic-finance)
NB="$ROOT/finance/order_day_watch.py"
FILES=("finance/darpan_kal.py bc6224d6" "finance/darpan_kal.html ec2e458b")
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
[ "$(m5 "$NB")" = "$(to_of finance/order_day_watch.py)" ] || { echo "!! $NB is not S1102's (or not there) -- STOP, nothing undone. Tell Claude."; exit 1; }
for e in "${FILES[@]}"; do n="${e%% *}"; cur=$(m5 "$ROOT/$n")
  [ "$cur" = "$(to_of "$n")" ] || { echo "!! $ROOT/$n is $(echo "$cur" | cut -c1-8), not S1102's -- a later change. STOP, nothing undone. Tell Claude."; exit 1; }; done
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; B="$ROOT/$n.bak_S1102_$fr"
  [ -f "$B" ] && [ "$(m5 "$B" | cut -c1-8)" = "$fr" ] || { echo "!! the backup of $n is missing - STOP, nothing undone. Tell Claude."; exit 1; }; done
T=$(mktemp); "$CRONTAB" -l > "$T" 2>/dev/null && [ -s "$T" ] || { echo "!! the crontab could not be read - nothing undone."; rm -f "$T"; exit 1; }
grep -v -F -- "$TAG" "$T" > "$T.want"; "$CRONTAB" - < "$T.want" || { echo "!! the crontab could not be written - nothing undone."; exit 1; }
rm -f "$T" "$T.want"
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; U="$ROOT/$(dirname "$n")/.$(basename "$n").u1102"
  \cp -p "$ROOT/$n.bak_S1102_$fr" "$U" && mv -f "$U" "$ROOT/$n" || { echo "!! could not put back $n - send a photo of this screen to Claude."; exit 1; }; done
mv -f "$NB" "$NB.undone_S1102"
for s in "${SVCS[@]}"; do "$SYSTEMCTL" restart "$s"; done
h1=$(wait200 8106 /finance/healthz)
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; echo "   $n $(m5 "$ROOT/$n" | cut -c1-8) (expected $fr)"; done
echo "   crontab $TAG lines: $("$CRONTAB" -l 2>/dev/null | grep -c -F -- "$TAG") · order_day_watch.py $( [ -f "$NB" ] && echo 'STILL THERE' || echo 'set aside')"
[ "$h1" = 200 ] || { echo "!! UNDONE but finance $h1 - send a photo of this screen to Claude."; exit 1; }
echo "$KIT: UNDONE (finance $h1)"
