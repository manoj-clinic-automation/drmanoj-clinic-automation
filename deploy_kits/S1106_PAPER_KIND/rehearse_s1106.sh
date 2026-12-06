#!/bin/bash
# rehearse_s1106.sh -- kit S1106 on a MADE-UP root (never /root), one step per call (the steps share the folder given):
#   seed · dry · red4 · red5 · install · again · pass · pass2 · undo · reinstall · undo_refused · wrong_from · oldlog · newlog
# The made-up database is made by the app itself, with one made-up pharmacy paper read as an estimate (the heal marks it) and one
# made-up clinic paper of a made-up Marg dealer with no number (the heal reads it again; with no reader on, it stays).
# usage: bash rehearse_s1101.sh <step> <work folder> <tree holding assetapp/, shared/ and finance/ (the live shape)> <repo dir holding deploy_kits/>
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; STEP="$1"; R="$2"; LIVE="$3"; RP="$4"
ok() { if [ "$1" = 0 ]; then echo "PASS $2"; echo "PASS $2" >> "$R/results"; else echo "FAIL $2"; echo "FAIL $2" >> "$R/results"; fi; }
mk() { rm -rf "$R/root"; mkdir -p "$R/root/deploy"; cp -r "$LIVE/assetapp" "$LIVE/shared" "$R/root/"; [ -d "$LIVE/finance" ] && cp -r "$LIVE/finance" "$R/root/"; mkdir -p "$R/root/finance"; cp "$R/seed/fin.db" "$R/root/finance/finance.db"; cp "$R/seed/assets.db" "$R/root/assetapp/assets.db"; }
export ROOT="$R/root" SYSTEMCTL="$R/fsys" SYSLOG="$R/sys.log" HEALTH_CMD="$R/fhz" LOG_CMD="${LOG_CMD:-$R/flog}" REPO="$RP"
export LOCK="$R/lock" NAP=0 TMPW="$R" APY="${APY:-python3}"
I="$KDIR/install_S1106_PAPER_KIND.sh"; U="$KDIR/undo_s1106.sh"; P="$KDIR/pass_s1106.sh"
DUO="assetapp/asset_register.py assetapp/sorting_desk.py shared/scan_checks_s441.py"
same() { for f in $DUO; do cmp -s "$LIVE/$f" "$R/root/$f" || return 1; done; }
allnew() { for f in $DUO; do cmp -s "$KDIR/$(basename "$f")" "$R/root/$f" || return 1; done; }
st() { python3 -c "import sqlite3,sys; d=sqlite3.connect(sys.argv[1]); print(d.execute(\"SELECT kind FROM bills WHERE stamp_no=?\", (sys.argv[2],)).fetchone()[0])" "$R/root/assetapp/assets.db" "$1"; }
case "$STEP" in
seed)
  rm -rf "$R"; mkdir -p "$R/seed/up"; : > "$R/results"
  (cd "$LIVE/assetapp" && ASSETS_DB="$R/seed/assets.db" ASSETS_UPLOADS="$R/seed/up" SHARED_LIB_DIR="$LIVE/shared" CLINIC_PORTAL_DIR="$R/noportal" \
     FINANCE_LOCAL_URL="http://127.0.0.1:9" FINANCE_DB_FOR_SCANS="$R/seed/fin.db" SPINE_DB_FOR_SCANS="$R/seed/sp.db" \
     python3 -B -W ignore -c "import asset_register" >/dev/null 2>&1)
  python3 - "$R/seed/assets.db" "$R/seed/fin.db" <<'PYEOF'
import sqlite3, sys, datetime, json
d = sqlite3.connect(sys.argv[1])
t = (datetime.date.today() - datetime.timedelta(days=3)).isoformat()
d.execute("CREATE TABLE IF NOT EXISTS claude_reading(bill_id INTEGER PRIMARY KEY, at TEXT, model TEXT, ok INTEGER NOT NULL DEFAULT 0, doc_kind TEXT, data TEXT, error TEXT)")
def ins(stamp, vendor, no, amt, kind, lane, status, rk):
    i = d.execute("INSERT INTO bills(kind, vendor, bill_no, total_amount, status, lane, created_at, submitted_at, stamp_no, ocr_status, source_stored) "
                  "VALUES(?,?,?,?,?,?,?,?,?,?,?)", (kind, vendor, no, amt, status, lane, t + " 06:00:00", t + " 11:30:00", stamp, "read", "reh.pdf")).lastrowid
    d.execute("INSERT INTO claude_reading(bill_id, at, model, ok, doc_kind, data) VALUES(?,?,?,?,?,?)", (i, t, "reh", 1, rk, json.dumps({"doc_kind": rk})))
