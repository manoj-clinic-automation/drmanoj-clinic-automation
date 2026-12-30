#!/bin/bash
# =============================================================================
#  install_S1747_LEAVING_OR_STAYING.sh . kit S1747 (30-Dec-2026, the parent, session 828) . his 18:25 'Shivani forgets to punch out when she leaves', 'Build' 18:29.
#   At 4:15 pm, when Shivani has not punched out, her phone asks: leaving or staying? Leaving, or no answer by 4:30: the reception phone and the covered work pass
#   to the next person in; staying: asked again at 7. Attendance, the punches and the salary are not touched.
#  NEW /root/portal/stay_ask.py; changed: portal/phone_desk.py, phone_alert.py, phone_rec.py, presence.py; finance/cover.py, reception_home.py.
#  No crontab line (the reception phone's own three-minute job carries it); one small table in phone_desk.db, made when the portal starts.
#  About two minutes; restarts clinic-finance and clinic-portal once.
#  One word from the phone:  publish S1747   (DRY=1 before bash: gates and walk only.)
#  Undo: bash /root/deploy/repo/deploy_kits/S1747_LEAVING_OR_STAYING/undo_s1747.sh   . Off without an undo: touch /root/finance/_off/S1747
# =============================================================================
KIT="S1747_LEAVING_OR_STAYING"; WALK="walk_s1747.py"; CONTROL_RED_MIN=30
FILES="portal/stay_ask.py portal/phone_desk.py portal/phone_alert.py portal/phone_rec.py portal/presence.py finance/cover.py finance/reception_home.py"
declare -A FROMS=([portal/stay_ask.py]=absent [portal/phone_desk.py]=41aaaa46 [portal/phone_alert.py]=c247441d [portal/phone_rec.py]=465788dd [portal/presence.py]=6bc7138c [finance/cover.py]=4e4a1344 [finance/reception_home.py]=4fb44387)
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FIN="$ROOT/finance"; PD="$ROOT/portal"; WD="$ROOT/wa"; APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; PPORT="${PPORT:-8099}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVCS=(clinic-finance clinic-portal)
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1747_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else for s in "${SVCS[@]}"; do journalctl -u "$s" --since "@$T0" --no-pager 2>/dev/null; done; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
restart() { for s in "${SVCS[@]}"; do "$SYSTEMCTL" restart "$s" || return 1; done; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { for f in $FILES; do rm -f "$ROOT/$f.s1747"; done; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
at_from() { if [ "${FROMS[$1]}" = absent ]; then [ ! -e "$ROOT/$1" ]; else [ "$(m5 "$ROOT/$1" | cut -c1-8)" = "${FROMS[$1]}" ]; fi; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  ROOT="$ROOT" NORESTART=1 bash "$KDIR/undo_s1747.sh" 2>&1 | sed 's/^/   /'
  restart || true
  local back=1; for f in $FILES; do at_from "$f" || back=0; done
  say "   all files $( [ $back = 1 ] && echo back || echo 'NOT BACK'); restarted: finance $(wait200 8106 /finance/healthz), portal $(wait200 "$PPORT" /portal/health). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
lay() { mkdir -p "$1/portal" "$1/finance"; \cp -p "$PD"/*.py "$PD/tile_grants.json" "$1/portal/" 2>/dev/null; \cp -p "$WD/clinic_users.py" "$1/portal/" 2>/dev/null; \cp -p "$FIN/cover.py" "$FIN/reception_home.py" "$1/finance/"
        rm -f "$1/portal/portal_config.py"; }
pyr() { (cd /tmp && env -i PATH="$PATH" HOME="$HOME" TMPDIR="$SCR" TZ=Asia/Kolkata PYTHONPATH="$ROOT/shared" PYTHONPYCACHEPREFIX="$SCR/pyc" PYTHONHASHSEED=0 \
         nice -n 10 timeout 400 "$VPY" -u -W ignore -B "$KDIR/$WALK" "$1/portal" "$1/finance" 2>&1); }
reds() { echo "$1" | awk '/ of [0-9]+ green/{print $3-$1}' | tail -1; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/5] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for f in $FILES; do [ "$(m5 "$KDIR/to/$(basename "$f")")" = "$(to_pin "$f")" ] || { say "!! [1/5] the kit's $f is not at its TO pin - nothing installed"; exit 1; }; done
ALL=1; for f in $FILES; do [ "$(m5 "$ROOT/$f")" = "$(to_pin "$f")" ] || ALL=0; done
[ "$ALL" = 1 ] && { say "$KIT: ALREADY INSTALLED - all seven files at their TO pins."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/5] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/5] kit gates green; the build lock taken by $KIT"
else say "!! [1/5] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for f in $FILES; do
  if [ "${FROMS[$f]}" = absent ]; then [ ! -e "$ROOT/$f" ] || stop "!! [2/5] $ROOT/$f is there already and is not this kit's - STOP, nothing installed. Tell Claude."
  else at_from "$f" || stop "!! [2/5] $f is $(m5 "$ROOT/$f" | cut -c1-8), not ${FROMS[$f]} - changed after this kit was built. STOP, nothing installed. Tell Claude."; fi
done
for f in to/*.py "$WALK"; do for P in "$APY" "$VPY"; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$P" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/5] $f does not compile on $P - nothing installed"; done; done
say "[2/5] the live files read at their pins; the kit compiles on both pythons"
lay "$SCR/ctl"; lay "$SCR/new"; for f in $FILES; do \cp -p "$KDIR/to/$(basename "$f")" "$SCR/new/$(dirname "$f")/"; done
say "[3/5] the walk: the real portal on a copy, made-up people and punches (a minute; nothing live is touched) ..."
WN=$(pyr "$SCR/new"); WO=$(pyr "$SCR/ctl"); RN=$(reds "$WN"); RO=$(reds "$WO")
[ "${RN:-x}" = 0 ] || { echo "$WN" | grep -E "^RED|Traceback|Error" | head -8 | cut -c1-240; stop "!! [3/5] the walk on the new files: ${RN:-?} check(s) red - nothing installed. Send a photo of this screen to Claude."; }
[ "${RO:-0}" -ge "$CONTROL_RED_MIN" ] || stop "!! [3/5] the control: the live files fail ${RO:-?} checks (at least $CONTROL_RED_MIN expected) - nothing installed"
say "[3/5] the walk: new $(echo "$WN" | grep ' of [0-9]* green' | awk '{print $1"/"$3}') green, the live files $RO red (the control)"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
f0=$(hz 8106 /finance/healthz); g0=$(hz "$PPORT" /portal/health); [ "$f0" = 200 ] && [ "$g0" = 200 ] || stop "!! [4/5] before the install finance $f0, portal $g0 - nothing installed"
for f in $FILES; do
  FR="${FROMS[$f]}"; REF="$ROOT/$f"
  if [ "$FR" = absent ]; then REF="$PD/phone_desk.py"
  else \cp -p "$ROOT/$f" "$ROOT/$f.bak_S1747_$FR" && [ "$(m5 "$ROOT/$f.bak_S1747_$FR" | cut -c1-8)" = "$FR" ] || stop "!! [4/5] could not back up $f - nothing placed"; fi
  { cat "$KDIR/to/$(basename "$f")" > "$ROOT/$f.s1747" && chmod --reference="$REF" "$ROOT/$f.s1747" && chown --reference="$REF" "$ROOT/$f.s1747" && [ "$(m5 "$ROOT/$f.s1747")" = "$(to_pin "$f")" ]; } || stop "!! [4/5] could not stage $f - nothing placed"
done
PLACING=1
for f in $FILES; do mv -f "$ROOT/$f.s1747" "$ROOT/$f" || restore "the rename of $f"; [ "$(m5 "$ROOT/$f")" = "$(to_pin "$f")" ] || restore "the read back of $f"; done
T0=$(date +%s); restart || restore "a restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/5]"
c1=$(wait200 8106 /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
c2=$(wait200 "$PPORT" /portal/health); [ "$c2" = 200 ] || restore "the portal $c2 after the restart"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback|(stay_ask|phone_desk|phone_rec|phone_copy|cover|reception_home) .*NOT mounted|stay_ask S1747:" | head -3)
[ -z "$bad" ] || restore "a service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/5]"
for x in "$PPORT /portal" "$PPORT /portal/phone/stay" "$PPORT /portal/phone/owner" "8106 /finance/cover" "8106 /finance/mine"; do
  set -- $x; h=$(hz "$1" "$2"); case "$h" in 200|404|000|5*) restore "$2 answers $h to a visitor";; esac; done
PLACING=0
say "[4/5] seven files placed (backups .bak_S1747_<old pin>), read back; finance $c1, portal $c2; the log clean; the doors refuse a visitor"
say "[5/5] no data step. The switch: Reception phone page, 'Ask Shivani on hers' (on)"
say "$KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). https://followup.dr-manoj.in/portal/phone/owner . Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1747.sh"
