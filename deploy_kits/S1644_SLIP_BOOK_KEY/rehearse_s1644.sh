H=$HOME/s781; KD=$H/k4; INST=$KD/install_S1644_SLIP_BOOK_KEY.sh
mk() { rm -rf $H/rr; mkdir -p $H/rr/finance $H/rr/deploy; cp $H/live4/slip_log.py $H/live4/slip_lookup.py $H/rr/finance/; cp $H/db/finance.db $H/rr/finance/finance.db; }
run() { ROOT=$H/rr SPY=$(which python3) LOCK=$H/rr/deploy/.lock SYSTEMCTL=true HEALTH_CMD="echo 200" LOG_CMD="echo clean" NAP=0 TMPROOT=$H/rr "$@" bash $INST ${ARG:-} 2>&1; echo "exit=$?"; }
pins() { md5sum $H/rr/finance/slip_log.py $H/rr/finance/slip_lookup.py | awk '{print substr($1,1,8)}' | tr '\n' ' '; python3 -c "import sqlite3;c=sqlite3.connect('$H/rr/finance/finance.db');print(sorted(r[0] for r in c.execute(\"select name from sqlite_master where type='index' and tbl_name='slip'\")))"; }
echo "== 1 dry"; mk; DRY=1 run env | tail -3; pins
echo "== 2 install"; run env | sed -n '/\[4\/6\]/,$p' | cut -c1-160; pins
echo "== 3 again"; run env | tail -2
echo "== 4 undo (no number in two books yet)"; ARG=--undo run env | tail -2; pins
echo "== 5 undo refused once a number lives in two books"; mk; run env >/dev/null; python3 - <<P
import sys,sqlite3; sys.path.insert(0,"$H/rr/finance"); import slip_log as SL
c=sqlite3.connect("$H/rr/finance/finance.db"); c.row_factory=sqlite3.Row; SL.ensure(c)
o=SL.book(c,"opd"); c.execute("UPDATE slip_book SET first_no=19201,last_no=19600,start_no=19201 WHERE series='opd'"); SL.new_book(c,"opd",o,19201,19600,19201,"r"); c.commit()
SL.log_slip(c,"r","opd",19378,"X","",[],confirm_gap=True)
P
ARG=--undo run env | tail -2; pins
echo "== 6 red at 4"; mk; FORCE_RED_AT=4 run env | tail -4; pins
echo "== 7 red at 5"; mk; FORCE_RED_AT=5 run env | tail -4; pins
echo "== 8 drift"; mk; echo "#" >> $H/rr/finance/slip_log.py; run env | tail -2
echo "== 9 Traceback in the log"; mk; LOG_CMD="echo Traceback" ROOT=$H/rr SPY=$(which python3) LOCK=$H/rr/deploy/.lock SYSTEMCTL=true HEALTH_CMD="echo 200" NAP=0 TMPROOT=$H/rr bash $INST 2>&1 | tail -3; pins
echo "== 10 from /tmp"; mk; rm -rf $H/rr/tk; cp -r $KD $H/rr/tk; INST=$H/rr/tk/install_S1644_SLIP_BOOK_KEY.sh; run env | tail -1; pins
ls $H/rr/finance | grep bak | head; find $KD -name __pycache__; rm -rf $H/rr
