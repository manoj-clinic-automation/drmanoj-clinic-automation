#!/bin/bash
# =============================================================================
#  install_S1339_HUB_SECTION_LINES.sh · kit S1339 (14-Dec-2026, Sanjeevni session 703) · AF-48 finished (the parent's S697 ask), his 'Do 1 and 2 now'
#   17:01. S1315 made the eleven Needs-you sections say themselves when their source fails; four later add-ons (the Stock Register ask, pharmacy
#   scans not found in Marg, the month's open asks, pharmacy alerts) still went silent. Each now adds one grey line in 'For your information'.
#   finance/sanjeevni_approvals.py   a475de39 -> TO : four silent excepts each say their section; one helper _s1339_unread at the end.
#  [3/6] = the walk (8 cases over a copy of the live finance.db; each add-on made to fail in turn; the helper checked) on the new file and on the old one
#  (the control); six mutants, each with a case only it turns red.
#  One line (keeps running if the window closes; its output also in /root/deploy/S1339_HUB_SECTION_LINES_install.log):
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1339kit && \cp -rp /root/deploy/repo/deploy_kits/S1339_HUB_SECTION_LINES /tmp/s1339kit && : > /root/deploy/S1339_HUB_SECTION_LINES_install.log && (setsid nohup bash /tmp/s1339kit/install_S1339_HUB_SECTION_LINES.sh > /root/deploy/S1339_HUB_SECTION_LINES_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1339_HUB_SECTION_LINES_install.log)
#  (DRY=1 before bash: every gate, the walk, the control and the mutants on copies; NOTHING written.)
#  Undo: bash /root/deploy/repo/deploy_kits/S1339_HUB_SECTION_LINES/undo_s1339.sh
# =============================================================================
KIT="S1339_HUB_SECTION_LINES"; FILE="sanjeevni_approvals.py"; FROM=a475de39; WALK="walk_s1339.py"; MUTATE="mutate_s1339.py"; MUTANTS="m1_register_silent m2_scans_misnamed m3_month_silent m4_alerts_silent m5_red_not_grey m6_count_raised"; CONTROL_RED_MIN="${CONTROL_RED_MIN:-6}"

