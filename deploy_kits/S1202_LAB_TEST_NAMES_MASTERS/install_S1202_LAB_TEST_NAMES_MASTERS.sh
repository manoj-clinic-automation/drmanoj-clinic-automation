#!/bin/bash
# =============================================================================
#  install_S1202_LAB_TEST_NAMES_MASTERS.sh . kit S1202 (09-Dec-2026, NK Pathology session 664; F-2081, the S1201
#  follow-up; drill_S1199 PASS 03:20 read first).
#   His discharge register and its Excel name each lab visit's tests from Labmate's OWN lists, grouped under the
#   package billed; his masters page shows a Labmate rate of 0 as a dash, not a difference:
#     /root/labdata/lab_reader.py f9a8af93 -> TO        -- bill_tests.booked = resultvalue1.BookingTestCode (the billed
#        PACKAGE; '' = a single test; NULL = never read) on every read (its own INSERT names its five columns) + a
#        ONE-TIME fill from the copies held (resultvalue1 only; no bill touched)
#     /root/finance/lab_discharge.py 70715951 -> TO     -- a visit = its packages (name + its own members met) and its
#        single tests (the item billed whole: sub-test, else test, else group), named from lm_master; a bill not read
#        keeps S1196's reading
#     /root/finance/lab_masters_page.py e6690c55 -> TO  -- a Labmate Charge of 0 is no rate: '—', never a difference
#   + clinic-finance restarted once. lab_door.py, lab_k2.py, lab_staff.py untouched (checked at their live pins).
#  [3/6] = the page walk (25, incl. the masters page) + the reader walk on made-up Labmate copies (8, incl. the undo
#          and the S1193 reader after it) + the control (17 mutants red).
#  [5/6] = one reader pass (the fill), then the register, the Excel and the masters page from the live lab.db
#          against the database: Labmate's lists there; >= half the visits named from them; >= 19 in 20 items named;
#          packages shown; no font name; no Labmate Rs 0 left on the masters page.
#  One line (keeps running if the window closes; its output also in /root/deploy/S1202_install.log):
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1202kit && \cp -rp /root/deploy/repo/deploy_kits/S1202_LAB_TEST_NAMES_MASTERS /tmp/s1202kit && : > /root/deploy/S1202_install.log && (setsid nohup bash /tmp/s1202kit/install_S1202_LAB_TEST_NAMES_MASTERS.sh > /root/deploy/S1202_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1202_install.log)
# =============================================================================
set -u
KIT="S1202_LAB_TEST_NAMES_MASTERS"
KDIR="$(cd "$(dirname "$0")" && pwd)"
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; FPY="${FPY:-/usr/bin/python3}"; RPY="${RPY:-$LAB/rvenv/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
CRONTAB="${CRONTAB:-crontab}"
R_FROM="f9a8af93"; P_FROM="70715951"; M_FROM="e6690c55"
WALK_MIN="${WALK_MIN:-25}"; RWALK_MIN="${RWALK_MIN:-8}"; CONTROL_MIN="${CONTROL_MIN:-17}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1202_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:8106/finance/healthz"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 20 -w '%{http_code}' -H "X-Finance-Cron: $TOK" "http://127.0.0.1:8106$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$SVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$FIN/.lab_discharge.py.s1202" "$FIN/.lab_masters_page.py.s1202" "$LAB/.lab_reader.py.s1202"; release_lock; rm -rf "${SCR:?}"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  FIN="$FIN" LAB="$LAB" RPY="$RPY" SYSTEMCTL="$SYSTEMCTL" SVC="$SVC" bash "$KDIR/undo_s1202.sh" 2>&1 | sed 's/^/   /'
  say "   finance $(wait200). Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
