#!/bin/bash
# rehearse_s1101.sh -- kit S1101 on a MADE-UP root (never /root), one step per call (the steps share the folder given):
#   seed · dry · red4 · red5 · install · again · pass · pass2 · undo · reinstall · undo_refused · wrong_from · oldlog · newlog
# The made-up database is made by the app itself, with one made-up corrected re-issue set aside by the server (the S441 rule of
# before this kit) -- the pass must put it back -- and one made-up person's 'same' that must stay.
# usage: bash rehearse_s1101.sh <step> <work folder> <tree holding assetapp/, shared/ and finance/ (the live shape)> <repo dir holding deploy_kits/>
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; STEP="$1"; R="$2"; LIVE="$3"; RP="$4"
ok() { if [ "$1" = 0 ]; then echo "PASS $2"; echo "PASS $2" >> "$R/results"; else echo "FAIL $2"; echo "FAIL $2" >> "$R/results"; fi; }
mk() { rm -rf "$R/root"; mkdir -p "$R/root/deploy"; cp -r "$LIVE/assetapp" "$LIVE/shared" "$R/root/"; [ -d "$LIVE/finance" ] && cp -r "$LIVE/finance" "$R/root/"; cp "$R/seed/assets.db" "$R/root/assetapp/assets.db"; }
export ROOT="$R/root" SYSTEMCTL="$R/fsys" SYSLOG="$R/sys.log" HEALTH_CMD="$R/fhz" LOG_CMD="${LOG_CMD:-$R/flog}" REPO="$RP"
export LOCK="$R/lock" NAP=0 TMPW="$R" APY="${APY:-python3}"
I="$KDIR/install_S1101_ONE_DUP_RULE.sh"; U="$KDIR/undo_s1101.sh"; P="$KDIR/pass_s1101.sh"
DUO="assetapp/asset_register.py shared/scan_checks_s441.py"
same() { for f in $DUO; do cmp -s "$LIVE/$f" "$R/root/$f" || return 1; done; }
allnew() { for f in $DUO; do cmp -s "$KDIR/$(basename "$f")" "$R/root/$f" || return 1; done; }
st() { python3 -c "import sqlite3,sys; d=sqlite3.connect(sys.argv[1]); print(d.execute(\"SELECT status FROM bills WHERE stamp_no=?\", (sys.argv[2],)).fetchone()[0])" "$R/root/assetapp/assets.db" "$1"; }
case "$STEP" in
seed)
  rm -rf "$R"; mkdir -p "$R/seed/up"; : > "$R/results"
  (cd "$LIVE/assetapp" && ASSETS_DB="$R/seed/assets.db" ASSETS_UPLOADS="$R/seed/up" SHARED_LIB_DIR="$LIVE/shared" CLINIC_PORTAL_DIR="$R/noportal" \
     FINANCE_LOCAL_URL="http://127.0.0.1:9" FINANCE_DB_FOR_SCANS="$R/seed/fin.db" SPINE_DB_FOR_SCANS="$R/seed/sp.db" \
     python3 -B -W ignore -c "import asset_register" >/dev/null 2>&1)
  python3 - "$R/seed/assets.db" <<'PYEOF'
import sqlite3, sys, datetime
d = sqlite3.connect(sys.argv[1])
t = (datetime.date.today() - datetime.timedelta(days=3)).isoformat()
def ins(stamp, no, amt, **kw):
    cols = dict(kind="Pharmacy", vendor="REHEARSAL DEALER", bill_no=no, bill_date="2031-02-10", total_amount=amt, status="captured",
                lane="pharmacy", created_at=t + " 06:00:00", stamp_no=stamp, ocr_status="read", fpc=kw.pop("fpc"))
    cols.update(kw)
    return d.execute("INSERT INTO bills(%s) VALUES(%s)" % (",".join(cols), ",".join("?" * len(cols))), tuple(cols.values())).lastrowid
a = ins("B-REH1", "RD-1", 1400, fpc="1111111111111111")
ins("B-REH2", "RD-1", 1410, fpc="eeeeeeeeeeeeeeee", status="rejected", dup_of=a, dup_flag="yes",
    dup_why="S441 sure: supplier + bill-number tail + amount within 2%", approved_by="server (S441 double-scan rule)")
