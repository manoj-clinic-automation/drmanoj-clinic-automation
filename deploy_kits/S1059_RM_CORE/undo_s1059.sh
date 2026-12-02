#!/bin/bash
# undo_s1059.sh · kit S1059_RM_CORE -- the three files back from their .bak_S1059_* copies; rm.py moved aside (rm.py.undone_S1059_*), so
# the section, the bar's tile and the desk's choice are gone; every paper on the R&M group put back to "not sorted" (subgroup 'rm' ->
# none, by compare-and-set, audited 'server (S1059 undo)') so the old pages never count one as a consumable; the scan app restarted.
# The R&M tables and their rows STAY (kept, unused) -- a reinstall finds them. Refused when a later kit has changed a file since.
set -u
KIT="S1059_RM_CORE"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; APY="${APY:-/usr/bin/python3}"
ADB="${ADB:-$ROOT/assetapp/assets.db}"
FILES=("assetapp/asset_register.py 1c0883b0" "assetapp/sorting_desk.py 2eeb8b39" "assetapp/clinic_papers.py 91305fe0")
NEW="assetapp/rm.py"
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
mkdir "$LOCK" 2>/dev/null || { echo "!! another build holds the lock $LOCK - nothing undone. Run it again in five minutes."; exit 3; }
echo "$KIT undo $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; trap 'rm -f "$LOCK/owner"; rmdir "$LOCK" 2>/dev/null' EXIT
for e in "${FILES[@]}" "$NEW x"; do n="${e%% *}"; cur=$(m5 "$ROOT/$n")
  [ "$cur" = "$(to_of "$n")" ] || { echo "!! $ROOT/$n is $(echo "$cur" | cut -c1-8), not S1059's -- a later change. STOP, nothing undone. Tell Claude."; exit 1; }; done
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; [ -f "$ROOT/$n.bak_S1059_$fr" ] && [ "$(m5 "$ROOT/$n.bak_S1059_$fr" | cut -c1-8)" = "$fr" ] || { echo "!! the backup of $n is missing - STOP, nothing undone. Tell Claude."; exit 1; }; done
STAMP="$(date +%Y%m%d_%H%M%S)"
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; T="$ROOT/$(dirname "$n")/.$(basename "$n").u1059"
  \cp -p "$ROOT/$n.bak_S1059_$fr" "$T" && mv -f "$T" "$ROOT/$n" || { echo "!! could not put back $n - send a photo of this screen to Claude."; exit 1; }; done
mv -f "$ROOT/$NEW" "$ROOT/$NEW.undone_S1059_$STAMP" || { echo "!! could not move rm.py aside - send a photo of this screen to Claude."; exit 1; }
BACK=$(cd /tmp && "$APY" -B -c "
import json, sqlite3, sys, datetime
try:
    d = sqlite3.connect(sys.argv[1], timeout=30)
except Exception as e:
    print('papers put back: the database not reached (%s)' % type(e).__name__); sys.exit(0)
try:
    at = (datetime.datetime.utcnow() + datetime.timedelta(hours=5, minutes=30)).strftime('%Y-%m-%d %H:%M:%S')
    ids = [r[0] for r in d.execute(\"SELECT id FROM bills WHERE COALESCE(subgroup,'')='rm'\")]
    n = 0
    for i in ids:
        c = d.execute(\"UPDATE bills SET subgroup=NULL WHERE id=? AND subgroup='rm'\", (i,))
        if c.rowcount == 1:
            d.execute('INSERT INTO bill_audit(bill_id, at, who, action, detail) VALUES(?,?,?,?,?)', (i, at, 'server (S1059 undo)', 'subgroup', json.dumps({'from': 'rm', 'to': '', 'via': 'S1059 undone'})))
            n += 1
    d.commit(); print('papers put back to not sorted: %d (the R&M jobs are kept, unused)' % n)
except sqlite3.Error as e:
    print('papers put back: none (%s)' % type(e).__name__)
" "$ADB" 2>&1 | tail -1)
"$SYSTEMCTL" restart "$ASVC"
h2=$(wait200 "$A_PORT" /healthz)
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; echo "   $n $(m5 "$ROOT/$n" | cut -c1-8) (expected $fr)"; done
echo "   rm.py moved aside: $(basename "$ROOT/$NEW.undone_S1059_$STAMP")"
echo "   $BACK"
[ "$h2" = 200 ] || { echo "!! UNDONE but scan app $h2 - send a photo of this screen to Claude."; exit 1; }
echo "$KIT: UNDONE (scan app $h2)"
