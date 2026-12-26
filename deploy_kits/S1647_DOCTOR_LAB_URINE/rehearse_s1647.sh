H=$HOME/s781; KD=$H/k6; INST=$KD/install_S1647_DOCTOR_LAB_URINE.sh
mk() { rm -rf $H/rr; mkdir -p $H/rr/finance $H/rr/deploy; cp $H/w5n/* $H/rr/finance/; cp $HOME/mnt/dr-manoj-git/drmanoj-clinic-automation/deploy_kits/S1643_LAB_URINE_LATER/to/lab_urine_later.py $H/rr/finance/; cp $H/db/keyed.db $H/rr/finance/finance.db; }
run() { ROOT=$H/rr SPY=$(which python3) LOCK=$H/rr/deploy/.lock SYSTEMCTL=true HEALTH_CMD="echo 200" LOG_CMD="echo clean" NAP=0 KITS=$HOME/mnt/dr-manoj-git/drmanoj-clinic-automation/deploy_kits TMPROOT=$H/rr "$@" bash $INST ${ARG:-} 2>&1; echo "exit=$?"; }
pin() { md5sum $H/rr/finance/doctor_core.py | cut -c1-8; }
echo "== 1 dry"; mk; DRY=1 run env | tail -3; pin
echo "== 2 install"; run env | sed -n '/\[4\/6\]/,$p' | cut -c1-200; pin
echo "== 3 again"; run env | tail -2
echo "== 4 undo"; ARG=--undo run env | tail -2; pin
echo "== 5 red at 4"; mk; FORCE_RED_AT=4 run env | tail -3; pin
echo "== 6 red at 5"; mk; FORCE_RED_AT=5 run env | tail -3; pin
echo "== 7 kill at 4"; mk; FORCE_KILL_AT=4 run env | tail -3; pin
echo "== 8 drift"; mk; echo "#" >> $H/rr/finance/doctor_core.py; run env | tail -2
echo "== 9 from /tmp"; mk; rm -rf $H/rr/tk; cp -r $KD $H/rr/tk; INST=$H/rr/tk/install_S1647_DOCTOR_LAB_URINE.sh; run env | tail -1; pin
find $KD -name __pycache__; rm -rf $H/rr
