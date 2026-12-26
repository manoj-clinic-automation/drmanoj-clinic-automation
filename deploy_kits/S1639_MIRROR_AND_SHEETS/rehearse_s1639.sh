#!/bin/bash
# rehearse_s1639: the installer on a made-up root (S1638's job_marks, the 26-Dec bundle's sheets_pull, a stand-in systemctl/health/log/mirror).
H=$HOME/s781; KD=$H/kits/S1639_MIRROR_AND_SHEETS; INST=$KD/install_S1639_MIRROR_AND_SHEETS.sh
mk() { rm -rf $H/rr; mkdir -p $H/rr/finance $H/rr/state_backup $H/rr/deploy
  cp $H/k/to/job_marks.py $H/b/root/finance/pulse_mark.sh $H/rr/finance/
  cp $HOME/mnt/dr-manoj-git/drmanoj-clinic-automation/deploy_kits/S1637_DOCTOR_MESSAGES/to/doctor_core.py $H/rr/finance/
  cp $H/b/root/state_backup/sheets_pull.py $H/rr/state_backup/; }
ME="APT_CMD=false CRON_PATH=/nonexistent RCLONE_CANDIDATES=/nonexistent RCLONE_LINK=$H/rr/rclone MIRROR_MADE=$H/rr/made"
run() { ROOT=$H/rr SPY=$(which python3) LOCK=$H/rr/deploy/.lock SYSTEMCTL=true HEALTH_CMD="echo 200" LOG_CMD="echo clean" NAP=0 MIRROR_ENV="$ME" \
        KITS=$HOME/mnt/dr-manoj-git/drmanoj-clinic-automation/deploy_kits TMPROOT=$H/rr "$@" bash $INST ${ARG:-} 2>&1; echo "exit=$?"; }
pins() { md5sum $H/rr/finance/job_marks.py $H/rr/state_backup/sheets_pull.py | awk '{print substr($1,1,8)}' | tr '\n' ' '; echo; }
echo "== 1 dry"; mk; DRY=1 run env | tail -3; pins
echo "== 2 install"; run env | sed -n '/\[4\/6\]/,$p' | cut -c1-200 | head -12; pins
echo "== 3 again"; run env | tail -2
echo "== 4 undo"; ARG=--undo run env | tail -3; pins
echo "== 5 red at 4"; mk; FORCE_RED_AT=4 run env | tail -4; pins
echo "== 6 red at 5"; mk; FORCE_RED_AT=5 run env | tail -4; pins
echo "== 7 kill at 4"; mk; FORCE_KILL_AT=4 run env | tail -4; pins
echo "== 8 drift"; mk; echo "# x" >> $H/rr/state_backup/sheets_pull.py; run env | tail -2; pins
echo "== 9 bad health"; mk; HEALTH_CMD="echo 502" ROOT=$H/rr SPY=$(which python3) LOCK=$H/rr/deploy/.lock SYSTEMCTL=true LOG_CMD="echo clean" NAP=0 KITS=$HOME/mnt/dr-manoj-git/drmanoj-clinic-automation/deploy_kits TMPROOT=$H/rr bash $INST 2>&1 | tail -3; pins
echo "== 10 Traceback"; mk; ROOT=$H/rr SPY=$(which python3) LOCK=$H/rr/deploy/.lock SYSTEMCTL=true HEALTH_CMD="echo 200" LOG_CMD="echo Traceback (most recent call last)" NAP=0 KITS=$HOME/mnt/dr-manoj-git/drmanoj-clinic-automation/deploy_kits TMPROOT=$H/rr bash $INST 2>&1 | tail -3; pins
echo "== 11 corrupt kit"; mk; echo x >> $KD/README.md; run env | tail -1; cp $H/k2/README.md $KD/README.md
echo "== 12 from /tmp"; mk; rm -rf $H/rr/tmpk; cp -r $KD $H/rr/tmpk; INST=$H/rr/tmpk/install_S1639_MIRROR_AND_SHEETS.sh; run env | tail -2; pins
find $KD -name __pycache__; rm -rf $H/rr
