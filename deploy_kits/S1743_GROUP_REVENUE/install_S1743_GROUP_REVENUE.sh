#!/bin/bash
# =============================================================================
#  install_S1743_GROUP_REVENUE.sh . kit S1743 (30-Dec-2026, the parent, session 828) . D1768, his FINAL 11:14 on mock-up v4.
#   The Group revenue report's boards: Group revenue, My practice, The lab (my patients), The year with its Excel, Settings, beside S1743's Net profit;
#   and one tile, 'Group revenue', in Dr Manoj's own Accounts & month-end folder.
#  Two files changed: /root/finance/group_revenue.py, /root/portal/portal.py. No table, no crontab line, no data step: the boards only read.
#  About two minutes; restarts clinic-finance and clinic-portal once.
#  One word from the phone:  publish S1743   (DRY=1 before bash: gates and walks only.)
#  Undo: bash /root/deploy/repo/deploy_kits/S1743_GROUP_REVENUE/undo_s1743.sh   (before S1743's undo, if both are to go)
# =============================================================================
KIT="S1743_GROUP_REVENUE"; WALK="walk_s1743.py"; PWALK="walk_s1743p.py"; CONTROL_RED_MIN=28
FILES="finance/group_revenue.py portal/portal.py"
declare -A FROMS=([finance/group_revenue.py]=8e3b888d [portal/portal.py]=ed1de263)
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FIN="$ROOT/finance"; PD="$ROOT/portal"; WD="$ROOT/wa"; LAB="${LAB:-$ROOT/labdata}"; APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; LIVE_DB="${LIVE_DB:-$FIN/finance.db}"; PPORT="${PPORT:-8099}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVCS=(clinic-finance clinic-portal)
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1743_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else for s in "${SVCS[@]}"; do journalctl -u "$s" --since "@$T0" --no-pager 2>/dev/null; done; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
restart() { for s in "${SVCS[@]}"; do "$SYSTEMCTL" restart "$s" || return 1; done; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { for f in $FILES; do rm -f "$ROOT/$f.s1743"; done; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
at_from() { if [ "${FROMS[$1]}" = absent ]; then [ ! -e "$ROOT/$1" ]; else [ "$(m5 "$ROOT/$1" | cut -c1-8)" = "${FROMS[$1]}" ]; fi; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  ROOT="$ROOT" NORESTART=1 bash "$KDIR/undo_s1743.sh" 2>&1 | sed 's/^/   /'
  restart || true
  local back=1; for f in $FILES; do at_from "$f" || back=0; done
  say "   all files $( [ $back = 1 ] && echo back || echo 'NOT BACK'); restarted: finance $(wait200 8106 /finance/healthz), portal $(wait200 "$PPORT" /portal/health). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { (cd /tmp && "$APY" -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null 2>&1); [ -s "$2" ]; }
layout() { mkdir -p "$1/finance_ui" "$1/spine"; \cp -p "$FIN"/*.py "$FIN"/*.json "$FIN"/*.html "$FIN"/*.sql "$1/" 2>/dev/null; \cp -p "$FIN"/spine/*.py "$FIN"/spine/*.json "$1/spine/" 2>/dev/null; rm -rf "$1/_off" "$1/_cache"; }
layp() { mkdir -p "$1/portal" "$1/wa"; \cp -p "$PD"/*.py "$PD"/*.html "$PD"/*.js "$PD/tile_grants.json" "$1/portal/" 2>/dev/null; \cp -p "$WD"/*.py "$1/wa/" 2>/dev/null
         rm -f "$1/portal/portal_config.py" "$1/portal/clinic_users.json" "$1/portal/signin_log.db"; }
pyw() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata nice -n 10 timeout 600 "$VPY" -B -W ignore "$KDIR/$PWALK" "$@" 2>&1); }
pyr() { mkdir -p "$SCR/t_$3/cache"; [ -d "$LAB/cache/month" ] && \cp -rp "$LAB/cache/month" "$SCR/t_$3/cache/"
        (cd /tmp && env -i PATH="$PATH" HOME="$HOME" TMPDIR="$SCR" TZ=Asia/Kolkata PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" PYTHONPYCACHEPREFIX="$SCR/pyc" PYTHONHASHSEED=0 \
         FIN="$1" DB="$2" TMP="$SCR/t_$3" KDIR="$KDIR" REAL_LAB="$LAB/lab.db" nice -n 10 timeout 400 "$APY" -u -W ignore -B "$KDIR/$WALK" 2>&1); }
reds() { echo "$1" | awk '/ of [0-9]+ green/{print $3-$1}' | tail -1; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/5] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for f in $FILES; do [ "$(m5 "$KDIR/to/$(basename "$f")")" = "$(to_pin "$f")" ] || { say "!! [1/5] the kit's $f is not at its TO pin - nothing installed"; exit 1; }; done
ALL=1; for f in $FILES; do [ "$(m5 "$ROOT/$f")" = "$(to_pin "$f")" ] || ALL=0; done
[ "$ALL" = 1 ] && { say "$KIT: ALREADY INSTALLED - both files at their TO pins."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/5] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/5] kit gates green; the build lock taken by $KIT"
else say "!! [1/5] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for f in $FILES; do
  if [ "${FROMS[$f]}" = absent ]; then [ ! -e "$ROOT/$f" ] || stop "!! [2/5] $ROOT/$f is there already and is not this kit's - STOP, nothing installed. Tell Claude."
  else at_from "$f" || stop "!! [2/5] $f is $(m5 "$ROOT/$f" | cut -c1-8), not ${FROMS[$f]} - changed after this kit was built. STOP, nothing installed. Tell Claude."; fi
done
for f in "to/group_revenue.py" "to/portal.py" "$WALK" "$PWALK" stublab.py; do for P in "$APY" "$VPY"; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$P" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/5] $f does not compile on $P - nothing installed"; done; done
[ -s "$LIVE_DB" ] || stop "!! [2/5] finance.db is not there - nothing installed. Tell Claude."
say "[2/5] the live files read at their pins; the kit compiles on both pythons"
copydb "$LIVE_DB" "$SCR/w.db" && \cp -p "$SCR/w.db" "$SCR/c.db" || stop "!! [3/5] no copy of finance.db - nothing installed"
layout "$SCR/ctl"; layout "$SCR/new"; \cp -p "$KDIR/to/group_revenue.py" "$SCR/new/"; layp "$SCR/pnew"; layp "$SCR/pref"; \cp -p "$KDIR/to/portal.py" "$SCR/pnew/portal/"
say "[3/5] the walks: the real pages and the real portal on copies (a minute; nothing live is touched) ..."
WN=$(pyr "$SCR/new" "$SCR/w.db" new); WO=$(pyr "$SCR/ctl" "$SCR/c.db" ctl); RN=$(reds "$WN"); RO=$(reds "$WO")
echo "$WN" | grep "the real lab: "
[ "${RN:-x}" = 0 ] || { echo "$WN" | grep -E "^RED|Traceback|Error" | head -8 | cut -c1-240; stop "!! [3/5] the walk on the new files: ${RN:-?} check(s) red - nothing installed. Send a photo of this screen to Claude."; }
[ "${RO:-0}" -ge "$CONTROL_RED_MIN" ] || stop "!! [3/5] the control: the live files fail ${RO:-?} checks (at least $CONTROL_RED_MIN expected) - nothing installed"
say "[3/5] the walk: new $(echo "$WN" | grep ' of [0-9]* green' | awk '{print $1"/"$3}') green, the live files $RO red (the control)"
PN=$(pyw "$SCR/pnew" "$SCR/pref" "$SCR/pwn"); PO=$(pyw "$SCR/pref" "$SCR/pref" "$SCR/pwo"); PR=$(echo "$PO" | grep -c "^FAIL")
echo "$PN" | grep -q "^RESULT S1743P 8/8$" || { echo "$PN" | grep -E "FAIL|HALF|Error" | head -6 | cut -c1-220; stop "!! [3/5] the portal's walk is not 8/8 - nothing installed. Send a photo of this screen to Claude."; }
[ "${PR:-0}" -ge 2 ] || stop "!! [3/5] the portal's control: the live portal.py fails ${PR:-?} checks (at least 2 expected) - nothing installed"
say "[3/5] the portal's walk: new 8/8 green (the tile in his folder, every other login byte for byte as today), the live file $PR red (the control)"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walks and the control green; NOTHING written"; exit 0; fi
f0=$(hz 8106 /finance/healthz); g0=$(hz "$PPORT" /portal/health); [ "$f0" = 200 ] && [ "$g0" = 200 ] || stop "!! [4/5] before the install finance $f0, portal $g0 - nothing installed"
for f in $FILES; do
  FR="${FROMS[$f]}"; REF="$ROOT/$f"
  \cp -p "$ROOT/$f" "$ROOT/$f.bak_S1743_$FR" && [ "$(m5 "$ROOT/$f.bak_S1743_$FR" | cut -c1-8)" = "$FR" ] || stop "!! [4/5] could not back up $f - nothing placed"
  { cat "$KDIR/to/$(basename "$f")" > "$ROOT/$f.s1743" && chmod --reference="$REF" "$ROOT/$f.s1743" && chown --reference="$REF" "$ROOT/$f.s1743" && [ "$(m5 "$ROOT/$f.s1743")" = "$(to_pin "$f")" ]; } || stop "!! [4/5] could not stage $f - nothing placed"
done
PLACING=1
for f in $FILES; do mv -f "$ROOT/$f.s1743" "$ROOT/$f" || restore "the rename of $f"; [ "$(m5 "$ROOT/$f")" = "$(to_pin "$f")" ] || restore "the read back of $f"; done
T0=$(date +%s); restart || restore "a restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/5]"
c1=$(wait200 8106 /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
c2=$(wait200 "$PPORT" /portal/health); [ "$c2" = 200 ] || restore "the portal $c2 after the restart"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback|S1715|group_revenue .*NOT mounted|group_revenue: .* not read" | head -3)
[ -z "$bad" ] || restore "a service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/5]"
for x in "8106 /finance/group" "8106 /finance/group/practice" "8106 /finance/group/lab" "8106 /finance/group/profit" "8106 /finance/group/year" "8106 /finance/group/settings" "8106 /finance/group/api/month" "$PPORT /portal"; do
  set -- $x; h=$(hz "$1" "$2"); case "$h" in 200|404|000|5*) restore "$2 answers $h to a visitor";; esac; done
PLACING=0
say "[4/5] both files placed (backups .bak_S1743_<old pin>), read back; finance $c1, portal $c2; the log clean; every board refuses a visitor"
say "[5/5] no data step: the boards read each owner's own figures as they stand"
say "$KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Group revenue: https://followup.dr-manoj.in/finance/group . Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1743.sh"
