#!/bin/bash
# rehearse_s1181.sh -- the installer on a MADE-UP root in the device VM (never the server): finance + portal dirs from the live
# shape (the bundle), a COPY of the database, the walk and the proof stubbed.
# Usage: rehearse_s1181.sh <kit dir> <finance dir> <portal dir> <finance.db copy> <scratch dir>
set -u
K="$1"; F="$2"; P="$3"; DBC="$4"; R="$5/rehearse_root"; rm -rf "$R"; mkdir -p "$R/finance" "$R/portal" "$R/deploy"
\cp -p "$F"/*.py "$F"/*.json "$R/finance/" 2>/dev/null; \cp -p "$P"/*.py "$R/portal/" 2>/dev/null; \cp "$DBC" "$R/finance/finance.db"
walk_ok() { if [ "$1" = new ]; then echo "RESULT 26/26 pass"; else echo "RESULT 1/8 pass"; fi; }; export -f walk_ok
walk_red() { echo "RESULT 22/23 pass"; }; export -f walk_red
E=(ROOT="$R" FD="$R/finance" PD="$R/portal" APY="$(command -v python3)" LOCK="$R/deploy/.lock" LIVE_DB="$R/finance/finance.db" TMPROOT="$5")
run() { env "${E[@]}" WALK_CMD="${WC:-walk_ok}" "$@" bash "$K/install_S1181_FOLLOWUP_LOG_NUDGE.sh" ${ARG:-} 2>&1 | tail -1 | cut -c1-130; }
st() { echo "e:$(md5sum "$R/finance/evening_check.py" | cut -c1-8) n:$(md5sum "$R/portal/docterz_taken_notice.py" | cut -c1-8)"; }
pfail() { echo "step: boom"; return 1; }; export -f pfail
echo "0 ground     : $(st)"
echo "1 dry        : $(run DRY=1) -> $(st)"
echo "2 install    : $(run) -> $(st)"
echo "3 again      : $(run) -> $(st)"
echo "4 undo       : $(ARG=--undo run) -> $(st)"
echo "5 undo again : $(ARG=--undo run) -> $(st)"
echo "6 walk red   : $(WC=walk_red run) -> $(st)"
echo "7 red at 5   : $(run FORCE_RED_AT=5) -> $(st)"
echo "8 proof fail : $(run PROOF_CMD=pfail) -> $(st)"
echo "9 kill at 4  : $(run FORCE_KILL_AT=4) -> $(st)"
echo "10 install2  : $(run) -> $(st)"
echo "11 undo2     : $(ARG=--undo run) -> $(st)"
echo "x" >> "$R/portal/docterz_taken_notice.py"
echo "12 drifted   : $(run) -> $(st)"
rm -rf "$R"
