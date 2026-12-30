#!/bin/bash
# =============================================================================
#  install_S1750_SCANNER_TILE.sh . kit S1750 (30-Dec-2026, the Scan App, session 826) . his 19:54: the scanner in his portal's Assets & papers.
#   One tile, 'Scanner', first in Dr Manoj's own Assets & papers folder. One file changed: /root/portal/portal.py (the parent's; PLANNED on the board).
#  About a minute; restarts clinic-portal once.   One word from the phone:  publish S1750   (DRY=1 before bash: gates and walk only.)
#  Undo: bash /root/deploy/repo/deploy_kits/S1750_SCANNER_TILE/undo_s1750.sh
# =============================================================================
KIT="S1750_SCANNER_TILE"; PWALK="walk_s1750.py"
FILES="portal/portal.py"
declare -A FROMS=([portal/portal.py]=b35e981f)
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; PD="$ROOT/portal"; WD="$ROOT/wa"; APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; PPORT="${PPORT:-8099}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVCS=(clinic-portal)
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1750_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else for s in "${SVCS[@]}"; do journalctl -u "$s" --since "@$T0" --no-pager 2>/dev/null; done; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
restart() { for s in "${SVCS[@]}"; do "$SYSTEMCTL" restart "$s" || return 1; done; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { for f in $FILES; do rm -f "$ROOT/$f.s1750"; done; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
at_from() { if [ "${FROMS[$1]}" = absent ]; then [ ! -e "$ROOT/$1" ]; else [ "$(m5 "$ROOT/$1" | cut -c1-8)" = "${FROMS[$1]}" ]; fi; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  ROOT="$ROOT" NORESTART=1 bash "$KDIR/undo_s1750.sh" 2>&1 | sed 's/^/   /'
  restart || true
  local back=1; for f in $FILES; do at_from "$f" || back=0; done
  say "   portal.py $( [ $back = 1 ] && echo back || echo 'NOT BACK'); restarted: portal $(wait200 "$PPORT" /portal/health). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
layp() { mkdir -p "$1/portal" "$1/wa"; \cp -p "$PD"/*.py "$PD"/*.html "$PD"/*.js "$PD/tile_grants.json" "$1/portal/" 2>/dev/null; \cp -p "$WD"/*.py "$1/wa/" 2>/dev/null
         rm -f "$1/portal/portal_config.py" "$1/portal/clinic_users.json" "$1/portal/signin_log.db"; }
pyw() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata nice -n 10 timeout 600 "$VPY" -B -W ignore "$KDIR/$PWALK" "$@" 2>&1); }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/5] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for f in $FILES; do [ "$(m5 "$KDIR/to/$(basename "$f")")" = "$(to_pin "$f")" ] || { say "!! [1/5] the kit's $f is not at its TO pin - nothing installed"; exit 1; }; done
ALL=1; for f in $FILES; do [ "$(m5 "$ROOT/$f")" = "$(to_pin "$f")" ] || ALL=0; done
[ "$ALL" = 1 ] && { say "$KIT: ALREADY INSTALLED - portal.py at its TO pin."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/5] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/5] kit gates green; the build lock taken by $KIT"
else say "!! [1/5] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for f in $FILES; do
  if [ "${FROMS[$f]}" = absent ]; then [ ! -e "$ROOT/$f" ] || stop "!! [2/5] $ROOT/$f is there already and is not this kit's - STOP, nothing installed. Tell Claude."
  else at_from "$f" || stop "!! [2/5] $f is $(m5 "$ROOT/$f" | cut -c1-8), not ${FROMS[$f]} - changed after this kit was built. STOP, nothing installed. Tell Claude."; fi
done
for f in "to/portal.py" "$PWALK"; do for P in "$APY" "$VPY"; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$P" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/5] $f does not compile on $P - nothing installed"; done; done
say "[2/5] the live portal.py read at its pin; the kit compiles on both pythons"
layp "$SCR/pnew"; layp "$SCR/pref"; \cp -p "$KDIR/to/portal.py" "$SCR/pnew/portal/"
say "[3/5] the walk: the real portal on copies, made-up logins (a minute; nothing live is touched) ..."
PN=$(pyw "$SCR/pnew" "$SCR/pref" "$SCR/pwn"); PO=$(pyw "$SCR/pref" "$SCR/pref" "$SCR/pwo"); PR=$(echo "$PO" | grep -c "^FAIL")
echo "$PN" | grep -q "^RESULT S1750P 8/8$" || { echo "$PN" | grep -E "FAIL|HALF|Error" | head -6 | cut -c1-220; stop "!! [3/5] the portal's walk is not 8/8 - nothing installed. Send a photo of this screen to Claude."; }
[ "${PR:-0}" -ge 2 ] || stop "!! [3/5] the portal's control: the live portal.py fails ${PR:-?} checks (at least 2 expected) - nothing installed"
say "[3/5] the walk: new 8/8 green (the tile first in his folder, every other login byte for byte as today), the live file $PR red (the control)"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
g0=$(hz "$PPORT" /portal/health); [ "$g0" = 200 ] || stop "!! [4/5] before the install portal $g0 - nothing installed"
for f in $FILES; do
  FR="${FROMS[$f]}"; REF="$ROOT/$f"
  \cp -p "$ROOT/$f" "$ROOT/$f.bak_S1750_$FR" && [ "$(m5 "$ROOT/$f.bak_S1750_$FR" | cut -c1-8)" = "$FR" ] || stop "!! [4/5] could not back up $f - nothing placed"
  { cat "$KDIR/to/$(basename "$f")" > "$ROOT/$f.s1750" && chmod --reference="$REF" "$ROOT/$f.s1750" && chown --reference="$REF" "$ROOT/$f.s1750" && [ "$(m5 "$ROOT/$f.s1750")" = "$(to_pin "$f")" ]; } || stop "!! [4/5] could not stage $f - nothing placed"
done
PLACING=1
for f in $FILES; do mv -f "$ROOT/$f.s1750" "$ROOT/$f" || restore "the rename of $f"; [ "$(m5 "$ROOT/$f")" = "$(to_pin "$f")" ] || restore "the read back of $f"; done
T0=$(date +%s); restart || restore "a restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/5]"
c2=$(wait200 "$PPORT" /portal/health); [ "$c2" = 200 ] || restore "the portal $c2 after the restart"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback|portal S1750" | head -3)
[ -z "$bad" ] || restore "a service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/5]"
h=$(hz "$PPORT" /portal); case "$h" in 200|404|000|5*) restore "/portal answers $h to a visitor";; esac
PLACING=0
say "[4/5] portal.py $(m5 "$PD/portal.py" | cut -c1-8) placed (backup .bak_S1750_b35e981f), read back; portal $c2; the log clean; a visitor still gets the sign-in"
say "[5/5] no data step"
say "$KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Assets & papers, first tile: https://followup.dr-manoj.in/portal . Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1750.sh"
