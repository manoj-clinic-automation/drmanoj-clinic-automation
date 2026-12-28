#!/bin/bash
# rehearse_s1702.sh -- on a made-up root in the device VM (never the server): dry, install, again, undo, undo again, forced red 4 / 5, kill, drift.
# Usage: rehearse_s1702.sh <kit dir> <folder with the five FROM files> <scratch>
set -u
K="$1"; F="$2"; S="$3"; R="$S/r1702"
mk() { rm -rf "$R"; mkdir -p "$R/portal" "$R/finance/logs" "$R/wa" "$R/deploy"; \cp -p "$F/home_frame.py" "$F/login_walk.py" "$F/ring_common.py" "$R/portal/"
  \cp -p "$F/doctor_core.py" "$R/finance/"; \cp -p "$F/clinic_health_report.py" "$R/wa/"; printf '0 3 * * * /bin/true # a line\n15 4 * * * /bin/true # another\n' > "$S/cron.txt"; }
printf '#!/bin/bash\necho 200\n' > "$S/hz.sh"; chmod +x "$S/hz.sh"; printf '#!/bin/bash\ntrue\n' > "$S/log.sh"; chmod +x "$S/log.sh"
run() { env ROOT="$R" SPY="$(command -v python3)" LOCK="$R/deploy/.lock" BAKDIR="$R/deploy" TMPROOT="$S" SYSTEMCTL=true HEALTH_CMD="$S/hz.sh" LOG_CMD="$S/log.sh" NAP=0 NO_PROBE=1 CRON_FILE="$S/cron.txt" "$@" bash "$K/install_S1702_SPEED_REACH_PAGES.sh" ${ARG:-} 2>&1 | tail -1 | cut -c1-150; }
st() { printf "hf %s dc %s probe %s cron %s lock %s" "$(md5sum "$R/portal/home_frame.py" | cut -c1-8)" "$(md5sum "$R/finance/doctor_core.py" | cut -c1-8)" \
  "$( [ -f "$R/portal/speed_probe.py" ] && echo IN || echo none)" "$(wc -l < "$S/cron.txt")" "$( [ -d "$R/deploy/.lock" ] && echo HELD || echo free)"; }
mk; echo "0 ground  : $(st)"; echo "1 dry     : $(run DRY=1) -> $(st)"; echo "2 install : $(run) -> $(st)"; echo "3 again   : $(run) -> $(st)"
echo "4 undo    : $(ARG=--undo run) -> $(st)"; echo "5 undo2   : $(ARG=--undo run) -> $(st)"
for at in 4 5; do mk; echo "6 red $at  : $(run FORCE_RED_AT=$at) -> $(st)"; done
mk; echo "7 kill 4  : $(run FORCE_KILL_AT=4) -> $(st)"; mk; echo x >> "$R/finance/doctor_core.py"; echo "8 drift   : $(run) -> $(st)"
rm -rf "$R" "$S/hz.sh" "$S/log.sh" "$S/cron.txt"
