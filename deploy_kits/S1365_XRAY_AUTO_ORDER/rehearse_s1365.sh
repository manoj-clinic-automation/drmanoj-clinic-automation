#!/bin/bash
# rehearse_s1365.sh -- kit S1365 on a MADE-UP root (never /root). usage: REH_DIR=<dir> bash rehearse_s1365.sh <folder with the live xray_film.py + xray_place.py> <part>
#   parts: mk . dry . r4 . r5 . inst . again . undo . reinst . drift      (one made-up root kept in REH_DIR between calls)
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; LIVE="$1"; PART="$2"; R="${REH_DIR:?}"; mkdir -p "$R"
ok() { if [ "$1" = 0 ]; then echo "PASS $2"; else echo "FAIL $2"; fi; }
printf '#!/bin/bash\necho "$@" >> "$SYSLOG"\nexit 0\n' > "$R/fsys"; printf '#!/bin/bash\necho 200\n' > "$R/fhz"; printf '#!/bin/bash\ntrue\n' > "$R/flog"
printf '#!/bin/bash\nif [ "$1" = "-l" ]; then cat "$CRONFILE" 2>/dev/null; else cat "$1" > "$CRONFILE"; fi\n' > "$R/fcron"; chmod +x "$R"/f*
export ROOT="$R/root" SYSTEMCTL="$R/fsys" SYSLOG="$R/sys.log" HEALTH_CMD="$R/fhz" LOG_CMD="$R/flog" LOCK="$R/lock" NAP=0 TMPW="$R" APY="${APY:-python3}" VPY="${VPY:-python3}"
export CRONTAB_CMD="$R/fcron" CRONFILE="$R/crontab.txt" ASSETS_DB="$R/assets.db"
I="$KDIR/install_S1365_XRAY_AUTO_ORDER.sh"; U="$KDIR/undo_s1365.sh"
sig() { echo "$(md5sum "$R/root/finance/xray_film.py" | cut -c1-8) $([ -e "$R/root/finance/xray_order.py" ] && echo xo || echo noxo) cron$(grep -c S1365 "$R/crontab.txt") $(python3 -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1]); print('|'.join(r[0] for r in c.execute(\"SELECT value FROM setting WHERE key LIKE 'supplier_msg.local_%' ORDER BY key\")))" "$R/root/finance/finance.db")"; }
case "$PART" in
mk) rm -rf "$R/root" "$R/lock" "$R/crontab.txt"; mkdir -p "$R/root/finance" "$R/root/deploy"; cp "$LIVE/xray_film.py" "$LIVE/xray_place.py" "$R/root/finance/"
  echo "5 3 * * * true # someone else" > "$R/crontab.txt"
  python3 -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1]); c.execute('CREATE TABLE setting(key TEXT PRIMARY KEY, value TEXT)'); c.execute(\"INSERT INTO setting VALUES('supplier_msg.local_kinds','renewal,tax,pack')\"); c.execute(\"INSERT INTO setting VALUES('supplier_msg.local_callers','renewals_one,income_tax,packs')\"); c.commit()" "$R/root/finance/finance.db"
  sig > "$R/s0"; echo "made-up root: $(cat "$R/s0")";;
dry) out=$(DRY=1 bash "$I" 2>&1); echo "$out" | tail -2; echo "$out" | grep -q "DRY RUN: every gate" && [ "$(sig)" = "$(cat "$R/s0")" ]; ok $? "dry run: green, nothing written";;
r4|r5) n=${PART#r}; out=$(REHEARSE_RED_AT=$n bash "$I" 2>&1); echo "$out" | grep -E "RED after|expected" | head -2; echo "$out" | grep -q "RED after placing" && [ "$(sig)" = "$(cat "$R/s0")" ] && [ ! -d "$R/lock" ]; ok $? "a red at [$n/5]: the files, the cron line and the data put back";;
inst) out=$(bash "$I" 2>&1); echo "$out" | tail -2; echo "$out" | grep -q "INSTALLED" && sig > "$R/s1" && grep -q "xo cron1 renewal_one\|xo cron1 " "$R/s1" && grep -q "xray_order" "$R/s1" && grep -q "xray_film" "$R/s1" && grep -q "someone else" "$R/crontab.txt" && ls "$R/root/finance/"xray_film.py.bak_S1365_* >/dev/null; ok $? "install: placed, the cron line added (the other kept), Sanjeevni's lists take the two words, the backup kept";;
again) out=$(bash "$I" 2>&1); echo "$out" | tail -1; echo "$out" | grep -q "ALREADY INSTALLED" && [ "$(sig)" = "$(cat "$R/s1")" ]; ok $? "again: already installed";;
undo) out=$(bash "$U" 2>&1); echo "$out" | tail -2; echo "$out" | grep -q "UNDONE" && [ "$(sig)" = "$(cat "$R/s0")" ]; ok $? "undo: everything as before";;
reinst) out=$(bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED" && [ "$(sig)" = "$(cat "$R/s1")" ]; ok $? "reinstall: the same result";;
drift) bash "$U" >/dev/null 2>&1; rm -f "$R/root/finance/"xray_order.py.removed_*; echo "# drift" >> "$R/root/finance/xray_film.py"; out=$(bash "$I" 2>&1); echo "$out" | tail -1; echo "$out" | grep -q "changed after this kit was built" && [ ! -d "$R/lock" ]; ok $? "a changed live file: STOP, nothing installed";;
esac
