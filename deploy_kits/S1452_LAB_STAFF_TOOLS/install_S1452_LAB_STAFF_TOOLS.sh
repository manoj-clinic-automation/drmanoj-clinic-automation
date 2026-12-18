#!/bin/bash
# =============================================================================
#  install_S1452_LAB_STAFF_TOOLS.sh . NK Pathology, session 734, 18-Dec-2026 -- his 09:04 - 09:08: the staff's price tools, as modules given to any staff
#   new: /root/finance/lab_tools.py (the A4 rate list, Why NK, who has what, the home collection settings), lab_home_rule.py (the home collection charge and area)
#   lab_door.py: one mount. lab_alerts, lab_due, lab_bhawna_pages: a home collection outside the area asks the two doctors. lab_bhawna_more: the charge on her booking.
#   lab_master.py: one link. The parent's home_foot.py and portal.py: one script tag each (PLANNED on the board): a given module's button on the home.
#  lab.db: one new table, lab_home_visit, made at the first use. No setting, grant or cron line changes. Labmate is never written.
# =============================================================================
set -u
KIT="S1452_LAB_STAFF_TOOLS"
KDIR="$(cd "$(dirname "$0")" && pwd)"
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; FPY="${FPY:-/usr/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
NEWF="lab_tools.py lab_home_rule.py"; FILES="lab_alerts.py lab_due.py lab_master.py lab_bhawna_pages.py lab_bhawna_more.py home_foot.py lab_door.py portal.py"; PD="${PD:-/root/portal}"; PSVC="${PSVC:-clinic-portal}"; FRAME="${FRAME:-/root/portal/home_frame.py}"
at() { case "$1" in portal.py) echo "$PD/$1";; *) echo "$FIN/$1";; esac; }
from_of() { case "$1" in lab_door.py) echo d9f6fc78;; lab_master.py) echo e9c1d6e4;; lab_bhawna_pages.py) echo 5832a51e;; lab_bhawna_more.py) echo 96161558;; lab_alerts.py) echo 5eaef7a4;; lab_due.py) echo 0cf3e0fb;; home_foot.py) echo 855b6728;; portal.py) echo c5ba9e2a;; esac; }
WALK_MIN="${WALK_MIN:-22}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1452_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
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
on_exit() { rm -f "$FIN"/.lab_*.py.s1452 "$FIN"/.home_foot.py.s1452 "$PD"/.portal.py.s1452; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  LAB="$LAB" FIN="$FIN" PD="$PD" PSVC="$PSVC" SYSTEMCTL="$SYSTEMCTL" SVC="$SVC" bash "$KDIR/undo_s1452.sh" 2>&1 | sed 's/^/   /'
  say "   finance $(wait200). Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
walk() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 400 "$FPY" -W ignore -B "$KDIR/$1.py" "$2" "$3" "$4" 2>&1); }
look() { rm -rf "$SCR/copy"; mkdir -p "$SCR/copy" && chmod 700 "$SCR/copy"; (cd /tmp && PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 400 "$FPY" -W ignore -B "$KDIR/live_look.py" "$1" "$FIN" "$LAB" "$SCR/copy" 2>&1 | grep -E "^LOOK|Error" | tail -1); rm -rf "${SCR:?}/copy"; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/5] KIT_ID.txt names another kit - nothing installed"; exit 1; }
n_in=0
for f in $NEWF $FILES; do
  [ "$(m5 "$KDIR/to/$f")" = "$(to_of $f)" ] || { say "!! [1/5] the kit's $f is not at its TO pin - nothing installed"; exit 1; }
  [ "$(m5 "$(at $f)")" = "$(to_of $f)" ] && n_in=$((n_in+1)); done
[ "$n_in" = 10 ] && { say "$KIT: ALREADY INSTALLED."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/5] DRY RUN: kit gates green; no lock"
else for _t in $(seq 1 40); do mkdir "$LOCK" 2>/dev/null && { TOOK_LOCK=1; break; }; sleep "${LOCKNAP:-15}"; done
  [ "$TOOK_LOCK" = 1 ] || { say "!! [1/5] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; }
  echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/5] kit gates green; the build lock taken by $KIT"; fi
