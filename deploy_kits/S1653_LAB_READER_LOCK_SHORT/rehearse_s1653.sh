H=$HOME/s787; KD=$HOME/mnt/Downloads/ClaudeCowork/S787/S1653_LAB_READER_LOCK_SHORT; INST=$KD/install_S1653_LAB_READER_LOCK_SHORT.sh
OLD=$HOME/mnt/dr-manoj-git/drmanoj-clinic-automation/deploy_kits/S1487_LAB_TYPED_VALUES/to/lab_reader.py
mk() { rm -rf $H/r3; mkdir -p $H/r3/lab/incoming $H/r3/deploy; cp $OLD $H/r3/lab/; (cd $H/r3/lab && LAB_HOME=$H/r3/lab python3 -B -c '
import lab_reader as R, zipfile, json, hashlib, os
c=R.connect(); n="labpc_20261226_0930.zip"
c.execute("INSERT INTO copies (name, source, kind, status, read_at, seconds) VALUES (?,?,?,?,?,?)", (n,"labpc","live","read","2026-12-26 09:31:00",41.0)); c.close()
p="incoming/"+n; z=zipfile.ZipFile(p,"w"); z.writestr("lab.mdb", b"\0"*100); z.close()
json.dump({n:{"bytes":os.path.getsize(p),"sha256":hashlib.sha256(open(p,"rb").read()).hexdigest()}}, open("incoming/snapshots.json","w"))'); }
run() { LAB=$H/r3/lab RPY=$(which python3) LOCK=$H/r3/deploy/.lock TMPROOT=$H/r3 "$@" bash $INST ${ARG:-} 2>&1; echo "exit=$?"; }
pin() { echo "pin $(md5sum $H/r3/lab/lab_reader.py | cut -c1-8)"; }
echo "== 1 dry with the real pass (no access_parser here: must stop, nothing installed)"; mk; DRY=1 run env | tail -3; pin
echo "== 2 dry, real pass skipped"; mk; DRY=1 run env SKIP_REAL=1 | tail -3
echo "== 3 install"; run env SKIP_REAL=1 | tail -4; pin
echo "== 4 again"; run env SKIP_REAL=1 | tail -1
echo "== 5 undo"; ARG=--undo run env | tail -2; pin
echo "== 6 red at 4"; mk; FORCE_RED_AT=4 run env SKIP_REAL=1 | tail -3; pin
echo "== 7 kill at 4"; mk; FORCE_KILL_AT=4 run env SKIP_REAL=1 | tail -3; pin
echo "== 8 drift"; mk; echo "#" >> $H/r3/lab/lab_reader.py; run env SKIP_REAL=1 | tail -2
echo "== 9 corrupt"; mk; cp -r $KD $H/r3/tk; echo x >> $H/r3/tk/to/lab_reader.py; INST=$H/r3/tk/install_S1653_LAB_READER_LOCK_SHORT.sh; run env SKIP_REAL=1 | tail -2
find $KD -name __pycache__; ls $H/r3/lab; rm -rf $H/r3
