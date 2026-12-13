#!/bin/bash
# =============================================================================
#  install_S1263_PCS_FRESHNESS_LINE.sh · kit S1263 (13-Dec-2026, Sanjeevni session 685) · his OK 13:51 IST on the wording (D1352)
#   The Clinic PCs page says against each PC, from live facts, whether it is up to date; the Medical PC's kit label is read from
#   the kit itself; the stale Wi-Fi note corrected. THE PARENT'S file (board planned_S685_pcs):
#   finance/pc_kits.py dcbc2f1c -> TO : one block appended + 3 hooks in the page + the medical network note. Read only, no new door.
#   (Its other half, D:\Downloads\margsync\MargPull\pipeline_status.py on Dr Manoj's PC, was placed by the file tools.)
#  [3/6] = the walk (13 cases, the real page drawn by Flask on a scratch database) on the new file; the old file red; 8 mutants red.
#  One line (keeps running if the window closes; its output also in /root/deploy/S1263_install.log):
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1263kit && \cp -rp /root/deploy/repo/deploy_kits/S1263_PCS_FRESHNESS_LINE /tmp/s1263kit && : > /root/deploy/S1263_install.log && (setsid nohup bash /tmp/s1263kit/install_S1263_PCS_FRESHNESS_LINE.sh > /root/deploy/S1263_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1263_install.log)
#  (DRY=1 before bash: every gate, the walk, the control and the mutants on copies; NOTHING written.)
# =============================================================================
set -u
KIT="S1263_PCS_FRESHNESS_LINE"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"; PCK="${PCK:-/root/deploy/repo/deploy_kits/PC_KITS}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVCS=(clinic-finance)
F=pc_kits.py; FROM=dcbc2f1c
CONTROL_RED_MIN="${CONTROL_RED_MIN:-13}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1263_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
TO="$(awk -v f="finance/$F" '$2==f{print $1}' "$KDIR/TO_PINS.md5")"
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else for s in "${SVCS[@]}"; do journalctl -u "$s" --since "@$T0" --no-pager 2>/dev/null; done; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
restart() { for s in "${SVCS[@]}"; do "$SYSTEMCTL" restart "$s" || return 1; done; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$ROOT/finance/.$F.s1263"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  ROOT="$ROOT" SYSTEMCTL="$SYSTEMCTL" NORESTART=1 bash "$KDIR/undo_s1263.sh" 2>&1 | sed 's/^/   /'
  restart || true
  say "   $F $( [ "$(m5 "$ROOT/finance/$F" | cut -c1-8)" = "$FROM" ] && echo back || echo 'NOT BACK'); restarted: finance $(wait200 8106 /finance/healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
layout() { mkdir -p "$1"; \cp -p "$ROOT"/finance/*.py "$1/" 2>/dev/null; }
pyr() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" PYTHONHASHSEED=0 TZ=Asia/Kolkata timeout 600 "$VPY" -u -W ignore -B "$@" 2>&1); }
walk() { pyr "$KDIR/walk_s1263.py" "$1" "$PCK" "$KDIR/pf_fixture.txt"; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
[ -n "$TO" ] && [ "$(m5 "$KDIR/to/$F")" = "$TO" ] || { say "!! [1/6] the kit's $F is not at its TO pin - nothing installed"; exit 1; }
if [ "$(m5 "$ROOT/finance/$F")" = "$TO" ]; then say "$KIT: ALREADY INSTALLED - $F at its TO pin."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
[ -s "$ROOT/finance/$F" ] || stop "!! [2/6] $ROOT/finance/$F is not there - STOP, nothing installed."
[ "$(m5 "$ROOT/finance/$F" | cut -c1-8)" = "$FROM" ] || stop "!! [2/6] $F is $(m5 "$ROOT/finance/$F" | cut -c1-8), not $FROM - changed after this kit was built. STOP, nothing installed. Tell Claude."
[ -d "$PCK/medical" ] || stop "!! [2/6] $PCK/medical is not there - nothing installed. Tell Claude."
for p in "$APY" "$VPY"; do for f in "to/$F" walk_s1263.py mutate_s1263.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$p" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $p - nothing installed"; done; done
[ -s "$LIVE_DB" ] || stop "!! [2/6] finance.db is not there - nothing installed. Tell Claude."
say "[2/6] $F read at its pin $FROM; the kit compiles on both pythons"
layout "$SCR/old"; layout "$SCR/new"; \cp -p "$KDIR/to/$F" "$SCR/new/"
WN=$(walk "$SCR/new"); WO=$(walk "$SCR/old")
FN=$(echo "$WN" | awk '/^FAILS /{print $2}' | tail -1); FO=$(echo "$WO" | awk '/^FAILS /{print $2}' | tail -1)
[ "${FN:-x}" = 0 ] || { echo "$WN" | grep -E "^FAIL|Traceback|Error" | head -6 | cut -c1-220; stop "!! [3/6] the walk on the new file: ${FN:-?} case(s) red - nothing installed. Send a photo of this screen to Claude."; }
[ "${FO:-0}" -ge "$CONTROL_RED_MIN" ] || stop "!! [3/6] the control: the old file fails ${FO:-?} cases (at least $CONTROL_RED_MIN expected) - nothing installed"
MUTS="${MUTANTS:-m1 m2 m3 m4 m5 m6 m7 m8}"; NMUT=$(echo $MUTS | wc -w)
MR=""; nred=0; for m in $MUTS; do rm -rf "${SCR:?}/${m:?}"; \cp -rp "$SCR/new" "$SCR/$m"; pyr "$KDIR/mutate_s1263.py" "$SCR/$m" $m >/dev/null || stop "!! [3/6] mutant $m could not be made - nothing installed"
  R=$(walk "$SCR/$m" | awk '/^FAILS /{print $2}' | tail -1); MR="$MR $m:$R"; [ "${R:-0}" -ge 1 ] && nred=$((nred+1)); rm -rf "${SCR:?}/${m:?}"; done
[ "$nred" = "$NMUT" ] && [ "$NMUT" -ge 1 ] || stop "!! [3/6] the control: only $nred of $NMUT mutants went red ($MR) - nothing installed"
say "[3/6] the walk: new $(echo "$WN" | awk '/^WALK /{print $2}') green, the old file $FO red (the control); mutants$MR all red"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk, the control and the mutants green; NOTHING written"; exit 0; fi
f0=$(hz 8106 /finance/healthz); [ "$f0" = 200 ] || stop "!! [4/6] before the install finance $f0 - nothing installed"
\cp -p "$ROOT/finance/$F" "$ROOT/finance/$F.bak_S1263_$FROM" && [ "$(m5 "$ROOT/finance/$F.bak_S1263_$FROM" | cut -c1-8)" = "$FROM" ] || stop "!! [4/6] could not back up $F - nothing placed"
STG="$ROOT/finance/.$F.s1263"; REF="$ROOT/finance/$F"
{ cat "$KDIR/to/$F" > "$STG" && chmod --reference="$REF" "$STG" 2>/dev/null; chown --reference="$REF" "$STG" 2>/dev/null; [ "$(m5 "$STG")" = "$TO" ]; } || stop "!! [4/6] could not stage $F - nothing placed"
PLACING=1
mv -f "$STG" "$ROOT/finance/$F" || restore "the rename of $F"; [ "$(m5 "$ROOT/finance/$F")" = "$TO" ] || restore "the read back of $F"
T0=$(date +%s); restart || restore "a restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200 8106 /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback" | head -3)
[ -z "$bad" ] || restore "a service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/6] $F placed (backup .bak_S1263_$FROM), read back at its TO pin; clinic-finance restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
LR=$( (cd "$ROOT/finance" && PC_KITS_ROOT="$PCK" PYTHONPYCACHEPREFIX="$SCR/pyc" "$VPY" -W ignore -B -c "
import sqlite3, pc_kits as K
c = sqlite3.connect('file:$LIVE_DB?mode=ro', uri=True, timeout=30)
K._db = lambda: c
p = K._s1263_payload()
print('LOADED', callable(getattr(K, '_s1263_html', None)))
for pc in ('medical', 'reception', 'manojz'):
    print('LIVE', pc, '|', K._s1263_line(pc, p)[:220])
info = K.kit_info('medical')
print('LABEL |', K._s1263_kit_label('medical', info) if info else 'no whole kit')" 2>&1) )
echo "$LR" | grep -q "^LOADED True" || restore "the placed module does not load: $(echo "$LR" | tail -1 | cut -c1-120)"
echo "$LR" | grep -E "^LIVE|^LABEL" | sed 's/^/   /'
say "[5/6] the placed pc_kits.py loads with S1263; the lines above are what the page says now (read only)"
PLACING=0
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1263.sh"
