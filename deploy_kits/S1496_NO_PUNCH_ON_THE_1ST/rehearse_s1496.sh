#!/bin/bash
# rehearse_s1496.sh -- the installer on a MADE-UP root. PYB=<python with flask> bash rehearse_s1496.sh <tree: staff_register/ as S1495 left it, att_*.py, staff_ledger.py> <scratch>
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; R="$2/r"; rm -rf "${R:?}"; mkdir -p "$R/root/deploy"; cp -r "$1/staff_register" "$R/root/"; cp "$1"/{att_month_report,att_core,att_scenario,staff_ledger}.py "$R/root/"
printf '#!/bin/bash\nexit 0\n' > "$R/fsys"; printf '#!/bin/bash\necho ${HZ:-200}\n' > "$R/fhz"; printf '#!/bin/bash\necho "${SAY:-}"\n' > "$R/flog"; chmod +x "$R"/f*
export ROOT="$R/root" SYSTEMCTL="$R/fsys" HEALTH_CMD="$R/fhz" LOG_CMD="$R/flog" LOCK="$R/root/deploy/lock" NAP=0 TMPROOT="$R" SPY="$PYB"
I="$KDIR/install_S1496_NO_PUNCH_ON_THE_1ST.sh"; F="$ROOT/staff_register/no_punch.py"; s() { md5sum < "$F"; }; S0="$(s)"
ok() { if [ "$1" = 0 ]; then echo "PASS $2"; else echo "FAIL $2"; echo "$out" | tail -4; fi; }
out=$(DRY=1 bash "$I" 2>&1); echo "$out" | grep -q "DRY ok" && [ "$(s)" = "$S0" ]; ok $? dry
out=$(FORCE_RED_AT=3 bash "$I" 2>&1); echo "$out" | grep -q "RED (" && [ "$(s)" = "$S0" ] && [ ! -d "$LOCK" ]; ok $? "red at 3: put back"
out=$(HZ=502 bash "$I" 2>&1); echo "$out" | grep -q "register 502" && [ "$(s)" = "$S0" ]; ok $? "no answer: put back"
out=$(SAY="no_punch not installed" bash "$I" 2>&1); echo "$out" | grep -q "service log" && [ "$(s)" = "$S0" ]; ok $? "does not load: put back"
out=$(bash "$I" 2>&1); echo "$out" | sed 's/^/   | /'; echo "$out" | grep -q INSTALLED && [ "$(s)" != "$S0" ] && [ ! -d "$LOCK" ]; ok $? install
out=$(bash "$I" 2>&1); echo "$out" | grep -q "ALREADY"; ok $? again
out=$(bash "$I" --undo 2>&1); echo "$out" | grep -q UNDONE && [ "$(s)" = "$S0" ]; ok $? undo
echo "# x" >> "$F"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "changed after"; ok $? "a changed file: STOP"
