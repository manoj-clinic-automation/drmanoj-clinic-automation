#!/bin/bash
# undo_s1229.sh · kit S1229_LICENCES_ONE_LIST -- scanapp_home.py back from scanapp_home.py.bak_S1229_f88c1fec (S1218); licences.py taken
# out (kept beside it as licences.py.off_S1229_<time>); the rows under 'Sanjeevni' (a group only licences.py adds) put back under
# 'NK Pathology' so the renewals list still shows them; the scan app restarted. His corrected dates and the two Envirad rows stay (they
# are his answers); its own tables are simply not read. Refused when a later kit changed a file since.
set -u
KIT="S1229_LICENCES_ONE_LIST"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; APY="${APY:-/usr/bin/python3}"
ADB="${ADB:-$ROOT/assetapp/assets.db}"
FILES=("assetapp/scanapp_home.py f88c1fec")
NEWF=("assetapp/licences.py")
STAMP="$(date +%Y%m%d_%H%M%S)"
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
mkdir "$LOCK" 2>/dev/null || { echo "!! another build holds the lock $LOCK - nothing undone. Run it again in five minutes."; exit 3; }
echo "$KIT undo $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; trap 'rm -f "$LOCK/owner"; rmdir "$LOCK" 2>/dev/null' EXIT
for e in "${FILES[@]}" "${NEWF[@]}"; do n="${e%% *}"; cur=$(m5 "$ROOT/$n")
  [ "$cur" = "$(to_of "$n")" ] || { echo "!! $ROOT/$n is $(echo "$cur" | cut -c1-8), not S1229's -- a later change. STOP, nothing undone. Tell Claude."; exit 1; }; done
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; [ -f "$ROOT/$n.bak_S1229_$fr" ] && [ "$(m5 "$ROOT/$n.bak_S1229_$fr" | cut -c1-8)" = "$fr" ] || { echo "!! the backup of $n is missing - STOP, nothing undone. Tell Claude."; exit 1; }; done
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; T="$ROOT/$(dirname "$n")/.$(basename "$n").u1229"
  \cp -p "$ROOT/$n.bak_S1229_$fr" "$T" && mv -f "$T" "$ROOT/$n" || { echo "!! could not put back $n - send a photo of this screen to Claude."; exit 1; }; done
for n in "${NEWF[@]}"; do mv -f "$ROOT/$n" "$ROOT/$n.off_S1229_$STAMP" || { echo "!! could not take out $n - send a photo of this screen to Claude."; exit 1; }; done
G=$("$APY" -c "
import sqlite3, sys
d = sqlite3.connect(sys.argv[1], timeout=60); n = d.execute(\"UPDATE renewal_item SET grp='NK Pathology' WHERE grp='Sanjeevni' AND closed=0\").rowcount; d.commit(); print(n)" "$ADB" 2>&1 | tail -1)
"$SYSTEMCTL" restart "$ASVC"
h2=$(wait200 "$A_PORT" /healthz)
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; echo "   $n $(m5 "$ROOT/$n" | cut -c1-8) (expected $fr)"; done
for n in "${NEWF[@]}"; do echo "   $n $([ -f "$ROOT/$n" ] && echo 'STILL THERE' || echo 'taken out')"; done
echo "   rows moved back from Sanjeevni to NK Pathology: $G"
[ "$h2" = 200 ] || { echo "!! UNDONE but scan app $h2 - send a photo of this screen to Claude."; exit 1; }
echo "$KIT: UNDONE (scan app $h2)"
