#!/bin/bash
# rehearse_s1110.sh -- the installer on a MADE-UP root in the device VM (never the server): a dry run, a clean install, again, an undo,
# a forced red at [5/6] (every file must go back, desk_place.py out), a kill at [4/6], a FROM that is not the kit's ground (must stop),
# and an install after the undo (desk_place.py set aside before). One line per run.
# Usage: rehearse_s1110.sh <kit dir> <bundle root (with finance/ portal/ wa/)> <database copy> <scratch dir>
set -u
K="$1"; B="$2"; DB="$3"; R="$4/rehearse_root"; rm -rf "$R"; mkdir -p "$R/finance" "$R/portal" "$R/wa" "$R/deploy"
\cp -p "$B"/finance/*.py "$B"/finance/*.html "$B"/finance/*.json "$R/finance/" 2>/dev/null; \cp "$DB" "$R/finance/finance.db"
\cp -p "$B"/portal/*.py "$B/portal/tile_grants.json" "$R/portal/"; \cp -p "$B"/wa/*.py "$R/wa/" 2>/dev/null
ok200() { echo 200; }; export -f ok200
E=(ROOT="$R" FD="$R/finance" PD="$R/portal" WD="$R/wa" VPY="$(command -v python3)" APY="$(command -v python3)" LOCK="$R/deploy/.lock" SYSTEMCTL=true
   HEALTH_CMD=ok200 DOOR_CMD=ok200 LOG_CMD="echo desk_place mounted S1110" NAP=0 LIVE_DB="$R/finance/finance.db" TMPDIR="$4" TMPROOT="$4")
run() { env "${E[@]}" "$@" bash "$K/install_S1110_PATIENTS_FOLDER.sh" ${ARG:-} 2>&1 | tail -1; }
m8() { local o=""; for f in portal/portal.py portal/tile_grants.json finance/parchi_desk.py finance/desk_place.py; do
  if [ -f "$R/$f" ]; then o="$o$(md5sum "$R/$f" | cut -c1-8)/"; else o="${o}ABSENT/"; fi; done; echo "$o"; }
echo "0 ground   : $(m8)"
echo "1 dry      : $(run DRY=1) -> $(m8)"
echo "2 install  : $(run) -> $(m8)"
echo "3 again    : $(run) -> $(m8)"
echo "4 undo     : $(ARG=--undo run) -> $(m8)"
echo "5 install2 : $(run) -> $(m8)"
echo "6 undo2    : $(ARG=--undo run) -> $(m8)"
echo "7 red at 5 : $(run FORCE_RED_AT=5) -> $(m8)"
echo "8 kill at 4: $(run FORCE_KILL_AT=4) -> $(m8)"
echo "x" >> "$R/finance/parchi_desk.py"
echo "9 drifted  : $(run) -> $(m8)"
rm -rf "$R"
