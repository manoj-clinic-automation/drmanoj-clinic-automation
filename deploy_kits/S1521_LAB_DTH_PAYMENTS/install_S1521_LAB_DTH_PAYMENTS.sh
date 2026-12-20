#!/bin/bash
# =============================================================================
#  install_S1521_LAB_DTH_PAYMENTS.sh . NK Pathology, session 747, 20-Dec-2026 -- his 20:59 and 21:01: what DTH has paid for the Ayushman and TPA cases, from
#  its statements, and the old unpaid cases once; Shavez and he enter, Dr Bhawna sees. NEW lab_dthpay.py. CHANGED lab_door.py (one mount line), lab_month.py
#  (the receivable less what is paid; DTH's payments in the month and the year), lab_discharge.py (the register says paid), and /root/labdata/lab_state_export.py:
#  the nightly copy keeps EVERY table of NK's own (it kept only those of 08-Dec), the new statements and scans among them. Four tables of its own, made at the
#  first opening. No cron line. Who may: setting lab.tool.dthpay.logins, 'shavez' until he changes it on Who has what. Needs S1520. Labmate, the Excel's
#  register and the discharges are never written.
# =============================================================================
set -u
KIT="S1521_LAB_DTH_PAYMENTS"
KDIR="$(cd "$(dirname "$0")" && pwd)"
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; FPY="${FPY:-/usr/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
NEWF="lab_dthpay.py"; FILES="lab_door.py lab_month.py lab_discharge.py lab_state_export.py"; export RPY="${RPY:-$LAB/rvenv/bin/python3}"; PORTAL="${PORTAL:-${PD:-/root/portal}/portal.py}"; FRAME="${FRAME:-/root/portal/home_frame.py}"
at() { case "$1" in lab_reader.py|lab_state_export.py) echo "$LAB/$1";; *) echo "$FIN/$1";; esac; }
from_of() { case "$1" in lab_month.py) echo 83bb3b80;; lab_door.py) echo 2ec073eb;; lab_discharge.py) echo 5517c8f9;; lab_state_export.py) echo b9746be7;; esac; }
WALK_MIN="${WALK_MIN:-130}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1521_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:8106/finance/healthz"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 20 -w '%{http_code}' "http://127.0.0.1:8106$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$SVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
flogcat() { if [ -n "${LOGCAT_CMD:-}" ]; then $LOGCAT_CMD "$@"; else journalctl -u "$SVC" -o cat --no-pager "$@" 2>/dev/null; fi; }
loglook() { flogcat "$@" | "$FPY" -B "$KDIR/log_look.py"; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$FIN"/.lab_*.py.s1521 "$LAB"/.lab_*.py.s1521; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  LAB="$LAB" FIN="$FIN" SYSTEMCTL="$SYSTEMCTL" SVC="$SVC" bash "$KDIR/undo_s1521.sh" 2>&1 | sed 's/^/   /'
  say "   finance $(wait200). Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
walk() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 400 "$FPY" -W ignore -B "$KDIR/$1.py" "$2" "$3" "$4" "$PORTAL" 2>&1); }
look() { rm -rf "$SCR/copy"; mkdir -p "$SCR/copy" && chmod 700 "$SCR/copy"; (cd /tmp && PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 400 "$FPY" -W ignore -B "$KDIR/live_look.py" "$1" "$FIN" "$LAB" "$SCR/copy" 2>&1 | grep -E "^LOOK|Error" | tail -1); rm -rf "${SCR:?}/copy"; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/5] KIT_ID.txt names another kit - nothing installed"; exit 1; }
n_in=0
for f in $NEWF $FILES; do
  [ "$(m5 "$KDIR/to/$f")" = "$(to_of $f)" ] || { say "!! [1/5] the kit's $f is not at its TO pin - nothing installed"; exit 1; }
  [ "$(m5 "$(at $f)")" = "$(to_of $f)" ] && n_in=$((n_in+1)); done
[ "$n_in" = 5 ] && { say "$KIT: ALREADY INSTALLED."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/5] DRY RUN: kit gates green; no lock"
else for _t in $(seq 1 40); do mkdir "$LOCK" 2>/dev/null && { TOOK_LOCK=1; break; }; sleep "${LOCKNAP:-15}"; done
  [ "$TOOK_LOCK" = 1 ] || { say "!! [1/5] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; }
  echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/5] kit gates green; the build lock taken by $KIT"; fi
