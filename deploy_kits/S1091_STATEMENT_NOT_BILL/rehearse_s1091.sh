#!/bin/bash
# rehearse_s1091.sh -- kit S1091 on a MADE-UP root (never /root): dry run · red at [4/6] · red at [5/6] · install · again · undo ·
# reinstall · undo refused after a later change · a wrong FROM refused · the old server's traceback ignored · a new one stops it.
# The made-up database is made by the app itself, with one made-up statement set aside as a double of a made-up bill (the 03-Dec shape).
# usage: bash rehearse_s1091.sh <tree holding assetapp/, shared/ and finance/ (the live shape)> <repo dir holding deploy_kits/S973_VOUCHER_SCANS + S1052_RETURN_SLIP_FILED>
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; LIVE="$1"; RP="$2"
R=$(mktemp -d "${TMPDIR:-/tmp}/s1091_reh_XXXX"); PASS=0; FAILN=0
ok() { if [ "$1" = 0 ]; then PASS=$((PASS+1)); echo "PASS $2"; else FAILN=$((FAILN+1)); echo "FAIL $2"; fi; }
mkdir -p "$R/seed/up"
(cd "$LIVE/assetapp" && ASSETS_DB="$R/seed/assets.db" ASSETS_UPLOADS="$R/seed/up" SHARED_LIB_DIR="$LIVE/shared" CLINIC_PORTAL_DIR="$R/noportal" \
   FINANCE_LOCAL_URL="http://127.0.0.1:9" FINANCE_DB_FOR_SCANS="$R/seed/fin.db" SPINE_DB_FOR_SCANS="$R/seed/sp.db" \
   python3 -B -W ignore -c "import asset_register" >/dev/null 2>&1)
python3 - "$R/seed/assets.db" <<'PYEOF'
import sqlite3, sys
d = sqlite3.connect(sys.argv[1])
c = d.execute("INSERT INTO bills(kind, vendor, bill_no, bill_date, total_amount, status, lane, created_at, stamp_no, ocr_status) "
              "VALUES('Pharmacy','REHEARSAL DEALER','RD-1','2031-02-10',500,'captured','pharmacy','2031-03-12 06:00:00','B-REH1','read')")
b = c.lastrowid
d.execute("INSERT INTO bills(kind, doc_kind, vendor, bill_no, bill_date, total_amount, status, lane, created_at, stamp_no, ocr_status, dup_of, dup_flag, "
          "dup_why, approved_by) VALUES('Summary','summary','REHEARSAL DEALER',NULL,'2031-02-28',500,'rejected','pharmacy','2031-03-12 06:10:00',"
          "'B-REH2','read',?,'yes','S441 person: the same paper (rehearsal)','server (S441 double-scan rule)')", (b,))
d.commit()
PYEOF
mk() { rm -rf "$R/root"; mkdir -p "$R/root/deploy"; cp -r "$LIVE/assetapp" "$LIVE/shared" "$R/root/"; [ -d "$LIVE/finance" ] && cp -r "$LIVE/finance" "$R/root/"; cp "$R/seed/assets.db" "$R/root/assetapp/assets.db"; }
printf '#!/bin/bash\necho "$@" >> "$SYSLOG"; exit 0\n' > "$R/fsys"
printf '#!/bin/bash\necho 200\n' > "$R/fhz"; printf '#!/bin/bash\ntrue\n' > "$R/flog"; chmod +x "$R"/f*
export ROOT="$R/root" SYSTEMCTL="$R/fsys" SYSLOG="$R/sys.log" HEALTH_CMD="$R/fhz" LOG_CMD="$R/flog" REPO="$RP"
export LOCK="$R/lock" NAP=0 TMPW="$R" APY="${APY:-python3}"
I="$KDIR/install_S1091_STATEMENT_NOT_BILL.sh"; U="$KDIR/undo_s1091.sh"
TRIO="assetapp/asset_register.py assetapp/claude_reader.py shared/scan_checks_s441.py"
same() { for f in $TRIO; do cmp -s "$LIVE/$f" "$R/root/$f" || return 1; done; }
allnew() { for f in $TRIO; do cmp -s "$KDIR/$(basename "$f")" "$R/root/$f" || return 1; done; }
mk; out=$(DRY=1 bash "$I" 2>&1); echo "$out" | tail -3; echo "$out" | grep -q "DRY RUN: every gate" && echo "$out" | grep -q "put back 1 (B-REH2)" && same; ok $? "dry run: green, the copy pass puts back the made-up statement, nothing written"
for at in 4 5; do mk; out=$(REHEARSE_RED_AT=$at bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same; ok $? "a red at [$at/6]: the three files put back"; done
mk; out=$(bash "$I" 2>&1); echo "$out" | tail -3; echo "$out" | grep -q "INSTALLED" && allnew; ok $? "install: placed, read back"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "ALREADY INSTALLED"; ok $? "again: already installed"
out=$(bash "$U" 2>&1); echo "$out" | tail -1; echo "$out" | grep -q "UNDONE" && same; ok $? "undo: the three files back"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED" && allnew; ok $? "reinstall: placed"
echo "# a later kit" >> "$R/root/shared/scan_checks_s441.py"; out=$(bash "$U" 2>&1); echo "$out" | grep -q "a later change"; ok $? "undo refused after a later change"
mk; echo "# drift" >> "$R/root/assetapp/claude_reader.py"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "changed after this kit was built" && [ ! -e "$R/root/assetapp/asset_register.py.bak_S1091_725aa710" ]; ok $? "a wrong FROM refused, nothing placed"
printf '#!/bin/bash\necho "gunicorn[1]: Traceback (most recent call last):"\necho "gunicorn[1]: Worker (pid:9) was sent SIGTERM!"\necho "gunicorn[2]: [INFO] Starting gunicorn 23.0.0"\necho "gunicorn[3]: [INFO] Booting worker"\n' > "$R/flog_old"; chmod +x "$R/flog_old"
mk; out=$(LOG_CMD="$R/flog_old" bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED" && ! echo "$out" | grep -q "RED after placing"; ok $? "the OLD server's shutdown traceback does not stop the install"
printf '#!/bin/bash\necho "gunicorn[2]: [INFO] Starting gunicorn 23.0.0"\necho "gunicorn[3]: S1091 start settle failed: OperationalError"\n' > "$R/flog_new"; chmod +x "$R/flog_new"
mk; out=$(LOG_CMD="$R/flog_new" bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same; ok $? "a NEW server's S1091 failure stops it and puts the files back"
rm -rf "$R"
echo "S1091 rehearsal $PASS/$((PASS+FAILN))"
