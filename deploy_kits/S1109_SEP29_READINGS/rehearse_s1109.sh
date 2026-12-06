#!/bin/bash
# rehearse_s1109.sh -- kit S1109 on a MADE-UP root (never /root), one step per call (the steps share the folder given):
#   seed · dry · red4 · red5 · install · again · pass · pass2 · undo · reinstall · undo_refused · wrong_from · oldlog · newlog
# The made-up database is made by the app itself, with a made-up 29-Sep batch: B-0060 (a real short name), B-0075 (a '1.00' line in
# both stores), B-0086 (two number lines in both stores, the supplier misread), B-0100 (a pharmacy-lane paper for the desk).
# usage: bash rehearse_s1109.sh <step> <work folder> <tree holding assetapp/, shared/ and finance/ (the live shape)> <repo dir holding deploy_kits/>
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; STEP="$1"; R="$2"; LIVE="$3"; RP="$4"
ok() { if [ "$1" = 0 ]; then echo "PASS $2"; echo "PASS $2" >> "$R/results"; else echo "FAIL $2"; echo "FAIL $2" >> "$R/results"; fi; }
mk() { rm -rf "$R/root"; mkdir -p "$R/root/deploy"; cp -r "$LIVE/assetapp" "$LIVE/shared" "$R/root/"; [ -d "$LIVE/finance" ] && cp -r "$LIVE/finance" "$R/root/"; mkdir -p "$R/root/finance"; cp "$R/seed/fin.db" "$R/root/finance/finance.db"; cp "$R/seed/assets.db" "$R/root/assetapp/assets.db"; }
export ROOT="$R/root" SYSTEMCTL="$R/fsys" SYSLOG="$R/sys.log" HEALTH_CMD="$R/fhz" LOG_CMD="${LOG_CMD:-$R/flog}" REPO="$RP"
export LOCK="$R/lock" NAP=0 TMPW="$R" APY="${APY:-python3}"
I="$KDIR/install_S1109_SEP29_READINGS.sh"; U="$KDIR/undo_s1109.sh"; P="$KDIR/pass_s1109.sh"
DUO="assetapp/asset_register.py"
same() { for f in $DUO; do cmp -s "$LIVE/$f" "$R/root/$f" || return 1; done; }
allnew() { for f in $DUO; do cmp -s "$KDIR/$(basename "$f")" "$R/root/$f" || return 1; done; }
q() { python3 -c "import sqlite3,sys; d=sqlite3.connect(sys.argv[1]); print(d.execute(sys.argv[2], sys.argv[3:]).fetchone()[0])" "$R/root/assetapp/assets.db" "$@"; }
n86() { q "SELECT COUNT(*) FROM bill_items i JOIN bills b ON b.id=i.bill_id WHERE b.stamp_no='B-0086'"; }
v86() { q "SELECT vendor FROM bills WHERE stamp_no='B-0086'"; }
l100() { q "SELECT COALESCE(lane,'') || '/' || kind || '/' || status FROM bills WHERE stamp_no='B-0100'"; }
case "$STEP" in
seed)
  rm -rf "$R"; mkdir -p "$R/seed/up"; : > "$R/results"
  (cd "$LIVE/assetapp" && ASSETS_DB="$R/seed/assets.db" ASSETS_UPLOADS="$R/seed/up" SHARED_LIB_DIR="$LIVE/shared" CLINIC_PORTAL_DIR="$R/noportal" \
     FINANCE_LOCAL_URL="http://127.0.0.1:9" FINANCE_DB_FOR_SCANS="$R/seed/fin.db" SPINE_DB_FOR_SCANS="$R/seed/sp.db" \
     python3 -B -W ignore -c "import asset_register" >/dev/null 2>&1)
  python3 - "$R/seed/assets.db" "$R/seed/fin.db" <<'PYEOF'
import sqlite3, sys, json
d = sqlite3.connect(sys.argv[1])
t = "2026-09-29"
d.execute("CREATE TABLE IF NOT EXISTS claude_reading(bill_id INTEGER PRIMARY KEY, at TEXT, model TEXT, ok INTEGER NOT NULL DEFAULT 0, doc_kind TEXT, data TEXT, error TEXT)")
def ins(stamp, vendor, no, amt, items):
    i = d.execute("INSERT INTO bills(kind, vendor, bill_no, total_amount, status, lane, created_at, submitted_at, stamp_no, ocr_status, source_stored) "
                  "VALUES('Pharmacy',?,?,?,'captured','pharmacy',?,?,?,'read','reh.pdf')", (vendor, no, amt, t + " 18:00:00", t + " 18:30:00", stamp)).lastrowid
    for nm, qty in items:
        d.execute("INSERT INTO bill_items(bill_id, item_name, quantity) VALUES(?,?,?)", (i, nm, qty))
    d.execute("INSERT INTO claude_reading(bill_id, at, model, ok, doc_kind, data) VALUES(?,?,?,?,?,?)",
              (i, t, "reh", 1, "tax_invoice", json.dumps({"doc_kind": "tax_invoice", "items": [{"name": n, "qty": q} for n, q in items]})))
