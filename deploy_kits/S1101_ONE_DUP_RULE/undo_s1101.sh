#!/bin/bash
# undo_s1101.sh · kit S1101_ONE_DUP_RULE -- if the one-time pass ran, its changes are put back first (compare-and-set, from its own
# bill_audit lines); then the two files back from their .bak_S1101_<old pin>; the scan app restarted; then every look-alike still held
# at capture (dup_why 'held: ...') is made the amber the old code shows -- once more after the restart, so none stays hidden.
# Refused when a later kit has changed one of the files.
set -u
KIT="S1101_ONE_DUP_RULE"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; APY="${APY:-/usr/bin/python3}"
ADB="${ADB:-$ROOT/assetapp/assets.db}"
FILES=("assetapp/asset_register.py 50f8efac" "shared/scan_checks_s441.py d6f78a0f")
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
mkdir "$LOCK" 2>/dev/null || { echo "!! another build holds the lock $LOCK - nothing undone. Run it again in five minutes."; exit 3; }
echo "$KIT undo $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; trap 'rm -f "$LOCK/owner"; rmdir "$LOCK" 2>/dev/null' EXIT
for e in "${FILES[@]}"; do n="${e%% *}"; cur=$(m5 "$ROOT/$n")
  [ "$cur" = "$(to_of "$n")" ] || { echo "!! $ROOT/$n is $(echo "$cur" | cut -c1-8), not S1101's -- a later change. STOP, nothing undone. Tell Claude."; exit 1; }; done
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; [ -f "$ROOT/$n.bak_S1101_$fr" ] && [ "$(m5 "$ROOT/$n.bak_S1101_$fr" | cut -c1-8)" = "$fr" ] || { echo "!! the backup of $n is missing - STOP, nothing undone. Tell Claude."; exit 1; }; done
U=$(cd /tmp && "$APY" -B -W ignore "$ROOT/shared/scan_checks_s441.py" s1101 undo "$ADB" 2>&1 | tail -1)
case "$U" in "S1101 undo:"*) echo "   $U";; *) echo "!! the pass's undo did not finish: $U - STOP, the files not touched. Tell Claude."; exit 1;; esac
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; T="$ROOT/$(dirname "$n")/.$(basename "$n").u1101"
  \cp -p "$ROOT/$n.bak_S1101_$fr" "$T" && mv -f "$T" "$ROOT/$n" || { echo "!! could not put back $n - send a photo of this screen to Claude."; exit 1; }; done
"$SYSTEMCTL" restart "$ASVC"
h2=$(wait200 "$A_PORT" /healthz)
HA=$(cd /tmp && "$APY" -B -W ignore -c "
import sqlite3, sys
d = sqlite3.connect(sys.argv[1], timeout=30)
n = d.execute(\"UPDATE bills SET dup_flag='maybe', dup_why=substr(dup_why, 7) WHERE COALESCE(dup_flag,'')='' AND dup_why LIKE 'held: %' AND COALESCE(status,'')<>'rejected'\").rowcount
d.commit(); print('held look-alikes shown as ambers after the restart: %d' % n)
" "$ADB" 2>&1 | tail -1)
echo "   $HA"
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; echo "   $n $(m5 "$ROOT/$n" | cut -c1-8) (expected $fr)"; done
[ "$h2" = 200 ] || { echo "!! UNDONE but scan app $h2 - send a photo of this screen to Claude."; exit 1; }
echo "$KIT: UNDONE (scan app $h2)"
