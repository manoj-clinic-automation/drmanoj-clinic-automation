# rehearse_s1681.sh -- S1681's installer on a box-shaped root in the device VM (finance + state_backup/code_bundle.py + assetapp +
# deploy), its walks stubbed (cases 1-16) and once for real (DRY, case 17). Not shipped to run on the box.
H=$HOME/s799; KD=$H/kit1/S1681_DOCTOR_CLINIC_1; INST=$KD/install_S1681_DOCTOR_CLINIC_1.sh; PY=$H/venv/bin/python
mk() { rm -rf $H/rr; mkdir -p $H/rr/finance/logs $H/rr/assetapp $H/rr/deploy $H/rr/state_backup $H/rr/portal; cp $H/bundle/root/finance/*.py $H/bundle/root/finance/pulse_mark.sh $H/rr/finance/ 2>/dev/null
  cp $H/bundle/root/state_backup/code_bundle.py $H/rr/state_backup/; cp $H/doctor_core_416.py $H/rr/finance/doctor_core.py; cp $H/db/finance.db $H/rr/finance/finance.db
  cp -r $H/bundle/root/assetapp/*.py $H/rr/assetapp/ 2>/dev/null; cp $H/fake/push_subs.json $H/rr/portal/push_subs.json; cp $H/fake/users.json $H/rr/portal/clinic_users.json; }
run() { ROOT=$H/rr SPY=$PY LOCK=$H/rr/deploy/.lock SYSTEMCTL=true HEALTH_CMD="echo 200" LOG_CMD="echo clean" NAP=0 TMPROOT=$H/rr KITS=$HOME/mnt/dr-manoj-git/drmanoj-clinic-automation/deploy_kits "$@" bash $INST ${ARG:-} 2>&1; echo "exit=$?"; }
cat > $H/stub_ok.sh <<'S'
#!/bin/bash
[ "$1" = new ] && echo "RESULT walk_s1681 28/28" || echo "RESULT walk_s1681 6/28"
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
echo "== 12 control not red"; mk; printf '#!/bin/bash\necho "RESULT walk_s1681 28/28"\n' > $H/stub_bad.sh; chmod +x $H/stub_bad.sh; run env WALK_CMD=$H/stub_bad.sh | tail -2; pin
echo "== 13 walk red"; mk; printf '#!/bin/bash\necho "FAIL X"; echo "RESULT walk_s1681 27/28"\n' > $H/stub_red.sh; chmod +x $H/stub_red.sh; run env WALK_CMD=$H/stub_red.sh | tail -2; pin
echo "== 14 no RESULT line"; mk; printf '#!/bin/bash\necho nothing\n' > $H/stub_none.sh; chmod +x $H/stub_none.sh; run env WALK_CMD=$H/stub_none.sh | tail -2
echo "== 15 from a /tmp copy"; mk; rm -rf $H/rr/tk; cp -r $KD $H/rr/tk; INST=$H/rr/tk/install_S1681_DOCTOR_CLINIC_1.sh; run env $STUB | tail -1; pin
echo "== 16 corrupt kit"; INST=$KD/install_S1681_DOCTOR_CLINIC_1.sh; mk; cp -r $KD $H/rr/tk2; echo x >> $H/rr/tk2/to/doctor_core.py; INST=$H/rr/tk2/install_S1681_DOCTOR_CLINIC_1.sh; run env $STUB | tail -2
