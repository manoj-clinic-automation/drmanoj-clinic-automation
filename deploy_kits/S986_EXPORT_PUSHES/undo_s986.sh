#!/bin/bash
# undo_s986.sh · kit S986_EXPORT_PUSHES: the crontab line out, expiry_watch.py back to its FROM (only when still at the kit's TO),
# monthly_exports.py moved aside, its three tables set aside (renamed), clinic-finance restarted.
#    bash /root/deploy/repo/deploy_kits/S986_EXPORT_PUSHES/undo_s986.sh
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; FIN_PORT="${FIN_PORT:-8106}"; CRONTAB="${CRONTAB:-crontab}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
n="finance/expiry_watch.py"; fr="38805560113708bf7cf9928bfa0b02cf"; NEWF="finance/monthly_exports.py"
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
fhz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD /finance/healthz; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$FIN_PORT/finance/healthz"; fi; }
mkdir "$LOCK" 2>/dev/null || { echo "!! another build holds the lock $LOCK - nothing undone. Run it again in five minutes."; exit 3; }
echo "S986 undo $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; trap 'rm -f "$LOCK/owner"; rmdir "$LOCK" 2>/dev/null' EXIT
f="$ROOT/$n"; c="$(m5 "$f")"; to=$(awk -v f="$n" '$2==f{print $1}' "$KDIR/TO_PINS.md5")
[ "$c" = "$fr" ] || [ "$c" = "$to" ] || { echo "!! $n is ${c:0:8} -- neither the kit's TO nor its FROM; nothing undone. Tell Claude."; exit 1; }
[ "$c" = "$fr" ] || [ "$(m5 "$f.bak_S986_${fr:0:8}")" = "$fr" ] || { echo "!! the backup of $n is missing or changed; nothing undone. Tell Claude."; exit 1; }
# second look S1: the crontab line out FIRST, so no tick re-makes the tables after they are set aside
"$CRONTAB" -l 2>/dev/null | grep -v '# S986_EXPORT_PUSHES' | "$CRONTAB" - && echo "   the crontab line out ($("$CRONTAB" -l 2>/dev/null | grep -c '# S986_EXPORT_PUSHES') left)"
"$CRONTAB" -l 2>/dev/null | grep -q '# S986_EXPORT_PUSHES' && { echo "!! the crontab line is still there - nothing else undone. Tell Claude."; exit 1; }
# its tables set aside (renamed, never dropped) so a later install starts clean with its own first run
DB="${LIVE_DB:-$ROOT/finance/finance.db}"; TS="$(date +%Y%m%d_%H%M%S)"
flock -w 120 "${XLOCK:-/tmp/s986_exports.lock}" "${VPY:-/root/wa/venv/bin/python3}" -B -c "   # re-look: never while a tick runs
import sqlite3,sys; c=sqlite3.connect(sys.argv[1], timeout=60)
n=[r[0] for r in c.execute(\"SELECT name FROM sqlite_master WHERE type='table' AND name IN ('monthly_export_seen','monthly_export_month','monthly_export_meta')\")]
for t in n: c.execute('ALTER TABLE %s RENAME TO %s_undone_S986_%s' % (t, t, sys.argv[2]))
c.commit(); print('   its tables set aside: %d' % len(n))" "$DB" "$TS" || { echo "!! could not set its tables aside. Tell Claude."; exit 1; }
if [ "$c" = "$fr" ]; then echo "   $n already at ${fr:0:8}"; else \cp -p "$f.bak_S986_${fr:0:8}" "$f" && [ "$(m5 "$f")" = "$fr" ] && echo "   $n back to ${fr:0:8}" || { echo "!! could not put $n back. Tell Claude."; exit 1; }; fi
if [ -f "$ROOT/$NEWF" ]; then mv -f "$ROOT/$NEWF" "$ROOT/$NEWF.undone_S986_$(date +%Y%m%d_%H%M%S)" && echo "   $NEWF moved aside"; fi
"$SYSTEMCTL" restart "$FSVC"; h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(fhz); [ "$h" = 200 ] && break; done
[ "$h" = 200 ] && echo "S986 UNDONE - $FSVC restarted, finance healthz 200." || { echo "!! put back but finance healthz $h - send a photo of this screen to Claude."; exit 1; }
