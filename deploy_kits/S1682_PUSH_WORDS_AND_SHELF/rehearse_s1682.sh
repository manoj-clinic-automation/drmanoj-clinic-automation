# rehearse_s1682.sh -- S1682's installer on a box-shaped root in the device VM; case 1 is a real DRY (the real walks). Not run on the box.
H=$HOME/s799; KD=$H/kit2/S1682_PUSH_WORDS_AND_SHELF; INST=$KD/install_S1682_PUSH_WORDS_AND_SHELF.sh; PY=$H/venv/bin/python
TG=$HOME/mnt/dr-manoj-git/drmanoj-clinic-automation/deploy_kits/S1674_LOGIN_WALK_CALIBRATE/to/tile_grants.json
mk() { rm -rf $H/rr2; mkdir -p $H/rr2/finance $H/rr2/portal $H/rr2/deploy $H/rr2/state_backup; cp $H/bundle/root/finance/*.py $H/rr2/finance/
  cp $H/bundle/root/portal/*.py $H/rr2/portal/; cp $TG $H/rr2/portal/tile_grants.json; cp $H/bundle/root/state_backup/clinic_state_backup.py $H/rr2/state_backup/; }
run() { ROOT=$H/rr2 SPY=$PY LOCK=$H/rr2/deploy/.lock SYSTEMCTL=true HEALTH_CMD="echo 200" LOG_CMD="echo clean" NAP=0 TMPROOT=$H/rr2 KITS=$HOME/mnt/dr-manoj-git/drmanoj-clinic-automation/deploy_kits "$@" bash $INST ${ARG:-} 2>&1; echo "exit=$?"; }
printf '#!/bin/bash\n[ "$1" = new ] && echo "RESULT walk_s1682 17/17" || echo "RESULT walk_s1682 7/17"\n' > $H/s2ok.sh; chmod +x $H/s2ok.sh; STUB="WALK_CMD=$H/s2ok.sh"
pins() { echo "pins $(cd $H/rr2 && md5sum portal/callback_clock.py finance/evening_check.py finance/register_push.py portal/tile_grants.json | cut -c1-8 | tr '\n' ' ')"; }
echo "== 1 real dry"; mk; DRY=1 run env | tail -4 | cut -c1-220; pins
echo "== 2 install"; run env $STUB | sed -n '/\[4\/6\]/,$p' | cut -c1-220; pins
echo "== 3 again"; run env $STUB | tail -2
echo "== 4 undo"; ARG=--undo run env | tail -2; pins
echo "== 5 undo again"; ARG=--undo run env | tail -2
echo "== 6 red at 4"; mk; FORCE_RED_AT=4 run env $STUB | tail -6 | cut -c1-160; pins
echo "== 7 red at 5"; mk; FORCE_RED_AT=5 run env $STUB | tail -2 | cut -c1-160; pins
echo "== 8 kill at 4"; mk; FORCE_KILL_AT=4 run env $STUB | tail -2 | cut -c1-160; pins
echo "== 9 drift"; mk; echo "#" >> $H/rr2/finance/register_push.py; run env $STUB | tail -2 | cut -c1-200
echo "== 10 control not red"; mk; printf '#!/bin/bash\necho "RESULT walk_s1682 17/17"\n' > $H/s2bad.sh; chmod +x $H/s2bad.sh; run env WALK_CMD=$H/s2bad.sh | tail -2; pins
echo "== 11 health 503"; mk; run env $STUB HEALTH_CMD="echo 503" | tail -2 | cut -c1-160; pins
echo "== 12 corrupt kit"; mk; rm -rf $H/rr2/tk; cp -r $KD $H/rr2/tk; echo x >> $H/rr2/tk/to/tile_grants.json; INST=$H/rr2/tk/install_S1682_PUSH_WORDS_AND_SHELF.sh; run env $STUB | tail -2