pwalk() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 300 "$FPY" -u -W ignore -B "$KDIR/walk_s1202.py" "$KDIR/to" ${1:-} 2>&1); }
rwalk() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 300 "$RPY" -u -W ignore -B "$KDIR/walk_reader_s1202.py" "$KDIR/to" ${1:-} 2>&1); }
red() { case "$1" in "WALK "*) a=${1#WALK }; [ "${a%%/*}" != "${a#*/}" ];; *) true;; esac; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for r in "finance lab_discharge.py" "finance lab_masters_page.py" "finance lab_door.py" "finance lab_staff.py" "labdata lab_k2.py" "labdata lab_reader.py"; do set -- $r
  [ "$(m5 "$KDIR/to/$2")" = "$(to_of "$1/$2")" ] || { say "!! [1/6] the kit's $2 is not at its TO pin - nothing installed"; exit 1; }; done
if [ "$(m5 "$FIN/lab_discharge.py")" = "$(to_of finance/lab_discharge.py)" ] && [ "$(m5 "$FIN/lab_masters_page.py")" = "$(to_of finance/lab_masters_page.py)" ] && [ "$(m5 "$LAB/lab_reader.py")" = "$(to_of labdata/lab_reader.py)" ]; then
  say "$KIT: ALREADY INSTALLED."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
[ "$(m5 "$LAB/lab_reader.py" | cut -c1-8)" = "$R_FROM" ] || stop "!! [2/6] $LAB/lab_reader.py is $(m5 "$LAB/lab_reader.py" | cut -c1-8), not $R_FROM - STOP, nothing installed. Tell Claude."
[ "$(m5 "$FIN/lab_discharge.py" | cut -c1-8)" = "$P_FROM" ] || stop "!! [2/6] $FIN/lab_discharge.py is $(m5 "$FIN/lab_discharge.py" | cut -c1-8), not $P_FROM - STOP, nothing installed. Tell Claude."
[ "$(m5 "$FIN/lab_masters_page.py" | cut -c1-8)" = "$M_FROM" ] || stop "!! [2/6] $FIN/lab_masters_page.py is $(m5 "$FIN/lab_masters_page.py" | cut -c1-8), not $M_FROM - STOP, nothing installed. Tell Claude."
[ "$(m5 "$FIN/lab_door.py")" = "$(to_of finance/lab_door.py)" ] && [ "$(m5 "$FIN/lab_staff.py")" = "$(to_of finance/lab_staff.py)" ] && [ "$(m5 "$LAB/lab_k2.py")" = "$(to_of labdata/lab_k2.py)" ] || stop "!! [2/6] lab_door.py, lab_staff.py or lab_k2.py is not at its live pin - STOP. Tell Claude."
[ "$(m5 "$KDIR/was/lab_reader.py" | cut -c1-8)" = "$R_FROM" ] || stop "!! [2/6] the kit's was/lab_reader.py is not $R_FROM - nothing installed"
[ -s "$LAB/lab.db" ] || stop "!! [2/6] $LAB/lab.db is not there - STOP. Tell Claude."
"$CRONTAB" -l 2>/dev/null | grep -q -F "# S1190_LAB_READER" || stop "!! [2/6] the reader's crontab line is not there - STOP. Tell Claude."
TOK=$("$SYSTEMCTL" show -p Environment "$SVC" 2>/dev/null | tr ' ' '\n' | sed -n 's/^FINANCE_CRON_TOKEN=//p')
[ -n "$TOK" ] || [ -n "${DOOR_CMD:-}" ] || stop "!! [2/6] the finance service's cron token could not be read - nothing installed. Tell Claude."
f0=$(hz); [ "$f0" = 200 ] || stop "!! [2/6] finance answers $f0 before the install - nothing installed"
for f in to/lab_discharge.py to/lab_masters_page.py walk_s1202.py live_s1202.py; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$FPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile - nothing installed"; done
for f in to/lab_reader.py walk_reader_s1202.py undo_db_s1202.py; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$RPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile - nothing installed"; done
say "[2/6] lab_reader.py at $R_FROM, lab_discharge.py at $P_FROM, lab_masters_page.py at $M_FROM, lab_door/lab_staff/lab_k2 at their live pins; lab.db, the reader's cron line there; finance $f0; the kit compiles"
nred=0; W0=""
for m in noowner billno paid lmonly rw nopkg nonest nosub nogroup nohead nullread nobilled zero; do R=$(pwalk $m | tail -1); W0="$W0 p.$m:${R#WALK }"; red "$R" && nred=$((nred+1)); done
for m in nocapture norebook noonce noblank; do R=$(rwalk $m | tail -1); W0="$W0 r.$m:${R#WALK }"; red "$R" && nred=$((nred+1)); done
[ "$nred" -ge "$CONTROL_MIN" ] || stop "!! [3/6] the control: only $nred of 17 mutants went red ($W0) - nothing installed"
W1=$(pwalk); R1=$(echo "$W1" | tail -1); W2=$(rwalk); R2=$(echo "$W2" | tail -1)
case "$R1" in "WALK "*) a=${R1#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ] || { echo "$W1" | grep -E "^RED" | head -6 | cut -c1-260; stop "!! [3/6] the page walk: $R1 - nothing installed"; };;
  *) echo "$W1" | tail -4 | cut -c1-220; stop "!! [3/6] the page walk did not finish: $R1 - nothing installed";; esac
