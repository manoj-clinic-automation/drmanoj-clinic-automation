#!/bin/bash
# rehearse_s1096.sh -- the installer on a MADE-UP root in the device VM (never the server): a clean install, again, an undo, a forced
# red at [5/6] (both files must go back), a kill at [4/6], and a FROM that is not the kit's ground (must stop). One line per run.
# Usage: rehearse_s1096.sh <kit dir> <finance code dir> <portal code dir> <database copy> <scratch dir>
set -u
K="$1"; FIN="$2"; POR="$3"; DB="$4"; R="$5/rehearse_root"; rm -rf "$R"; mkdir -p "$R/finance" "$R/portal" "$R/deploy"
\cp -p "$FIN"/*.py "$R/finance/"; \cp -p "$POR"/*.py "$R/portal/"; \cp "$DB" "$R/finance/finance.db"
ok200() { echo 200; }; export -f ok200
E=(ROOT="$R" FD="$R/finance" PD="$R/portal" VPY="$(command -v python3)" APY="$(command -v python3)" LOCK="$R/deploy/.lock" SYSTEMCTL=true
   HEALTH_CMD=ok200 DOOR_CMD=ok200 LOG_CMD=true NAP=0 LIVE_DB="$R/finance/finance.db" TMPDIR="$5" TMPROOT="$5")
run() { env "${E[@]}" "$@" bash "$K/install_S1096_AFTERNOON_CHECK.sh" ${ARG:-} 2>&1 | tail -1; }
m8() { echo "$(md5sum "$R/finance/evening_check.py" | cut -c1-8)/$(md5sum "$R/portal/docterz_missing_alert.py" | cut -c1-8)"; }
echo "0 ground   : $(m8)"
echo "1 install  : $(run) -> $(m8)"
echo "2 again    : $(run) -> $(m8)"
echo "3 undo     : $(ARG=--undo run) -> $(m8)"
echo "4 red at 5 : $(run FORCE_RED_AT=5) -> $(m8)"
echo "5 kill at 4: $(run FORCE_KILL_AT=4) -> $(m8)"
echo "x" >> "$R/portal/docterz_missing_alert.py"
echo "6 drifted  : $(run) -> $(m8)"
rm -rf "$R"
