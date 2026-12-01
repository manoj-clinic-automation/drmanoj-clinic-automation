#!/bin/bash
# undo_s1026.sh · kit S1026_OPEN_AT_ITEM -- the five files back from their .bak_S1026_<from8> copies, finance + portal restarted. Refused when a
# later kit has changed any of them since (not at S1026's TO pin). Nothing else to undo: no table, no crontab line, no setting.
set -u
KIT="S1026_OPEN_AT_ITEM"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; PPORT="${PPORT:-8099}"; PSVC="${PSVC:-clinic-portal}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"
FILES=("finance/check_screens.py 2fafa5d4" "portal/portal.py 892d5b39" "finance/owner_console.py 55a3daa2"
       "finance/xray_photo_nudge.py c15d0f68" "finance/xray_day_messages.py 63073eef")
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
mkdir "$LOCK" 2>/dev/null || { echo "!! another build holds the lock $LOCK - nothing undone. Run it again in five minutes."; exit 3; }
echo "$KIT undo $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; trap 'rm -f "$LOCK/owner"; rmdir "$LOCK" 2>/dev/null' EXIT
for e in "${FILES[@]}"; do n="${e%% *}"; cur=$(m5 "$ROOT/$n")
  [ "$cur" = "$(to_of "$n")" ] || { echo "!! $ROOT/$n is $(echo "$cur" | cut -c1-8), not S1026's -- a later change. STOP, nothing undone. Tell Claude."; exit 1; }; done
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; [ -f "$ROOT/$n.bak_S1026_$fr" ] && [ "$(m5 "$ROOT/$n.bak_S1026_$fr" | cut -c1-8)" = "$fr" ] || { echo "!! the backup of $n is missing - STOP, nothing undone. Tell Claude."; exit 1; }; done
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; T="$ROOT/$(dirname "$n")/.$(basename "$n").u1026"
  \cp -p "$ROOT/$n.bak_S1026_$fr" "$T" && mv -f "$T" "$ROOT/$n" || { echo "!! could not put back $n - send a photo of this screen to Claude."; exit 1; }; done
BAD=""; for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$fr" ] || BAD="$BAD $n"; done
[ -z "$BAD" ] || echo "!! not every file is back at its old version:$BAD -- the services are restarted anyway; send a photo of this screen to Claude."
"$SYSTEMCTL" restart "$FSVC"; "$SYSTEMCTL" restart "$PSVC"
h1=$(wait200 "$FIN_PORT" /finance/healthz); h2=$(wait200 "$PPORT" /portal/health)
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; echo "   $n $(m5 "$ROOT/$n" | cut -c1-8) (expected $fr)"; done
[ -z "$BAD" ] && [ "$h1" = 200 ] && [ "$h2" = 200 ] || { echo "!! UNDONE but finance $h1, portal $h2 - send a photo of this screen to Claude."; exit 1; }
echo "$KIT: UNDONE (finance $h1, portal $h2; the links open the pages as before, no bar on the portal home)"
