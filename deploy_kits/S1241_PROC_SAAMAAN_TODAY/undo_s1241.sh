#!/bin/bash
# undo_s1241.sh · kit S1241_PROC_SAAMAAN_TODAY -- procroom.py back from procroom.py.bak_S1241_3dac2a87 (S1238's); the scan app restarted.
# Saamaan saved meanwhile stays saved.
# Refused when a later kit changed a file since.
set -u
KIT="S1241_PROC_SAAMAAN_TODAY"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; FSVC="${FSVC:-clinic-finance}"; F_PORT="${F_PORT:-8106}"
FILES=("assetapp/procroom.py 3dac2a87")
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
mkdir "$LOCK" 2>/dev/null || { echo "!! another build holds the lock $LOCK - nothing undone. Run it again in five minutes."; exit 3; }
echo "$KIT undo $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; trap 'rm -f "$LOCK/owner"; rmdir "$LOCK" 2>/dev/null' EXIT
for e in "${FILES[@]}"; do set -- $e; cur=$(m5 "$ROOT/$1")
  [ "$cur" = "$(to_of "$1")" ] || { echo "!! $ROOT/$1 is $(echo "$cur" | cut -c1-8), not S1241's -- a later change. STOP, nothing undone. Tell Claude."; exit 1; }
  [ -f "$ROOT/$1.bak_S1241_$2" ] && [ "$(m5 "$ROOT/$1.bak_S1241_$2" | cut -c1-8)" = "$2" ] || { echo "!! the backup of $1 is missing - STOP, nothing undone. Tell Claude."; exit 1; }; done
for e in "${FILES[@]}"; do set -- $e; T="$ROOT/$(dirname "$1")/.$(basename "$1").u1241"
  \cp -p "$ROOT/$1.bak_S1241_$2" "$T" && mv -f "$T" "$ROOT/$1" || { echo "!! could not put back $1 - send a photo of this screen to Claude."; exit 1; }; done
"$SYSTEMCTL" restart "$ASVC"
h1=$(wait200 "$A_PORT" /healthz); h2=200
for e in "${FILES[@]}"; do set -- $e; echo "   $1 $(m5 "$ROOT/$1" | cut -c1-8) (expected $2)"; done
[ "$h1" = 200 ] && [ "$h2" = 200 ] || { echo "!! UNDONE but scan app $h1, finance $h2 - send a photo of this screen to Claude."; exit 1; }
echo "$KIT: UNDONE (scan app $h1, finance $h2)"
