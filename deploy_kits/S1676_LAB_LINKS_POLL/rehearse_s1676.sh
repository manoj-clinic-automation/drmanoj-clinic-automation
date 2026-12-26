H=$HOME/s792; KD=$HOME/mnt/Downloads/ClaudeCowork/S792/S1676_LAB_LINKS_POLL; INST=$KD/install_S1676_LAB_LINKS_POLL.sh
printf '#!/bin/bash\ncase $1 in new) echo "RESULT S1676 9/9";; *) echo "RESULT S1676 3/9";; esac\n' > $H/s76ok.sh; chmod +x $H/s76ok.sh
mk() { rm -rf $H/rs; mkdir -p $H/rs/fin $H/rs/deploy; cp $H/b27/root/finance/*.py $H/rs/fin/ 2>/dev/null; }
run() { FD=$H/rs/fin PY=$(which python3) LOCK=$H/rs/deploy/.lock TMPROOT=$H/rs NO_RESTART=1 NOW_HM=2200 WALK_CMD=$H/s76ok.sh "$@" bash $INST ${ARG:-} 2>&1; echo "exit=$?"; }
pins() { echo "pins $(cd $H/rs/fin && md5sum lab_day_report.py lab_msg.py | cut -c1-8 | tr '\n' ' ')"; }
echo "== 1 dry"; mk; DRY=1 run env | tail -2; pins
echo "== 2 install"; run env | tail -3; pins
echo "== 3 again"; run env | tail -2
echo "== 4 undo"; ARG=--undo run env | tail -2; pins
echo "== 5 undo again"; ARG=--undo run env | tail -2
for at in 4 5 6; do echo "== red at $at"; mk; FORCE_RED_AT=$at run env | tail -2; pins; done
echo "== kill at 4"; mk; FORCE_KILL_AT=4 run env | tail -2; pins
echo "== drift"; mk; echo "#" >> $H/rs/fin/lab_msg.py; run env | tail -2
echo "== control not red"; mk; printf '#!/bin/bash\necho "RESULT S1676 9/9"\n' > $H/s76b.sh; chmod +x $H/s76b.sh; run env WALK_CMD=$H/s76b.sh | tail -2
echo "== the real walks, a real DRY"; mk; FD=$H/rs/fin PY=$(which python3) LOCK=$H/rs/deploy/.lock TMPROOT=$H/rs NOW_HM=2200 DRY=1 bash $INST 2>&1 | tail -2
echo "== the real walk after placing (6/6 shape)"; mk; FD=$H/rs/fin PY=$(which python3) LOCK=$H/rs/deploy/.lock TMPROOT=$H/rs NO_RESTART=1 NOW_HM=2200 bash $INST 2>&1 | tail -3
echo "== corrupt kit"; mk; cp -r $KD $H/rs/tk; echo x >> $H/rs/tk/to/lab_day_report.py; INST=$H/rs/tk/install_S1676_LAB_LINKS_POLL.sh; run env | tail -2
find $KD -name __pycache__; rm -rf $H/rs
echo "== the hour: 18:30 refused"; INST=$KD/install_S1676_LAB_LINKS_POLL.sh; mk; run env NOW_HM=1830 | tail -2; pins
echo "== the hour: 07:15 accepted (dry)"; mk; DRY=1 run env NOW_HM=0715 | tail -1
rm -rf $H/rs
