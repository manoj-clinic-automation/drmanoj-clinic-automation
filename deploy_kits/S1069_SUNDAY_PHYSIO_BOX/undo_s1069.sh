#!/bin/bash
# undo_s1069.sh · kit S1069_SUNDAY_PHYSIO_BOX -- clinic_register.py back from its .bak_S1069_7a3a0eb7 copy, the setting physio_book.sunday_alone_from
# removed if S1069 laid it, finance restarted. Refused when a later kit has changed the file since (not at S1069's TO pin). Physio figures already
# written in the box stay, under their own dates (nothing deleted).
set -u
KIT="S1069_SUNDAY_PHYSIO_BOX"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; DBF="${DBF:-/root/finance/finance.db}"
VPY="${VPY:-/root/wa/venv/bin/python3}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
FILES=("finance/clinic_register.py 7a3a0eb7")
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
mkdir "$LOCK" 2>/dev/null || { echo "!! another build holds the lock $LOCK - nothing undone. Run it again in five minutes."; exit 3; }
echo "$KIT undo $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; trap 'rm -f "$LOCK/owner"; rmdir "$LOCK" 2>/dev/null' EXIT
for e in "${FILES[@]}"; do n="${e%% *}"; cur=$(m5 "$ROOT/$n")
  [ "$cur" = "$(to_of "$n")" ] || { echo "!! $ROOT/$n is $(echo "$cur" | cut -c1-8), not S1069's -- a later change. STOP, nothing undone. Tell Claude."; exit 1; }; done
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; [ -f "$ROOT/$n.bak_S1069_$fr" ] && [ "$(m5 "$ROOT/$n.bak_S1069_$fr" | cut -c1-8)" = "$fr" ] || { echo "!! the backup of $n is missing - STOP, nothing undone. Tell Claude."; exit 1; }; done
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; T="$ROOT/$(dirname "$n")/.$(basename "$n").u1069"
  \cp -p "$ROOT/$n.bak_S1069_$fr" "$T" && mv -f "$T" "$ROOT/$n" || { echo "!! could not put back $n - send a photo of this screen to Claude."; exit 1; }; done
BAD=""; for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$fr" ] || BAD="$BAD $n"; done
SET=$(cd /tmp && timeout 60 "$VPY" -W ignore -B -c "
import sqlite3, sys
c = sqlite3.connect(sys.argv[1], timeout=30)
n = c.execute(\"DELETE FROM setting WHERE key='physio_book.sunday_alone_from' AND note LIKE 'S1069 %'\").rowcount
c.commit(); c.close(); print('setting removed' if n else 'setting not S1069s - left')" "$DBF" 2>&1 | tail -1)
[ -z "$BAD" ] || echo "!! not every file is back at its old version:$BAD -- the service is restarted anyway; send a photo of this screen to Claude."
"$SYSTEMCTL" restart "$FSVC"
h1=$(wait200 "$FIN_PORT" /finance/healthz)
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; echo "   $n $(m5 "$ROOT/$n" | cut -c1-8) (expected $fr) · $SET"; done
[ -z "$BAD" ] && [ "$h1" = 200 ] || { echo "!! UNDONE but finance $h1 - send a photo of this screen to Claude."; exit 1; }
echo "$KIT: UNDONE (finance $h1; the register as before)"
