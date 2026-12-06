#!/bin/bash
# rehearse_s1137.sh -- kit S1137 on a MADE-UP root (never /root), one step per run (each install runs seven walks):
#   STEP=1 dry run (the data step's photo shown, nothing written, nothing read) · 2 red at [4/6] · 3 red at [5/6] · 4 install (the
#   database backed up; the reader has no key here, so the data step reads nothing and says so) · 5 again = ALREADY INSTALLED, then
#   undo · 6 reinstall, then undo refused after a later change · 7 a wrong FROM refused · 8 the old server's traceback ignored ·
#   9 a new one stops it. The made-up database is made by the real app itself: one made-up photo read the OLD way (one slip), its file.
# usage: STEP=n bash rehearse_s1137.sh <tree: assetapp/ (the box's files today)> <repo dir holding deploy_kits/ (S831, S913, S1133)> <work dir>
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; LIVE="$1"; RP="$2"; R="$3"; mkdir -p "$R"
FOUR="procroom.py"
ok() { if [ "$1" = 0 ]; then echo "PASS $2"; else echo "FAIL $2"; fi; }
mk() { rm -rf "$R/root" "$R/sys.log"; mkdir -p "$R/root/deploy" "$R/root/assetapp/uploads/procroom_month"; cp -r "$LIVE/assetapp/." "$R/root/assetapp/"; rm -f "$R/root/assetapp/assets.db"
  printf '\xff\xd8\xff\xe0made-up' > "$R/root/assetapp/uploads/procroom_month/proc_2031-03_c0c0c0c0c0c0.jpg"
  (cd "$R/root/assetapp" && ASSETS_DB="$R/root/assetapp/assets.db" ASSETS_UPLOADS="$R/root/assetapp/uploads" SCANAPP_ANTHROPIC_KEY_FILE="$R/nokey" python3 -B -c "
import sys; sys.path.insert(0, '.'); import asset_register as a, sqlite3, procroom as pr
d = sqlite3.connect(a.DB_PATH)
have = {r[1] for r in d.execute('PRAGMA table_info(bills)')}
for c in ('page_of', 'subgroup'):
    if c not in have: d.execute('ALTER TABLE bills ADD COLUMN %s TEXT' % c)
d.commit(); pr.seed_step(a.DB_PATH, out=lambda *_: None)
d.execute(\"INSERT INTO proc_photo(ym, stored, orig_name, md5, bytes, by_whom, at, read_state, read_json) VALUES('2031-03','proc_2031-03_c0c0c0c0c0c0.jpg','made-up march.jpeg','c0c0',12,'reh','2031-03-31 10:00:00','read','{\\\"bill_date\\\": \\\"2031-03-06\\\", \\\"items\\\": [{\\\"name\\\": \\\"Fibrecast\\\", \\\"qty\\\": 12}]}')\")
d.commit()" >/dev/null 2>&1); }
printf '#!/bin/bash\necho "$@" >> "$SYSLOG"; exit 0\n' > "$R/fsys"
printf '#!/bin/bash\necho 200\n' > "$R/fhz"; printf '#!/bin/bash\ntrue\n' > "$R/flog"; chmod +x "$R"/f*
export ROOT="$R/root" SYSTEMCTL="$R/fsys" SYSLOG="$R/sys.log" HEALTH_CMD="$R/fhz" LOG_CMD="$R/flog" REPO="$RP"
export LOCK="$R/lock" NAP=0 TMPW="$R" APY="${APY:-python3}" SCANAPP_ANTHROPIC_KEY_FILE="$R/nokey"
I="$KDIR/install_S1137_MONTH_SLIPS.sh"; U="$KDIR/undo_s1137.sh"
same() { for f in $FOUR; do cmp -s "$LIVE/assetapp/$f" "$R/root/assetapp/$f" || return 1; done; }
allnew() { for f in $FOUR; do cmp -s "$KDIR/$f" "$R/root/assetapp/$f" || return 1; done; }
case "${STEP:-0}" in
1) mk; out=$(DRY=1 bash "$I" 2>&1); echo "$out" | tail -4; echo "$out" | grep -q "DRY RUN: every gate" && echo "$out" | grep -q "made-up march.jpeg) -- would be read" && same; ok $? "dry run: green, the photo to read shown on a copy, nothing written";;
2|3) at=$((STEP+2)); mk; out=$(REHEARSE_RED_AT=$at bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same; ok $? "a red at [$at/6]: procroom.py put back";;
4) mk; out=$(bash "$I" 2>&1); echo "$out" | tail -7; echo "$out" | grep -q "INSTALLED" && allnew && echo "$out" | grep -q "S1137 data: nothing read" && ls "$R/root/assetapp/"assets.db.bak_S1137_* >/dev/null; ok $? "install: placed, read back, the database backed up; no key here -- nothing read, said so";;
5) out=$(bash "$I" 2>&1); echo "$out" | grep -q "ALREADY INSTALLED"; ok $? "again: already installed"
   out=$(bash "$U" 2>&1); echo "$out" | tail -2; echo "$out" | grep -q "UNDONE" && same; ok $? "undo: procroom.py back";;
6) out=$(bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED" && allnew; ok $? "reinstall: placed again"
   echo "# a later kit" >> "$R/root/assetapp/procroom.py"; out=$(bash "$U" 2>&1); echo "$out" | grep -q "a later change"; ok $? "undo refused after a later change";;
7) mk; echo "# drift" >> "$R/root/assetapp/procroom.py"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "changed after this kit was built"; ok $? "a wrong FROM refused, nothing placed";;
8) printf '#!/bin/bash\necho "gunicorn[1]: Traceback (most recent call last):"\necho "gunicorn[2]: [INFO] Starting gunicorn 23.0.0"\necho "gunicorn[3]: [INFO] Booting worker"\n' > "$R/flog_old"; chmod +x "$R/flog_old"
   mk; out=$(LOG_CMD="$R/flog_old" bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED" && ! echo "$out" | grep -q "RED after placing"; ok $? "the OLD server's shutdown traceback does not stop the install";;
9) printf '#!/bin/bash\necho "gunicorn[2]: [INFO] Starting gunicorn 23.0.0"\necho "gunicorn[3]: Traceback (most recent call last):"\n' > "$R/flog_new"; chmod +x "$R/flog_new"
   mk; out=$(LOG_CMD="$R/flog_new" bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same; ok $? "a NEW server's traceback stops it and puts procroom.py back";;
*) echo "STEP=1..9";;
esac
