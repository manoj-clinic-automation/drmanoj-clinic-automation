#!/bin/bash
# rehearse_s1069.sh -- kit S1069: the installer and undo on a MADE-UP root (never /root): dry run · red at [4/6] · red at [5/6] · install (the setting
# laid) · again (ALREADY INSTALLED) · undo (the setting removed) · reinstall · a setting already there left alone · undo refused after a later change ·
# a wrong FROM refused · the lock released.
# usage: bash rehearse_s1069.sh <a finance/ folder holding the live *.py (clinic_register.py at FROM)> <a database copy>   (VPY = a python with flask)
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; LIVE="$1"; DB="$2"
R=$(mktemp -d /tmp/s1069_reh_XXXX); PASS=0; FAILN=0
ok() { if [ "$1" = 0 ]; then PASS=$((PASS+1)); echo "PASS $2"; else FAILN=$((FAILN+1)); echo "FAIL $2"; fi; }
mk() { rm -rf "$R/root"; mkdir -p "$R/root/deploy" "$R/root/finance"; \cp -p "$LIVE"/*.py "$R/root/finance/"; cp "$DB" "$R/live.db"; }
printf '#!/bin/bash\necho "$@" >> "$SYSLOG"; exit 0\n' > "$R/fsys"
printf '#!/bin/bash\n[ "$2" = /finance/healthz ] && echo 200 || echo 302\n' > "$R/fhz"
printf '#!/bin/bash\necho 302\n' > "$R/fdoor"; printf '#!/bin/bash\ntrue\n' > "$R/flog"; printf '#!/bin/bash\ncp "$DBSRC" "$1"\n' > "$R/fdb"; chmod +x "$R"/f*
export ROOT="$R/root" SYSTEMCTL="$R/fsys" SYSLOG="$R/sys.log" HEALTH_CMD="$R/fhz" DOOR_CMD="$R/fdoor" LOG_CMD="$R/flog" DBCOPY_CMD="$R/fdb" DBSRC="$DB"
export LOCK="$R/lock" NAP=0 TMPW="$R" VPY="${VPY:-python3}" DBF="$R/live.db"
I="$KDIR/install_S1069_SUNDAY_PHYSIO_BOX.sh"; U="$KDIR/undo_s1069.sh"
same() { cmp -s "$LIVE/clinic_register.py" "$R/root/finance/clinic_register.py"; }
setv() { "$VPY" -c "import sqlite3,sys;r=sqlite3.connect(sys.argv[1]).execute(\"select value from setting where key='physio_book.sunday_alone_from'\").fetchone();print(r[0] if r else '')" "$R/live.db"; }
mk; out=$(DRY=1 bash "$I" 2>&1); echo "$out" | tail -2; echo "$out" | grep -q "DRY RUN: every gate" && same && [ -z "$(setv)" ]; ok $? "dry run: green, nothing written"
for at in 4 5; do mk; out=$(REHEARSE_RED_AT=$at bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same && [ -z "$(setv)" ]; ok $? "a red at [$at/6]: put back, no setting"; done
mk; out=$(bash "$I" 2>&1); echo "$out" | tail -2; echo "$out" | grep -q "INSTALLED" && ! same && [ "$("$VPY" -c "import datetime,sys;print(datetime.date.fromisoformat(sys.argv[1]).weekday())" "$(setv)")" = 6 ]; ok $? "install: the file + the setting (a Sunday)"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "ALREADY INSTALLED"; ok $? "again: already installed"
out=$(bash "$U" 2>&1); echo "$out" | tail -2; echo "$out" | grep -q "UNDONE" && same && [ -z "$(setv)" ]; ok $? "undo: the file back, the setting removed"
"$VPY" -c "import sqlite3,sys;c=sqlite3.connect(sys.argv[1]);c.execute(\"insert into setting (key,value,note) values ('physio_book.sunday_alone_from','2026-12-13','his own')\");c.commit()" "$R/live.db"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "already set: 2026-12-13" && [ "$(setv)" = 2026-12-13 ]; ok $? "reinstall: a setting already there left alone"
out=$(bash "$U" 2>&1); [ "$(setv)" = 2026-12-13 ]; ok $? "undo: a setting S1069 did not lay is left"
out=$(bash "$I" 2>&1); echo "# a later kit" >> "$R/root/finance/clinic_register.py"; out=$(bash "$U" 2>&1); echo "$out" | grep -q "a later change"; ok $? "undo refused after a later change"
mk; echo "# drift" >> "$R/root/finance/clinic_register.py"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "changed after this kit was built"; ok $? "a wrong FROM refused, nothing placed"
[ ! -e "$R/lock" ]; ok $? "the lock released"
rm -rf "$R"
echo "S1069 rehearsal $PASS/$((PASS+FAILN))"
[ "$FAILN" = 0 ]
