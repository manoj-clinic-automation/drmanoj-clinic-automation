#!/bin/bash
# rehearse_s1143.sh -- kit S1143 on a MADE-UP root (never /root): dry run · red at [4/6] · red at [5/6] · install (the new table made, the
# database backed up, no paper changed) · again · undo · reinstall · undo refused after a later change · a wrong FROM refused · the old
# server's traceback ignored · a new one stops it. The made-up database is made by the real app itself, with one made-up owner and one
# made-up manager login, two made-up renewal rows and three made-up read papers (so the live shape shows lines and taps Not this on its copy).
# usage: PART=1|2|3 bash rehearse_s1143.sh <tree: assetapp/ (the box's files today) shared/> <repo dir holding deploy_kits/ (the other kits' walks)>
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; LIVE="$1"; RP="$2"
R=$(mktemp -d "${TMPDIR:-/tmp}/s1143_reh_XXXX"); PASS=0; FAILN=0
TWO="renewals_one.py"
ok() { if [ "$1" = 0 ]; then PASS=$((PASS+1)); echo "PASS $2"; else FAILN=$((FAILN+1)); echo "FAIL $2"; fi; }
mk() { rm -rf "$R/root" "$R/up"; mkdir -p "$R/root/deploy"; cp -r "$LIVE/assetapp" "$LIVE/shared" "$R/root/"; rm -f "$R/root/assetapp/assets.db"
  (cd "$R/root/assetapp" && ASSETS_DB="$R/root/assetapp/assets.db" ASSETS_UPLOADS="$R/up" FINANCE_RENEWALS_STATE="$R/st.json" CLINIC_PORTAL_DIR="$R/np" \
   FINANCE_LOCAL_URL="http://127.0.0.1:9" FINANCE_DB_FOR_SCANS="$R/f.db" SPINE_DB_FOR_SCANS="$R/s.db" SHARED_LIB_DIR="$R/root/shared" python3 -B -W ignore -c "
import sys, json, datetime; sys.path.insert(0, '.'); import asset_register as a, sqlite3, renewals_one as ro
d = sqlite3.connect(a.DB_PATH); d.row_factory = sqlite3.Row; ro.ensure(d)
d.execute(\"CREATE TABLE IF NOT EXISTS claude_reading(bill_id INTEGER PRIMARY KEY, at TEXT, model TEXT, ok INTEGER NOT NULL DEFAULT 0, doc_kind TEXT, data TEXT, error TEXT)\")
d.execute(\"INSERT INTO users(username, display_name, role, password_hash, active) VALUES('reh_owner','Rehearsal owner','owner','x',1)\")
d.execute(\"INSERT INTO users(username, display_name, role, password_hash, active) VALUES('reh_mgr','Rehearsal manager','manager','x',1)\")
d.execute(\"INSERT OR REPLACE INTO settings(key, value) VALUES('desk.floor','2000-01-01')\"); d.execute(\"INSERT OR REPLACE INTO settings(key, value) VALUES('desk.on','on')\")
d.commit(); import rm; rm.seed_vehicles(a.DB_PATH); td = datetime.date.today(); ro.add_item(d, 'MADEUP Star City insurance', 'Vehicle', (td + datetime.timedelta(days=3)).isoformat(), number='UP25AB0997'); ro.add_item(d, 'MADEUP waste agreement', 'Clinic', (td + datetime.timedelta(days=10)).isoformat())
t = datetime.date.today().isoformat() + ' 09:00:00'
for n, (v, it) in enumerate((('MADEUP INSURANCE CO', [{'name': 'Two wheeler policy STAR CITY', 'serial': 'UP25AB0997'}]), ('MADEUP WASTE CO', [{'name': 'Waste agreement renewal'}]), ('MADEUP STATIONERS', [{'name': 'Register'}]))):
    i = d.execute(\"INSERT INTO bills(kind, vendor, bill_no, total_amount, status, lane, created_at, submitted_at, stamp_no, ocr_status) VALUES('Consumable',?,?,?,?,?,?,?,?,?)\", (v, 'R-%d' % n, 100, 'draft', 'clinic', t, t, 'B-R%03d' % n, 'read')).lastrowid
    d.execute('INSERT INTO claude_reading(bill_id, at, model, ok, doc_kind, data) VALUES(?,?,?,?,?,?)', (i, t, 'reh', 1, 'bill', json.dumps({'vendor': v, 'items': it})))
d.commit()" >/dev/null 2>&1); }
printf '#!/bin/bash\necho "$@" >> "$SYSLOG"; exit 0\n' > "$R/fsys"
printf '#!/bin/bash\necho 200\n' > "$R/fhz"; printf '#!/bin/bash\ntrue\n' > "$R/flog"; chmod +x "$R"/f*
export ROOT="$R/root" SYSTEMCTL="$R/fsys" SYSLOG="$R/sys.log" HEALTH_CMD="$R/fhz" LOG_CMD="$R/flog" REPO="$RP"
export LOCK="$R/lock" NAP=0 TMPW="$R" APY="${APY:-python3}"
I="$KDIR/install_S1143_RENEWALS_VEHICLES_LINK.sh"; U="$KDIR/undo_s1143.sh"
same() { for f in $TWO; do cmp -s "$LIVE/assetapp/$f" "$R/root/assetapp/$f" || return 1; done; }
allnew() { for f in $TWO; do cmp -s "$KDIR/$f" "$R/root/assetapp/$f" || return 1; done; }
tb() { python3 -c "import sqlite3,sys;d=sqlite3.connect(sys.argv[1]);print(d.execute(\"select count(*) from sqlite_master where name='renewal_fix'\").fetchone()[0])" "$R/root/assetapp/assets.db" 2>/dev/null; }
pap() { python3 -c "import sqlite3,sys;d=sqlite3.connect(sys.argv[1]);print(d.execute(\"select group_concat(id||lane||status||coalesce(subgroup,''),',') from bills\").fetchone()[0])" "$R/root/assetapp/assets.db" 2>/dev/null; }
if [ "${PART:-1}" = 1 ]; then
mk; P0=$(pap); out=$(DRY=1 bash "$I" 2>&1); echo "$out" | tail -2 | cut -c1-200; echo "$out" | grep -q "DRY RUN: every gate" && echo "$out" | grep -q "owner list: Vehicles link 1 . the Vehicles page 200 . open rows 2 with Add the paper 2 . managers [1-9]*, a link on 0" && same && [ "$(pap)" = "$P0" ]; ok $? "dry run: green (the owner's Vehicles link, none for the manager, on the live shape), nothing written"
for at in 4 5; do mk; out=$(REHEARSE_RED_AT=$at bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same; ok $? "a red at [$at/6]: renewals_one.py put back"; done
fi
if [ "${PART:-2}" = 2 ] || [ "${PART:-}" = "" ]; then
mk; P0=$(pap); out=$(bash "$I" 2>&1); echo "$out" | tail -3 | cut -c1-200; echo "$out" | grep -q "INSTALLED" && allnew && [ "$(pap)" = "$P0" ] && ls "$R/root/assetapp/"assets.db.bak_S1143_* >/dev/null; ok $? "install: placed, read back, no paper changed, the database backed up"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "ALREADY INSTALLED"; ok $? "again: already installed"
out=$(bash "$U" 2>&1); echo "$out" | tail -1; echo "$out" | grep -q "UNDONE" && same; ok $? "undo: renewals_one.py back"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED" && allnew; ok $? "reinstall: placed"
echo "# a later kit" >> "$R/root/assetapp/renewals_one.py"; out=$(bash "$U" 2>&1); echo "$out" | grep -q "a later change"; ok $? "undo refused after a later change"
fi
if [ "${PART:-3}" = 3 ] || [ "${PART:-}" = "" ]; then
mk; echo "# drift" >> "$R/root/assetapp/renewals_one.py"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "changed after this kit was built" && [ ! -e "$R/root/assetapp/renewals_one.py.bak_S1143_f4ef5c61" ]; ok $? "a wrong FROM refused, nothing placed"
printf '#!/bin/bash\necho "gunicorn[1]: Traceback (most recent call last):"\necho "gunicorn[1]: Message: Worker (pid:9) was sent SIGTERM!"\necho "gunicorn[2]: [INFO] Starting gunicorn 23.0.0"\necho "gunicorn[3]: [INFO] Booting worker"\n' > "$R/flog_old"; chmod +x "$R/flog_old"
mk; out=$(LOG_CMD="$R/flog_old" bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED" && ! echo "$out" | grep -q "RED after placing"; ok $? "the OLD server's shutdown traceback does not stop the install"
printf '#!/bin/bash\necho "gunicorn[2]: [INFO] Starting gunicorn 23.0.0"\necho "gunicorn[3]: Traceback (most recent call last):"\n' > "$R/flog_new"; chmod +x "$R/flog_new"
mk; out=$(LOG_CMD="$R/flog_new" bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same; ok $? "a NEW server's traceback stops it and puts renewals_one.py back"
fi
[ -n "${KEEP:-}" ] || rm -rf "$R"
echo "S1143 rehearsal part ${PART:-all}: $PASS/$((PASS+FAILN))"
