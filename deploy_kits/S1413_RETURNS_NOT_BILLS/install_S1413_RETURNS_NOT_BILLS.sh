#!/bin/bash
# =============================================================================
#  install_S1413_RETURNS_NOT_BILLS.sh · kit S1413 (16-Dec-2026, Sanjeevni session 718) · his 14:23, A and B.
#   A. A purchase return (a minus amount in Marg) is never asked for as a bill scan and never in a bill-scan count, old or new. Its paper, the
#      dealer's credit note, has its own row and page: 'Dealer ka credit note' (/finance/porders/s454/credit), with the return's number.
#   B. A scanned bill is judged against EVERY open order of its dealer (it was: one order). A false alert closes by itself, the reason kept; a
#      real one's line says the job: 'PRETOL: box Darpan ko dikhaiye'.
#  Nine files of /root/finance (FROM_PINS / TO_PINS). No table, no setting, nothing deleted. claude_code_briefs/DUTY_MAP.json v37 comes with the pull.
#  [3/6] = the walk over copies of the live finance.db and assets.db: 37 checks on the new files; the old files as the control, red on 20 or more.
#  One line (keeps running if the window closes; its output also in /root/deploy/S1413_install.log):
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1413kit && \cp -rp /root/deploy/repo/deploy_kits/S1413_RETURNS_NOT_BILLS /tmp/s1413kit && : > /root/deploy/S1413_install.log && (setsid nohup bash /tmp/s1413kit/install_S1413_RETURNS_NOT_BILLS.sh > /root/deploy/S1413_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1413_install.log)
#  (DRY=1 before bash: every gate, the walk and the control on copies; NOTHING written.)
#  Undo: bash /root/deploy/repo/deploy_kits/S1413_RETURNS_NOT_BILLS/undo_s1413.sh
# =============================================================================
KIT="S1413_RETURNS_NOT_BILLS"; FILES="porders.py porders_s454.py order_sheet.py order_due_book.py purchase_app.py scan_register.py marg_billwatch.py pharm_alert.py strength_check.py"; WALK="walk_s1413.py"; MUTATE="mutate_s1413.py"
CONTROL_RED_MIN="${CONTROL_RED_MIN:-20}"; MAP="${MAP:-/root/deploy/repo/claude_code_briefs/DUTY_MAP.json}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
declare -A FROMS=([porders.py]=16724d24 [porders_s454.py]=5c9752aa [order_sheet.py]=d53a9b2a [order_due_book.py]=cac1aeeb [purchase_app.py]=2d386153 [scan_register.py]=ff6cb77a [marg_billwatch.py]=bd806915 [pharm_alert.py]=fc18b7fe [strength_check.py]=587b8bd8)
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"; LIVE_SPINE="${LIVE_SPINE:-$ROOT/finance/spine/spine.db}"; LIVE_ASSETS="${LIVE_ASSETS:-$ROOT/assetapp/assets.db}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVCS=(clinic-finance)
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1413_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_pin() { awk -v f="finance/$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else for s in "${SVCS[@]}"; do journalctl -u "$s" --since "@$T0" --no-pager 2>/dev/null; done; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
restart() { for s in "${SVCS[@]}"; do "$SYSTEMCTL" restart "$s" || return 1; done; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { for f in $FILES; do rm -f "$ROOT/finance/.$f.s1413"; done; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  ROOT="$ROOT" SYSTEMCTL="$SYSTEMCTL" NORESTART=1 bash "$KDIR/undo_s1413.sh" 2>&1 | sed 's/^/   /'
  restart || true
  local back=1; for f in $FILES; do if [ "${FROMS[$f]}" = absent ]; then [ -e "$ROOT/finance/$f" ] && back=0; else [ "$(m5 "$ROOT/finance/$f" | cut -c1-8)" = "${FROMS[$f]}" ] || back=0; fi; done
  say "   all files $( [ $back = 1 ] && echo back || echo 'NOT BACK'); restarted: finance $(wait200 8106 /finance/healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { (cd /tmp && "$APY" -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null 2>&1); [ -s "$2" ]; }
layout() { mkdir -p "$1"; \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.json "$ROOT"/finance/*.html "$ROOT"/finance/*.sql "$1/" 2>/dev/null; [ -d "$ROOT/finance/finance_ui" ] && \cp -rp "$ROOT/finance/finance_ui" "$1/"; rm -rf "$1/_off" "$1/_cache"
  mkdir -p "$1/spine"; \cp -p "$ROOT"/finance/spine/*.py "$ROOT"/finance/spine/*.json "$1/spine/" 2>/dev/null; ln -s "$SCR/spine.db" "$1/spine/spine.db"; }
pyr() { (cd /tmp && PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" PYTHONHASHSEED=0 TZ=Asia/Kolkata \
         ORDER_PUSH_STUB="$SCR/push_stub.jsonl" OWNER_NOTICE_STUB="$SCR/notice_stub.txt" ASSETS_DB="$SCR/assets.db" WALK_KEEP="$SCR/keep" timeout 1200 "$APY" -u -W ignore -B "$@" 2>&1); }
reds() { echo "$1" | awk '/^WALK /{split($2,a,"/"); print a[2]-a[1]}' | tail -1; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for f in $FILES; do [ "$(m5 "$KDIR/to/$f")" = "$(to_pin "$f")" ] || { say "!! [1/6] the kit's $f is not at its TO pin - nothing installed"; exit 1; }; done
ALL=1; for f in $FILES; do [ "$(m5 "$ROOT/finance/$f")" = "$(to_pin "$f")" ] || ALL=0; done
[ "$ALL" = 1 ] && { say "$KIT: ALREADY INSTALLED - all nine files at their TO pins."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for f in $FILES; do
  if [ "${FROMS[$f]}" = absent ]; then [ -e "$ROOT/finance/$f" ] && stop "!! [2/6] $ROOT/finance/$f is already there (this kit makes it new) - STOP, nothing installed. Tell Claude."; continue; fi
  [ -s "$ROOT/finance/$f" ] || stop "!! [2/6] $ROOT/finance/$f is not there - STOP, nothing installed."
  [ "$(m5 "$ROOT/finance/$f" | cut -c1-8)" = "${FROMS[$f]}" ] || stop "!! [2/6] $f is $(m5 "$ROOT/finance/$f" | cut -c1-8), not ${FROMS[$f]} - changed after this kit was built. STOP, nothing installed. Tell Claude."
done
for f in to/porders.py to/porders_s454.py to/order_sheet.py to/order_due_book.py to/purchase_app.py to/scan_register.py to/marg_billwatch.py to/pharm_alert.py to/strength_check.py "$WALK" "$MUTATE"; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $APY - nothing installed"; done
grep -q '"version": 37' "$MAP" 2>/dev/null || stop "!! [2/6] DUTY_MAP.json is not v37 (the pull did not bring it) - nothing installed. Tell Claude."
[ -s "$LIVE_DB" ] || stop "!! [2/6] finance.db is not there - nothing installed. Tell Claude."
[ -s "$LIVE_SPINE" ] || stop "!! [2/6] spine.db is not there - nothing installed. Tell Claude."
say "[2/6] the nine live files read at their pins; the kit compiles on $APY"
copydb "$LIVE_DB" "$SCR/w.db" || stop "!! [3/6] no copy of finance.db - nothing installed"
copydb "$LIVE_SPINE" "$SCR/spine.db" || stop "!! [3/6] no copy of spine.db - nothing installed"
copydb "$LIVE_ASSETS" "$SCR/assets.db" || stop "!! [3/6] no copy of assets.db - nothing installed"
layout "$SCR/old"; layout "$SCR/new"; for f in $FILES; do \cp -p "$KDIR/to/$f" "$SCR/new/"; done; \cp -rp "$SCR/old" "$SCR/ctl"; mkdir -p "$SCR/keep"
say "[3/6] the walk is running on copies (about a minute; nothing is touched yet) ..."
WN=$(pyr "$KDIR/$WALK" "$SCR/new" "$SCR/w.db" "$SCR/assets.db" "$MAP"); WO=$(pyr "$KDIR/$WALK" "$SCR/ctl" "$SCR/w.db" "$SCR/assets.db" "$MAP")
RN=$(reds "$WN"); RO=$(reds "$WO")
[ "${RN:-x}" = 0 ] || { echo "$WN" | grep -E "^RED|Traceback|Error" | head -8 | cut -c1-220; stop "!! [3/6] the walk on the new files: ${RN:-?} check(s) red - nothing installed. Send a photo of this screen to Claude."; }
[ "${RO:-0}" -ge "$CONTROL_RED_MIN" ] || stop "!! [3/6] the control: the old files fail ${RO:-?} checks (at least $CONTROL_RED_MIN expected) - nothing installed"
rm -f "$SCR/w.db" "$SCR/assets.db"
say "[3/6] the walk: new $(echo "$WN" | awk '/^WALK /{print $2}' | tail -1) green, the old files $RO red (the control)"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
f0=$(hz 8106 /finance/healthz); [ "$f0" = 200 ] || stop "!! [4/6] before the install finance $f0 - nothing installed"
for f in $FILES; do
  if [ "${FROMS[$f]}" != absent ]; then \cp -p "$ROOT/finance/$f" "$ROOT/finance/$f.bak_S1413_${FROMS[$f]}" && [ "$(m5 "$ROOT/finance/$f.bak_S1413_${FROMS[$f]}" | cut -c1-8)" = "${FROMS[$f]}" ] || stop "!! [4/6] could not back up $f - nothing placed"; REF="$ROOT/finance/$f"; else REF="$ROOT/finance/porders.py"; fi
  STG="$ROOT/finance/.$f.s1413"
  { cat "$KDIR/to/$f" > "$STG" && chmod --reference="$REF" "$STG" 2>/dev/null; chown --reference="$REF" "$STG" 2>/dev/null; [ "$(m5 "$STG")" = "$(to_pin "$f")" ]; } || stop "!! [4/6] could not stage $f - nothing placed"
done
PLACING=1
for f in $FILES; do mv -f "$ROOT/finance/.$f.s1413" "$ROOT/finance/$f" || restore "the rename of $f"; [ "$(m5 "$ROOT/finance/$f")" = "$(to_pin "$f")" ] || restore "the read back of $f"; done
T0=$(date +%s); restart || restore "a restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200 8106 /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback" | head -3)
[ -z "$bad" ] || restore "a service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/6] the nine files placed (backups .bak_S1413_*), read back at their TO pins; clinic-finance restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
LR=$( (cd "$ROOT/finance" && PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -B -c "
import porders_s454 as S, strength_check as C, pharm_alert as A, scan_register as R
print('LOADED', callable(getattr(S, 'credit_page', None)), callable(getattr(C, 'open_orders', None)), callable(getattr(A, 'withdraw', None)) and callable(getattr(R, '_s1413_ret', None)))" 2>&1) )
echo "$LR" | grep -q "^LOADED True True True" || restore "the placed modules do not load: $(echo "$LR" | tail -1 | cut -c1-120)"
PLACING=0
SC=$( (cd "$ROOT/finance" && TZ=Asia/Kolkata PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 170 "$VPY" -W ignore -B strength_check.py --db "$LIVE_DB" --scan --say 2>&1) | tail -1 | cut -c1-260)
(cd "$ROOT/finance" && TZ=Asia/Kolkata PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 170 flock -w 60 /tmp/s1080_due.lock "$VPY" -W ignore -B order_flow_due.py write >/dev/null 2>&1) || true
say "[5/6] the nine placed files load with S1413; the alerts judged again: $SC"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1413.sh"
