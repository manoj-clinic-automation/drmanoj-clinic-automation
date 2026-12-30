#!/bin/bash
# =============================================================================
#  install_S1730_EOD_RECEPTION.sh . Sanjeevni, session 819, 30-Dec-2026 -- his 05:26: "how will he print the day statement? reception
#  mobile is one which I want as additional one for this system".  The reception mobile works Darpan's evening sheet and prints its A4
#  sheet to the reception HP laser (Android's print screen, as the order sheets).
#   /root/finance/darpan_eod.py 899bc292 -> TO: the login 'reception' (setting darpan_eod.extra_logins; it holds the porders maker row)
#       works the sheet as staff.  Restarts clinic-finance.
#   /root/portal/portal.py 8d1e609f -> TO (THE PARENT'S, planned_S819_portal_eod_tile): one appended block -- the tile 'din ka hisaab'
#       in the Sanjeevni group of reception's and Darpan's home.  Restarts clinic-portal.
#  Proof: walk_s1730 (the sheet, on a copy of the live finance.db) and walk_s1730p (the real portal on copies, made-up logins); each control red.
# =============================================================================
set -u
KIT="S1730_EOD_RECEPTION"
KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FIN="${FIN:-$ROOT/finance}"; PD="$ROOT/portal"; WD="$ROOT/wa"
FPY="${FPY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"; LIVE_DB="${LIVE_DB:-$FIN/finance.db}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
SVC="${SVC:-clinic-finance}"; PSVC="${PSVC:-clinic-portal}"; PPORT="${PPORT:-8099}"
EOD="darpan_eod.py"; FROM_EOD=899bc292; KAL_PIN=82c674c4; PF="portal.py"; FROM_P=8d1e609f
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1730_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:8106/finance/healthz"; fi; }
phz() { if [ -n "${PHEALTH_CMD:-}" ]; then $PHEALTH_CMD "$1"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$PPORT$1"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 20 -w '%{http_code}' "http://127.0.0.1:8106$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$1" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz); [ "$h" = 200 ] && break; done; echo "$h"; }
pwait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(phz /portal/health); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$FIN/.$EOD.s1730" "$PD/.$PF.s1730"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  ROOT="$ROOT" FIN="$FIN" SYSTEMCTL="$SYSTEMCTL" SVC="$SVC" PSVC="$PSVC" NAP="${NAP:-3}" HEALTH_CMD="${HEALTH_CMD:-}" bash "$KDIR/undo_s1730.sh" 2>&1 | sed 's/^/   /'
  say "   finance $(wait200), portal $(pwait200). Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { (cd /tmp && "$FPY" -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null 2>&1); [ -s "$2" ]; }
layf() { mkdir -p "$1/finance_ui" "$1/spine"; \cp -p "$FIN"/*.py "$FIN"/*.json "$FIN"/*.sql "$FIN"/*.html "$1/" 2>/dev/null
         \cp -p "$FIN"/finance_ui/*.html "$1/finance_ui/" 2>/dev/null; \cp -p "$FIN"/spine/*.py "$FIN"/spine/*.json "$1/spine/" 2>/dev/null; rm -rf "$1/_off" "$1/_cache"; }
layp() { mkdir -p "$1/portal" "$1/wa"; \cp -p "$PD"/*.py "$PD"/*.html "$PD"/*.js "$PD/tile_grants.json" "$1/portal/" 2>/dev/null; \cp -p "$WD"/*.py "$1/wa/" 2>/dev/null
         rm -f "$1/portal/portal_config.py" "$1/portal/clinic_users.json" "$1/portal/signin_log.db"; }
pyf() { (cd /tmp && PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout "${WT:-600}" "$FPY" -W ignore -B "$@" 2>&1); }
pyp() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata nice -n 10 timeout 600 "$VPY" -B -W ignore "$KDIR/walk_s1730p.py" "$@" 2>&1); }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/5] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for x in $EOD $PF; do [ -n "$(to_of $x)" ] && [ "$(m5 "$KDIR/to/$x")" = "$(to_of $x)" ] || { say "!! [1/5] the kit's $x is not at its TO pin - nothing installed"; exit 1; }; done
[ "$(m5 "$FIN/$EOD")" = "$(to_of $EOD)" ] && [ "$(m5 "$PD/$PF")" = "$(to_of $PF)" ] && { say "$KIT: ALREADY INSTALLED."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/5] DRY RUN: kit gates green; no lock"
else for _t in $(seq 1 40); do mkdir "$LOCK" 2>/dev/null && { TOOK_LOCK=1; break; }; sleep "${LOCKNAP:-15}"; done
  [ "$TOOK_LOCK" = 1 ] || { say "!! [1/5] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; }
  echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/5] kit gates green; the build lock taken by $KIT"; fi
[ "$(m5 "$FIN/$EOD" | cut -c1-8)" = "$FROM_EOD" ] || stop "!! [2/5] $FIN/$EOD is $(m5 "$FIN/$EOD" | cut -c1-8), not $FROM_EOD - STOP, nothing installed. Tell Claude."
[ "$(m5 "$FIN/darpan_kal.py" | cut -c1-8)" = "$KAL_PIN" ] || stop "!! [2/5] $FIN/darpan_kal.py is not $KAL_PIN - STOP, nothing installed. Tell Claude."
[ "$(m5 "$PD/$PF" | cut -c1-8)" = "$FROM_P" ] || stop "!! [2/5] $PD/$PF is $(m5 "$PD/$PF" | cut -c1-8), not $FROM_P - changed after this kit was built. STOP, nothing installed. Tell Claude."
[ "$(m5 "$KDIR/was/$EOD")" = "$(m5 "$FIN/$EOD")" ] && [ "$(m5 "$KDIR/was/$PF")" = "$(m5 "$PD/$PF")" ] || stop "!! [2/5] the kit's was/ files are not the live files - nothing installed"
[ -s "$LIVE_DB" ] || stop "!! [2/5] finance.db is not there - nothing installed. Tell Claude."
(cd /tmp && "$FPY" -B -c "import flask") 2>/dev/null || stop "!! [2/5] $FPY has no flask - nothing installed. Tell Claude."
f0=$(hz); [ "$f0" = 200 ] || stop "!! [2/5] finance answers $f0 before the install - nothing installed"
p0=$(phz /portal/health); [ "$p0" = 200 ] || stop "!! [2/5] the portal answers $p0 before the install - nothing installed"
PYTHONPYCACHEPREFIX="$SCR/pyc" "$FPY" -W ignore -m py_compile "$KDIR/to/$EOD" "$KDIR/walk_s1730.py" || stop "!! [2/5] the finance half does not compile - nothing installed"
PYTHONPYCACHEPREFIX="$SCR/pyc" "$VPY" -W ignore -m py_compile "$KDIR/to/$PF" "$KDIR/walk_s1730p.py" || stop "!! [2/5] the portal half does not compile on $VPY - nothing installed"
say "[2/5] darpan_eod.py, darpan_kal.py and portal.py at their pins; finance $f0, portal $p0; the kit compiles"
layf "$SCR/live" && layf "$SCR/new" && \cp -p "$KDIR/to/$EOD" "$SCR/new/" || stop "!! [3/5] could not lay out the finance walk - nothing installed"
copydb "$LIVE_DB" "$SCR/w.db" || stop "!! [3/5] no copy of finance.db - nothing installed"
W1=$(pyf "$KDIR/walk_s1730.py" --fin "$SCR/new" --db "$SCR/w.db"); R1=$(echo "$W1" | grep "^RESULT" | tail -1)
[ -n "$R1" ] && [ "$(echo "$R1" | awk '{split($2,a,"/"); print (a[1]==a[2] && a[2]>=50) ? "ok" : "red"}')" = ok ] || {
  echo "$W1" | grep -E "^FAIL" | head -8 | cut -c1-260; stop "!! [3/5] the sheet's walk: ${R1:-no result} - nothing installed"; }
W2=$(pyf "$KDIR/walk_s1730.py" --fin "$SCR/live" --db "$SCR/w.db"); R2=$(echo "$W2" | grep "^RESULT" | tail -1)
[ -n "$R2" ] && [ "$(echo "$R2" | awk '{split($2,a,"/"); print (a[1]<a[2]) ? "red" : "green"}')" = red ] || stop "!! [3/5] the sheet's control did not go red: ${R2:-no result} - nothing installed"
layp "$SCR/pnew"; layp "$SCR/pref"; \cp -p "$KDIR/to/$PF" "$SCR/pnew/portal/"
WN=$(pyp "$SCR/pnew" "$SCR/pref" "$SCR/wn"); WO=$(pyp "$SCR/pref" "$SCR/pref" "$SCR/wo")
echo "$WN" | grep -q "^RESULT S1730P 7/7$" || { echo "$WN" | grep -E "FAIL|HALF|Error" | head -6 | cut -c1-220; stop "!! [3/5] the portal walk on the new portal.py is not 7/7 - nothing installed. Send a photo of this screen to Claude."; }
RO=$(echo "$WO" | grep -c "^FAIL"); [ "${RO:-0}" -ge 1 ] || stop "!! [3/5] the portal control did not go red - nothing installed"
say "[3/5] the sheet on a copy of today's finance.db $R1 (control $R2 red); the portal on copies 7/7 (control $RO red: no tile)"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and both walks green; NOTHING written"; exit 0; fi
PLACING=1
b1="$FIN/$EOD.bak_S1730_$FROM_EOD"; cp -p "$FIN/$EOD" "$b1" && chmod 600 "$b1" || restore "the backup of $EOD"
b2="$PD/$PF.bak_S1730_$FROM_P"; \cp -p "$PD/$PF" "$b2" || restore "the backup of $PF"
tmp="$FIN/.$EOD.s1730"; { cat "$KDIR/to/$EOD" > "$tmp" && chmod --reference="$b1" "$tmp"; chown --reference="$b1" "$tmp" 2>/dev/null; chmod 644 "$tmp" && mv -f "$tmp" "$FIN/$EOD"; } || restore "placing $EOD"
[ "$(m5 "$FIN/$EOD")" = "$(to_of $EOD)" ] || restore "the read back of $EOD"
stg="$PD/.$PF.s1730"; { cat "$KDIR/to/$PF" > "$stg" && chmod --reference="$PD/$PF" "$stg" 2>/dev/null; chown --reference="$PD/$PF" "$stg" 2>/dev/null; mv -f "$stg" "$PD/$PF"; } || restore "placing $PF"
[ "$(m5 "$PD/$PF")" = "$(to_of $PF)" ] || restore "the read back of $PF"
T0=$(date +%s); "$SYSTEMCTL" restart "$SVC" || restore "the finance restart"; "$SYSTEMCTL" restart "$PSVC" || restore "the portal restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/5]"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
c2=$(pwait200); [ "$c2" = 200 ] || restore "portal health $c2 after the restart"
DD=""
for d in /finance/darpan/eod /finance/darpan/eod/api/day /finance/darpan/eod/api/healthz /finance/darpan/kal; do
  x=$(door "$d"); DD="$DD$x "; case "$x" in 200|302|401|403) ;; *) restore "$d answers $x";; esac; done
sleep "${NAP:-3}"
bad=$( { flog "$SVC"; flog "$PSVC"; } | grep -iE "darpan_eod not mounted|NOT mounted|Traceback|S1730|S1726_DARPAN_EOD_SHEET: .*not bound" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/5]"
grep -q "^S1730_TILE = " "$PD/$PF" || restore "the read in place: no S1730 block in portal.py"
PLACING=0
say "[4/5] darpan_eod.py and portal.py placed (backups .bak_S1730_*), read back; clinic-finance and clinic-portal restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1, portal $c2); the doors ($DD) and the logs clean"
say "[5/5] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash $KDIR/undo_s1730.sh"
