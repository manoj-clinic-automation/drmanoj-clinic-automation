#!/bin/bash
# undo_s1025.sh · kit S1025_XRAY_TRUTH -- the six files back from their .bak_S1025_* copies, xray_match.py taken out (kept beside as
# xray_match.py.undone_S1025_<time>, never deleted), the crontab line # S1025_XRAY_MATCH removed, the health leg out with the legs file,
# finance restarted. Refused when a later
# kit has changed a file since (it is not at S1025's TO pin). The two small tables (xray_day_state, xray_replan) stay: nothing reads
# xray_replan without this kit, and the duty map reads xray_day_state -- once stale it adds the old two-day rule by itself.
set -u
KIT="S1025_XRAY_TRUTH"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; CRONTAB="${CRONTAB:-crontab}"
FILES=("finance/records.py b335b03b" "finance/check_screens.py 45b5269d" "finance/slip_log.py ad871a14" "finance/clinic_lists.py d9f0d29b"
       "finance/xray_photo_nudge.py 20823798" "finance/xray_noslip.py b5f2c2c8" "finance/freshness_legs.json 21dd3539")
NEWF="finance/xray_match.py"; TAG="# S1025_XRAY_MATCH"; STAMP="$(date +%Y%m%d_%H%M%S)"
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
mkdir "$LOCK" 2>/dev/null || { echo "!! another build holds the lock $LOCK - nothing undone. Run it again in five minutes."; exit 3; }
CT="$(mktemp "${TMPW:-/tmp}/s1025undo.XXXXXX")"
echo "$KIT undo $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; trap 'rm -f "$LOCK/owner" "$CT" "$CT.want"; rmdir "$LOCK" 2>/dev/null' EXIT
for e in "${FILES[@]}" "$NEWF x"; do n="${e%% *}"; cur=$(m5 "$ROOT/$n")
  [ "$cur" = "$(to_of "$n")" ] || { echo "!! $ROOT/$n is $(echo "$cur" | cut -c1-8), not S1025's -- a later change. STOP, nothing undone. Tell Claude."; exit 1; }; done
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; [ -f "$ROOT/$n.bak_S1025_$fr" ] && [ "$(m5 "$ROOT/$n.bak_S1025_$fr" | cut -c1-8)" = "$fr" ] || { echo "!! the backup of $n is missing - STOP, nothing undone. Tell Claude."; exit 1; }; done
"$CRONTAB" -l > "$CT" 2>/dev/null && [ -s "$CT" ] || { echo "!! root's crontab could not be read - STOP, nothing undone. Tell Claude."; exit 1; }
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; T="$ROOT/$(dirname "$n")/.$(basename "$n").u1025"
  \cp -p "$ROOT/$n.bak_S1025_$fr" "$T" && mv -f "$T" "$ROOT/$n" || { echo "!! could not put back $n - send a photo of this screen to Claude."; exit 1; }; done
mv -f "$ROOT/$NEWF" "$ROOT/$NEWF.undone_S1025_$STAMP" || { echo "!! could not take out $NEWF - send a photo of this screen to Claude."; exit 1; }
grep -v -F -- "$TAG" "$CT" > "$CT.want"
if [ "$(wc -l < "$CT.want")" != "$(wc -l < "$CT")" ]; then
  "$CRONTAB" - < "$CT.want" || { echo "!! the crontab could not be written - send a photo of this screen to Claude."; exit 1; }
fi
[ "$("$CRONTAB" -l 2>/dev/null | grep -c -F -- "$TAG")" = 0 ] || { echo "!! the crontab line is still there - send a photo of this screen to Claude."; exit 1; }
"$SYSTEMCTL" restart "$FSVC"
h1=$(wait200 "$FIN_PORT" /finance/healthz)
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; echo "   $n $(m5 "$ROOT/$n" | cut -c1-8) (expected $fr)"; done
[ "$h1" = 200 ] || { echo "!! UNDONE but finance $h1 - send a photo of this screen to Claude."; exit 1; }
echo "$KIT: UNDONE (finance $h1; the X-ray rules as before; the crontab line out; xray_match.py kept aside as $NEWF.undone_S1025_$STAMP)"
