H=$HOME/s792; KD=$HOME/mnt/Downloads/ClaudeCowork/S792/S1669_DOCTOR_PHARMACY_1; INST=$KD/install_S1669_DOCTOR_PHARMACY_1.sh
mk() { rm -rf $H/rr; mkdir -p $H/rr/finance $H/rr/assetapp $H/rr/deploy $H/rr/state_backup; cp $H/fbase/*.py $H/fbase/pulse_mark.sh $H/rr/finance/ 2>/dev/null; mv $H/rr/finance/code_bundle.py $H/rr/state_backup/; cp $H/old/doctor_core.py $H/rr/finance/; cp $H/fin.db $H/rr/finance/finance.db; }
run() { ROOT=$H/rr SPY=$(which python3) LOCK=$H/rr/deploy/.lock SYSTEMCTL=true HEALTH_CMD="echo 200" LOG_CMD="echo clean" NAP=0 TMPROOT=$H/rr "$@" bash $INST ${ARG:-} 2>&1; echo "exit=$?"; }
cat > $H/stub_ok.sh <<'S'
#!/bin/bash
[ "$1" = new ] && echo "RESULT S1669 67/67" || echo "RESULT S1669 0/1"
S
chmod +x $H/stub_ok.sh; STUB="WALK_CMD=$H/stub_ok.sh"
pin() { echo "pin $(md5sum $H/rr/finance/doctor_core.py | cut -c1-8)"; }
echo "== 1 dry"; mk; DRY=1 run env $STUB | tail -2; pin
echo "== 2 install"; run env $STUB | sed -n '/\[4\/6\]/,$p' | cut -c1-160; pin
echo "== 3 again"; run env $STUB | tail -2
echo "== 4 undo"; ARG=--undo run env | tail -2; pin
echo "== 5 undo again"; ARG=--undo run env | tail -2
echo "== 6 red at 4"; mk; FORCE_RED_AT=4 run env $STUB | tail -3; pin
echo "== 7 red at 5"; mk; FORCE_RED_AT=5 run env $STUB | tail -3; pin
echo "== 8 kill at 4"; mk; FORCE_KILL_AT=4 run env $STUB | tail -3; pin
echo "== 9 health 503"; mk; run env $STUB HEALTH_CMD="echo 503" NAP=0 | tail -3; pin
echo "== 10 Traceback in the log"; mk; run env $STUB LOG_CMD="echo Traceback doctor_core mounted S1621" | tail -3; pin
echo "== 11 drift"; mk; echo "#" >> $H/rr/finance/doctor_core.py; run env $STUB | tail -2
echo "== 12 control not red"; mk; cat > $H/stub_bad.sh <<'S'
#!/bin/bash
echo "RESULT S1669 67/67"
S
chmod +x $H/stub_bad.sh; run env WALK_CMD=$H/stub_bad.sh | tail -2; pin
echo "== 13 walk red"; mk; cat > $H/stub_red.sh <<'S'
#!/bin/bash
echo "FAIL X"; echo "RESULT S1669 66/67"
S
chmod +x $H/stub_red.sh; run env WALK_CMD=$H/stub_red.sh | tail -2; pin
echo "== 14 no RESULT line"; mk; printf '#!/bin/bash\necho nothing\n' > $H/stub_none.sh; chmod +x $H/stub_none.sh; run env WALK_CMD=$H/stub_none.sh | tail -2
echo "== 15 from a /tmp copy"; mk; rm -rf $H/rr/tk; cp -r $KD $H/rr/tk; INST=$H/rr/tk/install_S1669_DOCTOR_PHARMACY_1.sh; run env $STUB | tail -1; pin
echo "== 16 corrupt kit"; INST=$KD/install_S1669_DOCTOR_PHARMACY_1.sh; mk; cp -r $KD $H/rr/tk2; echo x >> $H/rr/tk2/to/doctor_core.py; INST=$H/rr/tk2/install_S1669_DOCTOR_PHARMACY_1.sh; run env $STUB | tail -2
find $KD -name __pycache__; rm -rf $H/rr
