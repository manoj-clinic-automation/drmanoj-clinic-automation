H=$HOME/s792; KD=$HOME/mnt/Downloads/ClaudeCowork/S792/S1673_LAB_K2_PARSE_FIRST; INST=$KD/install_S1673_LAB_K2_PARSE_FIRST.sh
printf '#!/bin/bash\n[ "$1" = new ] && echo "RESULT S1673 6/6" || echo "RESULT S1673 5/7"\n' > $H/s73ok.sh; chmod +x $H/s73ok.sh
mk() { rm -rf $H/rl; mkdir -p $H/rl/lab $H/rl/deploy; cp $H/b27/root/labdata/*.py $H/rl/lab/; }
run() { LD=$H/rl/lab RPY=$(which python3) LOCK=$H/rl/deploy/.lock TMPROOT=$H/rl WALK_CMD=$H/s73ok.sh "$@" bash $INST ${ARG:-} 2>&1; echo "exit=$?"; }
pin() { echo "pin $(md5sum $H/rl/lab/lab_k2.py | cut -c1-8)"; }
echo "== 1 dry"; mk; DRY=1 run env | tail -2; pin
echo "== 2 install"; run env | tail -3; pin
echo "== 3 again"; run env | tail -2
echo "== 4 undo"; ARG=--undo run env | tail -2; pin
echo "== 5 undo again"; ARG=--undo run env | tail -2
echo "== 6 red at 4"; mk; FORCE_RED_AT=4 run env | tail -2; pin
echo "== 7 red at 5"; mk; FORCE_RED_AT=5 run env | tail -2; pin
echo "== 8 kill at 4"; mk; FORCE_KILL_AT=4 run env | tail -2; pin
echo "== 9 drift"; mk; echo "#" >> $H/rl/lab/lab_k2.py; run env | tail -2
echo "== 10 control not red"; mk; printf '#!/bin/bash\necho "RESULT S1673 6/6"\n' > $H/s73b.sh; chmod +x $H/s73b.sh; run env WALK_CMD=$H/s73b.sh | tail -2
echo "== 11 the real walks, a real DRY"; mk; LD=$H/rl/lab RPY=$(which python3) LOCK=$H/rl/deploy/.lock TMPROOT=$H/rl DRY=1 bash $INST 2>&1 | tail -2
echo "== 12 corrupt kit"; mk; cp -r $KD $H/rl/tk; echo x >> $H/rl/tk/to/lab_k2.py; INST=$H/rl/tk/install_S1673_LAB_K2_PARSE_FIRST.sh; run env | tail -2
find $KD -name __pycache__; rm -rf $H/rl
