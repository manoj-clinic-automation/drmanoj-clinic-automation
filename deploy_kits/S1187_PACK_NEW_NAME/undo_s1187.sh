#!/bin/bash
# undo_s1187.sh -- S1187_PACK_NEW_NAME taken back: order_sheet.py back to b3c00c87 from its backup, pack_newname.py set aside, its crontab
# line out, 'pack_newname' off alert.kinds, packname.on 0, its alerts settled and keyed ':undone:', its links cleared (the alerts and the
# road's log stay as the record), clinic-finance restarted.
set -u
ROOT="${ROOT:-/root}"; VPY="${VPY:-/root/wa/venv/bin/python3}"; CRONTAB="${CRONTAB:-crontab}"; LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; TAG="# S1187_PACK_NEW_NAME"; ST="$(date +%Y%m%d_%H%M%S)"
B="$ROOT/finance/order_sheet.py.bak_S1187_b3c00c87"
[ -f "$B" ] && \cp -p "$B" "$ROOT/finance/order_sheet.py" && echo "order_sheet.py back at $(md5sum "$ROOT/finance/order_sheet.py" | cut -c1-8)"
[ -f "$ROOT/finance/pack_newname.py" ] && mv -f "$ROOT/finance/pack_newname.py" "$ROOT/finance/pack_newname.py.removed_S1187_$ST" && echo "pack_newname.py set aside"
T=$(mktemp); if "$CRONTAB" -l > "$T" 2>/dev/null && [ -s "$T" ]; then grep -v -F -- "$TAG" "$T" > "$T.b"; [ -s "$T.b" ] && "$CRONTAB" - < "$T.b" && echo "crontab line out"; else echo "!! crontab not read - line left; tell Claude"; fi; rm -f "$T" "$T.b"
cd /tmp && "$VPY" -c "
import sqlite3, sys, datetime as dt
c = sqlite3.connect(sys.argv[1], timeout=30); t = dt.datetime.now().isoformat(timespec='seconds')
r = c.execute(\"SELECT value FROM setting WHERE key='alert.kinds'\").fetchone()
v = ','.join(x for x in (r[0] if r and r[0] else '').split(',') if x.strip() and x.strip() != 'pack_newname')
c.execute(\"UPDATE setting SET value=? WHERE key='alert.kinds'\", (v,)); c.execute(\"UPDATE setting SET value='0' WHERE key='packname.on'\")
a = 0
if c.execute(\"SELECT 1 FROM sqlite_master WHERE name='pharm_alert'\").fetchone():
    a = c.execute(\"UPDATE pharm_alert SET settled_at=COALESCE(settled_at, ?), settled_how=COALESCE(settled_how, 'undone S1187'), key=key || ':undone:' || id WHERE kind='pack_new_name' AND key NOT LIKE '%:undone:%'\", (t,)).rowcount
k = c.execute(\"DELETE FROM pack_link\").rowcount if c.execute(\"SELECT 1 FROM sqlite_master WHERE name='pack_link'\").fetchone() else 0
c.commit(); print('alert.kinds=%s . packname.on 0 . alerts set aside %d . links cleared %d' % (v, a, k))" "$LIVE_DB"
[ "${NORESTART:-0}" = 1 ] || { "$SYSTEMCTL" restart clinic-finance && echo "clinic-finance restarted"; }
echo "S1187 undone $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST')"
