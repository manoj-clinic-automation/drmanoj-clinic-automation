#!/bin/bash
# =============================================================================
#  install_S1259_STATIONERY_LAB_ZERO_DEC_SETS.sh · kit S1259 (13-Dec-2026, Scan App session 684) · his word 12:13 IST
#   DATA ONLY in /root/assetapp/assets.db -- no code file, no restart:
#    1 the Lab's own shelf starts afresh at 0 (the earlier shelf counts set aside as 'lab_pre_s1259', kept; one 0 count per Lab item now)
#    2 December's Reception / Sanjeevni / X-ray room sets recorded as issued with NO stock moved (issued by hand before his 13-12 opening stock)
#  [3/6] = the walk on the REAL app (a scratch copy, made-up rows): the step 12 green; no step (the control) >= 5 red; two wrong steps red.
#  One line (keeps running if the window closes; its output also in /root/deploy/S1259_install.log):
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1259kit && \cp -rp /root/deploy/repo/deploy_kits/S1259_STATIONERY_LAB_ZERO_DEC_SETS /tmp/s1259kit && : > /root/deploy/S1259_install.log && (setsid nohup bash /tmp/s1259kit/install_S1259_STATIONERY_LAB_ZERO_DEC_SETS.sh > /root/deploy/S1259_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1259_install.log)
#  (DRY=1 before bash: every gate and the walks; NOTHING written.)
# =============================================================================
set -u
KIT="S1259_STATIONERY_LAB_ZERO_DEC_SETS"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
ADB="${ADB:-$ROOT/assetapp/assets.db}"; A_PORT="${A_PORT:-8030}"
CONTROL_RED_MIN="${CONTROL_RED_MIN:-5}"
YM="${YM:-$(TZ=Asia/Kolkata date +%Y-%m)}"; DAY="${DAY:-$(TZ=Asia/Kolkata date +%F)}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1259_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
BAK="$ADB.bak_S1259_$STAMP"
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
apy() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 900 "$APY" -u -W ignore -B "$@" 2>&1); }
step() { apy "$KDIR/step_s1259.py" "$ADB" "$@"; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - taking the change back"
  step undo | sed 's/^/   /'; say "   Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
walk() { apy "$KDIR/walk_s1259_app.py" --live "$ROOT/assetapp" --shared "$ROOT/shared" --step "$KDIR/step_s1259.py" --mode "$1"; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
[ -s "$ADB" ] || { say "!! [1/6] assets.db is not there - nothing installed. Tell Claude."; exit 1; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
NOW=$(step check | tail -1); echo "$NOW" | grep -q "^STATE " || { say "!! [1/6] the stationery tables could not be read: $(echo "$NOW" | cut -c1-140) - nothing installed"; exit 1; }
if echo "$NOW" | grep -q "marker=yes"; then say "$KIT: ALREADY INSTALLED ($NOW)"; exit 0; fi
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock ($NOW)"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for f in step_s1259.py walk_s1259_app.py; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile - nothing installed"; done
say "[2/6] the data step and the walk compile; today: $NOW"
WK=$(walk kit); FK=$(echo "$WK" | awk '/^FAILS /{print $2}' | tail -1)
[ "${FK:-x}" = 0 ] || { echo "$WK" | grep -E "^RED|Traceback|Error" | head -8 | cut -c1-220; stop "!! [3/6] the walk with the step: ${FK:-?} red - nothing installed. Send a photo of this screen to Claude."; }
FO=$(walk none | awk '/^FAILS /{print $2}' | tail -1)
[ "${FO:-0}" -ge "$CONTROL_RED_MIN" ] || stop "!! [3/6] the control: no step fails ${FO:-?} (at least $CONTROL_RED_MIN expected) - nothing installed"
MR=""; nred=0; for m in m1 m2; do F=$(walk $m | awk '/^FAILS /{print $2}' | tail -1); MR="$MR $m:$F"; [ "${F:-0}" -ge 1 ] && nred=$((nred+1)); done
[ "$nred" = 2 ] || stop "!! [3/6] only $nred of 2 wrong steps went red ($MR) - nothing installed"
say "[3/6] the walk on the real app: $(echo "$WK" | awk '/^FAILS /{print $4}' | tail -1) green with the step; no step (the control) $FO red; wrong steps$MR red"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walks green; NOTHING written"; exit 0; fi
a0=$(hz "$A_PORT" /healthz); [ "$a0" = 200 ] || stop "!! [4/6] before the install scan app healthz $a0 - nothing installed"
(cd /tmp && "$APY" -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$ADB" "$BAK" >/dev/null 2>&1) && [ -s "$BAK" ] || stop "!! [4/6] could not back up assets.db - nothing placed"
PLACING=1
P=$(step apply --ym "$YM" --day "$DAY")
echo "$P" | grep -q "^APPLIED" || { PLACING=0; stop "!! [4/6] the step did not write ($(echo "$P" | head -1 | cut -c1-140)) - nothing placed"; }
RB=$(step check | tail -1); echo "$RB" | grep -q "marker=yes lab_counts=" || restore "the read back"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(hz "$A_PORT" /healthz); [ "$c1" = 200 ] || restore "scan app healthz $c1 after the step"
say "[4/6] $(echo "$P" | head -1); assets.db backed up first ($BAK); scan app $c1; no restart needed"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
LR=$( (cd "$ROOT/assetapp" && PYTHONPYCACHEPREFIX="$SCR/pyc" ASSETS_DB="$ADB" timeout 120 "$APY" -W ignore -B -c "
import sys, sqlite3, datetime
sys.path.insert(0, '.')
import stationery as ST
ST.TODAY = datetime.date.fromisoformat(sys.argv[2])
c = sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); c.row_factory = sqlite3.Row
v = ST.s1215_sets(c, sys.argv[2][:7]); sh = ST.s1215_lab_shelf(c)
sets = ['%s %s' % (s['word'], ('issued ' + s['issued']) if s['issued'] else 'not issued') for s in v['sets']]
lab = ['%s %s' % (r['name'], ST._s1214_n(r['count']) if r['count'] is not None else '-') for r in sh['rows']]
bad = [s for s in v['sets'] if s['lines'] and not s['issued']] + [r for r in sh['rows'] if r['count'] != 0 or r['used'] is not None]
print('LIVE', 'OK' if not bad else 'RED', '|', ' . '.join(sets), '|', ' . '.join(lab))
" "$ADB" "$DAY" 2>&1) )
echo "$LR" | grep -q "^LIVE OK" || restore "the live read: $(echo "$LR" | tail -1 | cut -c1-160)"
say "[5/6] the pages now read -- the monthly sets: $(echo "$LR" | awk -F'|' '{print $2}')"
say "      the Lab shelf (count 0, 'used last month' starts again from the next count): $(echo "$LR" | awk -F'|' '{print $3}')"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1259.sh"
