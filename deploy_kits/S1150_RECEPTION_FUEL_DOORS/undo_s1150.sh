#!/bin/bash
# undo_s1150.sh · kit S1150_RECEPTION_FUEL_DOORS -- rm.py back from rm.py.bak_S1150_35373600 (S1142); the two switches back to what they were
# before the install (assets.db.s1150_switches_before); the scan app restarted. What reception entered stays in the database (refills,
# petrol, meter readings) -- the pages read them as before. Refused when a later kit has changed rm.py since.
set -u
KIT="S1150_RECEPTION_FUEL_DOORS"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; APY="${APY:-/usr/bin/python3}"
ADB="${ADB:-$ROOT/assetapp/assets.db}"; SWF="$ADB.s1150_switches_before"
FILES=("assetapp/rm.py 35373600")
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
mkdir "$LOCK" 2>/dev/null || { echo "!! another build holds the lock $LOCK - nothing undone. Run it again in five minutes."; exit 3; }
echo "$KIT undo $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; trap 'rm -f "$LOCK/owner"; rmdir "$LOCK" 2>/dev/null' EXIT
for e in "${FILES[@]}"; do n="${e%% *}"; cur=$(m5 "$ROOT/$n")
  [ "$cur" = "$(to_of "$n")" ] || { echo "!! $ROOT/$n is $(echo "$cur" | cut -c1-8), not S1150's -- a later change. STOP, nothing undone. Tell Claude."; exit 1; }; done
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; [ -f "$ROOT/$n.bak_S1150_$fr" ] && [ "$(m5 "$ROOT/$n.bak_S1150_$fr" | cut -c1-8)" = "$fr" ] || { echo "!! the backup of $n is missing - STOP, nothing undone. Tell Claude."; exit 1; }; done
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; T="$ROOT/$(dirname "$n")/.$(basename "$n").u1150"
  \cp -p "$ROOT/$n.bak_S1150_$fr" "$T" && mv -f "$T" "$ROOT/$n" || { echo "!! could not put back $n - send a photo of this screen to Claude."; exit 1; }; done
SW="(no record -- the switches left as they are)"
if [ -f "$SWF" ]; then
  SW=$("$APY" -W ignore -B -c "
import sqlite3, sys, json, datetime
d = sqlite3.connect(sys.argv[1], timeout=30)
for kv in open(sys.argv[2]).read().split():
    k, v = kv.split('=', 1)
    if k in ('rm.diesel_on', 'rm.vehicles_staff_on') and v in ('on', 'off'):
        d.execute('INSERT OR REPLACE INTO settings(key, value) VALUES(?,?)', (k, v))
        d.execute('INSERT INTO rm_audit(at, who, job_id, action, detail) VALUES(?,?,NULL,?,?)',
                  (datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'), 'S1150 undo', 'switch', json.dumps({k: v})))
d.commit()
print(' '.join('%s=%s' % (k, (d.execute('SELECT value FROM settings WHERE key=?', (k,)).fetchone() or [''])[0]) for k in ('rm.diesel_on', 'rm.vehicles_staff_on')))
" "$ADB" "$SWF" 2>&1 | tail -1)
fi
"$SYSTEMCTL" restart "$ASVC"
h2=$(wait200 "$A_PORT" /healthz)
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; echo "   $n $(m5 "$ROOT/$n" | cut -c1-8) (expected $fr)"; done
echo "   the switches: $SW"
[ "$h2" = 200 ] || { echo "!! UNDONE but scan app $h2 - send a photo of this screen to Claude."; exit 1; }
echo "$KIT: UNDONE (scan app $h2)"
