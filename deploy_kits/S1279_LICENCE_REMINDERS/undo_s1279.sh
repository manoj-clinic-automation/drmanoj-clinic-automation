#!/bin/bash
# undo_s1279.sh · kit S1279_LICENCE_REMINDERS -- the cron line # S1279_LICENCE_WA out, licence_wa.py taken out (renamed .off_), licences.py
# back from its .bak_S1279_4616e064; the scan app restarted. The table lic_plan stays (harmless, unread); the data step's changes stay
# (Nagar Nigam due 30 June, the fire refills' 30 days, the indemnity vendors, the paramedic line's name: all ordinary values the pages
# edit); the database as before the kit is assets.db.bak_S1279_<stamp> if ever wanted. Refused when a later kit changed a file since.
set -u
KIT="S1279_LICENCE_REMINDERS"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; APY="${APY:-/usr/bin/python3}"; CRON="${CRONTAB_CMD:-crontab}"
ADB="${ADB:-$ROOT/assetapp/assets.db}"
FILES=("assetapp/licences.py 4616e064")
NEWF=("assetapp/licence_wa.py")
STAMP="$(date +%Y%m%d_%H%M%S)"
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
mkdir "$LOCK" 2>/dev/null || { echo "!! another build holds the lock $LOCK - nothing undone. Run it again in five minutes."; exit 3; }
echo "$KIT undo $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; trap 'rm -f "$LOCK/owner"; rmdir "$LOCK" 2>/dev/null' EXIT
for e in "${FILES[@]}" "${NEWF[@]}"; do n="${e%% *}"; cur=$(m5 "$ROOT/$n")
  [ "$cur" = "$(to_of "$n")" ] || { echo "!! $ROOT/$n is $(echo "$cur" | cut -c1-8), not S1279's -- a later change. STOP, nothing undone. Tell Claude."; exit 1; }; done
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; [ -f "$ROOT/$n.bak_S1279_$fr" ] && [ "$(m5 "$ROOT/$n.bak_S1279_$fr" | cut -c1-8)" = "$fr" ] || { echo "!! the backup of $n is missing - STOP, nothing undone. Tell Claude."; exit 1; }; done
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; T="$ROOT/$(dirname "$n")/.$(basename "$n").u1279"
  \cp -p "$ROOT/$n.bak_S1279_$fr" "$T" && mv -f "$T" "$ROOT/$n" || { echo "!! could not put back $n - send a photo of this screen to Claude."; exit 1; }; done
for n in "${NEWF[@]}"; do mv -f "$ROOT/$n" "$ROOT/$n.off_S1279_$STAMP" || { echo "!! could not take out $n - send a photo of this screen to Claude."; exit 1; }; done
T=$(mktemp); $CRON -l 2>/dev/null | grep -vF "# S1279_LICENCE_WA" > "$T"; if [ -s "$T" ]; then $CRON "$T" && echo "   the cron line taken out"; else echo "   !! the cron table would be empty without the line - left as it is; tell Claude"; fi; rm -f "$T"
"$SYSTEMCTL" restart "$ASVC"
h2=$(wait200 "$A_PORT" /healthz)
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; echo "   $n $(m5 "$ROOT/$n" | cut -c1-8) (expected $fr)"; done
for n in "${NEWF[@]}"; do echo "   $n $([ -f "$ROOT/$n" ] && echo 'STILL THERE' || echo 'taken out')"; done
[ "$h2" = 200 ] || { echo "!! UNDONE but scan app $h2 - send a photo of this screen to Claude."; exit 1; }
echo "$KIT: UNDONE (scan app $h2)"
