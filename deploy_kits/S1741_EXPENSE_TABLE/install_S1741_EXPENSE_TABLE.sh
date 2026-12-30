#!/bin/bash
# =============================================================================
#  install_S1741_EXPENSE_TABLE.sh . kit S1741 (30-Dec-2026, the parent, session 828) . D1768, his FINAL 11:14 on mock-up v4.
#   One expense table for the estate (finance.db expense_month), read every night from the pages that own each expense, and the Net profit page on it.
#  NEW /root/finance/expense_feed.py, /root/finance/group_revenue.py, /root/staff_register/salary_door.py; one block each in clinic_money.py,
#  lab_costs.py (NK's, planned_S828_lab_costs), month_read.py, owner_console.py, staff_register.py; one crontab line (02:56 IST).
#  Data step: the register's small table salary_unit (who works for which business, eleven names); then the first reading.
#  About two minutes; restarts clinic-finance and staff-register once.
#  One word from the phone:  publish S1741   (DRY=1 before bash: gates and walk only.)
#  Undo: bash /root/deploy/repo/deploy_kits/S1741_EXPENSE_TABLE/undo_s1741.sh
# =============================================================================
KIT="S1741_EXPENSE_TABLE"; WALK="walk_s1741.py"; CONTROL_RED_MIN=36
FILES="finance/expense_feed.py finance/group_revenue.py finance/lab_costs.py finance/clinic_money.py finance/month_read.py finance/owner_console.py staff_register/salary_door.py staff_register/staff_register.py"
declare -A FROMS=([finance/expense_feed.py]=absent [finance/group_revenue.py]=absent [finance/lab_costs.py]=5e31e50d [finance/clinic_money.py]=3131b14e [finance/month_read.py]=ed1d38c2 [finance/owner_console.py]=38d27445 [staff_register/salary_door.py]=absent [staff_register/staff_register.py]=d3af4a8e)
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FIN="$ROOT/finance"; REG="$ROOT/staff_register"; APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; LIVE_DB="${LIVE_DB:-$FIN/finance.db}"; REG_DB="${REG_DB:-$REG/staff_register.db}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVCS=(clinic-finance staff-register); MARK="# S1741_EXPENSE_FEED"
CRONLINE="56 2 * * * [ -e $FIN/_off/S1741_EXPENSE_FEED ] || (cd /tmp && TZ=Asia/Kolkata nice -n 10 $APY -B $FIN/expense_feed.py read >> $FIN/expense_feed.log 2>&1) ; $FIN/pulse_mark.sh expense_feed.py \$? $MARK"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1741_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else for s in "${SVCS[@]}"; do journalctl -u "$s" --since "@$T0" --no-pager 2>/dev/null; done; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
restart() { for s in "${SVCS[@]}"; do "$SYSTEMCTL" restart "$s" || return 1; done; }
cr_read() { if [ -n "${CRONTAB_FILE:-}" ]; then cat "$CRONTAB_FILE" 2>/dev/null; else crontab -l 2>/dev/null; fi; }
cr_write() { if [ -n "${CRONTAB_FILE:-}" ]; then cat > "$CRONTAB_FILE"; else crontab -; fi; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { for f in $FILES; do rm -f "$ROOT/$f.s1741"; done; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
at_from() { if [ "${FROMS[$1]}" = absent ]; then [ ! -e "$ROOT/$1" ]; else [ "$(m5 "$ROOT/$1" | cut -c1-8)" = "${FROMS[$1]}" ]; fi; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  ROOT="$ROOT" NORESTART=1 CRONTAB_FILE="${CRONTAB_FILE:-}" bash "$KDIR/undo_s1741.sh" 2>&1 | sed 's/^/   /'
  restart || true
  local back=1; for f in $FILES; do at_from "$f" || back=0; done
  say "   all files $( [ $back = 1 ] && echo back || echo 'NOT BACK'); restarted: finance $(wait200 8106 /finance/healthz), register $(wait200 8044 /register/login). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { (cd /tmp && "$APY" -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null 2>&1); [ -s "$2" ]; }
layout() { mkdir -p "$1/finance_ui" "$1/spine"; \cp -p "$FIN"/*.py "$FIN"/*.json "$FIN"/*.html "$FIN"/*.sql "$1/" 2>/dev/null; \cp -p "$FIN"/spine/*.py "$FIN"/spine/*.json "$1/spine/" 2>/dev/null; rm -rf "$1/_off" "$1/_cache"; }
pyr() { mkdir -p "$SCR/t_$3"; (cd /tmp && env -i PATH="$PATH" HOME="$HOME" TMPDIR="$SCR" TZ=Asia/Kolkata PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" PYTHONPYCACHEPREFIX="$SCR/pyc" PYTHONHASHSEED=0 \
         FIN="$1" DB="$2" TMP="$SCR/t_$3" KITTO="$KDIR/to" REGDB="$SCR/reg.db" nice -n 10 timeout 400 "$APY" -u -W ignore -B "$KDIR/$WALK" 2>&1); }
reds() { echo "$1" | awk '/ of [0-9]+ green/{print $3-$1}' | tail -1; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/5] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for f in $FILES; do [ "$(m5 "$KDIR/to/$(basename "$f")")" = "$(to_pin "$f")" ] || { say "!! [1/5] the kit's $f is not at its TO pin - nothing installed"; exit 1; }; done
ALL=1; for f in $FILES; do [ "$(m5 "$ROOT/$f")" = "$(to_pin "$f")" ] || ALL=0; done
[ "$ALL" = 1 ] && cr_read | grep -qF "$MARK" && { say "$KIT: ALREADY INSTALLED - every file at its TO pin, the crontab line in."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/5] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/5] kit gates green; the build lock taken by $KIT"
else say "!! [1/5] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for f in $FILES; do
  if [ "${FROMS[$f]}" = absent ]; then [ ! -e "$ROOT/$f" ] || stop "!! [2/5] $ROOT/$f is there already and is not this kit's - STOP, nothing installed. Tell Claude."
  else at_from "$f" || stop "!! [2/5] $f is $(m5 "$ROOT/$f" | cut -c1-8), not ${FROMS[$f]} - changed after this kit was built. STOP, nothing installed. Tell Claude."; fi
done
cr_read | grep -qF "$MARK" && stop "!! [2/5] the crontab already has a $MARK line but the files are not this kit's - nothing installed. Tell Claude."
for f in $FILES; do for P in "$APY" "$VPY"; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$P" -W ignore -m py_compile "$KDIR/to/$(basename "$f")" || stop "!! [2/5] $f does not compile on $P - nothing installed"; done; done
[ -s "$LIVE_DB" ] && [ -s "$REG_DB" ] || stop "!! [2/5] finance.db or the register's database is not there - nothing installed. Tell Claude."
say "[2/5] the live files read at their pins; the kit compiles on both pythons"
copydb "$LIVE_DB" "$SCR/w.db" && \cp -p "$SCR/w.db" "$SCR/c.db" && copydb "$REG_DB" "$SCR/reg.db" || stop "!! [3/5] no copies of the databases - nothing installed"
layout "$SCR/ctl"; layout "$SCR/new"; for f in $FILES; do case "$f" in finance/*) \cp -p "$KDIR/to/$(basename "$f")" "$SCR/new/";; esac; done
say "[3/5] the walk: the real modules on copies (a minute; nothing live is touched) ..."
WN=$(pyr "$SCR/new" "$SCR/w.db" new); WO=$(pyr "$SCR/ctl" "$SCR/c.db" ctl); RN=$(reds "$WN"); RO=$(reds "$WO")
echo "$WN" | grep "the register, "
[ "${RN:-x}" = 0 ] || { echo "$WN" | grep -E "^RED|Traceback|Error" | head -8 | cut -c1-240; stop "!! [3/5] the walk on the new files: ${RN:-?} check(s) red - nothing installed. Send a photo of this screen to Claude."; }
[ "${RO:-0}" -ge "$CONTROL_RED_MIN" ] || stop "!! [3/5] the control: the live files fail ${RO:-?} checks (at least $CONTROL_RED_MIN expected) - nothing installed"
say "[3/5] the walk: new $(echo "$WN" | grep ' of [0-9]* green' | awk '{print $1"/"$3}') green, the live files $RO red (the control)"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
f0=$(hz 8106 /finance/healthz); g0=$(hz 8044 /register/login); [ "$f0" = 200 ] && [ "$g0" = 200 ] || stop "!! [4/5] before the install finance $f0, register $g0 - nothing installed"
for f in $FILES; do
  FR="${FROMS[$f]}"; REF="$ROOT/$f"
  if [ "$FR" = absent ]; then case "$f" in finance/*) REF="$FIN/clinic_money.py";; *) REF="$REG/staff_register.py";; esac
  else \cp -p "$ROOT/$f" "$ROOT/$f.bak_S1741_$FR" && [ "$(m5 "$ROOT/$f.bak_S1741_$FR" | cut -c1-8)" = "$FR" ] || stop "!! [4/5] could not back up $f - nothing placed"; fi
  { cat "$KDIR/to/$(basename "$f")" > "$ROOT/$f.s1741" && chmod --reference="$REF" "$ROOT/$f.s1741" && chown --reference="$REF" "$ROOT/$f.s1741" && [ "$(m5 "$ROOT/$f.s1741")" = "$(to_pin "$f")" ]; } || stop "!! [4/5] could not stage $f - nothing placed"
done
PLACING=1
for f in $FILES; do mv -f "$ROOT/$f.s1741" "$ROOT/$f" || restore "the rename of $f"; [ "$(m5 "$ROOT/$f")" = "$(to_pin "$f")" ] || restore "the read back of $f"; done
cr_read > "$SCR/cron.old"; \cp -p "$SCR/cron.old" "$FIN/crontab.bak_S1741_$STAMP" && chmod 600 "$FIN/crontab.bak_S1741_$STAMP" || restore "the crontab's backup"
{ cat "$SCR/cron.old"; echo "$CRONLINE"; } | cr_write || restore "writing the crontab"
[ "$(cr_read | grep -cF "$MARK")" = 1 ] && [ "$(cr_read | grep -vF "$MARK" | md5sum)" = "$(md5sum < "$SCR/cron.old")" ] || restore "the crontab's read back"
T0=$(date +%s); restart || restore "a restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/5]"
c1=$(wait200 8106 /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
c2=$(wait200 8044 /register/login); [ "$c2" = 200 ] || restore "the register $c2 after the restart"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback|salary_door not installed|group_revenue NOT mounted|(clinic_money|owner_console|lab_costs) .*NOT mounted" | head -3)
[ -z "$bad" ] || restore "a service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/5]"
for x in "8106 /finance/group/profit" "8106 /finance/group/api/profit" "8106 /finance/clinic/revenue" "8106 /finance/lab/tests/expenses" "8044 /register/salary/api/month?ym=2026-11"; do
  set -- $x; h=$(hz "$1" "$2"); case "$h" in 200|404|000|5*) restore "$2 answers $h to a visitor";; esac; done
PLACING=0
say "[4/5] eight files placed (backups .bak_S1741_<old pin>), read back; the crontab line in (02:56 IST); finance $c1, register $c2; the log clean; the new doors refuse a visitor"
# ---- the data step and the first reading; the installed code stands whatever these say
if copydb "$REG_DB" "$REG/staff_register.db.bak_S1741_$STAMP"; then (cd /tmp && "$APY" -B "$REG/salary_door.py" --seed "$REG_DB" 2>&1 | tail -1); else say "   no backup of the register's database - the names were NOT placed; tell Claude."; fi
FR1=$(cd /tmp && TZ=Asia/Kolkata "$APY" -B "$FIN/expense_feed.py" read 2>&1 | tail -1); echo "$FR1" >> "$FIN/expense_feed.log"; say "[5/5] the first reading: $(echo "$FR1" | cut -c1-300)"
say "$KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Net profit: https://followup.dr-manoj.in/finance/group/profit . Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1741.sh"
