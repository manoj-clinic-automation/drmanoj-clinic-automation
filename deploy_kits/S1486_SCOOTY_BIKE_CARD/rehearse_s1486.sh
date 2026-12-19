#!/bin/bash
# rehearse_s1486.sh -- the installer on a MADE-UP root (never /root). usage: PYB=<python with flask> bash rehearse_s1486.sh <tree with assetapp/ shared/ finance/> <scratch dir>
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; T="$1"; R="$2"; rm -rf "${R:?}/r"; mkdir -p "$R/r/root/deploy" "$R/r/root/finance"; R="$R/r"
cp -r "$T/assetapp" "$T/shared" "$R/root/"; cp "$T/finance/reception_home.py" "$T/finance/shavez_home.py" "$R/root/finance/"; rm -f "$R/root/assetapp/assets.db"*
printf '#!/bin/bash\necho "$@" >> "%s/sys.log"\nexit 0\n' "$R" > "$R/fsys"; printf '#!/bin/bash\necho ${HZ:-200}\n' > "$R/fhz"; printf '#!/bin/bash\ntrue\n' > "$R/flog"; chmod +x "$R"/f*
export ROOT="$R/root" SYSTEMCTL="$R/fsys" HEALTH_CMD="$R/fhz" LOG_CMD="$R/flog" LOCK="$R/root/deploy/lock" NAP=0 TMPROOT="$R" APY="$PYB" SPY="$PYB"
I="$KDIR/install_S1486_SCOOTY_BIKE_CARD.sh"; ADB="$ROOT/assetapp/assets.db"; F="$ROOT/assetapp/rm.py $ROOT/finance/reception_home.py $ROOT/finance/shavez_home.py"
(cd "$ROOT/assetapp" && mkdir -p "$R/up" && ASSETS_DB="$ADB" ASSETS_UPLOADS="$R/up" SHARED_LIB_DIR="$ROOT/shared" CLINIC_PORTAL_DIR="$R/no" "$PYB" -W ignore -B - <<'P'
import os, sqlite3, asset_register, rm
rm.seed_vehicles(os.environ["ASSETS_DB"])
c = sqlite3.connect(os.environ["ASSETS_DB"])
b = c.execute("SELECT id FROM rm_vehicle WHERE vkey='bike'").fetchone()[0]
c.execute("INSERT INTO rm_vreading(vehicle_id, day, meter, source, by_whom, by_role, at) VALUES(?,'2026-12-08',11111,'meter','x','reception','2026-12-08 09:00:00')", (b,))
c.commit()
P
) >/dev/null 2>"$R/seed.err" || { tail -3 "$R/seed.err"; exit 1; }
sig() { cat $F | md5sum | cut -c1-8; }; live() { "$PYB" -c "import sqlite3,sys; print(sqlite3.connect(sys.argv[1]).execute(\"SELECT COUNT(*) FROM rm_vreading WHERE day='2026-12-08' AND voided_at=''\").fetchone()[0])" "$ADB"; }
ok() { if [ "$1" = 0 ]; then echo "PASS $2"; else echo "FAIL $2"; echo "$out" | tail -4; fi; }
S0=$(sig)
out=$(DRY=1 bash "$I" 2>&1); echo "$out" | grep -q "DRY ok" && [ "$(sig)" = "$S0" ] && [ "$(live)" = 1 ]; ok $? "dry: green, nothing written"
for n in 4 5; do out=$(FORCE_RED_AT=$n bash "$I" 2>&1); echo "$out" | grep -q "RED (\[$n/5\]" && [ "$(sig)" = "$S0" ] && [ ! -d "$LOCK" ] && [ "$(live)" = 1 ]; ok $? "a red at [$n/5]: the files back, the lock released, the reading untouched"; done
out=$(HZ=502 bash "$I" 2>&1); echo "$out" | grep -q "after the restart: scan app 502" && [ "$(sig)" = "$S0" ]; ok $? "a service that does not answer: put back"
out=$(bash "$I" 2>&1); echo "$out" | sed 's/^/   | /'; echo "$out" | grep -q "INSTALLED" && S1=$(sig) && [ "$S1" != "$S0" ] && [ "$(live)" = 0 ] && [ ! -d "$LOCK" ]; ok $? "install: placed, the 08-Dec reading voided"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "ALREADY in place"; ok $? "again: already in place"
out=$(bash "$I" --undo 2>&1); echo "$out" | grep -q "UNDONE" && [ "$(sig)" = "$S0" ]; ok $? "undo: the three files as before"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "none live" && [ "$(sig)" = "$S1" ]; ok $? "reinstall: the same files, the reading step finds nothing"
bash "$I" --undo >/dev/null 2>&1
for f in $F; do cp -p "$f" "$f.keep"; echo "# drift" >> "$f"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "changed after this kit was built" && [ ! -d "$LOCK" ]; ok $? "a changed $(basename "$f"): STOP"; mv -f "$f.keep" "$f"; done
