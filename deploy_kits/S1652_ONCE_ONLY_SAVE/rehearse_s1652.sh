H=$HOME/s787; KD=$HOME/mnt/Downloads/ClaudeCowork/S787/S1652_ONCE_ONLY_SAVE; INST=$KD/install_S1652_ONCE_ONLY_SAVE.sh
KR=$HOME/mnt/dr-manoj-git/drmanoj-clinic-automation/deploy_kits
mk() { rm -rf $H/rr; mkdir -p $H/rr/finance $H/rr/state_backup $H/rr/deploy; cp $H/b26/root/finance/*.py $H/b26/root/finance/pulse_mark.sh $H/rr/finance/ 2>/dev/null
  cp $KR/S1643_LAB_URINE_LATER/to/*.py $KR/S1638_CAUSES_AND_BOOKS/to/*.py $KR/S1639_MIRROR_AND_SHEETS/to/job_marks.py $KR/S1644_SLIP_BOOK_KEY/to/*.py $H/rr/finance/ 2>/dev/null
  rm -f $H/rr/finance/code_bundle.py; cp $H/new/doctor_core.py $H/rr/finance/; cp $H/new/code_bundle.py $H/rr/state_backup/; cp $H/fin.db $H/rr/finance/finance.db; cp $H/lab.made.db $H/rr/lab.db; }
run() { ROOT=$H/rr SPY=$(which python3) LOCK=$H/rr/deploy/.lock SYSTEMCTL=true HEALTH_CMD="echo 200" LOG_CMD="echo clean" NAP=0 KITS=$KR TMPROOT=$H/rr LAB_DB_LIVE=$H/rr/lab.db "$@" bash $INST ${ARG:-} 2>&1; echo "exit=$?"; }
STUB="WALK_CMD=$H/stub.sh"
pins() { echo "pins $(md5sum $H/rr/finance/doctor_core.py | cut -c1-8) once:$(md5sum $H/rr/finance/once_save.py 2>/dev/null | cut -c1-8)"; }
echo "== 1 dry, real walks"; mk; cp -r $KD $H/rr/tk1; INST=$H/rr/tk1/install_S1652_ONCE_ONLY_SAVE.sh; DRY=1 run env | grep -v "^   \[1\|^   \[2" | cut -c1-330; pins
INST=$KD/install_S1652_ONCE_ONLY_SAVE.sh; echo "== 2 install"; run env $STUB | sed -n '/\[4\/6\]/,$p' | cut -c1-200; pins
echo "== 3 again"; run env $STUB | tail -2
echo "== 4 undo"; ARG=--undo run env | tail -2; pins
echo "== 4b reinstall after undo"; run env $STUB | tail -1; pins
echo "== 5 red at 4"; mk; FORCE_RED_AT=4 run env $STUB | tail -3; pins
echo "== 6 red at 5"; mk; FORCE_RED_AT=5 run env $STUB | tail -3; pins
echo "== 7 kill at 4"; mk; FORCE_KILL_AT=4 run env $STUB | tail -3; pins
echo "== 8 drift"; mk; echo "#" >> $H/rr/finance/doctor_core.py; run env $STUB | tail -2
echo "== 9 S1650 not in"; mk; cp $H/old/doctor_core.py $H/rr/finance/; run env $STUB | tail -2
echo "== 10 from /tmp copy"; mk; rm -rf $H/rr/tk; cp -r $KD $H/rr/tk; INST=$H/rr/tk/install_S1652_ONCE_ONLY_SAVE.sh; run env $STUB | tail -1; pins
echo "== 11 corrupt kit"; mk; cp -r $KD $H/rr/tk2; echo x >> $H/rr/tk2/to/once_save.py; INST=$H/rr/tk2/install_S1652_ONCE_ONLY_SAVE.sh; run env $STUB | tail -2
find $KD -name __pycache__; rm -rf $H/rr
