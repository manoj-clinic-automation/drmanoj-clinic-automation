#!/bin/bash
# =============================================================================
#  install_S1713_REVENUE_TODAY_AND_LINK.sh . kit S1713 (29-Dec-2026, the parent, session 812) . after S1712 went live (his 'Done' 15:50).
#   His clinic revenue page no longer calls TODAY 'evening off' before the evening has come; the console's month view links its clinic
#   head to the page (https://followup.dr-manoj.in/finance/clinic/revenue). Read-only: no table written.
#  Files of /root/finance: clinic_revenue.py (S1712's, one condition), month_read.py (one link). No data step. About a minute; restarts clinic-finance once.
#  One word from the phone:  publish S1713   (DRY=1 before bash: gates and walk only.)
#  Undo: bash /root/deploy/repo/deploy_kits/S1713_REVENUE_TODAY_AND_LINK/undo_s1713.sh
# =============================================================================
KIT="S1713_REVENUE_TODAY_AND_LINK"; FILES="clinic_revenue.py month_read.py"
WALK="walk_s1713.py"
CONTROL_RED_MIN="${CONTROL_RED_MIN:-2}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
declare -A FROMS=([clinic_revenue.py]=d3bfb84e [month_read.py]=ec464ce9)
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-$VPY}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVCS=(clinic-finance)
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1713_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_pin() { awk -v f="finance/$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else for s in "${SVCS[@]}"; do journalctl -u "$s" --since "@$T0" --no-pager 2>/dev/null; done; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
restart() { for s in "${SVCS[@]}"; do "$SYSTEMCTL" restart "$s" || return 1; done; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { for f in $FILES; do rm -f "$ROOT/finance/.$f.s1713"; done; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
at_from() { if [ "${FROMS[$1]}" = absent ]; then [ ! -e "$ROOT/finance/$1" ]; else [ "$(m5 "$ROOT/finance/$1" | cut -c1-8)" = "${FROMS[$1]}" ]; fi; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  ROOT="$ROOT" SYSTEMCTL="$SYSTEMCTL" NORESTART=1 bash "$KDIR/undo_s1713.sh" 2>&1 | sed 's/^/   /'
  restart || true
  local back=1; for f in $FILES; do at_from "$f" || back=0; done
  say "   all files $( [ $back = 1 ] && echo back || echo 'NOT BACK'); restarted: finance $(wait200 8106 /finance/healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { (cd /tmp && "$APY" -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null 2>&1); [ -s "$2" ]; }
layout() { mkdir -p "$1/finance_ui" "$1/spine"; \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.json "$ROOT"/finance/*.html "$ROOT"/finance/*.sql "$1/" 2>/dev/null
           \cp -p "$ROOT"/finance/finance_ui/*.html "$ROOT"/finance/finance_ui/*.js "$1/finance_ui/" 2>/dev/null; \cp -p "$ROOT"/finance/spine/*.py "$ROOT"/finance/spine/*.json "$1/spine/" 2>/dev/null; rm -rf "$1/_off" "$1/_cache"; }
pyr() { (cd /tmp && PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" PYTHONHASHSEED=0 TZ=Asia/Kolkata \
         FINANCE_DB="$2" SPINE_DB="$SCR/nospine.db" nice -n 10 timeout 600 env FIN="$1" DB="$2" USERS_FILE="$ROOT/portal/clinic_users.json" "$APY" -u -W ignore -B "$KDIR/$WALK" 2>&1); }
reds() { echo "$1" | awk '/ of [0-9]+ green/{print $3-$1}' | tail -1; }
fin() { (cd "$ROOT/finance" && TZ=Asia/Kolkata PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" PYTHONPYCACHEPREFIX="$SCR/pyc" "$VPY" -B -W ignore "$@" 2>&1); }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/5] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for f in $FILES; do [ "$(m5 "$KDIR/to/$f")" = "$(to_pin "$f")" ] || { say "!! [1/5] the kit's $f is not at its TO pin - nothing installed"; exit 1; }; done
ALL=1; for f in $FILES; do [ "$(m5 "$ROOT/finance/$f")" = "$(to_pin "$f")" ] || ALL=0; done
[ "$ALL" = 1 ] && { say "$KIT: ALREADY INSTALLED - every file at its TO pin."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/5] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/5] kit gates green; the build lock taken by $KIT"
else say "!! [1/5] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for f in $FILES; do
  [ "${FROMS[$f]}" = absent ] || [ -s "$ROOT/finance/$f" ] || stop "!! [2/5] $ROOT/finance/$f is not there - STOP, nothing installed."
  at_from "$f" || stop "!! [2/5] $f is $(m5 "$ROOT/finance/$f" | cut -c1-8), not ${FROMS[$f]} - changed after this kit was built. STOP, nothing installed. Tell Claude."
done
for f in $FILES; do case "$f" in *.py) ;; *) continue;; esac; PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$KDIR/to/$f" || stop "!! [2/5] $f does not compile on $APY - nothing installed"; done
PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$KDIR/$WALK" || stop "!! [2/5] the walk does not compile - nothing installed"
[ -s "$LIVE_DB" ] || stop "!! [2/5] finance.db is not there - nothing installed. Tell Claude."
say "[2/5] the live files read at their pins; the kit compiles on $APY"
copydb "$LIVE_DB" "$SCR/w.db" || stop "!! [3/5] no copy of finance.db - nothing installed"
\cp -p "$SCR/w.db" "$SCR/c.db"
layout "$SCR/ctl"; layout "$SCR/new"; for f in $FILES; do \cp -p "$KDIR/to/$f" "$SCR/new/"; done
say "[3/5] the walk: the real modules mounted on copies (a minute; nothing live is touched) ..."
WN=$(pyr "$SCR/new" "$SCR/w.db"); WO=$(pyr "$SCR/ctl" "$SCR/c.db")
RN=$(reds "$WN"); RO=$(reds "$WO")
[ "${RN:-x}" = 0 ] || { echo "$WN" | grep -E "^RED|Traceback|Error" | head -8 | cut -c1-240; stop "!! [3/5] the walk on the new files: ${RN:-?} check(s) red - nothing installed. Send a photo of this screen to Claude."; }
[ "${RO:-0}" -ge "$CONTROL_RED_MIN" ] || stop "!! [3/5] the control: the live files fail ${RO:-?} checks (at least $CONTROL_RED_MIN expected) - nothing installed"
say "[3/5] the walk: new $(echo "$WN" | grep ' of [0-9]* green' | awk '{print $1"/"$3}') green (S1712's twelve checks, today not judged a shift off, the month view's link), the live files $RO red (the control)"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
f0=$(hz 8106 /finance/healthz); [ "$f0" = 200 ] || stop "!! [4/5] before the install finance $f0 - nothing installed"
for f in $FILES; do
  if [ "${FROMS[$f]}" != absent ]; then \cp -p "$ROOT/finance/$f" "$ROOT/finance/$f.bak_S1713_${FROMS[$f]}" && [ "$(m5 "$ROOT/finance/$f.bak_S1713_${FROMS[$f]}" | cut -c1-8)" = "${FROMS[$f]}" ] || stop "!! [4/5] could not back up $f - nothing placed"; fi
  STG="$ROOT/finance/.$f.s1713"
  { REF="$ROOT/finance/$f"; [ -e "$REF" ] || REF="$ROOT/finance/clinic_money.py"; cat "$KDIR/to/$f" > "$STG" && chmod --reference="$REF" "$STG" 2>/dev/null; chown --reference="$REF" "$STG" 2>/dev/null; [ "$(m5 "$STG")" = "$(to_pin "$f")" ]; } || stop "!! [4/5] could not stage $f - nothing placed"
done
PLACING=1
for f in $FILES; do mv -f "$ROOT/finance/.$f.s1713" "$ROOT/finance/$f" || restore "the rename of $f"; [ "$(m5 "$ROOT/finance/$f")" = "$(to_pin "$f")" ] || restore "the read back of $f"; done
T0=$(date +%s); restart || restore "a restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/5]"
c1=$(wait200 8106 /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback" | head -3)
[ -z "$bad" ] || restore "a service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/5] clinic_revenue.py and month_read.py placed (backups .bak_S1713_<old pin>), read back at their TO pins; clinic-finance restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/5]"
RD=$(fin -c "
import clinic_revenue as C, month_read as M, inspect
print('READ the installed file: %s' % ('carries S1713' if C.KIT == 'S1713_REVENUE_TODAY_AND_LINK' and 'd < t and' in inspect.getsource(C.month) and 'revenue page' in open(M.__file__).read() else 'WITHOUT S1713'))
" | grep '^READ' | tail -1)
echo "$RD" | grep -q "^READ the installed file: carries S1713$" || restore "the read in place: $(echo "$RD" | cut -c1-200)"
h=$(hz 8106 /finance/clinic/revenue); case "$h" in 404|000|5*) restore "/finance/clinic/revenue answers $h";; esac; h2=$(hz 8106 /finance/clinic/revenue/api); case "$h2" in 404|000|5*) restore "/finance/clinic/revenue/api answers $h2";; esac
PLACING=0
rm -f "$SCR/w.db" "$SCR/c.db"
say "[5/5] ${RD#READ } . the page and its door answer a visitor with no login ($h, $h2: refused, as they should)"
say "$KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Today is no longer called a shift off before its evening; your console's month view links to https://followup.dr-manoj.in/finance/clinic/revenue . Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1713.sh"