c = ins("B-REH3", "RD-7", 900, fpc="2222222222222222")
ins("B-REH4", "RD-7", 905, fpc="dddddddddddddddd", status="rejected", dup_of=c, dup_flag="yes",
    dup_why="S441 person: the same paper (rehearsal)", approved_by="server (S441 double-scan rule)")
d.commit()
PYEOF
  printf '#!/bin/bash\necho "$@" >> "$SYSLOG"; exit 0\n' > "$R/fsys"
  printf '#!/bin/bash\necho 200\n' > "$R/fhz"; printf '#!/bin/bash\ntrue\n' > "$R/flog"; chmod +x "$R"/f*
  printf '#!/bin/bash\necho "gunicorn[1]: Traceback (most recent call last):"\necho "gunicorn[1]: Worker (pid:9) was sent SIGTERM!"\necho "gunicorn[2]: [INFO] Starting gunicorn 23.0.0"\necho "gunicorn[3]: [INFO] Booting worker"\n' > "$R/flog_old"
  printf '#!/bin/bash\necho "gunicorn[2]: [INFO] Starting gunicorn 23.0.0"\necho "gunicorn[3]: S1101 sweep: OperationalError"\n' > "$R/flog_new"; chmod +x "$R"/flog_*
  echo "seeded";;
dry) mk; out=$(DRY=1 bash "$I" 2>&1); echo "$out" | tail -2; echo "$out" | grep -q "DRY RUN: every gate" && echo "$out" | grep -q "put back 1 (B-REH2; pharmacy B-REH2)" && same && [ "$(st B-REH2)" = rejected ]; ok $? "dry run: green, the copy pass would put back the made-up re-issue only, nothing written";;
red4|red5) mk; out=$(REHEARSE_RED_AT=${STEP#red} bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same; ok $? "a red at [${STEP#red}/6]: the two files put back";;
install) mk; out=$(bash "$I" 2>&1); echo "$out" | tail -4; echo "$out" | grep -q "INSTALLED" && allnew && [ "$(st B-REH2)" = rejected ] && echo "$out" | grep -q "^\[5/6\].*put back 1 (B-REH2"; ok $? "install: placed, read back, no paper changed, the [5/6] list printed";;
again) out=$(bash "$I" 2>&1); echo "$out" | grep -q "ALREADY INSTALLED"; ok $? "again: already installed";;
pass) out=$(bash "$P" 2>&1); echo "$out" | tail -2; echo "$out" | grep -q "PASS DONE" && [ "$(st B-REH2)" = captured ] && [ "$(st B-REH4)" = rejected ] && ls "$R/root/assetapp/" | grep -q "assets.db.bak_S1101_pass_"; ok $? "the pass: the copy made, the server's re-issue set-aside put back, the person's 'same' kept";;
pass2) out=$(bash "$P" 2>&1); echo "$out" | grep -q "put back 0 (-" ; ok $? "the pass again: nothing more";;
undo) out=$(bash "$U" 2>&1); echo "$out" | tail -2; echo "$out" | grep -q "UNDONE" && same && [ "$(st B-REH2)" = rejected ]; ok $? "undo: the pass put back, the two files back";;
reinstall) out=$(bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED" && allnew; ok $? "reinstall: placed";;
undo_refused) echo "# a later kit" >> "$R/root/shared/scan_checks_s441.py"; out=$(bash "$U" 2>&1); echo "$out" | grep -q "a later change"; ok $? "undo refused after a later change";;
wrong_from) mk; echo "# drift" >> "$R/root/assetapp/asset_register.py"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "changed after this kit was built" && [ ! -e "$R/root/shared/scan_checks_s441.py.bak_S1101_d6f78a0f" ]; ok $? "a wrong FROM refused, nothing placed";;
oldlog) mk; out=$(LOG_CMD="$R/flog_old" bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED" && ! echo "$out" | grep -q "RED after placing"; ok $? "the OLD server's shutdown traceback does not stop the install";;
newlog) mk; out=$(LOG_CMD="$R/flog_new" bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same; ok $? "a NEW server's S1101 failure stops it and puts the files back";;
summary) echo "S1101 rehearsal $(grep -c '^PASS' "$R/results")/$(grep -c . "$R/results")"; grep '^FAIL' "$R/results";;
esac