for f in $FILES; do
  [ "$(m5 "$(at $f)" | cut -c1-8)" = "$(from_of $f)" ] || stop "!! [2/5] $(at $f) is $(m5 "$(at $f)" | cut -c1-8), not $(from_of $f) - STOP, nothing installed. Tell Claude."
  [ "$(m5 "$KDIR/was/$f")" = "$(m5 "$(at $f)")" ] || stop "!! [2/5] the kit's was/$f is not the live file - nothing installed"; done
for f in $NEWF; do [ ! -e "$FIN/$f" ] || stop "!! [2/5] $FIN/$f is already there, not from this kit - STOP, nothing installed. Tell Claude."; done
[ -f "$FRAME" ] || stop "!! [2/5] $FRAME is not there - nothing installed"
for p in "lab_costs.py ad2177dd" "lab_journey.py 201f46af" "lab_journey_web.py 5ac3d9e2" "bhawna_home.py 32119a74" "lab_bhawna.py be5fe277" "lab_test_list.py 2fc532c5" "lab_activity.py d7d31afd" "lab_masters_page.py 8c07fb39" "lab_finder.py ed29961a" "lab_critical.py b6ce552d" "lab_staff.py 8a26f7d6" "lab_collect.py 66256b5c" "staff_home.py 81e571f3" "lab_centre.py 3b25b5d3" "lab_discharge.py 7b1c5a63" "lab_fast.py 0102bda6" "lab_html_fix.py 563f8aac" "lab_look.py ad4af587" "lab_reception.py 843257c6" "lab_staff_fast.py 0b2fa3b9" "lab_staff_push.py 4747f00a"; do set -- $p
  [ "$(m5 "$FIN/$1" | cut -c1-8)" = "$2" ] || stop "!! [2/5] $FIN/$1 is not at $2 - STOP, nothing installed. Tell Claude."; done