case "$R2" in "WALK "*) a=${R2#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$RWALK_MIN" ] || { echo "$W2" | grep -E "^RED" | head -6 | cut -c1-260; stop "!! [3/6] the reader walk: $R2 - nothing installed"; };;
  *) echo "$W2" | tail -4 | cut -c1-220; stop "!! [3/6] the reader walk did not finish: $R2 - nothing installed";; esac
say "[3/6] the page walk $R1; the reader walk on made-up Labmate copies $R2; the control: $nred of 17 mutants red"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walks and the control green; NOTHING written"; exit 0; fi
PLACING=1
cp -p "$LAB/lab_reader.py" "$LAB/lab_reader.py.bak_S1202_$R_FROM" && cp -p "$FIN/lab_discharge.py" "$FIN/lab_discharge.py.bak_S1202_$P_FROM" && cp -p "$FIN/lab_masters_page.py" "$FIN/lab_masters_page.py.bak_S1202_$M_FROM" || restore "the backups"
for r in "labdata/lab_reader.py $LAB 700" "finance/lab_discharge.py $FIN 644" "finance/lab_masters_page.py $FIN 644"; do set -- $r; f=$(basename "$1")
  { cat "$KDIR/to/$f" > "$2/.$f.s1202" && chmod "$3" "$2/.$f.s1202" && mv -f "$2/.$f.s1202" "$2/$f"; } || restore "placing $f"
  [ "$(m5 "$2/$f")" = "$(to_of "$1")" ] || restore "the read back of $f"; done
T0=$(date +%s); "$SYSTEMCTL" restart "$SVC" || restore "the restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
d1=$(door /finance/lab/discharge); [ "$d1" = 403 ] || restore "the register answers $d1 to an unsigned caller (403 wanted)"
d2=$(door /finance/lab/masters); [ "$d2" = 403 ] || restore "the masters page answers $d2 to an unsigned caller (403 wanted)"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback|S1194 discharge page is not mounted|S1201 masters page is not mounted|S1198 lab staff app is not mounted|lab_door NOT mounted" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
say "[4/6] lab_reader.py, lab_discharge.py, lab_masters_page.py placed (backups .bak_S1202_*), read back; $SVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); both pages mounted and closed ($d1 . $d2); the log clean"
P5=$(cd "$LAB" && LAB_HOME="$LAB" TZ=Asia/Kolkata timeout 3000 "$RPY" -B "$LAB/lab_reader.py" run --wait 2>&1); rc=$?
echo "$P5" | grep -v "overflow record" | sed 's/^/   /' | cut -c1-300
[ $rc = 0 ] || restore "the reader pass ended $rc"
BAD=$(cd "$LAB" && "$RPY" -c "import sqlite3; c=sqlite3.connect('lab.db'); print(c.execute(\"SELECT COUNT(*) FROM copies WHERE status='error'\").fetchone()[0], (c.execute(\"SELECT v FROM settings WHERE k='booked_rule'\").fetchone() or ['none'])[0])" 2>&1 | tail -1)
set -- $BAD; [ "${1:-1}" = 0 ] && [ "${2:-none}" = S1202 ] || restore "after the reader pass: copies in error ${1:-?} . booked_rule ${2:-?} (wanted 0 . S1202)"
L5=$(cd /tmp && LAB_MASTERS_SRC="$LAB/masters/masters_sources.json" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 600 "$FPY" -W ignore -B "$KDIR/live_s1202.py" "$FIN" "$LAB/lab.db" 2>&1); rc=$?
echo "$L5" | cut -c1-300
[ $rc = 0 ] || restore "the live read: $(echo "$L5" | tail -1 | cut -c1-160)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
say "[5/6] the fill done (copies in error 0); the register, Excel and masters page from the live lab.db: every figure equal; tests named from Labmate's lists, packages grouped; no Labmate Rs 0"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1202.sh"