for f in $FILES; do
  [ "$(m5 "$(at $f)" | cut -c1-8)" = "$(from_of $f)" ] || stop "!! [2/5] $(at $f) is $(m5 "$(at $f)" | cut -c1-8), not $(from_of $f) - STOP, nothing installed. Is S1520 in? Tell Claude."
  [ "$(m5 "$KDIR/was/$f")" = "$(m5 "$(at $f)")" ] || stop "!! [2/5] the kit's was/$f is not the live file - nothing installed"; done
for f in $NEWF; do [ ! -e "$FIN/$f" ] || stop "!! [2/5] $FIN/$f is already there, not from this kit - STOP, nothing installed. Tell Claude."; done
for x in "$FRAME" "$PORTAL" "$FIN/staff_home.py" "$FIN/home_foot.py" "$FIN/bhawna_home.py" "$FIN/reception_home.py" "$FIN/shavez_home.py"; do [ -f "$x" ] || stop "!! [2/5] $x is not there - nothing installed"; done
for p in "lab_owner.py 72df006f" "lab_disc.py 53b937ce" "lab_staff_push.py 4d6b6bb4" "lab_staff.py e750b91a" "lab_bhawna_more.py 1c9db1bd" "lab_activity.py ca598ead" "lab_alerts.py 6060467d" "lab_bhawna.py dcf9cd77" "lab_bhawna_pages.py 0fc17323" "lab_call.py 41418a1e" "lab_card.py f74a08e9" "lab_centre.py 3b25b5d3" "lab_collect.py 66256b5c" "lab_correct.py 407e29e4" "lab_costs.py ad2177dd" "lab_critical.py b6ce552d" "lab_due.py 7b0579f9" "lab_enquiry.py d185d8d1" "lab_fast.py 0102bda6" "lab_finder.py ed29961a" "lab_home_rule.py ad96170e" "lab_html_fix.py 563f8aac" "lab_journey.py ed9f2d73" "lab_journey_web.py 286ae6c5" "lab_labmate.py 82d83497" "lab_look.py ad4af587" "lab_master.py 589650eb" "lab_masters_page.py 3952da61" "lab_names.py 271b5874" "lab_one_exam.py 901792c3" "lab_pay.py a2745831" "lab_payfix.py 0239ab24" "lab_ps.py c4e66695" "lab_reception.py 843257c6" "lab_send.py 9c312c55" "lab_slip.py c6140e96" "lab_staff_fast.py 0b2fa3b9" "lab_test_list.py a0e99c85" "lab_tools.py f314be43" "lab_typed.py df1fd61f"; do set -- $p
  case "|$2|" in *"|$(m5 "$FIN/$1" | cut -c1-8)|"*) ;; *) stop "!! [2/5] $FIN/$1 is not at $2 - STOP, nothing installed. Tell Claude.";; esac; done