ins("B-0060", "REHEARSAL KEDAR", "K-60", 500, [("MEG QCS", 2)])
ins("B-0075", "REHEARSAL DEEPAM", "D-75", 900, [("1.00", 5), ("ZYLORIC 100", 3)])
ins("B-0086", "CUNINA PHARMACEUTICALS PVT. LTD.", "G-86", 2557, [("3096065", 10), ("3096065", 5)])
ins("B-0100", "REHEARSAL ELECTRICALS", "E-100", 4100, [("COPPER WIRE", 1)])
d.commit()
f = sqlite3.connect(sys.argv[2])
f.execute("CREATE TABLE purchase_bill(id INTEGER PRIMARY KEY, supplier TEXT)"); f.execute("CREATE TABLE purchase_scan_link(asset_bill_id INTEGER)"); f.commit()
PYEOF
  printf '#!/bin/bash\necho "$@" >> "$SYSLOG"; exit 0\n' > "$R/fsys"
  printf '#!/bin/bash\necho 200\n' > "$R/fhz"; printf '#!/bin/bash\ntrue\n' > "$R/flog"; chmod +x "$R"/f*
  printf '#!/bin/bash\necho "gunicorn[1]: Traceback (most recent call last):"\necho "gunicorn[1]: Worker (pid:9) was sent SIGTERM!"\necho "gunicorn[2]: [INFO] Starting gunicorn 23.0.0"\necho "gunicorn[3]: [INFO] Booting worker"\n' > "$R/flog_old"
  printf '#!/bin/bash\necho "gunicorn[2]: [INFO] Starting gunicorn 23.0.0"\necho "gunicorn[3]: S1109 guard: OperationalError"\n' > "$R/flog_new"; chmod +x "$R"/flog_*
  echo "seeded";;
dry) mk; out=$(DRY=1 bash "$I" 2>&1); echo "$out" | tail -2; echo "$out" | grep -q "DRY RUN: every gate" && echo "$out" | grep -q "junk lines 6 . B-0086: supplier .* . B-0100: Pharmacy lane -> Clinic lane, draft (on the sorting desk) . on the copy: applied" && same && [ "$(n86)" = 2 ]; ok $? "dry run: green, the copy check lists 6 junk lines and applies/undoes them on the copy, nothing written";;
red4|red5) mk; out=$(REHEARSE_RED_AT=${STEP#red} bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same; ok $? "a red at [${STEP#red}/6]: the file put back";;
install) mk; out=$(bash "$I" 2>&1); echo "$out" | tail -9; echo "$out" | grep -q "INSTALLED" && allnew && [ "$(n86)" = 2 ] && echo "$out" | grep -q "^  - B-0086 item '3096065' qty 10" && echo "$out" | grep -q "^  - B-0075 reading '1.00'"; ok $? "install: placed, read back, no paper changed, the [5/6] list printed line by line";;
again) out=$(bash "$I" 2>&1); echo "$out" | grep -q "ALREADY INSTALLED"; ok $? "again: already installed";;
pass) out=$(timeout 120 bash "$P" 2>&1); echo "$out" | tail -2; echo "$out" | grep -q "PASS DONE" && [ "$(n86)" = 0 ] && [ "$(v86)" = "GUNINA PHARMACEUTICALS PVT LTD" ] && [ "$(l100)" = "clinic/Consumable/draft" ] && echo "$out" | grep -q "could not name" && ls "$R/root/assetapp/" | grep -q "assets.db.bak_S1109_pass_" && [ -f "$R/root/assetapp/s1109_before.json" ]; ok $? "the pass: the copy made; junk out; B-0086 (no reader here) lines gone, said so, Marg's spelling; B-0100 a clinic draft";;
pass2) out=$(timeout 120 bash "$P" 2>&1); echo "$out" | grep -q "junk lines 0 . changes 0"; ok $? "the pass again: nothing more";;
undo) out=$(bash "$U" 2>&1); echo "$out" | tail -2; echo "$out" | grep -q "UNDONE" && same && [ "$(n86)" = 2 ] && [ "$(v86)" = "CUNINA PHARMACEUTICALS PVT. LTD." ] && [ "$(l100)" = "pharmacy/Pharmacy/captured" ]; ok $? "undo: every row back, the file back";;
reinstall) out=$(bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED" && allnew; ok $? "reinstall: placed";;
undo_refused) echo "# a later kit" >> "$R/root/assetapp/asset_register.py"; out=$(bash "$U" 2>&1); echo "$out" | grep -q "a later change"; ok $? "undo refused after a later change";;
wrong_from) mk; echo "# drift" >> "$R/root/assetapp/asset_register.py"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "changed after this kit was built" && [ ! -e "$R/root/assetapp/asset_register.py.bak_S1109_063af088" ]; ok $? "a wrong FROM refused, nothing placed";;
oldlog) mk; out=$(LOG_CMD="$R/flog_old" bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED" && ! echo "$out" | grep -q "RED after placing"; ok $? "the OLD server's shutdown traceback does not stop the install";;
newlog) mk; out=$(LOG_CMD="$R/flog_new" bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same; ok $? "a NEW server's S1109 failure stops it and puts the files back";;
summary) echo "S1109 rehearsal $(grep -c '^PASS' "$R/results")/$(grep -c . "$R/results")"; grep '^FAIL' "$R/results";;
esac
