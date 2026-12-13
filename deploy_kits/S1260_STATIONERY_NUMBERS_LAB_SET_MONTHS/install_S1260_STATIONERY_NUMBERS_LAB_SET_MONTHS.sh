#!/bin/bash
# =============================================================================
#  install_S1260_STATIONERY_NUMBERS_LAB_SET_MONTHS.sh · kit S1260 (13-Dec-2026, Scan App session 684) · his word 12:35 IST
#   /root/assetapp/stationery.py 3b04e767 -> 53aaeb25 (ONE appended block, rebuilt here from the box's own bytes) + a data step:
#    1 numbered items: Remaining = the unused numbers of the books entered (a spare book numbered below the one in use counts); a books line
#    2 his number ranges entered (OPD, X-ray, Physio -- a new numbered item --, Lab booking slip, NK receipt book)
#    3 the Lab (NK) gets a monthly set; any set can be issued for 1-6 months in one tap (each month voided on its own)
#  One line (keeps running if the window closes; its output also in /root/deploy/S1260_install.log):
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1260kit && \cp -rp /root/deploy/repo/deploy_kits/S1260_STATIONERY_NUMBERS_LAB_SET_MONTHS /tmp/s1260kit && : > /root/deploy/S1260_install.log && (setsid nohup bash /tmp/s1260kit/install_S1260_STATIONERY_NUMBERS_LAB_SET_MONTHS.sh > /root/deploy/S1260_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1260_install.log)
#  (DRY=1 before bash: every gate and the walks; NOTHING written.)
# =============================================================================
set -u
KIT="S1260_STATIONERY_NUMBERS_LAB_SET_MONTHS"
FROM="3b04e7674d998f5839740344c0912f63"; TO="53aaeb25b7b48ccf8771a60834cf6a48"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
ADB="${ADB:-$ROOT/assetapp/assets.db}"; LF="$ROOT/assetapp/stationery.py"
CONTROL_RED_MIN="${CONTROL_RED_MIN:-8}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1260_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; DATA=0
BAK="$LF.bak_S1260_${FROM:0:8}"; DBB="$ADB.bak_S1260_$STAMP"; STG="$ROOT/assetapp/.stationery.py.s1260"
say() { echo "$@"; }
m5() { md5sum "$1" 2>/dev/null | cut -d' ' -f1; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
alog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$ASVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$STG"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
apy() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 900 "$APY" -u -W ignore -B "$@" 2>&1); }
step() { apy "$KDIR/step_s1260.py" "$ADB" "$@"; }
walk() { apy "$KDIR/walk_s1260_app.py" --live "$ROOT/assetapp" --shared "$ROOT/shared" --files "$1" --step "$KDIR/step_s1260.py" --mode "$2"; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  [ "$DATA" = 1 ] && step undo | head -1 | sed 's/^/   data step: /'
  [ -f "$BAK" ] && \cp -p "$BAK" "$LF"; "$SYSTEMCTL" restart "$ASVC" || true
  say "   stationery.py $(m5 "$LF" | cut -c1-8) (expected ${FROM:0:8}); scan app $(wait200 "$A_PORT" /healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
[ "$(m5 "$KDIR/stationery.py")" = "$TO" ] || { say "!! [1/6] the kit's stationery.py is not at its TO pin - nothing installed"; exit 1; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
LIVE=$(m5 "$LF"); NOW=$(step check | tail -1)
if [ "$LIVE" = "$TO" ] && echo "$NOW" | grep -q "marker=yes"; then say "$KIT: ALREADY INSTALLED ($NOW)"; exit 0; fi
[ "$LIVE" = "$FROM" ] || [ "$LIVE" = "$TO" ] || stop "!! [1/6] $LF is ${LIVE:0:8}, expected ${FROM:0:8} - changed after this kit was built. STOP, nothing installed. Tell Claude."
echo "$NOW" | grep -q "^STATE " || stop "!! [1/6] the stationery tables could not be read: $(echo "$NOW" | cut -c1-140) - nothing installed"
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock ($NOW)"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
mkdir -p "$SCR/from" "$SCR/to"
if [ "$LIVE" = "$FROM" ]; then \cp -p "$LF" "$SCR/from/" && apy "$KDIR/make_s1260.py" "$SCR/from" "$SCR/to" "$KDIR/block_s1260.py" | grep -q REBUILT \
  && cmp -s "$SCR/to/stationery.py" "$KDIR/stationery.py" || stop "!! [2/6] the rebuild from the box's own stationery.py does not match the kit's - nothing installed"
else \cp -p "$KDIR/stationery.py" "$SCR/to/"; [ -f "$BAK" ] && \cp -p "$BAK" "$SCR/from/stationery.py"; fi
for f in stationery.py step_s1260.py walk_s1260_app.py; do src="$KDIR/$f"; [ "$f" = stationery.py ] && src="$SCR/to/$f"
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$src" || stop "!! [2/6] $f does not compile - nothing installed"; done
say "[2/6] stationery.py ${LIVE:0:8}: the kit's file rebuilt from the box's own bytes and equal; everything compiles; today: $NOW"
WK=$(walk "$SCR/to" kit); FK=$(echo "$WK" | awk '/^FAILS /{print $2}' | tail -1)
[ "${FK:-x}" = 0 ] || { echo "$WK" | grep -E "^RED|Traceback|Error" | head -8 | cut -c1-220; stop "!! [3/6] the walk with the new file: ${FK:-?} red - nothing installed. Send a photo of this screen to Claude."; }
if [ -f "$SCR/from/stationery.py" ]; then FO=$(walk "$SCR/from" control | awk '/^FAILS /{print $2}' | tail -1)
  [ "${FO:-0}" -ge "$CONTROL_RED_MIN" ] || stop "!! [3/6] the control (the old file) fails ${FO:-?} (at least $CONTROL_RED_MIN expected) - nothing installed"
else FO="(old file already replaced)"; fi
say "[3/6] the walk on the real app: $(echo "$WK" | awk '/^FAILS /{print $4}' | tail -1) green with the new file; the old file (the control) $FO red"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walks green; NOTHING written"; exit 0; fi
a0=$(hz "$A_PORT" /healthz); [ "$a0" = 200 ] || stop "!! [4/6] before the install scan app healthz $a0 - nothing installed"
if [ "$LIVE" = "$FROM" ]; then { \cp -p "$LF" "$BAK" && [ "$(m5 "$BAK")" = "$FROM" ]; } || stop "!! [4/6] could not write the backup of stationery.py - nothing placed"; fi
apy -c "
import sqlite3, sys
s = sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True, timeout=30); d = sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()
print('ok')" "$ADB" "$DBB" | grep -qx ok || stop "!! [4/6] could not back up the database - nothing placed"
PLACING=1
if [ "$LIVE" = "$FROM" ]; then
  { cat "$KDIR/stationery.py" > "$STG" && chmod --reference="$LF" "$STG" 2>/dev/null; chown --reference="$LF" "$STG" 2>/dev/null; [ "$(m5 "$STG")" = "$TO" ]; } || restore "staging the file"
  mv -f "$STG" "$LF" && [ "$(m5 "$LF")" = "$TO" ] || restore "the read back of stationery.py"; fi
EN=$(cd "$ROOT/assetapp" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$APY" -W ignore -B -c "import stationery as s; print('loads:', s.S1260, s.S1260_TPL_OK)" 2>&1 | tail -1)
[ "$EN" = "loads: S1260 True" ] || restore "the new file does not load: $EN"
T0=$(date +%s); "$SYSTEMCTL" restart "$ASVC" || restore "the restart of $ASVC"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c2=$(wait200 "$A_PORT" /healthz); [ "$c2" = 200 ] || restore "scan app healthz $c2 after the restart"
sleep "${NAP:-3}"; bad=$(alog | awk '/Starting gunicorn/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}' | grep -iE "NOT mounted|NOT opened|Traceback|S1260" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/6] stationery.py placed ${TO:0:8} (backup $BAK; the database copied first to $DBB); $ASVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c2, the log clean"
P=$(step apply); DATA=1
echo "$P" | grep -q "^APPLIED" || { DATA=0; restore "the data step: $(echo "$P" | head -1 | cut -c1-140)"; }
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
LR=$( (cd "$ROOT/assetapp" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$APY" -W ignore -B -c "
import sys, sqlite3, datetime
sys.path.insert(0, '.')
import stationery as ST
c = sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); c.row_factory = sqlite3.Row
sl = ST.s1214_slips(ST._today()); out = []
for name, ser in (('OPD slip', 'opd'), ('X-ray / procedure slip', 'xp'), ('Physio slip', None), ('Booking slip', None), ('Receipt book — NK', None)):
    r = c.execute('SELECT id FROM stationery_item WHERE name=? AND active=1', (name,)).fetchone()
    row = {'id': r['id'], 'now': sl.get(ser, (None, None))[0] if ser else None, 'used': None, 'low': None, 'rem': None}
    ST.s1260_books(c, [row])
    out.append('%s: %s%s' % (name, row.get('books') or '-', (' -> remaining %s' % ST._grp(row['rem'])) if row.get('rem') is not None else ''))
print('LIVE OK' if all(not x.endswith(': -') for x in out) else 'LIVE RED: ' + ' || '.join(out))
for x in out: print('      ' + x)
" "$ADB" 2>&1) )
echo "$LR" | head -1 | grep -q "^LIVE OK" || restore "the live read: $(echo "$LR" | head -1 | cut -c1-160)"
PLACING=0
say "[5/6] $(echo "$P" | head -1); the numbered items now read:"
echo "$LR" | sed -n '2,$p'
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash $KDIR/undo_s1260.sh"
