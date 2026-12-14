#!/bin/bash
# =============================================================================
#  install_S1344_CARRY_CLOSE_NIGHT.sh · kit S1344 (15-Dec-2026, Sanjeevni session 703) · his 'yes' 04:44 IST
#   Night 7 of the plan v2 night checks was red (FALSE_CARRY 2): the order book's 00:12 build reads a line 'dropped' at midnight, but S1182's
#   carry close runs only inside the daytime order pass, so the 00:20 data doctor found the carry still open. Now the SAME close
#   (order_track.s1182_close, unchanged) also runs once at 00:16, after the 00:12 build (it waits for the book's lock).
#   finance/carry_close_night.py   NEW : the one call; its own switch /root/finance/_off/S1344_OFF; any fault -> nothing closed, exit 0.
#   crontab                        + one line tagged # S1344_CARRY_CLOSE_NIGHT (00:16 IST daily).
#   No existing file changes; no service restart. order_track.py and data_doctor.py are read at their pins (the walk uses them).
#  [3/6] = the walk (8 cases over a copy of the live finance.db) with the new file and without it (the control); four mutants, each with a
#  case only it turns red.
#  One line (keeps running if the window closes; its output also in /root/deploy/S1344_install.log):
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1344kit && \cp -rp /root/deploy/repo/deploy_kits/S1344_CARRY_CLOSE_NIGHT /tmp/s1344kit && : > /root/deploy/S1344_install.log && (setsid nohup bash /tmp/s1344kit/install_S1344_CARRY_CLOSE_NIGHT.sh > /root/deploy/S1344_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1344_install.log)
#  (DRY=1 before bash: every gate, the walk, the control and the mutants on copies; NOTHING written.)
#  Switch: touch /root/finance/_off/S1344_OFF.  Undo: bash /root/deploy/repo/deploy_kits/S1344_CARRY_CLOSE_NIGHT/undo_s1344.sh
# =============================================================================
set -u
KIT="S1344_CARRY_CLOSE_NIGHT"; TAG="# S1344_CARRY_CLOSE_NIGHT"; FILE="carry_close_night.py"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"; CRON="${CRONTAB_CMD:-crontab}"
FROM_OT=b5de1bdd; FROM_DD=6eb0e400
MUTANTS="m1_reads_only m2_no_switch m3_fault_fails m4_closes_all"; CONTROL_RED_MIN="${CONTROL_RED_MIN:-6}"
LINE="16 0 * * * [ -e $ROOT/finance/_off/ALL_OFF ] || (cd $ROOT/finance && mkdir -p logs && TZ=Asia/Kolkata flock -w 300 /tmp/order_book.lock $VPY -B $ROOT/finance/$FILE run >> $ROOT/finance/logs/carry_close_night.log 2>&1) $TAG"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1344_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
CRONB="$ROOT/deploy/crontab_before_S1344_$STAMP.txt"
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_pin() { awk -v f="finance/$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
cronn() { $CRON -l 2>/dev/null | grep -cF "$TAG"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$ROOT/finance/.$FILE.s1344"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  ROOT="$ROOT" CRONTAB_CMD="$CRON" bash "$KDIR/undo_s1344.sh" 2>&1 | sed 's/^/   /'
  say "   $FILE $( [ -e "$ROOT/finance/$FILE" ] && echo 'STILL THERE' || echo gone) . cron line $(cronn). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { (cd /tmp && "$APY" -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null 2>&1); [ -s "$2" ]; }
layout() { mkdir -p "$1"; \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.json "$ROOT"/finance/*.html "$1/" 2>/dev/null; rm -rf "$1/_off" "$1/_cache"; }
pyr() { (cd /tmp && PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" PYTHONHASHSEED=0 TZ=Asia/Kolkata \
         ORDER_PUSH_STUB="$SCR/push_stub.jsonl" timeout 900 "$APY" -u -W ignore -B "$@" 2>&1); }
reds() { echo "$1" | awk '/^WALK /{split($2,a,"/"); print a[2]-a[1]}' | tail -1; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
[ "$(m5 "$KDIR/to/$FILE")" = "$(to_pin "$FILE")" ] || { say "!! [1/6] the kit's $FILE is not at its TO pin - nothing installed"; exit 1; }
if [ "$(m5 "$ROOT/finance/$FILE")" = "$(to_pin "$FILE")" ] && [ "$(cronn)" = 1 ]; then say "$KIT: ALREADY INSTALLED - $FILE at its TO pin and the cron line in place."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
[ -e "$ROOT/finance/$FILE" ] && stop "!! [2/6] $FILE is already there but not at its pin - STOP, nothing installed. Tell Claude."
[ "$(cronn)" = 0 ] || stop "!! [2/6] the crontab already holds a $TAG line - STOP, nothing installed. Tell Claude."
[ "$(m5 "$ROOT/finance/order_track.py" | cut -c1-8)" = "$FROM_OT" ] || stop "!! [2/6] order_track.py is $(m5 "$ROOT/finance/order_track.py" | cut -c1-8), not $FROM_OT - changed after this kit was built. STOP, nothing installed. Tell Claude."
[ "$(m5 "$ROOT/finance/data_doctor.py" | cut -c1-8)" = "$FROM_DD" ] || stop "!! [2/6] data_doctor.py is $(m5 "$ROOT/finance/data_doctor.py" | cut -c1-8), not $FROM_DD - changed after this kit was built. STOP, nothing installed. Tell Claude."
for f in "to/$FILE" walk_s1344.py mutate_s1344.py; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $APY - nothing installed"; done
[ -x "$VPY" ] || stop "!! [2/6] $VPY is not there - nothing installed. Tell Claude."
[ -s "$LIVE_DB" ] || stop "!! [2/6] finance.db is not there - nothing installed. Tell Claude."
say "[2/6] no $FILE and no cron line yet; order_track.py and data_doctor.py at their pins; the kit compiles on $APY"
layout "$SCR/old"; layout "$SCR/new"; \cp -p "$KDIR/to/$FILE" "$SCR/new/"
copydb "$LIVE_DB" "$SCR/w.db" || stop "!! [3/6] no copy of finance.db - nothing installed"
WN=$(pyr "$KDIR/walk_s1344.py" "$SCR/new" "$SCR/w.db"); WO=$(pyr "$KDIR/walk_s1344.py" "$SCR/old" "$SCR/w.db")
RN=$(reds "$WN"); RO=$(reds "$WO")
[ "${RN:-x}" = 0 ] || { echo "$WN" | grep -E "^RED|Traceback|Error" | head -6 | cut -c1-220; stop "!! [3/6] the walk with the new file: ${RN:-?} case(s) red - nothing installed. Send a photo of this screen to Claude."; }
[ "${RO:-0}" -ge "$CONTROL_RED_MIN" ] || stop "!! [3/6] the control: without the file ${RO:-?} cases red (at least $CONTROL_RED_MIN expected) - nothing installed"
MR=""; nred=0; NMUT=0; mkdir -p "$SCR/mut"; pyr "$KDIR/mutate_s1344.py" "$KDIR/to/$FILE" "$SCR/mut" >/dev/null || stop "!! [3/6] the mutants could not be made - nothing installed"
for m in ${MUTS:-$MUTANTS}; do NMUT=$((NMUT+1)); rm -rf "${SCR:?}/m"; \cp -rp "$SCR/new" "$SCR/m"; \cp -p "$SCR/mut/$m.py" "$SCR/m/$FILE"
  F=$(reds "$(pyr "$KDIR/walk_s1344.py" "$SCR/m" "$SCR/w.db")"); MR="$MR ${m%%_*}:$F"; [ "${F:-0}" -ge 1 ] && nred=$((nred+1)); rm -rf "${SCR:?}/m"; done
[ "$nred" = "$NMUT" ] || stop "!! [3/6] the control: only $nred of $NMUT mutants went red ($MR) - nothing installed"
say "[3/6] the walk: new $(echo "$WN" | awk '/^WALK /{print $2}' | tail -1) green, without the file $RO red (the control); mutants$MR all red"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk, the control and the mutants green; NOTHING written"; exit 0; fi
$CRON -l > "$CRONB" 2>/dev/null; [ -s "$CRONB" ] || stop "!! [4/6] could not save the crontab - nothing placed"
STG="$ROOT/finance/.$FILE.s1344"; REF="$ROOT/finance/order_track.py"
{ cat "$KDIR/to/$FILE" > "$STG" && chmod --reference="$REF" "$STG" 2>/dev/null; chown --reference="$REF" "$STG" 2>/dev/null; [ "$(m5 "$STG")" = "$(to_pin "$FILE")" ]; } || stop "!! [4/6] could not stage $FILE - nothing placed"
PLACING=1
mv -f "$STG" "$ROOT/finance/$FILE" || restore "the rename of $FILE"; [ "$(m5 "$ROOT/finance/$FILE")" = "$(to_pin "$FILE")" ] || restore "the read back of $FILE"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
{ grep -vF "$TAG" "$CRONB"; echo "$LINE"; } > "$SCR/cron.new" && $CRON "$SCR/cron.new" && [ "$(cronn)" = 1 ] || restore "the cron line"
say "[4/6] $FILE placed and read back at its TO pin; the cron line in place, 00:16 IST daily (crontab saved $CRONB); no service restarted"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
copydb "$LIVE_DB" "$SCR/p.db" || restore "no copy of finance.db for the proof"
PR=$( (cd "$ROOT/finance" && TZ=Asia/Kolkata PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 300 "$VPY" -B "$ROOT/finance/$FILE" run --db "$SCR/p.db" 2>&1); echo "EXIT $?")
rm -f "$SCR/p.db"
echo "$PR" | grep -q "^EXIT 0" && echo "$PR" | grep -q "$KIT: [0-9]* carr" || restore "the placed script's run (on a copy) did not answer: $(echo "$PR" | grep -v '^EXIT' | tail -1 | cut -c1-120)"
say "[5/6] the placed script runs with the cron's python on a copy of today's database: $(echo "$PR" | grep "$KIT" | tail -1 | cut -c18-120)"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). First night run 00:16 IST; the 00:20 night check reads after it. Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1344.sh"