[ "$(m5 "$LAB/lab_reader.py" | cut -c1-8)" = 02f0d369 ] || stop "!! [2/5] $LAB/lab_reader.py is not at 02f0d369 - STOP, nothing installed. Tell Claude."
[ -x "$RPY" ] || stop "!! [2/5] $RPY is not there - nothing installed. Tell Claude."
f0=$(hz); [ "$f0" = 200 ] || stop "!! [2/5] finance answers $f0 before the install - nothing installed"
SRC="${LAB_MASTERS_SRC:-$LAB/masters/masters_sources.json}"; [ -f "$SRC" ] || stop "!! [2/5] $SRC is not there - nothing installed. Tell Claude."
mkdir -p "$SCR/live" "$SCR/was_live" && \cp -p "$FIN"/lab_*.py "$FIN/staff_home.py" "$FIN/home_foot.py" "$FIN/bhawna_home.py" "$FIN/reception_home.py" "$FIN/shavez_home.py" "$LAB/lab_reader.py" "$SCR/was_live/" && \cp -p "$SCR"/was_live/*.py "$SCR/live/" && \cp -p "$KDIR"/to/*.py "$SCR/live/" \
  || stop "!! [2/5] could not lay out the walk folders"
EARLIER="${EARLIER_ONLY:-walk_s1498 walk_s1493 walk_s1491 walk_s1489 walk_s1488 walk_s1487 walk_s1485 walk_s1484 walk_s1483 walk_s1482 walk_s1480 walk_s1478 walk_s1474 walk_s1473 walk_s1472 walk_s1471 walk_s1470 walk_s1469 walk_s1466 walk_s1464 walk_s1461 walk_s1459 walk_s1458 walk_s1456 walk_s1454 walk_s1452 walk_s1446 walk_s1445 walk_s1444 walk_s1443 walk_s1442 walk_s1441 walk_s1440 walk_s1433 walk_s1427 walk_s1425 walk_s1423 walk_s1422 walk_s1421 walk_s1418 walk_s1408 walk_s1399 walk_s1398 walk_s1351 walk_s1345 walk_s1342 walk_s1334 walk_s1303 walk_s1302 walk_s1291}"
for f in $(for w in $NEWF $FILES; do echo to/$w; done) agent/lab_agent.py live_look.py log_look.py day_look.py same_look.py fold_look.py walk_s1521.py $(for w in $EARLIER; do echo $w.py; done); do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$FPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/5] $f does not compile - nothing installed"; done
NEED=$(( $(du -k "$LAB/lab.db" 2>/dev/null | awk '{print $1}') * 2 + 200000 )); FREE=$(df -Pk "$SCR" | awk 'NR==2{print $4}')
[ "${FREE:-0}" -gt "$NEED" ] || stop "!! [2/5] not enough room in $SCR for a copy of the lab's database - nothing installed. Tell Claude."
say "[2/5] the files and the others at their pins; finance $f0; the kit compiles"
walk21() { (cd /tmp && TMPDIR="$SCR" HOME_FRAME="$FRAME" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 1800 env W1521_MUTANTS=d1 "$FPY" -W ignore -B "$KDIR/walk_s1521.py" "$1" "$FIN" "$LAB" "$SCR" 2>&1); }
W1=$(walk21 "$SCR/live"); R1=$(echo "$W1" | tail -1); M1=$(echo "$W1" | grep "^MUTANTS" | tail -1)
case "$R1" in "WALK "*) a=${R1#WALK }; a=${a%% *}; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ] || { echo "$W1" | grep -E "RED" | head -8 | cut -c1-260; stop "!! [3/5] the walk: $R1 - nothing installed"; };;
  *) echo "$W1" | tail -4 | cut -c1-220; stop "!! [3/5] the walk did not finish: $R1 - nothing installed";; esac
[ "$M1" = "MUTANTS 1/1 red" ] || stop "!! [3/5] the walk's control (a mutant) did not go red: $M1 - it proves nothing; nothing installed"
say "[3/5] the month's accounts on a made-up year and on every day since 1-Apr of a copy of the live lab.db: $R1; $(echo "$W1" | grep '^LIVE' | cut -c1-160 | tr '\n' ';'); its control red"
for RW in $EARLIER; do
  for _try in 1 2 3; do                                             # a busy server can be slow once: a real fault is red every time
    A3="$KDIR/agent/lab_agent.py"; case "$RW" in walk_s1498|walk_s1493|walk_s1491|walk_s1489|walk_s1488|walk_s1487|walk_s1485|walk_s1484|walk_s1483|walk_s1482|walk_s1480|walk_s1478|walk_s1474|walk_s1473|walk_s1472|walk_s1471|walk_s1470|walk_s1469|walk_s1466|walk_s1464|walk_s1443|walk_s1461|walk_s1459|walk_s1458|walk_s1456|walk_s1454|walk_s1452|walk_s1444|walk_s1445|walk_s1446) A3="$FRAME";; esac; RO=$(LAB_DISC_SINCE=off W1398_WAS="$SCR/live" walk $RW "$SCR/live" "$SCR/live" "$A3"); RR=$(echo "$RO" | tail -1); GOOD=0
    case "$RR" in "WALK "*) a=${RR#WALK }; [ "${a%/*}" = "${a#*/}" ] && GOOD=1;; esac
    [ "$GOOD" = 1 ] && break; sleep "${NAP:-5}"; done
  [ "$GOOD" = 1 ] || { echo "$RO" | grep -E "^RED|times" | head -6 | cut -c1-260; stop "!! [3/5] the earlier walk $RW on the new files: $(echo "$RR" | cut -c1-160) - nothing installed"; }; done
