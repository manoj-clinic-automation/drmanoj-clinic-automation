#!/bin/bash
# undo_s1080.sh · kit S1080_DUTY_FROM_FLOW -- aaj_seed.py back from its .bak_S1080_ copy, the crontab line out, order_flow_due.py moved
# aside, finance restarted. The duty map goes back to v28 only by a publish (DUTY_MAP_v28.json in this kit -> claude_code_briefs/DUTY_MAP.json).
# Refused when a later kit has changed aaj_seed.py since (it is not at S1080's TO pin). The table order_flow_due stays (nothing else writes it).
set -u
KIT="S1080_DUTY_FROM_FLOW"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVCS=(clinic-finance); CRONTAB="${CRONTAB:-crontab}"
TAG="# S1080_DUTY_FROM_FLOW"; N="finance/aaj_seed.py"; FR="0b29d6bd"; NEWF="$ROOT/finance/order_flow_due.py"
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
cur=$(m5 "$ROOT/$N"); [ "$cur" = "$(to_of "$N")" ] || { echo "!! $ROOT/$N is $(echo "$cur" | cut -c1-8), not S1080's -- a later change. STOP, nothing undone. Tell Claude."; exit 1; }
B="$ROOT/$N.bak_S1080_$FR"; [ -f "$B" ] && [ "$(m5 "$B" | cut -c1-8)" = "$FR" ] || { echo "!! the backup of $N is missing - STOP, nothing undone. Tell Claude."; exit 1; }
"$CRONTAB" -l > /tmp/s1080_undo_cron 2>/dev/null && [ -s /tmp/s1080_undo_cron ] || { echo "!! the crontab could not be read - STOP, nothing undone."; exit 1; }
grep -v -F -- "$TAG" /tmp/s1080_undo_cron > /tmp/s1080_undo_cron2; "$CRONTAB" - < /tmp/s1080_undo_cron2 || { echo "!! the crontab could not be written - STOP."; exit 1; }
rm -f /tmp/s1080_undo_cron /tmp/s1080_undo_cron2
T="$ROOT/finance/.aaj_seed.py.u1080"; \cp -p "$B" "$T" && mv -f "$T" "$ROOT/$N" || { echo "!! could not put back $N - send a photo of this screen to Claude."; exit 1; }
[ -f "$NEWF" ] && mv -f "$NEWF" "$NEWF.undone_S1080_$(date +%Y%m%d_%H%M%S)"
for s in "${SVCS[@]}"; do "$SYSTEMCTL" restart "$s"; done
h1=$(wait200 8106 /finance/healthz)
echo "   $N $(m5 "$ROOT/$N" | cut -c1-8) (expected $FR); crontab lines $TAG: $("$CRONTAB" -l 2>/dev/null | grep -c -F -- "$TAG")"
[ "$h1" = 200 ] || { echo "!! UNDONE but finance $h1 - send a photo of this screen to Claude."; exit 1; }
echo "$KIT: UNDONE (finance $h1). Publish the kit's DUTY_MAP_v28.json as claude_code_briefs/DUTY_MAP.json to bring the old counts back."
