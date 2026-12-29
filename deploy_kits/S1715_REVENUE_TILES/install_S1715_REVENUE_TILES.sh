#!/bin/bash
# =============================================================================
#  install_S1715_REVENUE_TILES.sh . kit S1715 (29-Dec-2026, the parent, session 812) . his 17:37: the clinic and pathology revenue tiles
#   in his Accounts & month-end folder. Two tiles at its end, his login alone: 'Clinic revenue' -> /finance/clinic/revenue and
#   'NK revenue' -> /finance/lab/month. Every other login's home unchanged; tile_grants.json untouched.
#  File: /root/portal/portal.py (one appended block, S1575's shape). No data step. About a minute; restarts clinic-portal once.
#  One word from the phone:  publish S1715   (DRY=1 before bash: gates and walk only.)
#  Undo: bash /root/deploy/repo/deploy_kits/S1715_REVENUE_TILES/undo_s1715.sh
# =============================================================================
KIT="S1715_REVENUE_TILES"; F="portal.py"; FROM="5eb6d834"
VPY="${VPY:-/root/wa/venv/bin/python3}"; CONTROL_RED_MIN="${CONTROL_RED_MIN:-2}"
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; PD="$ROOT/portal"; WD="$ROOT/wa"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; PSVC="${PSVC:-clinic-portal}"; PPORT="${PPORT:-8099}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1715_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
TO="$(awk '$2=="portal/portal.py"{print $1}' "$KDIR/TO_PINS.md5")"
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$PSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$PD/.$F.s1715"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  ROOT="$ROOT" SYSTEMCTL="$SYSTEMCTL" NORESTART=1 bash "$KDIR/undo_s1715.sh" 2>&1 | sed 's/^/   /'
  "$SYSTEMCTL" restart "$PSVC" || true
  say "   portal.py $( [ "$(m5 "$PD/$F" | cut -c1-8)" = "$FROM" ] && echo back || echo 'NOT BACK'); restarted: portal $(wait200 "$PPORT" /portal/health). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
layp() { mkdir -p "$1/portal" "$1/wa"; \cp -p "$PD"/*.py "$PD"/*.html "$PD"/*.js "$PD/tile_grants.json" "$1/portal/" 2>/dev/null; \cp -p "$WD"/*.py "$1/wa/" 2>/dev/null
         rm -f "$1/portal/portal_config.py" "$1/portal/clinic_users.json" "$1/portal/signin_log.db"; }
pyw() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata nice -n 10 timeout 600 "$VPY" -B -W ignore "$KDIR/walk_s1715p.py" "$@" 2>&1); }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/5] KIT_ID.txt names another kit - nothing installed"; exit 1; }
[ "$(m5 "$KDIR/to/$F")" = "$TO" ] || { say "!! [1/5] the kit's portal.py is not at its TO pin - nothing installed"; exit 1; }
[ "$(m5 "$PD/$F")" = "$TO" ] && { say "$KIT: ALREADY INSTALLED - portal.py at its TO pin."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/5] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/5] kit gates green; the build lock taken by $KIT"
else say "!! [1/5] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
[ "$(m5 "$PD/$F" | cut -c1-8)" = "$FROM" ] || stop "!! [2/5] portal.py is $(m5 "$PD/$F" | cut -c1-8), not $FROM - changed after this kit was built. STOP, nothing installed. Tell Claude."
PYTHONPYCACHEPREFIX="$SCR/pyc" "$VPY" -W ignore -m py_compile "$KDIR/to/$F" || stop "!! [2/5] portal.py does not compile on $VPY - nothing installed"
PYTHONPYCACHEPREFIX="$SCR/pyc" "$VPY" -W ignore -m py_compile "$KDIR/walk_s1715p.py" || stop "!! [2/5] the walk does not compile - nothing installed"
say "[2/5] the live portal.py read at $FROM; the kit compiles on $VPY"
layp "$SCR/pnew"; layp "$SCR/pref"; \cp -p "$KDIR/to/$F" "$SCR/pnew/portal/"
say "[3/5] the walk: the real portal on copies, made-up logins (a minute; nothing live is touched) ..."
WN=$(pyw "$SCR/pnew" "$SCR/pref" "$SCR/wn"); WO=$(pyw "$SCR/pref" "$SCR/pref" "$SCR/wo")
echo "$WN" | grep -q "^RESULT S1715P 8/8$" || { echo "$WN" | grep -E "FAIL|HALF|Error" | head -6 | cut -c1-220; stop "!! [3/5] the walk on the new portal.py is not 8/8 - nothing installed. Send a photo of this screen to Claude."; }
RO=$(echo "$WO" | grep -c "^FAIL")
[ "${RO:-0}" -ge "$CONTROL_RED_MIN" ] || stop "!! [3/5] the control: the live portal.py fails ${RO:-?} checks (at least $CONTROL_RED_MIN expected) - nothing installed"
say "[3/5] the walk: new 8/8 green (the two tiles at the end of his Accounts & month-end folder, every other login byte for byte as today, tile_grants untouched), the live file $RO red (the control)"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
p0=$(hz "$PPORT" /portal/health); [ "$p0" = 200 ] || stop "!! [4/5] before the install portal $p0 - nothing installed"
\cp -p "$PD/$F" "$PD/$F.bak_S1715_$FROM" && [ "$(m5 "$PD/$F.bak_S1715_$FROM" | cut -c1-8)" = "$FROM" ] || stop "!! [4/5] could not back up portal.py - nothing placed"
STG="$PD/.$F.s1715"; { cat "$KDIR/to/$F" > "$STG" && chmod --reference="$PD/$F" "$STG" 2>/dev/null; chown --reference="$PD/$F" "$STG" 2>/dev/null; [ "$(m5 "$STG")" = "$TO" ]; } || stop "!! [4/5] could not stage portal.py - nothing placed"
PLACING=1
mv -f "$STG" "$PD/$F" || restore "the rename"; [ "$(m5 "$PD/$F")" = "$TO" ] || restore "the read back"
T0=$(date +%s); "$SYSTEMCTL" restart "$PSVC" || restore "a restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/5]"
c1=$(wait200 "$PPORT" /portal/health); [ "$c1" = 200 ] || restore "portal health $c1 after the restart"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback|S1715" | head -3)
[ -z "$bad" ] || restore "the portal's log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/5] portal.py placed (backup portal.py.bak_S1715_$FROM), read back at its TO pin; clinic-portal restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (portal $c1); the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/5]"
grep -q "^S1715_TILES = (" "$PD/$F" || restore "the read in place: no S1715 block"
h=$(hz "$PPORT" /portal); case "$h" in 404|000|5*) restore "/portal answers $h";; esac
PLACING=0
say "[5/5] the installed file carries S1715 . /portal answers a visitor with no login ($h)"
say "$KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Your Accounts & month-end folder now ends with Clinic revenue and NK revenue. Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1715.sh"
