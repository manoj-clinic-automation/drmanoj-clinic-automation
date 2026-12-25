#!/bin/bash
# rehearse_s1613.sh -- the installer on a MADE-UP root (never /root). usage: PYB=<python with flask> bash rehearse_s1613.sh <tree with assetapp/ shared/> <scratch dir>
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; T="$1"; R="$2"; rm -rf "${R:?}/r"; mkdir -p "$R/r/root/deploy" "$R/r/root/finance"; R="$R/r"
cp -r "$T/assetapp" "$T/shared" "$R/root/"; rm -f "$R/root/assetapp/assets.db"*
printf '#!/bin/bash\necho "$@" >> "%s/sys.log"\nexit 0\n' "$R" > "$R/fsys"; printf '#!/bin/bash\necho ${HZ:-200}\n' > "$R/fhz"; printf '#!/bin/bash\necho ${LOGW:-started}\n' > "$R/flog"; chmod +x "$R"/f*
export ROOT="$R/root" SYSTEMCTL="$R/fsys" HEALTH_CMD="$R/fhz" LOG_CMD="$R/flog" LOCK="$R/root/deploy/lock" NAP=0 TMPROOT="$R" APY="$PYB" SPY="$PYB"
I="$KDIR/install_S1613_PETROL_FORM_FIX.sh"; F="$ROOT/assetapp/rm.py"
(cd "$ROOT/assetapp" && mkdir -p "$R/up" && ASSETS_DB="$ROOT/assetapp/assets.db" ASSETS_UPLOADS="$R/up" SHARED_LIB_DIR="$ROOT/shared" CLINIC_PORTAL_DIR="$R/no" "$PYB" -W ignore -B -c 'import asset_register' ) >/dev/null 2>"$R/seed.err" || { tail -3 "$R/seed.err"; exit 1; }
sig() { md5sum "$F" | cut -c1-8; }
ok() { if [ "$1" = 0 ]; then echo "PASS $2"; else echo "FAIL $2"; echo "$out" | tail -4; fi; }
S0=$(sig)
out=$(DRY=1 bash "$I" 2>&1); echo "$out" | grep -q "DRY ok" && [ "$(sig)" = "$S0" ]; ok $? "dry: green, nothing written"
for n in 4 5; do out=$(FORCE_RED_AT=$n bash "$I" 2>&1); echo "$out" | grep -q "RED (\[$n/5\]" && [ "$(sig)" = "$S0" ] && [ ! -d "$LOCK" ]; ok $? "a red at [$n/5]: the file back, the lock released"; done
out=$(HZ=502 bash "$I" 2>&1); echo "$out" | grep -q "after the restart: scan app 502" && [ "$(sig)" = "$S0" ]; ok $? "a service that does not answer: put back"
out=$(LOGW=Traceback bash "$I" 2>&1); echo "$out" | grep -q "the service log after the restart" && [ "$(sig)" = "$S0" ]; ok $? "a Traceback in the log: put back"
out=$(bash "$I" 2>&1); echo "$out" | sed 's/^/   | /'; echo "$out" | grep -q "INSTALLED" && S1=$(sig) && [ "$S1" = "b609989a" ] && [ ! -d "$LOCK" ]; ok $? "install: placed"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "ALREADY in place"; ok $? "again: already in place"
out=$(bash "$I" --undo 2>&1); echo "$out" | grep -q "UNDONE" && [ "$(sig)" = "$S0" ]; ok $? "undo: the file as before"
out=$(bash "$I" --undo 2>&1); echo "$out" | grep -q "not installed"; ok $? "undo again: nothing to undo"
cp -p "$F" "$F.keep"; echo "# drift" >> "$F"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "changed after this kit was built" && [ ! -d "$LOCK" ]; ok $? "a changed rm.py: STOP"; mv -f "$F.keep" "$F"
