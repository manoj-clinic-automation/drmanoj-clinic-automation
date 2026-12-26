H=$HOME/s792; KD=$HOME/mnt/Downloads/ClaudeCowork/S792/S1674_LOGIN_WALK_CALIBRATE; INST=$KD/install_S1674_LOGIN_WALK_CALIBRATE.sh
printf '#!/bin/bash\ncase $1 in new) echo "RESULT walk_s1674 30/30";; *) echo "RESULT walk_s1674 20/30";; esac\n' > $H/s74ok.sh; chmod +x $H/s74ok.sh
mk() { rm -rf $H/rp; mkdir -p $H/rp/portal $H/rp/fin $H/rp/deploy; cp $H/b27/root/portal/{login_walk.py,login_walk_config.json,tile_grants.json,clinic_sso.py} $H/rp/portal/; cp $H/b27/root/finance/doctor_core.py $H/rp/fin/; echo '{"/x":{}}' > $H/rp/portal/login_walk_learned.json; }
run() { PD=$H/rp/portal FIN=$H/rp/fin PY=$(which python3) LOCK=$H/rp/deploy/.lock TMPROOT=$H/rp WALK_CMD=$H/s74ok.sh "$@" bash $INST ${ARG:-} 2>&1; echo "exit=$?"; }
pins() { echo "pins $(cd $H/rp/portal && md5sum login_walk.py login_walk_config.json tile_grants.json | cut -c1-8 | tr '\n' ' ') learned=$(cat $H/rp/portal/login_walk_learned.json 2>/dev/null | head -c 12)"; }
echo "== 1 dry"; mk; DRY=1 run env | tail -2; pins
echo "== 2 install"; run env | tail -3; pins
echo "== 3 again"; run env | tail -2
echo "== 4 undo"; ARG=--undo run env | tail -2; pins
echo "== 5 undo again"; ARG=--undo run env | tail -2
for at in 4 5 6; do echo "== red at $at"; mk; FORCE_RED_AT=$at run env | tail -2; pins; done
echo "== kill at 4"; mk; FORCE_KILL_AT=4 run env | tail -2; pins
echo "== drift (grants changed by someone)"; mk; sed -i 's/"version": 59,/"version": 59 ,/' $H/rp/portal/tile_grants.json; run env | tail -2
echo "== control not red"; mk; printf '#!/bin/bash\necho "RESULT walk_s1674 30/30"\n' > $H/s74b.sh; chmod +x $H/s74b.sh; run env WALK_CMD=$H/s74b.sh | tail -2
echo "== the real walks, a real DRY"; mk; PD=$H/rp/portal FIN=$H/rp/fin PY=$(which python3) LOCK=$H/rp/deploy/.lock TMPROOT=$H/rp DRY=1 bash $INST 2>&1 | tail -2
echo "== corrupt kit"; mk; cp -r $KD $H/rp/tk; echo x >> $H/rp/tk/to/tile_grants.json; INST=$H/rp/tk/install_S1674_LOGIN_WALK_CALIBRATE.sh; run env | tail -2
find $KD -name __pycache__; rm -rf $H/rp