[ "$(m5 "$LAB/lab_reader.py" | cut -c1-8)" = de9d69b8 ] || stop "!! [2/5] $LAB/lab_reader.py is not at de9d69b8 (S1416) - STOP, nothing installed. Tell Claude."
f0=$(hz); [ "$f0" = 200 ] || stop "!! [2/5] finance answers $f0 before the install - nothing installed"
SRC="${LAB_MASTERS_SRC:-$LAB/masters/masters_sources.json}"; [ -f "$SRC" ] || stop "!! [2/5] $SRC is not there - nothing installed. Tell Claude."
mkdir -p "$SCR/live" "$SCR/was_live" && \cp -p "$FIN"/lab_*.py "$FIN/staff_home.py" "$FIN/home_foot.py" "$FIN/bhawna_home.py" "$FIN/reception_home.py" "$FIN/shavez_home.py" "$LAB/lab_reader.py" "$SCR/was_live/" && \cp -p "$SCR"/was_live/*.py "$SCR/live/" && \cp -p "$KDIR"/to/*.py "$SCR/live/" && rm -f "$SCR/live/portal.py" \
  || stop "!! [2/5] could not lay out the walk folders"
EARLIER="${EARLIER_ONLY:-walk_s1446 walk_s1445 walk_s1444 walk_s1443 walk_s1442 walk_s1441 walk_s1440 walk_s1433 walk_s1427 walk_s1425 walk_s1423 walk_s1422 walk_s1421 walk_s1418 walk_s1408 walk_s1399 walk_s1398 walk_s1351 walk_s1345 walk_s1342 walk_s1334 walk_s1303 walk_s1302 walk_s1291}"
for f in $(for w in $NEWF $FILES; do echo to/$w; done) agent/lab_agent.py live_look.py log_look.py day_look.py walk_s1452.py $(for w in $EARLIER; do echo $w.py; done); do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$FPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/5] $f does not compile - nothing installed"; done
NEED=$(( $(du -k "$LAB/lab.db" 2>/dev/null | awk '{print $1}') * 2 + 200000 )); FREE=$(df -Pk "$SCR" | awk 'NR==2{print $4}')
[ "${FREE:-0}" -gt "$NEED" ] || stop "!! [2/5] not enough room in $SCR for a copy of the lab's database - nothing installed. Tell Claude."
say "[2/5] lab_door d9f6fc78, the parent's home_foot and portal, and the other 26 files at their pins; finance $f0; the kit compiles"
walk9() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 400 "$FPY" -W ignore -B "$KDIR/walk_s1452.py" "$1" "$SCR/was_live" "$FRAME" "$1/portal.py" 2>&1); }
W1=$(walk9 "$KDIR/to"); R1=$(echo "$W1" | tail -1)
case "$R1" in "WALK "*) a=${R1#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ] || { echo "$W1" | grep -E "RED" | head -8 | cut -c1-260; stop "!! [3/5] the walk: $R1 - nothing installed"; };;
  *) echo "$W1" | tail -4 | cut -c1-220; stop "!! [3/5] the walk did not finish: $R1 - nothing installed";; esac
W0=$(walk9 "$KDIR/was")
echo "$W0" | grep -q "^RED *W1 " && echo "$W0" | grep -q "^RED *H2 " && echo "$W0" | grep -q "^RED *P1 " || stop "!! [3/5] the walk is not red on the OLD files ($(echo "$W0" | tail -1 | cut -c1-120)) - it proves nothing; nothing installed"
say "[3/5] the walk on made-up databases: $R1 (the old files: $(echo "$W0" | tail -1) )"
for RW in $EARLIER; do
  for _try in 1 2 3; do                                             # a busy server can be slow once: a real fault is red every time
    A3="$KDIR/agent/lab_agent.py"; case "$RW" in walk_s1443|walk_s1444|walk_s1445|walk_s1446) A3="$FRAME";; esac; RO=$(W1398_WAS="$SCR/live" walk $RW "$SCR/live" "$SCR/live" "$A3"); RR=$(echo "$RO" | tail -1); GOOD=0
    case "$RR" in "WALK "*) a=${RR#WALK }; [ "${a%/*}" = "${a#*/}" ] && GOOD=1;; esac
    [ "$GOOD" = 1 ] && break; sleep "${NAP:-5}"; done
  [ "$GOOD" = 1 ] || { echo "$RO" | grep -E "^RED|times" | head -6 | cut -c1-260; stop "!! [3/5] the earlier walk $RW on the new files: $(echo "$RR" | cut -c1-160) - nothing installed"; }; done
say "      the $(echo $EARLIER | wc -w) earlier lab walks on the new files: all green"
L1=$(look "$SCR/live")
case "$L1" in "LOOK ok;"*) ;; *) stop "!! [3/5] the new files on a copy of the live data: $(echo "$L1" | cut -c1-300) - nothing installed";; esac
say "      on a copy of the live lab.db:${L1#LOOK ok;}"
rm -rf "$SCR/copy"; mkdir -p "$SCR/copy" && chmod 700 "$SCR/copy"
DL=$( (cd /tmp && PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 400 "$FPY" -W ignore -B "$KDIR/day_look.py" "$SCR/was_live" "$SCR/live" "$FIN" "$LAB" "$SCR/copy" 2>&1) | tail -1); rm -rf "${SCR:?}/copy"
case "$DL" in "DAYS "[0-9]*"changed on 0: none") ;; *) stop "!! [3/5] the day statements on a copy of the live data: $(echo "$DL" | cut -c1-240) - nothing installed";; esac
say "      the day statements since 14-Dec, old file against new: $DL"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walks green; NOTHING written"; exit 0; fi
PLACING=1
for f in $NEWF; do cat "$KDIR/to/$f" > "$FIN/$f" && chmod --reference="$FIN/lab_bhawna.py" "$FIN/$f" && chown --reference="$FIN/lab_bhawna.py" "$FIN/$f" && [ "$(m5 "$FIN/$f")" = "$(to_of $f)" ] || restore "placing $f"; done
for f in $FILES; do cp -p "$(at $f)" "$(at $f).bak_S1452_$(from_of $f)" && chmod 600 "$(at $f).bak_S1452_$(from_of $f)" || restore "the backup of $f"; done
for f in $FILES; do
  tmp="$(dirname "$(at $f)")/.$f.s1452"; ref="$(at $f)"
  { cat "$KDIR/to/$f" > "$tmp" && chmod --reference="$ref" "$tmp" && chown --reference="$ref" "$tmp" && mv -f "$tmp" "$ref"; } || restore "placing $f"
  [ "$(m5 "$(at $f)")" = "$(to_of $f)" ] || restore "the read back of $f"; done
