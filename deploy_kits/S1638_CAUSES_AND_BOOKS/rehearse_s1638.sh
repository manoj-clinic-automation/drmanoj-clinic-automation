#!/bin/bash
# rehearse_s1638: the installer on a made-up root (live files from the 26-Dec bundle, the db copy, a stand-in systemctl/health/log).
H=$HOME/s781; KD=$H/kits/S1638_CAUSES_AND_BOOKS; INST=$KD/install_S1638_CAUSES_AND_BOOKS.sh
mk() { rm -rf $H/rr; mkdir -p $H/rr/finance $H/rr/state_backup $H/rr/deploy
  cp $H/b/root/finance/slip_lookup.py $H/b/root/finance/job_marks.py $H/b/root/finance/pulse_mark.sh $H/rr/finance/
  cp $HOME/mnt/dr-manoj-git/drmanoj-clinic-automation/deploy_kits/S1637_DOCTOR_MESSAGES/to/doctor_core.py $H/rr/finance/
  cp $H/b/root/state_backup/code_bundle.py $H/rr/state_backup/; cp $HOME/mnt/Downloads/_kbtools/vps_code/2026-12-26.code_nightly.tar.gz $H/rr/state_backup/code_nightly.tar.gz
  cp $H/db/finance.db $H/rr/finance/finance.db; }
run() { ROOT=$H/rr SPY=$(which python3) LOCK=$H/rr/deploy/.lock SYSTEMCTL=true HEALTH_CMD="echo 200" LOG_CMD="echo clean" NAP=0 \
        KITS=$HOME/mnt/dr-manoj-git/drmanoj-clinic-automation/deploy_kits TMPROOT=$H/rr WALK_CMD="${WC:-}" "$@" bash $INST ${ARG:-} 2>&1; echo "exit=$?"; }
pins() { md5sum $H/rr/finance/slip_lookup.py $H/rr/finance/job_marks.py $H/rr/state_backup/code_bundle.py | awk '{print substr($1,1,8)}' | tr '\n' ' '; echo; }
echo "== 1 dry"; mk; DRY=1 run env | tail -4; pins
echo "== 2 install"; run env | tail -4; pins
echo "== 3 again"; run env | tail -2
echo "== 4 undo"; ARG=--undo run env | tail -2; pins
echo "== 5 red at 4"; mk; FORCE_RED_AT=4 run env | tail -5; pins
echo "== 6 red at 5"; mk; FORCE_RED_AT=5 run env | tail -5; pins
echo "== 7 kill at 4"; mk; FORCE_KILL_AT=4 run env | tail -5; pins
echo "== 8 drift: job_marks changed after the build"; mk; echo "# x" >> $H/rr/finance/job_marks.py; run env | tail -2; pins
echo "== 9 a bad health after the restart"; mk; HEALTH_CMD="echo 502" ROOT=$H/rr SPY=$(which python3) LOCK=$H/rr/deploy/.lock SYSTEMCTL=true LOG_CMD="echo clean" NAP=0 KITS=$HOME/mnt/dr-manoj-git/drmanoj-clinic-automation/deploy_kits TMPROOT=$H/rr bash $INST 2>&1 | tail -4; pins
echo "== 10 a Traceback in the log"; mk; ROOT=$H/rr SPY=$(which python3) LOCK=$H/rr/deploy/.lock SYSTEMCTL=true HEALTH_CMD="echo 200" LOG_CMD="echo Traceback (most recent call last)" NAP=0 KITS=$HOME/mnt/dr-manoj-git/drmanoj-clinic-automation/deploy_kits TMPROOT=$H/rr bash $INST 2>&1 | tail -3; pins
echo "== 11 a corrupt kit"; mk; echo x >> $KD/README.md; run env | tail -1; cp $H/k/README.md $KD/README.md; pins
echo "== 12 from /tmp (the phone's publish)"; mk; rm -rf $H/rr/tmpk; cp -r $KD $H/rr/tmpk; INST=$H/rr/tmpk/install_S1638_CAUSES_AND_BOOKS.sh; run env | tail -2; pins
find $KD -name __pycache__; rm -rf $H/rr
