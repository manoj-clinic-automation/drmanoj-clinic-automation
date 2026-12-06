#!/bin/bash
# rehearse_s1131.sh -- kit S1131 on a MADE-UP root (never /root): dry run · red at [4/6] · red at [5/6] · install (the two tables made, the
# database backed up) · again · undo · reinstall · undo refused after a later change · a wrong FROM refused · the old server's traceback
# ignored · a new one stops it. The made-up database is made by the real app itself, with one made-up owner login, three made-up
# renewal rows and one made-up scanned paper (so the live shape does one Done on its copy).
# usage: PART=1|2|3 bash rehearse_s1131.sh <tree: assetapp/ (the box's files today) shared/> <repo dir holding deploy_kits/ (S890, S1059, S1068, S1077, S1120, S1124, S1126, S1130)>
#        (three parts: each fits one three-minute shell call; no PART = all three)
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; LIVE="$1"; RP="$2"
R=$(mktemp -d /tmp/s1131_reh_XXXX); PASS=0; FAILN=0
FOUR="rm.py renewals_one.py"
ok() { if [ "$1" = 0 ]; then PASS=$((PASS+1)); echo "PASS $2"; else FAILN=$((FAILN+1)); echo "FAIL $2"; fi; }
mk() { rm -rf "$R/root" "$R/up"; mkdir -p "$R/root/deploy"; cp -r "$LIVE/assetapp" "$LIVE/shared" "$R/root/"; rm -f "$R/root/assetapp/assets.db"
  (cd "$R/root/assetapp" && ASSETS_DB="$R/root/assetapp/assets.db" ASSETS_UPLOADS="$R/up" python3 -B rm.py --vehicles "$R/root/assetapp/assets.db" >/dev/null 2>&1)
  (cd "$R/root/assetapp" && ASSETS_DB="$R/root/assetapp/assets.db" ASSETS_UPLOADS="$R/up" FINANCE_RENEWALS_STATE="$R/st.json" python3 -B -c "
import sys; sys.path.insert(0, '.'); import asset_register as a, sqlite3, renewals_one as ro
d = sqlite3.connect(a.DB_PATH); d.row_factory = sqlite3.Row; ro.ensure(d)
d.execute(\"INSERT INTO users(username, display_name, role, password_hash, active) VALUES('reh_owner','Rehearsal owner','owner','x',1)\")
for w, g, e, s in (('MADEUP Honda Aviator insurance', 'Vehicle', '2031-01-19', 'typed'), ('MADEUP licence', 'Clinic', '2030-12-26', 'typed'), ('MADEUP upkeep', 'Clinic', '2031-05-28', 'rm')):
    ro.add_item(d, w, g, e, source=s)
d.execute(\"INSERT INTO bills(kind, vendor, stamp_no, status, created_at) VALUES('Consumable','MADEUP DEALER','B-0001','captured','2030-12-01 10:00:00')\"); d.commit()" >/dev/null 2>&1); }
printf '#!/bin/bash\necho "$@" >> "$SYSLOG"; exit 0\n' > "$R/fsys"
printf '#!/bin/bash\necho 200\n' > "$R/fhz"; printf '#!/bin/bash\ntrue\n' > "$R/flog"; chmod +x "$R"/f*
export ROOT="$R/root" SYSTEMCTL="$R/fsys" SYSLOG="$R/sys.log" HEALTH_CMD="$R/fhz" LOG_CMD="$R/flog" REPO="$RP"
export LOCK="$R/lock" NAP=0 TMPW="$R" APY="${APY:-python3}"
I="$KDIR/install_S1131_VEHICLE_PAPERS.sh"; U="$KDIR/undo_s1131.sh"
same() { for f in $FOUR; do cmp -s "$LIVE/assetapp/$f" "$R/root/assetapp/$f" || return 1; done; }
allnew() { for f in $FOUR; do cmp -s "$KDIR/$f" "$R/root/assetapp/$f" || return 1; done; }
tb() { python3 -c "import sqlite3,sys;d=sqlite3.connect(sys.argv[1]);print(d.execute(\"select count(*) from sqlite_master where name in ('renewal_done','renewal_paper')\").fetchone()[0])" "$R/root/assetapp/assets.db" 2>/dev/null; }
opn() { python3 -c "import sqlite3,sys;d=sqlite3.connect(sys.argv[1]);print(d.execute('select count(*) from renewal_item where closed=0').fetchone()[0])" "$R/root/assetapp/assets.db" 2>/dev/null; }
if [ "${PART:-1}" = 1 ]; then
mk; out=$(DRY=1 bash "$I" 2>&1); echo "$out" | tail -3; echo "$out" | grep -q "DRY RUN: every gate" && same && [ "$(opn)" = 3 ]; ok $? "dry run: green, nothing written"
for at in 4 5; do mk; out=$(REHEARSE_RED_AT=$at bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same; ok $? "a red at [$at/6]: files put back"; done
fi
if [ "${PART:-2}" = 2 ] || [ "${PART:-}" = "" ]; then
mk; out=$(bash "$I" 2>&1); echo "$out" | tail -5; echo "$out" | grep -q "INSTALLED" && allnew && [ "$(opn)" = 3 ] && ls "$R/root/assetapp/"assets.db.bak_S1131_* >/dev/null; ok $? "install: placed, read back, no row closed, the database backed up"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "ALREADY INSTALLED"; ok $? "again: already installed"
out=$(bash "$U" 2>&1); echo "$out" | tail -2; echo "$out" | grep -q "UNDONE" && same; ok $? "undo: both files back"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED" && allnew; ok $? "reinstall: placed"
echo "# a later kit" >> "$R/root/assetapp/renewals_one.py"; out=$(bash "$U" 2>&1); echo "$out" | grep -q "a later change"; ok $? "undo refused after a later change"
fi
if [ "${PART:-3}" = 3 ] || [ "${PART:-}" = "" ]; then
mk; echo "# drift" >> "$R/root/assetapp/renewals_one.py"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "changed after this kit was built"; ok $? "a wrong FROM refused, nothing placed"
printf '#!/bin/bash\necho "gunicorn[1]: Traceback (most recent call last):"\necho "gunicorn[1]: Message: Worker (pid:9) was sent SIGTERM!"\necho "gunicorn[2]: [INFO] Starting gunicorn 23.0.0"\necho "gunicorn[3]: [INFO] Booting worker"\n' > "$R/flog_old"; chmod +x "$R/flog_old"
mk; out=$(LOG_CMD="$R/flog_old" bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED" && ! echo "$out" | grep -q "RED after placing"; ok $? "the OLD server's shutdown traceback does not stop the install"
printf '#!/bin/bash\necho "gunicorn[2]: [INFO] Starting gunicorn 23.0.0"\necho "gunicorn[3]: Traceback (most recent call last):"\n' > "$R/flog_new"; chmod +x "$R/flog_new"
mk; out=$(LOG_CMD="$R/flog_new" bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same; ok $? "a NEW server's traceback stops it and puts both files back"
fi
rm -rf "$R"
echo "S1131 rehearsal part ${PART:-all}: $PASS/$((PASS+FAILN))"
