#!/bin/bash
# =============================================================================
#  install_S1212_SPINE_SUPERSEDED_WITNESS.sh · kit S1212 (10-Dec-2026, Sanjeevni session 670) · F-2105
#   The spine's gate has been red since 09:50 IST 10-Dec: Marg renumbered L.K. Drug House's purchase return 11 (25-Nov, Rs 116) to
#   8660; the older November (09-Dec 20:37) and December (05-Dec) item exports still print 11, no longer tie to a RETURN bill, fail
#   the returns witness -- and the gate counted them although a later export is the authority for every day they hold.
#   finance/spine/spine_build.py 402a4d7a -> 2df1d361: ONE block -- a refused item export that is the authority for NO day is
#   listed for information; a refused export that is still the authority for some day blocks exactly as before. No table, no
#   setting, no service restart (the cron builds the spine every 10 min, 08-23; the services use only spine_build's helpers).
#  [3/6] = the walk on copies of the live evidence store + finance.db: A the store passes · B the control (the 09-Dec November
#          export made the authority again) stays RED · C the store before 10-Dec 09:35 builds the SAME spine with the old file and
#          the new (digest) · D L.K. 8660 is in the spine as a RETURN, bill 11 is not · E the witness line names what it no longer
#          counts. The old file must fail A, D, E (the control); three mutants, each red.
#  [5/6] = the spine built once, live, exactly as the cron builds it (the same lock): the gate passes and the state file says so.
#  One line (keeps running if the window closes; its output also in /root/deploy/S1212_install.log):
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1212kit && \cp -rp /root/deploy/repo/deploy_kits/S1212_SPINE_SUPERSEDED_WITNESS /tmp/s1212kit && : > /root/deploy/S1212_install.log && (setsid nohup bash /tmp/s1212kit/install_S1212_SPINE_SUPERSEDED_WITNESS.sh > /root/deploy/S1212_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1212_install.log)
#  (DRY=1 before bash: every gate, the walk, the control and the mutants on copies; NOTHING written.)
# =============================================================================
set -u
KIT="S1212_SPINE_SUPERSEDED_WITNESS"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SPLOCK="${SPLOCK:-/tmp/spine.lock}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"; SP="$ROOT/finance/spine"
N="finance/spine/spine_build.py"; FROM="402a4d7a"
CONTROL_RED_MIN="${CONTROL_RED_MIN:-3}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1212_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
TO="$(awk -v f="$N" '$2==f{print $1}' "$KDIR/TO_PINS.md5")"
say() { echo "$@"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
STG="$SP/.spine_build.py.s1212"
on_exit() { rm -f "$STG"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  ROOT="$ROOT" bash "$KDIR/undo_s1212.sh" 2>&1 | sed 's/^/   /'
  say "   spine_build.py $( [ "$(m5 "$ROOT/$N" | cut -c1-8)" = "$FROM" ] && echo "back at $FROM" || echo 'NOT BACK'). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { (cd /tmp && "$VPY" -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null 2>&1); [ -s "$2" ]; }
layout() { mkdir -p "$1"; \cp -p "$SP"/*.py "$SP"/*.json "$1/" 2>/dev/null; }
pyr() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" PYTHONHASHSEED=0 TZ=Asia/Kolkata timeout 1200 "$VPY" -u -W ignore -B "$@" 2>&1); }
walk() { pyr "$KDIR/walk_s1212.py" "$1" "$SCR/store" "$SCR/w.db" "$SCR/w_$(basename "$1")"; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
[ "$(m5 "$KDIR/to/spine_build.py")" = "$TO" ] || { say "!! [1/6] the kit's spine_build.py is not at its TO pin - nothing installed"; exit 1; }
if [ "$(m5 "$ROOT/$N")" = "$TO" ]; then say "$KIT: ALREADY INSTALLED - spine_build.py at its TO pin ${TO:0:8}."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
[ -s "$ROOT/$N" ] || stop "!! [2/6] $ROOT/$N is not there - STOP, nothing installed."
[ "$(m5 "$ROOT/$N" | cut -c1-8)" = "$FROM" ] || stop "!! [2/6] $ROOT/$N is $(m5 "$ROOT/$N" | cut -c1-8), not $FROM - changed after this kit was built. STOP, nothing installed. Tell Claude."
for p in "$APY" "$VPY"; do for f in to/spine_build.py walk_s1212.py mutate_s1212.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$p" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $p - nothing installed"; done; done
[ -s "$LIVE_DB" ] && [ -d "$SP/readings" ] || stop "!! [2/6] finance.db or the spine's evidence store is not there - nothing installed. Tell Claude."
say "[2/6] spine_build.py read at its pin $FROM; the kit compiles on both pythons"
layout "$SCR/old"; layout "$SCR/new"; \cp -p "$KDIR/to/spine_build.py" "$SCR/new/"
\cp -rp "$SP/readings" "$SCR/store" && copydb "$LIVE_DB" "$SCR/w.db" || stop "!! [3/6] no copy of the evidence store or of finance.db - nothing installed"
WO=$(walk "$SCR/old"); WN=$(walk "$SCR/new")
FO=$(echo "$WO" | awk '/^FAILS /{print $2}' | tail -1); FN=$(echo "$WN" | awk '/^FAILS /{print $2}' | tail -1)
DO=$(echo "$WO" | awk '/^DIGEST_C /{print $2}'); DN=$(echo "$WN" | awk '/^DIGEST_C /{print $2}')
[ "${FN:-x}" = 0 ] || { echo "$WN" | grep -E "^FAIL" | head -6 | cut -c1-220; stop "!! [3/6] the walk on the new file: ${FN:-?} case(s) red - nothing installed. Send a photo of this screen to Claude."; }
[ "${FO:-0}" -ge "$CONTROL_RED_MIN" ] || stop "!! [3/6] the control: the old file fails ${FO:-?} cases (at least $CONTROL_RED_MIN expected) - nothing installed"
[ -n "$DO" ] && [ "$DO" != "-" ] && [ "$DO" = "$DN" ] || stop "!! [3/6] the store before 10-Dec 09:35: the old file and the new built different spines ($DO / $DN) - nothing installed. Send a photo of this screen to Claude."
MUTS="${MUTANTS:-m1 m2 m3}"; NMUT=$(echo $MUTS | wc -w)          # MUTANTS: the rehearsal on a made-up root only
MR=""; nred=0; for m in $MUTS; do rm -rf "$SCR/$m"; \cp -rp "$SCR/new" "$SCR/$m"; pyr "$KDIR/mutate_s1212.py" "$SCR/$m" $m >/dev/null || stop "!! [3/6] mutant $m could not be made - nothing installed"
  F=$(walk "$SCR/$m" | awk '/^FAILS /{print $2}' | tail -1); MR="$MR $m:$F"; [ "${F:-0}" -ge 1 ] && nred=$((nred+1)); rm -rf "$SCR/$m"; done
[ "$nred" = "$NMUT" ] && [ "$NMUT" -ge 1 ] || stop "!! [3/6] the control: only $nred of $NMUT mutants went red ($MR) - nothing installed"
rm -rf "$SCR/store" "$SCR/w.db"
say "[3/6] the walk: new 5/5 green, the old file $FO red (the control); mutants$MR all red; the spine before 10-Dec 09:35 identical old vs new (${DN:0:8})"
echo "$WN" | grep -E "^PASS (B|D)" | sed 's/^/      /' | cut -c1-200
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk, the control and the mutants green; NOTHING written"; exit 0; fi
\cp -p "$ROOT/$N" "$ROOT/$N.bak_S1212_$FROM" && [ "$(m5 "$ROOT/$N.bak_S1212_$FROM" | cut -c1-8)" = "$FROM" ] || stop "!! [4/6] could not back up spine_build.py - nothing placed"
{ cat "$KDIR/to/spine_build.py" > "$STG" && chmod --reference="$ROOT/$N" "$STG" 2>/dev/null; chown --reference="$ROOT/$N" "$STG" 2>/dev/null; [ "$(m5 "$STG")" = "$TO" ]; } || stop "!! [4/6] could not stage spine_build.py - nothing placed"
PLACING=1
mv -f "$STG" "$ROOT/$N" || restore "the rename"; [ "$(m5 "$ROOT/$N")" = "$TO" ] || restore "the read back"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
say "[4/6] spine_build.py placed (backup .bak_S1212_$FROM), read back at ${TO:0:8}"
T1=$(date +%s)
(cd "$SP" && flock -w 900 "$SPLOCK" "$VPY" -B spine_build.py --readings readings --out spine.db --finance-db "$LIVE_DB" >> "$SP/spine.log" 2>&1); RC=$?
ST=$("$VPY" -c "import json,sys; s=json.load(open(sys.argv[1])); print(s.get('passed'), s.get('gate'), s.get('at','')[:16].replace('T',' '))" "$SP/spine_state.json" 2>/dev/null)
AT_OK=$("$VPY" -c "import os,sys; print(int(os.path.getmtime(sys.argv[1]) >= int(sys.argv[2])))" "$SP/spine_state.json" "$T1" 2>/dev/null)
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
[ "$RC" = 0 ] && [ "${ST%% *}" = True ] && [ "$AT_OK" = 1 ] || restore "the spine built live: exit $RC, state '$ST'"
say "[5/6] the spine built live under the cron's own lock: gate ${ST#* } -- passed"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1212.sh"
