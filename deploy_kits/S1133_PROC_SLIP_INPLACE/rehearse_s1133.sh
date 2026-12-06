#!/bin/bash
# rehearse_s1133.sh -- kit S1133 on a MADE-UP root (never /root): dry run · red at [4/6] · red at [5/6] · install (data step done, the
# database backed up) · again · undo · reinstall · undo refused after a later change · a wrong FROM refused · the old server's traceback
# ignored · a new one stops it. The made-up database is made by the real app itself: the owner's product list, one made-up waiting slip,
# one made-up Stockinette line kept in metres (so the live shape and the data step both have work).
# usage: PART=1|2|3 bash rehearse_s1133.sh <tree: assetapp/ (the box's files today)> <repo dir holding deploy_kits/ (S831, S913)>
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; LIVE="$1"; RP="$2"
R=$(mktemp -d /tmp/s1133_reh_XXXX); PASS=0; FAILN=0
FOUR="procroom.py"
ok() { if [ "$1" = 0 ]; then PASS=$((PASS+1)); echo "PASS $2"; else FAILN=$((FAILN+1)); echo "FAIL $2"; fi; }
mk() { rm -rf "$R/root" "$R/up"; mkdir -p "$R/root/deploy"; cp -r "$LIVE/assetapp" "$R/root/"; rm -f "$R/root/assetapp/assets.db"
  (cd "$R/root/assetapp" && ASSETS_DB="$R/root/assetapp/assets.db" ASSETS_UPLOADS="$R/up" python3 -B -c "
import sys; sys.path.insert(0, '.'); import asset_register as a, sqlite3, procroom as pr
d = sqlite3.connect(a.DB_PATH); d.row_factory = sqlite3.Row
have = {r[1] for r in d.execute('PRAGMA table_info(bills)')}
for c in ('page_of', 'subgroup'):
    if c not in have: d.execute('ALTER TABLE bills ADD COLUMN %s TEXT' % c)
d.commit(); pr.seed_step(a.DB_PATH, out=lambda *_: None)
b = d.execute(\"INSERT INTO bills(kind, vendor, stamp_no, status, lane, created_at, doc_kind, bill_date, subgroup) VALUES('Consumable','MADEUP YUVIKA','Z-2031-R1','draft','clinic','2026-11-04 05:00:00','estimate','2026-11-04','procedure')\").lastrowid
d.execute(\"INSERT INTO bill_items(bill_id, item_name, quantity) VALUES(?, 'Glostar 5\\\"', 5)\", (b,))
st = d.execute(\"SELECT id FROM proc_item WHERE name LIKE 'Stockinette 3%'\").fetchone()[0]
s = d.execute(\"INSERT INTO proc_slip(day, supplier, note, by_whom, at) VALUES('2026-10-10','MADEUP YUVIKA','','reh','2026-10-10 10:00')\").lastrowid
d.execute(\"INSERT INTO proc_line(slip_id, line_no, name, qty, unit, item_id, place, rate, day, ts, by_whom, at) VALUES(?,1,'Stockinette',10,'metre',?,'proc',41,'2026-10-10',0,'reh','2026-10-10 10:00')\", (s, st))
d.commit()" >/dev/null 2>&1); }
printf '#!/bin/bash\necho "$@" >> "$SYSLOG"; exit 0\n' > "$R/fsys"
printf '#!/bin/bash\necho 200\n' > "$R/fhz"; printf '#!/bin/bash\ntrue\n' > "$R/flog"; chmod +x "$R"/f*
export ROOT="$R/root" SYSTEMCTL="$R/fsys" SYSLOG="$R/sys.log" HEALTH_CMD="$R/fhz" LOG_CMD="$R/flog" REPO="$RP"
export LOCK="$R/lock" NAP=0 TMPW="$R" APY="${APY:-python3}"
I="$KDIR/install_S1133_PROC_SLIP_INPLACE.sh"; U="$KDIR/undo_s1133.sh"
same() { for f in $FOUR; do cmp -s "$LIVE/assetapp/$f" "$R/root/assetapp/$f" || return 1; done; }
allnew() { for f in $FOUR; do cmp -s "$KDIR/$f" "$R/root/assetapp/$f" || return 1; done; }
roll() { python3 -c "import sqlite3,sys;d=sqlite3.connect(sys.argv[1]);print(d.execute(\"select unit||':'||qty||':'||rate from proc_line where name='Stockinette'\").fetchone()[0])" "$R/root/assetapp/assets.db" 2>/dev/null; }
if [ "${PART:-1}" = 1 ]; then
mk; out=$(DRY=1 bash "$I" 2>&1); echo "$out" | tail -4; echo "$out" | grep -q "DRY RUN: every gate" && echo "$out" | grep -q "10 metre at 41 -> 1 roll at 410" && same && [ "$(roll)" = "metre:10.0:41.0" ]; ok $? "dry run: green, the data step shown on a copy, nothing written"
for at in 4 5; do mk; out=$(REHEARSE_RED_AT=$at bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same; ok $? "a red at [$at/6]: procroom.py put back"; done
fi
if [ "${PART:-2}" = 2 ] || [ "${PART:-}" = "" ]; then
mk; out=$(bash "$I" 2>&1); echo "$out" | tail -6; echo "$out" | grep -q "INSTALLED" && allnew && [ "$(roll)" = "roll:1.0:410.0" ] && ls "$R/root/assetapp/"assets.db.bak_S1133_* >/dev/null; ok $? "install: placed, read back, Stockinette in rolls, the database backed up"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "ALREADY INSTALLED"; ok $? "again: already installed"
out=$(bash "$U" 2>&1); echo "$out" | tail -2; echo "$out" | grep -q "UNDONE" && same; ok $? "undo: procroom.py back"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "S1133 data: already done" && allnew; ok $? "reinstall: placed, the data step already done (nothing written twice)"
echo "# a later kit" >> "$R/root/assetapp/procroom.py"; out=$(bash "$U" 2>&1); echo "$out" | grep -q "a later change"; ok $? "undo refused after a later change"
fi
if [ "${PART:-3}" = 3 ] || [ "${PART:-}" = "" ]; then
mk; echo "# drift" >> "$R/root/assetapp/procroom.py"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "changed after this kit was built"; ok $? "a wrong FROM refused, nothing placed"
printf '#!/bin/bash\necho "gunicorn[1]: Traceback (most recent call last):"\necho "gunicorn[2]: [INFO] Starting gunicorn 23.0.0"\necho "gunicorn[3]: [INFO] Booting worker"\n' > "$R/flog_old"; chmod +x "$R/flog_old"
mk; out=$(LOG_CMD="$R/flog_old" bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED" && ! echo "$out" | grep -q "RED after placing"; ok $? "the OLD server's shutdown traceback does not stop the install"
printf '#!/bin/bash\necho "gunicorn[2]: [INFO] Starting gunicorn 23.0.0"\necho "gunicorn[3]: Traceback (most recent call last):"\n' > "$R/flog_new"; chmod +x "$R/flog_new"
mk; out=$(LOG_CMD="$R/flog_new" bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same; ok $? "a NEW server's traceback stops it and puts procroom.py back"
fi
rm -rf "$R"
echo "S1133 rehearsal part ${PART:-all}: $PASS/$((PASS+FAILN))"
