H=$HOME/s792; KD=$HOME/mnt/Downloads/ClaudeCowork/S792/S1675_STAFF_HOME_LINKS; INST=$KD/install_S1675_STAFF_HOME_LINKS.sh
printf '#!/bin/bash\ncase $1 in new) echo "RESULT S1675 11/11";; *) echo "RESULT S1675 4/11";; esac\n' > $H/s75ok.sh; chmod +x $H/s75ok.sh
mk() { rm -rf $H/rs; mkdir -p $H/rs/fin $H/rs/deploy; cp $H/b27/root/finance/*.py $H/rs/fin/ 2>/dev/null; }
run() { FD=$H/rs/fin PY=$(which python3) LOCK=$H/rs/deploy/.lock TMPROOT=$H/rs NO_RESTART=1 WALK_CMD=$H/s75ok.sh "$@" bash $INST ${ARG:-} 2>&1; echo "exit=$?"; }
pins() { echo "pins $(cd $H/rs/fin && md5sum staff_home.py shavez_home.py | cut -c1-8 | tr '\n' ' ')"; }
echo "== 1 dry"; mk; DRY=1 run env | tail -2; pins
echo "== 2 install"; run env | tail -3; pins
echo "== 3 again"; run env | tail -2
echo "== 4 undo"; ARG=--undo run env | tail -2; pins
echo "== 5 undo again"; ARG=--undo run env | tail -2
for at in 4 5 6; do echo "== red at $at"; mk; FORCE_RED_AT=$at run env | tail -2; pins; done
echo "== kill at 4"; mk; FORCE_KILL_AT=4 run env | tail -2; pins
echo "== drift"; mk; echo "#" >> $H/rs/fin/shavez_home.py; run env | tail -2
echo "== control not red"; mk; printf '#!/bin/bash\necho "RESULT S1675 11/11"\n' > $H/s75b.sh; chmod +x $H/s75b.sh; run env WALK_CMD=$H/s75b.sh | tail -2
echo "== the real walks, a real DRY"; mk; FD=$H/rs/fin PY=$(which python3) LOCK=$H/rs/deploy/.lock TMPROOT=$H/rs DRY=1 bash $INST 2>&1 | tail -2
echo "== the real walk after placing (6/6 shape)"; mk; FD=$H/rs/fin PY=$(which python3) LOCK=$H/rs/deploy/.lock TMPROOT=$H/rs NO_RESTART=1 bash $INST 2>&1 | tail -3
echo "== corrupt kit"; mk; cp -r $KD $H/rs/tk; echo x >> $H/rs/tk/to/staff_home.py; INST=$H/rs/tk/install_S1675_STAFF_HOME_LINKS.sh; run env | tail -2
find $KD -name __pycache__; rm -rf $H/rs
