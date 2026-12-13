#!/bin/bash
# =============================================================================
#  install_S1254_AMIR_STEPS_V1.sh · kit S1254 (13-Dec-2026, Sanjeevni session 681) · his "ok build" 10:05 IST on mock-up YUW2TsQBPwgG71c3sLrhNV
#   Amir's steps: each opens with its own work. The Marg sudhar card on step 3 only (one-time jobs first, then the batch vouchers as PAIRS
#   with one button each, then the rest); one red line to it on the other steps; the returns-awaiting-credit-note lines off his pages; the
#   month's pack and the NEFT sheet on Band, folded; the STOCK ISSUE card says 'aaj ki' and its waiting days; Bill entry shows the
#   'gayab' card and a "Marg mein pehle se hai" button per scan; Band lists what is undone with "Pehle poora karein" / "Jaisa hai waisa
#   band karein"; Amir's stock page puts the open work first when the rest is finished, and #rest scrolls.
#   NEEDS kit S1253_SCAN_LINK_GAYAB installed first (scan_gayab.py).
#   finance/amir_day.py      eb0984f0 -> TO : one block appended.
#   finance/expiry_watch.py  87fe4b70 -> TO : one block before __main__.
#   finance/stock_amir.html  72034c2e -> TO : one counted edit in render().
#  [3/6] = the walk (12 cases over a copy of the live finance.db) on the old files (the control) and the new; nine mutants, each red.
#  One line (keeps running if the window closes; its output also in /root/deploy/S1254_install.log):
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1254kit && \cp -rp /root/deploy/repo/deploy_kits/S1254_AMIR_STEPS_V1 /tmp/s1254kit && : > /root/deploy/S1254_install.log && (setsid nohup bash /tmp/s1254kit/install_S1254_AMIR_STEPS_V1.sh > /root/deploy/S1254_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1254_install.log)
#  (DRY=1 before bash: every gate, the walk, the control and the mutants on copies; NOTHING written.)
# =============================================================================
set -u
KIT="S1254_AMIR_STEPS_V1"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVCS=(clinic-finance)
FILES=(amir_day.py expiry_watch.py stock_amir.html)
declare -A FROM=([amir_day.py]=eb0984f0 [expiry_watch.py]=87fe4b70 [stock_amir.html]=72034c2e)
CONTROL_RED_MIN="${CONTROL_RED_MIN:-9}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1254_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_pin() { awk -v f="finance/$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else for s in "${SVCS[@]}"; do journalctl -u "$s" --since "@$T0" --no-pager 2>/dev/null; done; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
restart() { for s in "${SVCS[@]}"; do "$SYSTEMCTL" restart "$s" || return 1; done; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { for f in "${FILES[@]}"; do rm -f "$ROOT/finance/.$f.s1254"; done; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  ROOT="$ROOT" SYSTEMCTL="$SYSTEMCTL" NORESTART=1 bash "$KDIR/undo_s1254.sh" 2>&1 | sed 's/^/   /'
  restart || true
  say "   amir_day.py $( [ "$(m5 "$ROOT/finance/amir_day.py" | cut -c1-8)" = eb0984f0 ] && echo back || echo 'NOT BACK') . expiry_watch.py $( [ "$(m5 "$ROOT/finance/expiry_watch.py" | cut -c1-8)" = 87fe4b70 ] && echo back || echo 'NOT BACK') . stock_amir.html $( [ "$(m5 "$ROOT/finance/stock_amir.html" | cut -c1-8)" = 72034c2e ] && echo back || echo 'NOT BACK'); restarted: finance $(wait200 8106 /finance/healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { (cd /tmp && "$VPY" -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null 2>&1); [ -s "$2" ]; }
layout() { mkdir -p "$1"; \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.json "$ROOT"/finance/*.html "$1/" 2>/dev/null; rm -rf "$1/_off"; }
pyr() { (cd /tmp && PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" PYTHONHASHSEED=0 TZ=Asia/Kolkata timeout 600 "$VPY" -u -W ignore -B "$@" 2>&1); }
walk() { \cp -p "$SCR/w.db" "$SCR/w_$(basename "$1").db" && pyr "$KDIR/walk_s1254.py" "$1" "$SCR/w_$(basename "$1").db"; rm -f "$SCR/w_$(basename "$1").db"; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for f in "${FILES[@]}"; do [ "$(m5 "$KDIR/to/$f")" = "$(to_pin "$f")" ] || { say "!! [1/6] the kit's $f is not at its TO pin - nothing installed"; exit 1; }; done
all=1; for f in "${FILES[@]}"; do [ "$(m5 "$ROOT/finance/$f")" = "$(to_pin "$f")" ] || all=0; done
if [ "$all" = 1 ]; then say "$KIT: ALREADY INSTALLED - all three files at their TO pins."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for f in amir_day.py expiry_watch.py stock_amir.html; do
  [ -s "$ROOT/finance/$f" ] || stop "!! [2/6] $ROOT/finance/$f is not there - STOP, nothing installed."
  [ "$(m5 "$ROOT/finance/$f" | cut -c1-8)" = "${FROM[$f]}" ] || stop "!! [2/6] $f is $(m5 "$ROOT/finance/$f" | cut -c1-8), not ${FROM[$f]} - changed after this kit was built. STOP, nothing installed. Tell Claude."
done
[ "$(m5 "$ROOT/finance/scan_gayab.py" | cut -c1-8)" = 206891a1 ] || stop "!! [2/6] kit S1253 is not installed (scan_gayab.py) - install it first. Nothing installed."
for p in "$APY" "$VPY"; do for f in to/amir_day.py to/expiry_watch.py walk_s1254.py mutate_s1254.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$p" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $p - nothing installed"; done; done
[ -s "$LIVE_DB" ] || stop "!! [2/6] finance.db is not there - nothing installed. Tell Claude."
say "[2/6] the three files read at their pins; S1253 in place; the kit compiles on both pythons"
layout "$SCR/old"; layout "$SCR/new"; for f in "${FILES[@]}"; do \cp -p "$KDIR/to/$f" "$SCR/new/"; done
copydb "$LIVE_DB" "$SCR/w.db" || stop "!! [3/6] no copy of finance.db - nothing installed"
WN=$(walk "$SCR/new"); WO=$(walk "$SCR/old")
FN=$(echo "$WN" | awk '/^FAILS /{print $2}' | tail -1); FO=$(echo "$WO" | awk '/^FAILS /{print $2}' | tail -1)
[ "${FN:-x}" = 0 ] || { echo "$WN" | grep -E "^FAIL|Traceback|Error" | head -6 | cut -c1-220; stop "!! [3/6] the walk on the new files: ${FN:-?} case(s) red - nothing installed. Send a photo of this screen to Claude."; }
[ "${FO:-0}" -ge "$CONTROL_RED_MIN" ] || stop "!! [3/6] the control: the old files fail ${FO:-?} cases (at least $CONTROL_RED_MIN expected) - nothing installed"
MUTS="${MUTANTS:-m1 m2 m3 m4 m5 m6 m7 m8 m9}"; NMUT=$(echo $MUTS | wc -w)
MR=""; nred=0; for m in $MUTS; do rm -rf "${SCR:?}/${m:?}"; \cp -rp "$SCR/new" "$SCR/$m"; pyr "$KDIR/mutate_s1254.py" "$SCR/$m" $m >/dev/null || stop "!! [3/6] mutant $m could not be made - nothing installed"
  F=$(walk "$SCR/$m" | awk '/^FAILS /{print $2}' | tail -1); MR="$MR $m:$F"; [ "${F:-0}" -ge 1 ] && nred=$((nred+1)); rm -rf "${SCR:?}/${m:?}"; done
[ "$nred" = "$NMUT" ] && [ "$NMUT" -ge 1 ] || stop "!! [3/6] the control: only $nred of $NMUT mutants went red ($MR) - nothing installed"
rm -f "$SCR/w.db"
say "[3/6] the walk: new $(echo "$WN" | awk '/^WALK /{print $2}') green, the old files $FO red (the control); mutants$MR all red"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk, the control and the mutants green; NOTHING written"; exit 0; fi
f0=$(hz 8106 /finance/healthz); [ "$f0" = 200 ] || stop "!! [4/6] before the install finance $f0 - nothing installed"
for f in "${FILES[@]}"; do
  \cp -p "$ROOT/finance/$f" "$ROOT/finance/$f.bak_S1254_${FROM[$f]}" && [ "$(m5 "$ROOT/finance/$f.bak_S1254_${FROM[$f]}" | cut -c1-8)" = "${FROM[$f]}" ] || stop "!! [4/6] could not back up $f - nothing placed"
done
for f in "${FILES[@]}"; do STG="$ROOT/finance/.$f.s1254"; REF="$ROOT/finance/$f"
  { cat "$KDIR/to/$f" > "$STG" && chmod --reference="$REF" "$STG" 2>/dev/null; chown --reference="$REF" "$STG" 2>/dev/null; [ "$(m5 "$STG")" = "$(to_pin "$f")" ]; } || stop "!! [4/6] could not stage $f - nothing placed"
done
PLACING=1
for f in stock_amir.html expiry_watch.py amir_day.py; do mv -f "$ROOT/finance/.$f.s1254" "$ROOT/finance/$f" || restore "the rename of $f"; [ "$(m5 "$ROOT/finance/$f")" = "$(to_pin "$f")" ] || restore "the read back of $f"; done
T0=$(date +%s); restart || restore "a restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200 8106 /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback" | head -3)
[ -z "$bad" ] || restore "a service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/6] three files placed (backups .bak_S1254_*), read back at their TO pins; clinic-finance restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
LR=$( (cd "$ROOT/finance" && PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" PYTHONPYCACHEPREFIX="$SCR/pyc" "$VPY" -W ignore -B -c "import amir_day as A, expiry_watch as E; print('LOADED', callable(getattr(A, '_page_before_s1254', None)) and callable(getattr(E, 's1254_tap', None)))" 2>&1) )
echo "$LR" | grep -q "^LOADED True" || restore "the placed modules do not load: $(echo "$LR" | tail -1 | cut -c1-120)"
grep -q 's1254done' "$ROOT/finance/stock_amir.html" || restore "stock_amir.html is not the new one"
say "[5/6] the placed amir_day.py and expiry_watch.py load with S1254; stock_amir.html in place"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1254.sh"
