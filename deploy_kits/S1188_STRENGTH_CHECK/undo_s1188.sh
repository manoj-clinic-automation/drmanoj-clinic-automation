#!/bin/bash
# undo_s1188.sh -- S1188_STRENGTH_CHECK taken back: strength_check.py set aside, its crontab line out, 'strength_check' off alert.kinds,
# strength.on 0, its alerts settled and keyed ':undone:' (kept, with the road's log, as the record), its cases cleared. Lines already put in
# the return box on a person's tap stay there (the returns road's own record; remove them there if wanted).
set -u
ROOT="${ROOT:-/root}"; VPY="${VPY:-/root/wa/venv/bin/python3}"; CRONTAB="${CRONTAB:-crontab}"; LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
TAG="# S1188_STRENGTH_CHECK"; ST="$(date +%Y%m%d_%H%M%S)"
[ -f "$ROOT/finance/strength_check.py" ] && mv -f "$ROOT/finance/strength_check.py" "$ROOT/finance/strength_check.py.removed_S1188_$ST" && echo "strength_check.py set aside"
T=$(mktemp); if "$CRONTAB" -l > "$T" 2>/dev/null && [ -s "$T" ]; then grep -v -F -- "$TAG" "$T" > "$T.b"; [ -s "$T.b" ] && "$CRONTAB" - < "$T.b" && echo "crontab line out"; else echo "!! crontab not read - line left; tell Claude"; fi; rm -f "$T" "$T.b"
cd /tmp && "$VPY" -c "
import sqlite3, sys, datetime as dt
c = sqlite3.connect(sys.argv[1], timeout=30); t = dt.datetime.now().isoformat(timespec='seconds')
r = c.execute(\"SELECT value FROM setting WHERE key='alert.kinds'\").fetchone()
v = ','.join(x for x in (r[0] if r and r[0] else '').split(',') if x.strip() and x.strip() != 'strength_check')
c.execute(\"UPDATE setting SET value=? WHERE key='alert.kinds'\", (v,)); c.execute(\"UPDATE setting SET value='0' WHERE key='strength.on'\")
a = 0
if c.execute(\"SELECT 1 FROM sqlite_master WHERE name='pharm_alert'\").fetchone():
    a = c.execute(\"UPDATE pharm_alert SET settled_at=COALESCE(settled_at, ?), settled_how=COALESCE(settled_how, 'undone S1188'), key=key || ':undone:' || id WHERE kind IN ('strength','strength_marg') AND key NOT LIKE '%:undone:%'\", (t,)).rowcount
k = c.execute(\"DELETE FROM strength_case\").rowcount if c.execute(\"SELECT 1 FROM sqlite_master WHERE name='strength_case'\").fetchone() else 0
c.commit(); print('alert.kinds=%s . strength.on 0 . alerts set aside %d . cases cleared %d' % (v, a, k))" "$LIVE_DB"
echo "S1188 undone $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST')"
