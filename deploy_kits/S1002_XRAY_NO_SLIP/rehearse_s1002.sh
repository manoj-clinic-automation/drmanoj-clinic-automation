#!/bin/bash
# rehearse_s1002.sh -- the installer on a MADE-UP root in the device VM (never the server): a clean install, a forced red at [5/6]
# (the file must go back), an undo, a re-run, and a FROM that is not the kit's ground (must stop). Prints one line per run.
# Usage: rehearse_s1002.sh <kit dir> <finance code dir> <database copy>
set -u
K="$1"; CODE="$2"; DB="$3"; R="$(mktemp -d)"; mkdir -p "$R/finance" "$R/deploy"
\cp -p "$CODE"/*.py "$R/finance/"; \cp "$DB" "$R/finance/finance.db"
ok200() { echo 200; }; export -f ok200
E=(ROOT="$R" FD="$R/finance" VPY="$(command -v python3)" APY="$(command -v python3)" LOCK="$R/deploy/.lock" SYSTEMCTL=true
   HEALTH_CMD=ok200 DOOR_CMD=ok200 LOG_CMD=true NAP=0 LIVE_DB="$R/finance/finance.db")
run() { env "${E[@]}" "$@" bash "$K/install_S1002_XRAY_NO_SLIP.sh" ${ARG:-} 2>&1 | tail -1; }
m8() { echo "$(md5sum "$R/finance/parchi_desk.py" | cut -c1-8)/$( [ -f "$R/finance/xray_noslip.py" ] && md5sum "$R/finance/xray_noslip.py" | cut -c1-8 || echo none)"; }
echo "1 install  : $(run) -> $(m8)"
echo "2 again    : $(run) -> $(m8)"
echo "3 undo     : $(ARG=--undo run) -> $(m8)"
echo "4 red at 5 : $(run FORCE_RED_AT=5) -> $(m8)"
echo "5 kill at 4: $(run FORCE_KILL_AT=4) -> $(m8)"
echo "x" >> "$R/finance/parchi_desk.py"
echo "6 drifted  : $(run) -> $(m8)"
rm -rf "$R"
