#!/bin/bash
# undo_s1186.sh -- S1186_PACK_EDITED taken back: pack_edit.py set aside, its crontab line out, 'pack_edit' off alert.kinds, pack_edit.on 0,
# the stock jumps it closed re-opened on the Marg watch (billwatch_act 'reopen'), its alerts settled and keyed ':undone:' (kept, with the road's
# log, as the record), its cases cleared -- so an install again judges afresh.
set -u
ROOT="${ROOT:-/root}"; VPY="${VPY:-/root/wa/venv/bin/python3}"; CRONTAB="${CRONTAB:-crontab}"; LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
TAG="# S1186_PACK_EDIT"; ST="$(date +%Y%m%d_%H%M%S)"
[ -f "$ROOT/finance/pack_edit.py" ] && mv -f "$ROOT/finance/pack_edit.py" "$ROOT/finance/pack_edit.py.removed_S1186_$ST" && echo "pack_edit.py set aside"
T=$(mktemp); if "$CRONTAB" -l > "$T" 2>/dev/null && [ -s "$T" ]; then grep -v -F -- "$TAG" "$T" > "$T.b"; [ -s "$T.b" ] && "$CRONTAB" - < "$T.b" && echo "crontab line out"; else echo "!! crontab not read - line left; tell Claude"; fi; rm -f "$T" "$T.b"
cd /tmp && "$VPY" -c "
import sqlite3, sys, datetime as dt
c = sqlite3.connect(sys.argv[1], timeout=30); t = dt.datetime.now().isoformat(timespec='seconds')
r = c.execute(\"SELECT value FROM setting WHERE key='alert.kinds'\").fetchone()
v = ','.join(x for x in (r[0] if r and r[0] else '').split(',') if x.strip() and x.strip() != 'pack_edit')
c.execute(\"UPDATE setting SET value=? WHERE key='alert.kinds'\", (v,)); c.execute(\"UPDATE setting SET value='0' WHERE key='pack_edit.on'\")
n = 0
for (fk,) in c.execute(\"SELECT DISTINCT fkey FROM billwatch_act WHERE by_user='system:S1186' AND action='close'\").fetchall():
    c.execute(\"INSERT INTO billwatch_act (fkey, action, decision, reason, by_user, at) VALUES (?,?,?,?,?,?)\", (fk, 'reopen', None, 'S1186 undone', 'system:S1186', t)); n += 1
a = c.execute(\"UPDATE pharm_alert SET settled_at=COALESCE(settled_at, ?), settled_how=COALESCE(settled_how, 'undone S1186'), key=key || ':undone:' || id WHERE kind='pack_edit' AND key NOT LIKE '%:undone:%'\", (t,)).rowcount
k = c.execute(\"DELETE FROM pack_edit_case\").rowcount if c.execute(\"SELECT 1 FROM sqlite_master WHERE name='pack_edit_case'\").fetchone() else 0
c.commit(); print('alert.kinds=%s . pack_edit.on 0 . moves re-opened %d . alerts set aside %d . cases cleared %d' % (v, n, a, k))" "$LIVE_DB"
echo "S1186 undone $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST')"
