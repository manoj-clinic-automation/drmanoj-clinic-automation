#!/bin/bash
# rehearse_s1694.sh -- S1694's installer on a MADE-UP root in the device VM (never the server), restarts and health stubbed, the real walks:
# dry, install, again, undo, undo again, forced red at [4/5] [5/5], a kill at [4/5], a drifted FROM, the map not v40.
# Usage: rehearse_s1694.sh <kit dir> <bundle root (holds portal/ finance/)> <DUTY_MAP v40> <S1687 kit> <S1674 kit> <scratch>
set -u
K="$1"; B="$2"; MAP40="$3"; K87="$4"; K74="$5"; S="$6"; R="$S/rehearse_root"
mk() { rm -rf "$R"; mkdir -p "$R/portal" "$R/finance" "$R/deploy" "$R/repo/claude_code_briefs"
  for f in home_frame.py login_walk.py clinic_sso.py; do \cp -p "$B/portal/$f" "$R/portal/"; done
  for f in aaj_seed.py clinic_money.py doctor_core.py; do \cp -p "$B/finance/$f" "$R/finance/"; done
  \cp -p "$MAP40" "$R/repo/claude_code_briefs/DUTY_MAP.json"
  python3 -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1]); c.execute('CREATE TABLE clinic_day_revenue (business_date TEXT)'); c.execute('CREATE TABLE clinic_money_day (business_date TEXT, status TEXT)'); c.execute(\"INSERT INTO clinic_day_revenue VALUES ('2026-12-26')\"); c.commit()" "$R/finance/finance.db"; }
printf '#!/bin/bash\necho 200\n' > "$S/hz.sh"; chmod +x "$S/hz.sh"; printf '#!/bin/bash\ntrue\n' > "$S/log.sh"; chmod +x "$S/log.sh"
run() { env ROOT="$R" SPY="$(command -v python3)" LOCK="$R/deploy/.lock" TMPROOT="$S" REPO="$R/repo" K87="$K87" K74="$K74" SYSTEMCTL=true HEALTH_CMD="$S/hz.sh" LOG_CMD="$S/log.sh" NAP=0 "$@" bash "$K/install_S1694_BACK_FORTH.sh" ${ARG:-} 2>&1 | tail -1 | cut -c1-200; }
st() { printf "hf %s lw %s seed %s cm %s lock %s" "$(md5sum "$R/portal/home_frame.py" | cut -c1-8)" "$(md5sum "$R/portal/login_walk.py" | cut -c1-8)" "$(md5sum "$R/finance/aaj_seed.py" | cut -c1-8)" "$(md5sum "$R/finance/clinic_money.py" | cut -c1-8)" "$( [ -d "$R/deploy/.lock" ] && echo HELD || echo free)"; }
mk; echo "0 ground   : $(st)"
echo "1 dry      : $(run DRY=1) -> $(st)"
echo "2 install  : $(run) -> $(st)"
echo "3 again    : $(run) -> $(st)"
echo "4 undo     : $(ARG=--undo run) -> $(st)"
echo "5 undo2    : $(ARG=--undo run) -> $(st)"
for at in 4 5; do mk; echo "6 red at $at : $(run FORCE_RED_AT=$at) -> $(st)"; done
mk; echo "7 kill at 4: $(run FORCE_KILL_AT=4) -> $(st)"
mk; echo "x" >> "$R/finance/clinic_money.py"; echo "8 drifted  : $(run) -> $(st)"
mk; echo "{}" > "$R/repo/claude_code_briefs/DUTY_MAP.json"; echo "9 old map  : $(run) -> $(st)"
mk; echo "10 [5/5]   : $(env ROOT="$R" SPY="$(command -v python3)" LOCK="$R/deploy/.lock" TMPROOT="$S" REPO="$R/repo" K87="$K87" K74="$K74" SYSTEMCTL=true HEALTH_CMD="$S/hz.sh" LOG_CMD="$S/log.sh" NAP=0 bash "$K/install_S1694_BACK_FORTH.sh" 2>&1 | grep '\[5/5\]' | cut -c1-220)"
rm -rf "$R" "$S/hz.sh" "$S/log.sh"