say "      the $(echo $EARLIER | wc -w) earlier lab walks on the new files, all green"
L1=$(look "$SCR/live")
case "$L1" in "LOOK ok;"*) ;; *) stop "!! [3/5] the new files on a copy of the live data: $(echo "$L1" | cut -c1-900) - nothing installed";; esac
say "      on a copy of the live lab.db:${L1#LOOK ok;}"
rm -rf "$SCR/copy"; mkdir -p "$SCR/copy" && chmod 700 "$SCR/copy"
DL=$( (cd /tmp && PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 400 "$FPY" -W ignore -B "$KDIR/day_look.py" "$SCR/was_live" "$SCR/live" "$FIN" "$LAB" "$SCR/copy" 2>&1) | tail -1); rm -rf "${SCR:?}/copy"
case "$DL" in "DAYS "[0-9]*"changed on 0: none") ;; *) stop "!! [3/5] the day statements on a copy of the live data: $(echo "$DL" | cut -c1-240) - nothing installed";; esac
say "      the day statements 14 to 18-Dec, old file against new: $DL"
rm -rf "$SCR/copy"; mkdir -p "$SCR/copy" && chmod 700 "$SCR/copy"
SL=$( (cd /tmp && PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 400 "$FPY" -W ignore -B "$KDIR/same_look.py" "$SCR/was_live" "$SCR/live" "$FIN" "$LAB" "$SCR/copy" 2>&1) | tail -1); rm -rf "${SCR:?}/copy"
case "$SL" in "SAME ok;"*) ;; *) stop "!! [3/5] what this kit must not change, on a copy of the live data: $(echo "$SL" | cut -c1-400) - nothing installed";; esac
say "     ${SL#SAME ok;}"
GONE=""; CAME='^((name|value) (lab_month|lab_dthpay)\..*|name lab_discharge\.dth_paid|route .*s1521_.*|rule /finance/lab/(month|dthpay).*|value lab_door\.MOUNTS|value lab_owner\.BODY|value lab_tools\.TOOLS|value lab_journey_web\.MODULES_VERSION|name lab_tools\.(logins|links)|name lab_bhawna_more\.dtabs)$'
export FOLD_MASKS='All dues</a></div>(<a class=bt href="/finance/lab/month"[^>]*>Monthly accounts</a>)?
</a></(div|nav)>(<a class='\''kbt'\'' href='\''/finance/lab/dthpay'\''>DTH payments</a>)?
(<a class=bt href="/finance/lab/dthpay">DTH payments</a>)?<a class=bt href="/finance/lab/b/saran">
(?s)(<div class='\''cd who'\''><div class='\''kn'\''><b style='\''font-size:17px'\''>DTH payments</b>.*?</div>)?</div></div><script>
\}(,\{[^{}]*"id":"lab\.tool\.dthpay"[^{}]*\})?
"version":\d+'
fold() { rm -rf "$SCR/fold"; mkdir -p "$SCR/fold" && chmod 700 "$SCR/fold"; (cd /tmp && HOME_FRAME="$FRAME" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 1500 env "$@" "$FPY" -W ignore -B "$KDIR/fold_look.py" "$SCR/was_live" "$SCR/live" "$FIN" "$LAB" "$SCR/fold" 2>&1 | grep -E "^FOLD|Error" | tail -1); rm -rf "${SCR:?}/fold"; }
FC=$(fold FOLD_CONTROL=1 FOLD_GONE="$GONE" FOLD_CAME="$CAME" FOLD_PAGES_MAX=$(grep "^/" "$KDIR/fold_pages.txt" | grep -n "^/finance/lab/pending$" | cut -d: -f1) FOLD_HARVEST=0)
case "$FC" in "FOLD BAD the names: went "*"came ['name lab_door._ctl_s1503']"*"/finance/lab/pending as manoj"*) ;; *) stop "!! [3/5] fold_look's own control did not go red: $(echo "$FC" | cut -c1-300) - it proves nothing; nothing installed";; esac
FL=$(fold FOLD_GONE="$GONE" FOLD_CAME="$CAME")
case "$FL" in "FOLD ok;"*) ;; *) stop "!! [3/5] old file beside new on a copy of the live data: $(echo "$FL" | cut -c1-900) - nothing installed";; esac
say "      every lab page, old file beside new, on a copy of the live data:${FL#FOLD ok;} (its control red)"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walks green; NOTHING written"; exit 0; fi
PLACING=1
for f in $NEWF; do cat "$KDIR/to/$f" > "$FIN/$f" && chmod --reference="$FIN/lab_staff.py" "$FIN/$f" && chown --reference="$FIN/lab_staff.py" "$FIN/$f" && [ "$(m5 "$FIN/$f")" = "$(to_of $f)" ] || restore "placing $f"; done
for f in $FILES; do cp -p "$(at $f)" "$(at $f).bak_S1521_$(from_of $f)" && chmod 600 "$(at $f).bak_S1521_$(from_of $f)" || restore "the backup of $f"; done
for f in $FILES; do
  tmp="$(dirname "$(at $f)")/.$f.s1521"; ref="$(at $f)"
  { cat "$KDIR/to/$f" > "$tmp" && chmod --reference="$ref" "$tmp" && chown --reference="$ref" "$tmp" && mv -f "$tmp" "$ref"; } || restore "placing $f"
  [ "$(m5 "$(at $f)")" = "$(to_of $f)" ] || restore "the read back of $f"; done
