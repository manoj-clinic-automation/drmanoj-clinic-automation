#!/bin/bash
# =============================================================================
#  install_S1327_BHAWNA_COUNTS_CASH.sh · kit S1327 (14-Dec-2026, Sanjeevni session 687) · his word 10:14-10:18 on Dr Bhawna's Kal ka hisaab.
#   - She enters the amount she COUNTED on a day Darpan typed: her figure becomes the record (decided and landed as the owner's correction
#     is); Darpan's figure is kept beside it and shown on the owner's day. Before, a different amount from her was refused.
#   - Her page opens on any day (before, a day not handed to her showed only 'Yeh din aapko nahin diya gaya.'); date box hidden for her;
#     English 'Received'; last 7 days with the older ones folded; the green bar's title follows the page ('Cash handed to you').
#   finance/darpan_kal.py    ad7ea70a -> TO : one block at the end (S1327).
#   finance/darpan_kal.html  6857d462 -> TO : her screen as above; the owner's day shows 'Counted by ... · Darpan had typed ...'.
#  [3/6] = the walk (16 checks over a copy of the live finance.db + 7 on the page) on the new files and on the old ones (the control);
#  six mutants, each red.  Off: /root/finance/_off/S1327_OFF (or the setting darpan_kal.s1327_count = 0) -- the old refusal stands.
#  One line (keeps running if the window closes; its output also in /root/deploy/S1327_BHAWNA_COUNTS_CASH_install.log):
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1327kit && \cp -rp /root/deploy/repo/deploy_kits/S1327_BHAWNA_COUNTS_CASH /tmp/s1327kit && : > /root/deploy/S1327_BHAWNA_COUNTS_CASH_install.log && (setsid nohup bash /tmp/s1327kit/install_S1327_BHAWNA_COUNTS_CASH.sh > /root/deploy/S1327_BHAWNA_COUNTS_CASH_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1327_BHAWNA_COUNTS_CASH_install.log)
#  (DRY=1 before bash: every gate, the walk, the control and the mutants on copies; NOTHING written.)
#  Undo: bash /root/deploy/repo/deploy_kits/S1327_BHAWNA_COUNTS_CASH/undo_s1327.sh
# =============================================================================
KIT="S1327_BHAWNA_COUNTS_CASH"; FILES="darpan_kal.py darpan_kal.html"; WALK="walk_s1327.py"; MUTATE="mutate_s1327.py"
MUTANTS="m1_still_refused m2_typed_lost m3_any_party m4_no_switch m5_page_error m6_owner_blind"; CONTROL_RED_MIN="${CONTROL_RED_MIN:-9}"
declare -A FROMS=([darpan_kal.py]=ad7ea70a [darpan_kal.html]=6857d462)
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVCS=(clinic-finance)
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1327_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_pin() { awk -v f="finance/$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else for s in "${SVCS[@]}"; do journalctl -u "$s" --since "@$T0" --no-pager 2>/dev/null; done; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
restart() { for s in "${SVCS[@]}"; do "$SYSTEMCTL" restart "$s" || return 1; done; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { for f in $FILES; do rm -f "$ROOT/finance/.$f.s1327"; done; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  ROOT="$ROOT" SYSTEMCTL="$SYSTEMCTL" NORESTART=1 bash "$KDIR/undo_s1327.sh" 2>&1 | sed 's/^/   /'
  restart || true
  local back=1; for f in $FILES; do [ "$(m5 "$ROOT/finance/$f" | cut -c1-8)" = "${FROMS[$f]}" ] || back=0; done
  say "   both files $( [ $back = 1 ] && echo back || echo 'NOT BACK'); restarted: finance $(wait200 8106 /finance/healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { (cd /tmp && "$APY" -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null 2>&1); [ -s "$2" ]; }
layout() { mkdir -p "$1"; \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.json "$ROOT"/finance/*.html "$ROOT"/finance/*.sql "$1/" 2>/dev/null; [ -d "$ROOT/finance/finance_ui" ] && \cp -rp "$ROOT/finance/finance_ui" "$1/"; rm -rf "$1/_off" "$1/_cache"; }
pyr() { (cd /tmp && PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" PYTHONHASHSEED=0 TZ=Asia/Kolkata \
         ORDER_PUSH_STUB="$SCR/push_stub.jsonl" timeout 1200 "$APY" -u -W ignore -B "$@" 2>&1); }
reds() { echo "$1" | awk '/^WALK /{split($2,a,"/"); print a[2]-a[1]}' | tail -1; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for f in $FILES; do [ "$(m5 "$KDIR/to/$f")" = "$(to_pin "$f")" ] || { say "!! [1/6] the kit's $f is not at its TO pin - nothing installed"; exit 1; }; done
ALL=1; for f in $FILES; do [ "$(m5 "$ROOT/finance/$f")" = "$(to_pin "$f")" ] || ALL=0; done
[ "$ALL" = 1 ] && { say "$KIT: ALREADY INSTALLED - both files at their TO pins."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for f in $FILES; do
  [ -s "$ROOT/finance/$f" ] || stop "!! [2/6] $ROOT/finance/$f is not there - STOP, nothing installed."
  [ "$(m5 "$ROOT/finance/$f" | cut -c1-8)" = "${FROMS[$f]}" ] || stop "!! [2/6] $f is $(m5 "$ROOT/finance/$f" | cut -c1-8), not ${FROMS[$f]} - changed after this kit was built. STOP, nothing installed. Tell Claude."
done
for f in "to/darpan_kal.py" "$WALK" "$MUTATE"; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $APY - nothing installed"; done
[ -s "$LIVE_DB" ] || stop "!! [2/6] finance.db is not there - nothing installed. Tell Claude."
say "[2/6] both files read at their pins; the kit compiles on $APY"
layout "$SCR/old"; layout "$SCR/new"; for f in $FILES; do \cp -p "$KDIR/to/$f" "$SCR/new/"; done
copydb "$LIVE_DB" "$SCR/w.db" || stop "!! [3/6] no copy of finance.db - nothing installed"
WN=$(pyr "$KDIR/$WALK" "$SCR/new" "$SCR/w.db" "$SCR/old/darpan_kal.html"); WO=$(pyr "$KDIR/$WALK" "$SCR/old" "$SCR/w.db")
RN=$(reds "$WN"); RO=$(reds "$WO")
[ "${RN:-x}" = 0 ] || { echo "$WN" | grep -E "^RED|Traceback|Error" | head -6 | cut -c1-220; stop "!! [3/6] the walk on the new files: ${RN:-?} check(s) red - nothing installed. Send a photo of this screen to Claude."; }
[ "${RO:-0}" -ge "$CONTROL_RED_MIN" ] || stop "!! [3/6] the control: the old files fail ${RO:-?} checks (at least $CONTROL_RED_MIN expected) - nothing installed"
MR=""; nred=0; NMUT=0; mkdir -p "$SCR/mut"; pyr "$KDIR/$MUTATE" "$KDIR/to" "$SCR/mut" >/dev/null || stop "!! [3/6] the mutants could not be made - nothing installed"
for m in $MUTANTS; do NMUT=$((NMUT+1)); rm -rf "${SCR:?}/m"; \cp -rp "$SCR/new" "$SCR/m"; \cp -p "$SCR/mut/$m/"* "$SCR/m/"
  F=$(reds "$(pyr "$KDIR/$WALK" "$SCR/m" "$SCR/w.db")"); MR="$MR ${m%%_*}:$F"; [ "${F:-0}" -ge 1 ] && nred=$((nred+1)); rm -rf "${SCR:?}/m"; done
[ "$nred" = "$NMUT" ] || stop "!! [3/6] the control: only $nred of $NMUT mutants went red ($MR) - nothing installed"
rm -f "$SCR/w.db"
say "[3/6] the walk: new $(echo "$WN" | awk '/^WALK /{print $2}' | tail -1) green, the old files $RO red (the control); mutants$MR all red"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk, the control and the mutants green; NOTHING written"; exit 0; fi
f0=$(hz 8106 /finance/healthz); [ "$f0" = 200 ] || stop "!! [4/6] before the install finance $f0 - nothing installed"
for f in $FILES; do
  \cp -p "$ROOT/finance/$f" "$ROOT/finance/$f.bak_S1327_${FROMS[$f]}" && [ "$(m5 "$ROOT/finance/$f.bak_S1327_${FROMS[$f]}" | cut -c1-8)" = "${FROMS[$f]}" ] || stop "!! [4/6] could not back up $f - nothing placed"
  STG="$ROOT/finance/.$f.s1327"; REF="$ROOT/finance/$f"
  { cat "$KDIR/to/$f" > "$STG" && chmod --reference="$REF" "$STG" 2>/dev/null; chown --reference="$REF" "$STG" 2>/dev/null; [ "$(m5 "$STG")" = "$(to_pin "$f")" ]; } || stop "!! [4/6] could not stage $f - nothing placed"
done
PLACING=1
for f in $FILES; do mv -f "$ROOT/finance/.$f.s1327" "$ROOT/finance/$f" || restore "the rename of $f"; [ "$(m5 "$ROOT/finance/$f")" = "$(to_pin "$f")" ] || restore "the read back of $f"; done
T0=$(date +%s); restart || restore "a restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200 8106 /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback" | head -3)
[ -z "$bad" ] || restore "a service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/6] both files placed (backups .bak_S1327_*), read back at their TO pins; clinic-finance restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
LR=$( (cd "$ROOT/finance" && PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -B -c "
import darpan_kal as K
print('LOADED', callable(getattr(K, 's1327_counted', None)), K._log_one.__name__)" 2>&1) )
echo "$LR" | grep -q "^LOADED True _log_one" || restore "the placed module does not load: $(echo "$LR" | tail -1 | cut -c1-120)"
PLACING=0
say "[5/6] the placed darpan_kal.py loads with S1327"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1327.sh"
