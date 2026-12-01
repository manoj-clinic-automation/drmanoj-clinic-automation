#!/bin/bash
# undo_s1052.sh · kit S1052_RETURN_SLIP_FILED -- asset_register.py back from its .bak_S1052_* copy, and every paper S1052 filed (its audit
# rows: who 'server (S973 ...; S1052 ...)') put back to kind 'Pharmacy' by compare-and-set, audited 'server (S1052 undo)'; the scan app
# restarted. Refused when a later kit has changed the file since (it is not at S1052's TO pin).
set -u
KIT="S1052_RETURN_SLIP_FILED"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; APY="${APY:-/usr/bin/python3}"
ADB="${ADB:-$ROOT/assetapp/assets.db}"
FILES=("assetapp/asset_register.py 9cd00d72")
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
mkdir "$LOCK" 2>/dev/null || { echo "!! another build holds the lock $LOCK - nothing undone. Run it again in five minutes."; exit 3; }
echo "$KIT undo $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; trap 'rm -f "$LOCK/owner"; rmdir "$LOCK" 2>/dev/null' EXIT
for e in "${FILES[@]}"; do n="${e%% *}"; cur=$(m5 "$ROOT/$n")
  [ "$cur" = "$(to_of "$n")" ] || { echo "!! $ROOT/$n is $(echo "$cur" | cut -c1-8), not S1052's -- a later change. STOP, nothing undone. Tell Claude."; exit 1; }; done
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; [ -f "$ROOT/$n.bak_S1052_$fr" ] && [ "$(m5 "$ROOT/$n.bak_S1052_$fr" | cut -c1-8)" = "$fr" ] || { echo "!! the backup of $n is missing - STOP, nothing undone. Tell Claude."; exit 1; }; done
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; T="$ROOT/$(dirname "$n")/.$(basename "$n").u1052"
  \cp -p "$ROOT/$n.bak_S1052_$fr" "$T" && mv -f "$T" "$ROOT/$n" || { echo "!! could not put back $n - send a photo of this screen to Claude."; exit 1; }; done
BACK=$(cd /tmp && "$APY" -B -c "
import json, sqlite3, sys, datetime
p = sys.argv[1]
try:
    d = sqlite3.connect(p, timeout=30)
except Exception as e:
    print('papers put back: the database not reached (%s)' % type(e).__name__); sys.exit(0)
try:
    ids = [r[0] for r in d.execute(\"SELECT DISTINCT bill_id FROM bill_audit WHERE action='kind' AND who LIKE 'server (S973%' AND who LIKE '%S1052%'\")]
    n = 0
    for i in ids:
        c = d.execute(\"UPDATE bills SET kind='Pharmacy', doc_kind=NULL WHERE id=? AND kind='Stock voucher' AND lane='pharmacy'\", (i,))
        if c.rowcount == 1:
            d.execute('INSERT INTO bill_audit(bill_id, at, who, action, detail) VALUES(?,?,?,?,?)', (i, (datetime.datetime.utcnow() + datetime.timedelta(hours=5, minutes=30)).strftime('%Y-%m-%d %H:%M'), 'server (S1052 undo)', 'kind', json.dumps({'from': 'Stock voucher', 'to': 'Pharmacy', 'via': 'S1052 undone'})))
            n += 1
    d.commit(); print('papers put back to Pharmacy: %d' % n)
except sqlite3.Error as e:
    print('papers put back: none (%s)' % type(e).__name__)
" "$ADB" 2>&1 | tail -1)
"$SYSTEMCTL" restart "$ASVC"
h2=$(wait200 "$A_PORT" /healthz)
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; echo "   $n $(m5 "$ROOT/$n" | cut -c1-8) (expected $fr)"; done
echo "   $BACK"
[ "$h2" = 200 ] || { echo "!! UNDONE but scan app $h2 - send a photo of this screen to Claude."; exit 1; }
echo "$KIT: UNDONE (scan app $h2)"