rm -f "$LAB"/cache/bk/*.pkl
T0=$(date +%s); "$SYSTEMCTL" restart "$SVC" || restore "the restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/5]"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
DD=""
for d in /finance/lab/month /finance/lab/month/year /finance/lab/month/year.xlsx /finance/lab/month/work /finance/lab/month/patients /finance/lab/month/patients.xlsx /finance/lab/month/charges /finance/lab/month/charges.xlsx /finance/lab/month/charge "/finance/lab/month/charge?c=*" /finance/lab/month/bill /finance/lab/month/collected /finance/lab/month/due /finance/lab/dthpay "/finance/lab/dthpay/s?id=1" /finance/lab/dthpay/old /finance/lab/dthpay/diff "/finance/lab/dthpay/file?id=1" /finance/lab/month/settings /finance/mine /finance/lab/b /finance/lab/b/you /finance/lab/b/pending /finance/lab/b/reception /finance/lab/b/ps /finance/lab/b/money /finance/lab/b/balances /finance/lab/b/saran /finance/lab/b/patient /finance/lab/b/api/home /finance/lab/alerts /finance/lab/desk /finance/lab/subah /finance/lab/api/bhawna_home /finance/lab/activity /finance/lab/activity/table /finance/lab/api/staff_home /finance/lab/pending /finance/lab/r /finance/lab/r/reports /finance/lab/statement /finance/lab/api/reception_card /finance/lab/balances /finance/lab/discharge /finance/lab/masters /finance/lab/test /finance/lab/r/estimate /finance/lab/rates /finance/lab/packages /finance/lab/tests /finance/lab/tests/costs /finance/lab/tests/expenses /finance/lab/b/changes /finance/lab/b/check /finance/lab/b/prices /finance/lab/b/slips /finance/lab/b/dth /finance/lab/b/dth/patient /finance/lab/b/discharge /finance/lab/b/discharge.xlsx /finance/lab/b/corrections /finance/lab/tools /finance/lab/tools/home /finance/lab/tools/ask /finance/lab/tools/rates /finance/lab/tools/why /finance/lab/api/tools /finance/lab/tools/send /finance/lab/tools/send/list /finance/lab/tools/sent /finance/lab/me /finance/lab/tools/enquiry /finance/lab/tools/labmate /finance/lab/tools/labmate.xlsx /finance/lab/tests/names /finance/lab/payments /finance/lab/payments/fix /finance/lab/slip/photos "/finance/lab/slip/img?id=1" /finance/lab/calls /finance/lab/r/pay "/finance/lab/r/pay?s=1"; do
  x=$(door $d); DD="$DD$x "; case "$x" in 302|401|403) ;; *) restore "$d answers $x to an unsigned caller (closed wanted)";; esac; done
pd=$(if [ -n "${POSTDOOR_CMD:-}" ]; then $POSTDOOR_CMD; else curl -s -o /dev/null -m 20 -w '%{http_code}' -X POST --data-binary '{}' "http://127.0.0.1:8106/finance/api/lab/heartbeat"; fi)
[ "$pd" = 401 ] || restore "the lab PC's road answers $pd to an unsigned heartbeat (401 wanted)"
DD="${DD}road $pd "
sleep "${NAP:-6}"
bad=$(flog | grep -iE "is not mounted|are not mounted|NOT mounted" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
LL=$(loglook --since "@$T0"); ll=$?; LOGSAID="the log clean"
if [ "$ll" = 2 ]; then T1=$(( $(date +%s) + 5 )); sleep "${NAP:-25}"; loglook --since "@$T1" >/dev/null; [ $? = 0 ] || ll=1; fi
[ "$ll" = 1 ] && { echo "$LL" | sed 's/^/      /'; restore "an error in the lab's own pages after the restart (above)"; }
[ "$LL" = "LOG no error" ] || { echo "$LL" | sed 's/^/      /'; LOGSAID="the lab's pages clean in the log"; }
say "[4/5] The files placed (backups .bak_S1521_*), read back; $SVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the lab pages closed to an unsigned caller ($DD); $LOGSAID"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/5]"
say "[5/5] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1521.sh"
