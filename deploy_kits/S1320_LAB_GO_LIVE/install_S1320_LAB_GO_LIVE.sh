#!/bin/bash
# =============================================================================
#  install_S1320_LAB_GO_LIVE.sh . NK Pathology, session 701, 14-Dec-2026 -- his 'PORTAL TILES ?' 08:09: THE GO-LIVE of the
#  new lab pages, with everyone's tile.
#   1. finance settings: lab.journey.on = 1 (golive_s1281.sh on: + since today, lab.reception.logins shivani,alisha,shavez
#      and lab.desk.logins bhawna if not set) and lab.collect.on = 1 (golive_s1304.sh on). No restart: read per request.
#   2. THE PARENT'S /root/portal/tile_grants.json v57 -> v58 (PLANNED line planned_S701_tiles): the 'Lab' tile granted to
#      vikky, shavez, surendra, shivani, alisha, sandeep, bhawna, manoj (ranjit and sukhveer have it). The tile already
#      sends each login to its own page. portal.py not changed; no restart (the file is read by its time).
#  [3/6] walk 5/5 on the live grants file's copy + the control (2 mutants red).
#  One line (keeps running if the window closes; its output also in /root/deploy/S1320_install.log):
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1320kit && \cp -rp /root/deploy/repo/deploy_kits/S1320_LAB_GO_LIVE /tmp/s1320kit && : > /root/deploy/S1320_install.log && (setsid nohup bash /tmp/s1320kit/install_S1320_LAB_GO_LIVE.sh >> /root/deploy/S1320_install.log 2>&1 &) ; sleep 2 ; tail -f /root/deploy/S1320_install.log
# =============================================================================
set -u
KIT="S1320_LAB_GO_LIVE"
KDIR="$(cd "$(dirname "$0")" && pwd)"
FIN="${FIN:-/root/finance}"; FDB="${FDB:-$FIN/finance.db}"; PD="${PD:-/root/portal}"; FPY="${FPY:-/usr/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
TG="$PD/tile_grants.json"; TG_FROM="c873df9a"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1320_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
say() { echo "$@"; }
phz() { if [ -n "${PHEALTH_CMD:-}" ]; then $PHEALTH_CMD; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:8099/portal/health"; fi; }
setting() { "$FPY" - "$FDB" "$1" <<'PY'
import sqlite3, sys
r = sqlite3.connect("file:%s?mode=ro" % sys.argv[1], uri=True).execute("SELECT value FROM setting WHERE key=?", (sys.argv[2],)).fetchone()
print(r[0] if r else "")
PY
}
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$PD/.tile_grants.json.s1320"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  FIN="$FIN" FDB="$FDB" PD="$PD" FPY="$FPY" bash "$KDIR/undo_s1320.sh" 2>&1 | sed 's/^/   /'
  say "   Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
g0=$("$FPY" -B grants_s1320.py check "$TG" 2>&1)
if [ "$(setting lab.journey.on)" = 1 ] && [ "$(setting lab.collect.on)" = 1 ] && echo "$g0" | grep -q "S1320 GRANTS: done"; then
  say "$KIT: ALREADY LIVE."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
[ "$(m5 "$TG" | cut -c1-8)" = "$TG_FROM" ] || stop "!! [2/6] $TG is $(m5 "$TG" | cut -c1-8), not $TG_FROM (v57) - the parent changed it since; STOP, nothing installed. Tell Claude."
[ "$(setting lab.staff.on)" = 1 ] || stop "!! [2/6] lab.staff.on is not 1 (the Lab tile would not be drawn) - STOP, nothing installed. Tell Claude."
[ -s "$FIN/lab_collect.py" ] && [ -s "$FIN/lab_journey_web.py" ] || stop "!! [2/6] the lab journey files are not there - STOP, nothing installed"
p0=$(phz); [ "$p0" = 200 ] || stop "!! [2/6] portal health $p0 before the install - nothing installed"
say "[2/6] tile_grants.json at $TG_FROM (v57); lab.staff.on 1; journey $(setting lab.journey.on || true) . collect $(setting lab.collect.on || true) (before); portal $p0"
W1=$(cd /tmp && TMPDIR="$SCR" "$FPY" -B "$KDIR/walk_s1320.py" "$KDIR/grants_s1320.py" "$TG" 2>&1); R1=$(echo "$W1" | tail -1)
[ "$R1" = "WALK 5/5" ] || { echo "$W1" | grep RED | head -5; stop "!! [3/6] the walk: $R1 - nothing installed"; }
NR=0; for m in nodedupe extrauser; do (cd /tmp && TMPDIR="$SCR" "$FPY" -B "$KDIR/walk_s1320.py" "$KDIR/grants_s1320.py" "$TG" $m 2>&1) | grep -q "^RED" && NR=$((NR+1)); done
[ "$NR" = 2 ] || stop "!! [3/6] the control: $NR/2 red - nothing installed"
say "[3/6] the walk on a copy of the live grants file: $R1; the control: 2/2 red"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
PLACING=1
cp -p "$TG" "$TG.bak_S1320_$TG_FROM" || restore "the backup of tile_grants.json"
"$FPY" -B grants_s1320.py apply "$TG" "$PD/.tile_grants.json.s1320" >/dev/null || restore "making the new grants file"
chmod --reference="$TG" "$PD/.tile_grants.json.s1320" && chown --reference="$TG" "$PD/.tile_grants.json.s1320" && mv -f "$PD/.tile_grants.json.s1320" "$TG" || restore "placing tile_grants.json"
"$FPY" -B grants_s1320.py check "$TG" | grep -q "S1320 GRANTS: done" || restore "the grants read back"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
FIN="$FIN" FDB="$FDB" bash "$KDIR/golive_s1281.sh" on | sed 's/^/      /'
FIN="$FIN" FDB="$FDB" bash "$KDIR/golive_s1304.sh" on | sed 's/^/      /'
[ "$(setting lab.journey.on)" = 1 ] && [ "$(setting lab.collect.on)" = 1 ] || restore "the switches read back"
say "[4/6] the Lab tile granted (tile_grants.json v58, backup .bak_S1320_$TG_FROM); lab.journey.on 1 . lab.collect.on 1"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
sleep "${NAP:-2}"; p1=$(phz); [ "$p1" = 200 ] || restore "portal health $p1 after the change"
say "[5/6] portal health $p1; the tile appears on each person's home at the next page load"
say "[6/6] $KIT LIVE $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1320.sh"