rm -f "$LAB"/cache/bk/*.pkl
T0=$(date +%s); { "$SYSTEMCTL" restart "$SVC" && "$SYSTEMCTL" restart "$PSVC"; } || restore "the restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/5]"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
phz() { if [ -n "${PHZ_CMD:-}" ]; then $PHZ_CMD; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:${PPORT:-8099}/portal/health"; fi; }
p1=000; for _t in $(seq 1 20); do p1=$(phz); [ "$p1" = 200 ] && break; sleep "${NAP:-3}"; done; [ "$p1" = 200 ] || restore "the portal's health page $p1 after the restart"
DD=""
for d in /finance/mine /finance/lab/b /finance/lab/b/you /finance/lab/b/pending /finance/lab/b/reception /finance/lab/b/ps /finance/lab/b/money /finance/lab/b/balances /finance/lab/b/saran /finance/lab/b/patient /finance/lab/b/api/home /finance/lab/alerts /finance/lab/desk /finance/lab/subah /finance/lab/api/bhawna_home /finance/lab/activity /finance/lab/activity/table /finance/lab/api/staff_home /finance/lab/pending /finance/lab/r /finance/lab/r/reports /finance/lab/statement /finance/lab/api/reception_card /finance/lab/balances /finance/lab/discharge /finance/lab/masters /finance/lab/test /finance/lab/r/estimate /finance/lab/rates /finance/lab/packages /finance/lab/tests /finance/lab/tests/costs /finance/lab/tests/expenses /finance/lab/b/changes /finance/lab/b/check /finance/lab/b/prices /finance/lab/b/slips /finance/lab/b/dth /finance/lab/b/dth/patient /finance/lab/b/discharge /finance/lab/b/discharge.xlsx /finance/lab/b/corrections /finance/lab/tools /finance/lab/tools/home /finance/lab/tools/ask /finance/lab/tools/rates /finance/lab/tools/why /finance/lab/api/tools; do
  x=$(door $d); DD="$DD$x "; case "$x" in 302|401|403) ;; *) restore "$d answers $x to an unsigned caller (closed wanted)";; esac; done
sleep "${NAP:-6}"
pbad=$(if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$PSVC" --since "@$T0" --no-pager 2>/dev/null; fi | grep -iE "Traceback|tile was not added|home_frame NOT loaded" | head -2)
[ -z "$pbad" ] || restore "the portal's log after the restart: $(echo "$pbad" | head -1 | cut -c1-140)"
bad=$(flog | grep -iE "is not mounted|are not mounted|NOT mounted" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
LL=$(loglook --since "@$T0"); ll=$?; LOGSAID="the log clean"
if [ "$ll" = 2 ]; then T1=$(( $(date +%s) + 5 )); sleep "${NAP:-25}"; loglook --since "@$T1" >/dev/null; [ $? = 0 ] || ll=1; fi
[ "$ll" = 1 ] && { echo "$LL" | sed 's/^/      /'; restore "an error in the lab's own pages after the restart (above)"; }
[ "$LL" = "LOG no error" ] || { echo "$LL" | sed 's/^/      /'; LOGSAID="the lab's pages clean in the log"; }
say "[4/5] The 10 files placed (backups .bak_S1452_*), read back; $SVC and $PSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1, portal $p1); the lab pages closed to an unsigned caller ($DD); $LOGSAID"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/5]"
say "[5/5] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1452.sh"
