H=$HOME/s792; KD=$HOME/mnt/Downloads/ClaudeCowork/S792/S1670_ASSET_RESTORE_DRILL; INST=$KD/install_S1670_ASSET_RESTORE_DRILL.sh
cat > $H/fcron.sh <<'S'
#!/bin/bash
F=$HOME/s792/rr/cron.txt; [ "$1" = "-l" ] && { cat $F; exit 0; }; [ "$1" = "-" ] && { cat > $F.n && mv $F.n $F; exit 0; }
S
chmod +x $H/fcron.sh
printf '#!/bin/bash\n[ "$1" = new ] && echo "RESULT S1670 20/20" || echo "RESULT S1670 0/1"\n' > $H/s70ok.sh; chmod +x $H/s70ok.sh
mk() { rm -rf $H/rr; mkdir -p $H/rr/state_backup $H/rr/finance $H/rr/deploy; printf '30 2 * * * backup # S286\n10 2 * * 0 drill # S661\n' > $H/rr/cron.txt; }
run() { ROOT=$H/rr SPY=$(which python3) LOCK=$H/rr/deploy/.lock CRONTAB=$H/fcron.sh BK=$H/rr/deploy TMPROOT=$H/rr WALK_CMD=$H/s70ok.sh DRILL_CMD="echo DRILL PASS -- made" "$@" bash $INST ${ARG:-} 2>&1; echo "exit=$?"; }
st() { echo "file=$( [ -f $H/rr/state_backup/verify_restore_assets.py ] && md5sum $H/rr/state_backup/verify_restore_assets.py | cut -c1-8 || echo none) cron=$(grep -c S1670 $H/rr/cron.txt) lines=$(wc -l < $H/rr/cron.txt)"; }
echo "== 1 dry"; mk; DRY=1 run env | tail -2; st
echo "== 2 install"; run env | tail -4; st
echo "== 3 again"; run env | tail -2; st
echo "== 4 undo"; ARG=--undo run env | tail -2; st
echo "== 5 undo again"; ARG=--undo run env | tail -2
echo "== 6 red at 4"; mk; FORCE_RED_AT=4 run env | tail -3; st
echo "== 7 red at 5"; mk; FORCE_RED_AT=5 run env | tail -3; st
echo "== 8 kill at 4"; mk; FORCE_KILL_AT=4 run env | tail -3; st
echo "== 9 the first drill fails"; mk; run env DRILL_CMD="echo DRILL FAIL -- x: archive unreadable" | tail -3; st
echo "== 10 a foreign file in the way"; mk; echo x > $H/rr/state_backup/verify_restore_assets.py; run env | tail -2; st
echo "== 11 control not red"; mk; printf '#!/bin/bash\necho "RESULT S1670 20/20"\n' > $H/s70b.sh; chmod +x $H/s70b.sh; run env WALK_CMD=$H/s70b.sh | tail -2; st
echo "== 12 the real walk + a real DRY on a made-up root"; mk; touch $H/rr/finance/drive_backup.conf; ROOT=$H/rr SPY=$(which python3) LOCK=$H/rr/deploy/.lock CRONTAB=$H/fcron.sh BK=$H/rr/deploy TMPROOT=$H/rr DRY=1 bash $INST 2>&1 | tail -3
echo "== 13 corrupt kit"; mk; cp -r $KD $H/rr/tk; echo x >> $H/rr/tk/to/verify_restore_assets.py; INST=$H/rr/tk/install_S1670_ASSET_RESTORE_DRILL.sh; run env | tail -2
find $KD -name __pycache__; rm -rf $H/rr
