#!/bin/bash
# rehearse_s1691.sh -- S1691's installer on a MADE-UP root in the device VM (never the server): dry, install, again, undo, undo again,
# forced red at [4/5] [5/5], a kill at [4/5], a drifted FROM, a missing database.
# Usage: rehearse_s1691.sh <kit dir> <clinic_health_report.py at 7af21432> <doctor_core.py> <scratch>
set -u
K="$1"; FROM="$2"; DC="$3"; S="$4"; R="$S/rehearse_root"
mk() { rm -rf "$R"; mkdir -p "$R/wa" "$R/finance" "$R/deploy"; \cp -p "$FROM" "$R/wa/clinic_health_report.py"; \cp -p "$DC" "$R/finance/doctor_core.py"
  python3 -c "import sys,sqlite3; sys.path.insert(0,sys.argv[1]); import doctor_core as d; c=sqlite3.connect(sys.argv[2]); d.ensure(c); c.execute('INSERT INTO clinic_finding (\"check\",key,first_seen,last_seen,severity,project,what,need) VALUES (\"x\",\"k\",\"2026-12-26 08:00:00\",\"2026-12-26 08:00:00\",\"S2\",\"parent\",\"A test finding\",\"Do it: https://followup.dr-manoj.in/finance/x\")'); c.commit()" "$R/finance" "$R/finance/finance.db"; }
run() { env WA="$R/wa" FIN="$R/finance" PY="$(command -v python3)" LOCK="$R/deploy/.lock" TMPROOT="$S" "$@" bash "$K/install_S1691_HEALTH_MAIL_DOCTOR.sh" ${ARG:-} 2>&1 | tail -1; }
st() { printf "file %s lock %s" "$(md5sum "$R/wa/clinic_health_report.py" | cut -c1-8)" "$( [ -d "$R/deploy/.lock" ] && echo HELD || echo free)"; }
mk; echo "0 ground   : $(st)"
echo "1 dry      : $(run DRY=1) -> $(st)"
echo "2 install  : $(run) -> $(st)"
echo "3 again    : $(run) -> $(st)"
echo "4 undo     : $(ARG=--undo run) -> $(st)"
echo "5 undo2    : $(ARG=--undo run) -> $(st)"
for at in 4 5; do mk; echo "6 red at $at : $(run FORCE_RED_AT=$at) -> $(st)"; done
mk; echo "7 kill at 4: $(run FORCE_KILL_AT=4) -> $(st)"
mk; echo "x" >> "$R/wa/clinic_health_report.py"; echo "8 drifted  : $(run) -> $(st)"
mk; rm -f "$R/finance/finance.db"; echo "9 no db    : $(run) -> $(st)"
mk; echo "10 preview : $(env WA="$R/wa" FIN="$R/finance" PY="$(command -v python3)" LOCK="$R/deploy/.lock" TMPROOT="$S" bash "$K/install_S1691_HEALTH_MAIL_DOCTOR.sh" 2>&1 | grep '\[5/5\]')"
rm -rf "$R"
