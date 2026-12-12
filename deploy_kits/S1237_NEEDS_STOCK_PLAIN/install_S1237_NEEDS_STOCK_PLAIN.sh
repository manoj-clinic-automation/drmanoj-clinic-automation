#!/bin/bash
# =============================================================================
#  install_S1237_NEEDS_STOCK_PLAIN.sh · kit S1237 (12-Dec-2026, Sanjeevni session 670) · his OK 18:18 on mock-up Y7LdbbBnQVNLppBfqns8ua
#   The stock lines of the Sanjeevni 'Needs you' made plain (board issue m_1eud_sanj): the below-zero items as ONE line; Darpan's counts
#   as ONE line with only the items that differ; a voucher Marg does not agree with in words ('Marg took 1 strip more than voucher 9');
#   the Stage summary folded away while its voucher lines stand; the self-check, the report to take, the full count and the shelf note in
#   a few words. Every other line untouched. A merged line marked Seen stays seen.
#   finance/sanjeevni_approvals.py cb654722 -> 4943215d: ONE block appended at the end, nothing above changed. clinic-finance restarted.
#  [3/6] = the walk (13 cases over a copy of the live finance.db) on the old file (the control: it must go red) and the new; three
#          mutants, each red.
#  One line (keeps running if the window closes; its output also in /root/deploy/S1237_install.log):
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1237kit && \cp -rp /root/deploy/repo/deploy_kits/S1237_NEEDS_STOCK_PLAIN /tmp/s1237kit && : > /root/deploy/S1237_install.log && (setsid nohup bash /tmp/s1237kit/install_S1237_NEEDS_STOCK_PLAIN.sh > /root/deploy/S1237_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1237_install.log)
#  (DRY=1 before bash: every gate, the walk, the control and the mutants on copies; NOTHING written.)
# =============================================================================
set -u
KIT="S1237_NEEDS_STOCK_PLAIN"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVCS=(clinic-finance)
N="finance/sanjeevni_approvals.py"; FROM="cb654722"
CONTROL_RED_MIN="${CONTROL_RED_MIN:-3}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1237_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
TO="$(awk -v f="$N" '$2==f{print $1}' "$KDIR/TO_PINS.md5")"
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else for s in "${SVCS[@]}"; do journalctl -u "$s" --since "@$T0" --no-pager 2>/dev/null; done; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
restart() { for s in "${SVCS[@]}"; do "$SYSTEMCTL" restart "$s" || return 1; done; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
STG="$ROOT/finance/.sanjeevni_approvals.py.s1237"
on_exit() { rm -f "$STG"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  ROOT="$ROOT" SYSTEMCTL="$SYSTEMCTL" NORESTART=1 bash "$KDIR/undo_s1237.sh" 2>&1 | sed 's/^/   /'
  restart || true
  say "   sanjeevni_approvals.py $( [ "$(m5 "$ROOT/$N" | cut -c1-8)" = "$FROM" ] && echo "back at $FROM" || echo 'NOT BACK'); restarted: finance $(wait200 8106 /finance/healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { (cd /tmp && "$VPY" -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null 2>&1); [ -s "$2" ]; }
layout() { mkdir -p "$1"; \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.json "$1/" 2>/dev/null; }
pyr() { (cd /tmp && PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" PYTHONHASHSEED=0 TZ=Asia/Kolkata timeout 600 "$VPY" -u -W ignore -B "$@" 2>&1); }
walk() { \cp -p "$SCR/w.db" "$SCR/w_$(basename "$1").db" && pyr "$KDIR/walk_s1237.py" "$1" "$SCR/w_$(basename "$1").db"; rm -f "$SCR/w_$(basename "$1").db"; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
[ "$(m5 "$KDIR/to/sanjeevni_approvals.py")" = "$TO" ] || { say "!! [1/6] the kit's sanjeevni_approvals.py is not at its TO pin - nothing installed"; exit 1; }
if [ "$(m5 "$ROOT/$N")" = "$TO" ]; then say "$KIT: ALREADY INSTALLED - sanjeevni_approvals.py at its TO pin ${TO:0:8}."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
[ -s "$ROOT/$N" ] || stop "!! [2/6] $ROOT/$N is not there - STOP, nothing installed."
[ "$(m5 "$ROOT/$N" | cut -c1-8)" = "$FROM" ] || stop "!! [2/6] $ROOT/$N is $(m5 "$ROOT/$N" | cut -c1-8), not $FROM - changed after this kit was built. STOP, nothing installed. Tell Claude."
for p in "$APY" "$VPY"; do for f in to/sanjeevni_approvals.py walk_s1237.py mutate_s1237.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$p" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $p - nothing installed"; done; done
[ -s "$LIVE_DB" ] || stop "!! [2/6] finance.db is not there - nothing installed. Tell Claude."
say "[2/6] sanjeevni_approvals.py read at its pin $FROM; the kit compiles on both pythons"
layout "$SCR/old"; layout "$SCR/new"; \cp -p "$KDIR/to/sanjeevni_approvals.py" "$SCR/new/"
copydb "$LIVE_DB" "$SCR/w.db" || stop "!! [3/6] no copy of finance.db - nothing installed"
WN=$(walk "$SCR/new"); WO=$(walk "$SCR/old")
FN=$(echo "$WN" | awk '/^FAILS /{print $2}' | tail -1); FO=$(echo "$WO" | awk '/^FAILS /{print $2}' | tail -1)
[ "${FN:-x}" = 0 ] || { echo "$WN" | grep -E "^FAIL|Traceback|Error" | head -6 | cut -c1-220; stop "!! [3/6] the walk on the new file: ${FN:-?} case(s) red - nothing installed. Send a photo of this screen to Claude."; }
[ "${FO:-0}" -ge "$CONTROL_RED_MIN" ] || stop "!! [3/6] the control: the old file fails ${FO:-?} cases (at least $CONTROL_RED_MIN expected) - nothing installed"
MUTS="${MUTANTS:-m1 m2 m3}"; NMUT=$(echo $MUTS | wc -w)          # MUTANTS: the rehearsal on a made-up root only
MR=""; nred=0; for m in $MUTS; do rm -rf "${SCR:?}/${m:?}"; \cp -rp "$SCR/new" "$SCR/$m"; pyr "$KDIR/mutate_s1237.py" "$SCR/$m" $m >/dev/null || stop "!! [3/6] mutant $m could not be made - nothing installed"
  F=$(walk "$SCR/$m" | awk '/^FAILS /{print $2}' | tail -1); MR="$MR $m:$F"; [ "${F:-0}" -ge 1 ] && nred=$((nred+1)); rm -rf "${SCR:?}/${m:?}"; done
[ "$nred" = "$NMUT" ] && [ "$NMUT" -ge 1 ] || stop "!! [3/6] the control: only $nred of $NMUT mutants went red ($MR) - nothing installed"
rm -f "$SCR/w.db"
say "[3/6] the walk: new $(echo "$WN" | awk '/^WALK /{print $2}') green, the old file $FO red (the control); mutants$MR all red"
echo "$WN" | grep -E "on the copy|old answer" | sed 's/^ */      /' | cut -c1-200
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk, the control and the mutants green; NOTHING written"; exit 0; fi
f0=$(hz 8106 /finance/healthz); [ "$f0" = 200 ] || stop "!! [4/6] before the install finance $f0 - nothing installed"
\cp -p "$ROOT/$N" "$ROOT/$N.bak_S1237_$FROM" && [ "$(m5 "$ROOT/$N.bak_S1237_$FROM" | cut -c1-8)" = "$FROM" ] || stop "!! [4/6] could not back up sanjeevni_approvals.py - nothing placed"
{ cat "$KDIR/to/sanjeevni_approvals.py" > "$STG" && chmod --reference="$ROOT/$N" "$STG" 2>/dev/null; chown --reference="$ROOT/$N" "$STG" 2>/dev/null; [ "$(m5 "$STG")" = "$TO" ]; } || stop "!! [4/6] could not stage sanjeevni_approvals.py - nothing placed"
PLACING=1
mv -f "$STG" "$ROOT/$N" || restore "the rename"; [ "$(m5 "$ROOT/$N")" = "$TO" ] || restore "the read back"
T0=$(date +%s); restart || restore "a restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200 8106 /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback|sanjeevni_approvals NOT" | head -3)
[ -z "$bad" ] || restore "a service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/6] sanjeevni_approvals.py placed (backup .bak_S1237_$FROM), read back at ${TO:0:8}; clinic-finance restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
LR=$( (cd "$ROOT/finance" && PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" PYTHONPYCACHEPREFIX="$SCR/pyc" "$VPY" -W ignore -B -c "import sanjeevni_approvals as F; print('LOADED', callable(getattr(F, 's1237_plain', None)) and callable(getattr(F, '_needs_you_before_s1237', None)))" 2>&1) )
echo "$LR" | grep -q "^LOADED True" || restore "the placed module does not load: $(echo "$LR" | tail -1 | cut -c1-120)"
say "[5/6] the placed sanjeevni_approvals.py loads with the plain stock lines"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1237.sh"