ins("B-REH1", "REHEARSAL SURGICALS", None, None, "Pharmacy", "pharmacy", "captured", "estimate")
ins("B-REH3", "REHEARSALDEAL BAREILLY", None, 1557, "Consumable", "clinic", "draft", "other")
d.commit()
f = sqlite3.connect(sys.argv[2])
f.execute("CREATE TABLE purchase_bill(id INTEGER PRIMARY KEY, supplier TEXT)"); f.execute("CREATE TABLE purchase_scan_link(asset_bill_id INTEGER)")
f.execute("INSERT INTO purchase_bill(supplier) VALUES('REHEARSALDEAL BAREILLY')"); f.commit()
PYEOF
  printf '#!/bin/bash\necho "$@" >> "$SYSLOG"; exit 0\n' > "$R/fsys"
  printf '#!/bin/bash\necho 200\n' > "$R/fhz"; printf '#!/bin/bash\ntrue\n' > "$R/flog"; chmod +x "$R"/f*
  printf '#!/bin/bash\necho "gunicorn[1]: Traceback (most recent call last):"\necho "gunicorn[1]: Worker (pid:9) was sent SIGTERM!"\necho "gunicorn[2]: [INFO] Starting gunicorn 23.0.0"\necho "gunicorn[3]: [INFO] Booting worker"\n' > "$R/flog_old"
  printf '#!/bin/bash\necho "gunicorn[2]: [INFO] Starting gunicorn 23.0.0"\necho "gunicorn[3]: S1106 recognise: OperationalError"\n' > "$R/flog_new"; chmod +x "$R"/flog_*
  echo "seeded";;
dry) mk; out=$(DRY=1 bash "$I" 2>&1); echo "$out" | tail -2; echo "$out" | grep -q "DRY RUN: every gate" && echo "$out" | grep -q "estimates to mark 1 (B-REH1) . summaries to read again 1 (B-REH3) . pharmacy rows re-kinded on the copy 1" && same && [ "$(st B-REH1)" = Pharmacy ]; ok $? "dry run: green, the copy check lists the made-up estimate and summary, nothing written";;
red4|red5) mk; out=$(REHEARSE_RED_AT=${STEP#red} bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same; ok $? "a red at [${STEP#red}/6]: the three files put back";;
install) mk; out=$(bash "$I" 2>&1); echo "$out" | tail -4; echo "$out" | grep -q "INSTALLED" && allnew && [ "$(st B-REH1)" = Pharmacy ] && echo "$out" | grep -q "^\[5/6\].*estimates to mark 1 (B-REH1)"; ok $? "install: placed, read back, no paper changed, the [5/6] list printed";;
again) out=$(bash "$I" 2>&1); echo "$out" | grep -q "ALREADY INSTALLED"; ok $? "again: already installed";;
pass) out=$(timeout 120 bash "$P" 2>&1); echo "$out" | tail -2; echo "$out" | grep -q "HEAL DONE" && echo "$out" | grep -q "summaries read again 1 (B-REH3)" && [ "$(st B-REH1)" = Estimate ] && [ "$(st B-REH3)" = Consumable ] && ls "$R/root/assetapp/" | grep -q "assets.db.bak_S1106_pass_"; ok $? "the heal: the copy made, the estimate marked 'Estimate', the unread summary left (no reader on)";;
pass2) out=$(timeout 120 bash "$P" 2>&1); echo "$out" | grep -q "estimates marked 0 (-) . summaries read again 1 (B-REH3) . moved to Pharmacy as a summary 0 (-)"; ok $? "the heal again: nothing more to mark; the unread summary read again, still left (no reader on)";;
undo) out=$(bash "$U" 2>&1); echo "$out" | tail -2; echo "$out" | grep -q "UNDONE" && same && [ "$(st B-REH1)" = Pharmacy ]; ok $? "undo: the estimate put back, the three files back";;
reinstall) out=$(bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED" && allnew; ok $? "reinstall: placed";;
undo_refused) echo "# a later kit" >> "$R/root/shared/scan_checks_s441.py"; out=$(bash "$U" 2>&1); echo "$out" | grep -q "a later change"; ok $? "undo refused after a later change";;
wrong_from) mk; echo "# drift" >> "$R/root/assetapp/sorting_desk.py"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "changed after this kit was built" && [ ! -e "$R/root/assetapp/asset_register.py.bak_S1106_6c3fae9d" ]; ok $? "a wrong FROM refused, nothing placed";;
oldlog) mk; out=$(LOG_CMD="$R/flog_old" bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED" && ! echo "$out" | grep -q "RED after placing"; ok $? "the OLD server's shutdown traceback does not stop the install";;
newlog) mk; out=$(LOG_CMD="$R/flog_new" bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same; ok $? "a NEW server's S1106 failure stops it and puts the files back";;
summary) echo "S1106 rehearsal $(grep -c '^PASS' "$R/results")/$(grep -c . "$R/results")"; grep '^FAIL' "$R/results";;
esac
