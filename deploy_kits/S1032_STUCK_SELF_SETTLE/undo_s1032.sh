#!/bin/bash
# undo_s1032.sh · kit S1032_STUCK_SELF_SETTLE -- the three files back from their .bak_S1032_* copies, xray_settle.py taken out (kept beside
# as xray_settle.py.undone_S1032_<time>, never deleted), the crontab line # S1032_XRAY_SETTLE removed, the health leg out with the legs
# file, finance restarted. Refused when a later kit has changed a file since (it is not at S1032's TO pin). The small table xray_settle
# and anything it settled stay (a filing it marked filed is a real filed photo); without this kit nothing reads xray_settle.
set -u
KIT="S1032_STUCK_SELF_SETTLE"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; CRONTAB="${CRONTAB:-crontab}"
FILES=("finance/records.py 8acfc3fe" "finance/records_drive.py 83a7171f" "finance/freshness_legs.json 3f58fdaa")
NEWF="finance/xray_settle.py"; TAG="# S1032_XRAY_SETTLE"; STAMP="$(date +%Y%m%d_%H%M%S)"
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
mkdir "$LOCK" 2>/dev/null || { echo "!! another build holds the lock $LOCK - nothing undone. Run it again in five minutes."; exit 3; }
CT="$(mktemp "${TMPW:-/tmp}/s1032undo.XXXXXX")"
echo "$KIT undo $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; trap 'rm -f "$LOCK/owner" "$CT" "$CT.want"; rmdir "$LOCK" 2>/dev/null' EXIT
for e in "${FILES[@]}" "$NEWF x"; do n="${e%% *}"; cur=$(m5 "$ROOT/$n")
  [ "$cur" = "$(to_of "$n")" ] || { echo "!! $ROOT/$n is $(echo "$cur" | cut -c1-8), not S1032's -- a later change. STOP, nothing undone. Tell Claude."; exit 1; }; done
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; [ -f "$ROOT/$n.bak_S1032_$fr" ] && [ "$(m5 "$ROOT/$n.bak_S1032_$fr" | cut -c1-8)" = "$fr" ] || { echo "!! the backup of $n is missing - STOP, nothing undone. Tell Claude."; exit 1; }; done
"$CRONTAB" -l > "$CT" 2>/dev/null && [ -s "$CT" ] || { echo "!! root's crontab could not be read - STOP, nothing undone. Tell Claude."; exit 1; }
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; T="$ROOT/$(dirname "$n")/.$(basename "$n").u1032"
  \cp -p "$ROOT/$n.bak_S1032_$fr" "$T" && mv -f "$T" "$ROOT/$n" || { echo "!! could not put back $n - send a photo of this screen to Claude."; exit 1; }; done
mv -f "$ROOT/$NEWF" "$ROOT/$NEWF.undone_S1032_$STAMP" || { echo "!! could not take out $NEWF - send a photo of this screen to Claude."; exit 1; }
grep -v -F -- "$TAG" "$CT" > "$CT.want"
if [ "$(wc -l < "$CT.want")" != "$(wc -l < "$CT")" ]; then
  "$CRONTAB" - < "$CT.want" || { echo "!! the crontab could not be written - send a photo of this screen to Claude."; exit 1; }
fi
[ "$("$CRONTAB" -l 2>/dev/null | grep -c -F -- "$TAG")" = 0 ] || { echo "!! the crontab line is still there - send a photo of this screen to Claude."; exit 1; }
"$SYSTEMCTL" restart "$FSVC"
h1=$(wait200 "$FIN_PORT" /finance/healthz)
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; echo "   $n $(m5 "$ROOT/$n" | cut -c1-8) (expected $fr)"; done
[ "$h1" = 200 ] || { echo "!! UNDONE but finance $h1 - send a photo of this screen to Claude."; exit 1; }
echo "$KIT: UNDONE (finance $h1; stuck filings as S1031 left them; the crontab line out; xray_settle.py kept aside as $NEWF.undone_S1032_$STAMP)"