set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVCS=(clinic-finance)
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1339_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_pin() { awk -v f="finance/$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else for s in "${SVCS[@]}"; do journalctl -u "$s" --since "@$T0" --no-pager 2>/dev/null; done; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
restart() { for s in "${SVCS[@]}"; do "$SYSTEMCTL" restart "$s" || return 1; done; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$ROOT/finance/.$FILE.s1339"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  ROOT="$ROOT" SYSTEMCTL="$SYSTEMCTL" LIVE_DB="$LIVE_DB" APY="$APY" NORESTART=1 bash "$KDIR/undo_s1339.sh" 2>&1 | sed 's/^/   /'
  restart || true
  say "   $FILE $( [ "$(m5 "$ROOT/finance/$FILE" | cut -c1-8)" = $FROM ] && echo back || echo 'NOT BACK'); restarted: finance $(wait200 8106 /finance/healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { (cd /tmp && "$APY" -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null 2>&1); [ -s "$2" ]; }
layout() { mkdir -p "$1"; \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.json "$ROOT"/finance/*.html "$1/" 2>/dev/null; [ -d "$ROOT/finance/finance_ui" ] && \cp -rp "$ROOT/finance/finance_ui" "$1/"; rm -rf "$1/_off" "$1/_cache"; }
pyr() { (cd /tmp && PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" PYTHONHASHSEED=0 TZ=Asia/Kolkata \
         ORDER_PUSH_STUB="$SCR/push_stub.jsonl" timeout 1200 "$APY" -u -W ignore -B "$@" 2>&1); }
reds() { echo "$1" | awk '/^WALK /{split($2,a,"/"); print a[2]-a[1]}' | tail -1; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
[ "$(m5 "$KDIR/to/$FILE")" = "$(to_pin "$FILE")" ] || { say "!! [1/6] the kit's $FILE is not at its TO pin - nothing installed"; exit 1; }
if [ "$(m5 "$ROOT/finance/$FILE")" = "$(to_pin "$FILE")" ]; then say "$KIT: ALREADY INSTALLED - $FILE at its TO pin."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
[ -s "$ROOT/finance/$FILE" ] || stop "!! [2/6] $ROOT/finance/$FILE is not there - STOP, nothing installed."
[ "$(m5 "$ROOT/finance/$FILE" | cut -c1-8)" = "$FROM" ] || stop "!! [2/6] $FILE is $(m5 "$ROOT/finance/$FILE" | cut -c1-8), not $FROM - changed after this kit was built. STOP, nothing installed. Tell Claude."
for f in "to/$FILE" "$WALK" "$MUTATE"; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $APY - nothing installed"; done
[ -s "$LIVE_DB" ] || stop "!! [2/6] finance.db is not there - nothing installed. Tell Claude."
say "[2/6] $FILE read at its pin; the kit compiles on $APY"
layout "$SCR/old"; layout "$SCR/new"; \cp -p "$KDIR/to/$FILE" "$SCR/new/"
copydb "$LIVE_DB" "$SCR/w.db" || stop "!! [3/6] no copy of finance.db - nothing installed"
WN=$(pyr "$KDIR/$WALK" "$SCR/new" "$SCR/w.db" "$SCR/old"); WO=$(pyr "$KDIR/$WALK" "$SCR/old" "$SCR/w.db")
RN=$(reds "$WN"); RO=$(reds "$WO")
[ "${RN:-x}" = 0 ] || { echo "$WN" | grep -E "^RED|Traceback|Error" | head -6 | cut -c1-220; stop "!! [3/6] the walk on the new file: ${RN:-?} case(s) red - nothing installed. Send a photo of this screen to Claude."; }
[ "${RO:-0}" -ge "$CONTROL_RED_MIN" ] || stop "!! [3/6] the control: the old file fails ${RO:-?} cases (at least $CONTROL_RED_MIN expected) - nothing installed"
MR=""; nred=0; NMUT=0; mkdir -p "$SCR/mut"; pyr "$KDIR/$MUTATE" "$KDIR/to/$FILE" "$SCR/mut" >/dev/null || stop "!! [3/6] the mutants could not be made - nothing installed"
for m in ${MUTS:-$MUTANTS}; do NMUT=$((NMUT+1)); rm -rf "${SCR:?}/m"; \cp -rp "$SCR/new" "$SCR/m"; \cp -p "$SCR/mut/$m.py" "$SCR/m/$FILE"
  F=$(reds "$(pyr "$KDIR/$WALK" "$SCR/m" "$SCR/w.db" "$SCR/old")"); MR="$MR ${m%%_*}:$F"; [ "${F:-0}" -ge 1 ] && nred=$((nred+1)); rm -rf "${SCR:?}/m"; done
[ "$nred" = "$NMUT" ] || stop "!! [3/6] the control: only $nred of $NMUT mutants went red ($MR) - nothing installed"
rm -f "$SCR/w.db"
say "[3/6] the walk: new $(echo "$WN" | awk '/^WALK /{print $2}' | tail -1) green, the old file $RO red (the control); mutants$MR all red"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk, the control and the mutants green; NOTHING written"; exit 0; fi
f0=$(hz 8106 /finance/healthz); [ "$f0" = 200 ] || stop "!! [4/6] before the install finance $f0 - nothing installed"
\cp -p "$ROOT/finance/$FILE" "$ROOT/finance/$FILE.bak_S1339_$FROM" && [ "$(m5 "$ROOT/finance/$FILE.bak_S1339_$FROM" | cut -c1-8)" = "$FROM" ] || stop "!! [4/6] could not back up $FILE - nothing placed"
STG="$ROOT/finance/.$FILE.s1339"; REF="$ROOT/finance/$FILE"
{ cat "$KDIR/to/$FILE" > "$STG" && chmod --reference="$REF" "$STG" 2>/dev/null; chown --reference="$REF" "$STG" 2>/dev/null; [ "$(m5 "$STG")" = "$(to_pin "$FILE")" ]; } || stop "!! [4/6] could not stage $FILE - nothing placed"
PLACING=1
mv -f "$STG" "$ROOT/finance/$FILE" || restore "the rename of $FILE"; [ "$(m5 "$ROOT/finance/$FILE")" = "$(to_pin "$FILE")" ] || restore "the read back of $FILE"
T0=$(date +%s); restart || restore "a restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200 8106 /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback" | head -3)
[ -z "$bad" ] || restore "a service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/6] $FILE placed (backup .bak_S1339_$FROM), read back at its TO pin; clinic-finance restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
LR=$( (cd "$ROOT/finance" && PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -B -c "
import sanjeevni_approvals as S
print('LOADED', callable(getattr(S, '_s1339_unread', None)) and callable(getattr(S, '_s1315_unread', None)))" 2>&1) )
echo "$LR" | grep -q "^LOADED True" || restore "the placed module does not load: $(echo "$LR" | tail -1 | cut -c1-120)"
say "[5/6] the placed sanjeevni_approvals.py loads with S1339"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1339.sh"
