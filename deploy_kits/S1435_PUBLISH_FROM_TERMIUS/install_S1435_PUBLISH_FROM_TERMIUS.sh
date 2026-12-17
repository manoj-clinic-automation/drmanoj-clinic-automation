#!/bin/bash
# =============================================================================
#  install_S1435_PUBLISH_FROM_TERMIUS.sh · kit S1435 (17-Dec-2026, Sanjeevni session 718) · his 'Yes' 09:44.
#   The word `publish` on this server: his PC runs PUBLISH_ALL.bat (unchanged) and this server checks GitHub; `publish S1434` installs that kit too.
#   Places /root/finance/marg_door.py (one block: the PC asks, claims, reports), /usr/local/bin/publish (new), /root/deploy/publish_ask/ (new).
#   No table, no setting, no crontab line. The PC's half: D:\Downloads\margsync\PublishAgent\SETUP_AND_PUBLISH.bat (once).
#  [3/6] = the walk: the real door, the real command and the real PC job together on made-up repositories, 24 checks; the old door as the control.
#  (DRY=1 before bash: every gate, the walk and the control; NOTHING written.)
#  Undo: bash /root/deploy/repo/deploy_kits/S1435_PUBLISH_FROM_TERMIUS/undo_s1435.sh
# =============================================================================
KIT="S1435_PUBLISH_FROM_TERMIUS"; FILES="marg_door.py"; BIN="${BIN:-/usr/local/bin}"; ASKD="${ASKD:-/root/deploy/publish_ask}"; WALK="walk_s1435.py"; MUTATE="mutate_s1435.py"
CONTROL_RED_MIN="${CONTROL_RED_MIN:-6}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
declare -A FROMS=([marg_door.py]=fcbcfb13)
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"

SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVCS=(clinic-finance)
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1435_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_pin() { awk -v f="finance/$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else for s in "${SVCS[@]}"; do journalctl -u "$s" --since "@$T0" --no-pager 2>/dev/null; done; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
restart() { for s in "${SVCS[@]}"; do "$SYSTEMCTL" restart "$s" || return 1; done; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { for f in $FILES; do rm -f "$ROOT/finance/.$f.s1435"; done; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  ROOT="$ROOT" BIN="$BIN" SYSTEMCTL="$SYSTEMCTL" NORESTART=1 bash "$KDIR/undo_s1435.sh" 2>&1 | sed 's/^/   /'
  restart || true
  local back=1; for f in $FILES; do if [ "${FROMS[$f]}" = absent ]; then [ -e "$ROOT/finance/$f" ] && back=0; else [ "$(m5 "$ROOT/finance/$f" | cut -c1-8)" = "${FROMS[$f]}" ] || back=0; fi; done
  say "   all files $( [ $back = 1 ] && echo back || echo 'NOT BACK'); restarted: finance $(wait200 8106 /finance/healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
pyr() { (cd /tmp && PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" PYTHONHASHSEED=0 TZ=Asia/Kolkata \
         ORDER_PUSH_STUB="$SCR/push_stub.jsonl" OWNER_NOTICE_STUB="$SCR/notice_stub.txt" timeout 1200 "$APY" -u -W ignore -B "$@" 2>&1); }
reds() { echo "$1" | awk '/^WALK /{split($2,a,"/"); print a[2]-a[1]}' | tail -1; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for f in $FILES; do [ "$(m5 "$KDIR/to/$f")" = "$(to_pin "$f")" ] || { say "!! [1/6] the kit's $f is not at its TO pin - nothing installed"; exit 1; }; done
ALL=1; for f in $FILES; do [ "$(m5 "$ROOT/finance/$f")" = "$(to_pin "$f")" ] || ALL=0; done
cmp -s "$KDIR/vps/publish" "$BIN/publish" || ALL=0
[ "$ALL" = 1 ] && { say "$KIT: ALREADY INSTALLED - the door at its TO pin, the word in its place."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for f in $FILES; do
  if [ "${FROMS[$f]}" = absent ]; then [ -e "$ROOT/finance/$f" ] && stop "!! [2/6] $ROOT/finance/$f is already there (this kit makes it new) - STOP, nothing installed. Tell Claude."; continue; fi
  [ -s "$ROOT/finance/$f" ] || stop "!! [2/6] $ROOT/finance/$f is not there - STOP, nothing installed."
  [ "$(m5 "$ROOT/finance/$f" | cut -c1-8)" = "${FROMS[$f]}" ] || stop "!! [2/6] $f is $(m5 "$ROOT/finance/$f" | cut -c1-8), not ${FROMS[$f]} - changed after this kit was built. STOP, nothing installed. Tell Claude."
done
for f in to/marg_door.py pc/publish_agent.py "$WALK" "$MUTATE"; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $APY - nothing installed"; done
bash -n "$KDIR/vps/publish" || stop "!! [2/6] the publish command does not parse - nothing installed"
if [ -e "$BIN/publish" ] && ! grep -q S1435 "$BIN/publish"; then stop "!! [2/6] another $BIN/publish is already there - nothing installed. Tell Claude."; fi
command -v setsid >/dev/null && command -v flock >/dev/null && command -v git >/dev/null || stop "!! [2/6] setsid, flock or git is missing - nothing installed"
say "[2/6] the live door read at its pin; the kit compiles on $APY"
mkdir -p "$SCR/ctl" && \cp -p "$ROOT/finance/marg_door.py" "$SCR/ctl/"
say "[3/6] the walk is running on copies (about a minute; nothing is touched yet) ..."
WN=$(pyr "$KDIR/$WALK" "$KDIR/to" "$KDIR"); WO=$(pyr "$KDIR/$WALK" "$SCR/ctl" "$KDIR" door)
RN=$(reds "$WN"); RO=$(reds "$WO")
[ "${RN:-x}" = 0 ] || { echo "$WN" | grep -E "^RED|Traceback|Error" | head -8 | cut -c1-220; stop "!! [3/6] the walk on the new files: ${RN:-?} check(s) red - nothing installed. Send a photo of this screen to Claude."; }
[ "${RO:-0}" -ge "$CONTROL_RED_MIN" ] || stop "!! [3/6] the control: the old files fail ${RO:-?} checks (at least $CONTROL_RED_MIN expected) - nothing installed"
say "[3/6] the walk: new $(echo "$WN" | awk '/^WALK /{print $2}' | tail -1) green, the old files $RO red (the control)"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
f0=$(hz 8106 /finance/healthz); [ "$f0" = 200 ] || stop "!! [4/6] before the install finance $f0 - nothing installed"
for f in $FILES; do
  if [ "${FROMS[$f]}" != absent ]; then \cp -p "$ROOT/finance/$f" "$ROOT/finance/$f.bak_S1435_${FROMS[$f]}" && [ "$(m5 "$ROOT/finance/$f.bak_S1435_${FROMS[$f]}" | cut -c1-8)" = "${FROMS[$f]}" ] || stop "!! [4/6] could not back up $f - nothing placed"; REF="$ROOT/finance/$f"; else REF="$ROOT/finance/expiry_watch.py"; fi
  STG="$ROOT/finance/.$f.s1435"
  { cat "$KDIR/to/$f" > "$STG" && chmod --reference="$REF" "$STG" 2>/dev/null; chown --reference="$REF" "$STG" 2>/dev/null; [ "$(m5 "$STG")" = "$(to_pin "$f")" ]; } || stop "!! [4/6] could not stage $f - nothing placed"
done
PLACING=1
for f in $FILES; do mv -f "$ROOT/finance/.$f.s1435" "$ROOT/finance/$f" || restore "the rename of $f"; [ "$(m5 "$ROOT/finance/$f")" = "$(to_pin "$f")" ] || restore "the read back of $f"; done
mkdir -p "$ASKD" && chmod 700 "$ASKD" || restore "the folder $ASKD"
{ cat "$KDIR/vps/publish" > "$BIN/.publish.s1435" && chmod 755 "$BIN/.publish.s1435" && mv -f "$BIN/.publish.s1435" "$BIN/publish" && cmp -s "$KDIR/vps/publish" "$BIN/publish"; } || restore "the word publish"
T0=$(date +%s); restart || restore "a restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200 8106 /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback" | head -3)
[ -z "$bad" ] || restore "a service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/6] the door placed (backups .bak_S1435_*), read back at its TO pin, and the word publish; clinic-finance restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
PLACING=0
rm -f "$ASKD/seen.json"; PCS=0
for _t in $(seq 1 "${SEEN_TRIES:-30}"); do [ -s "$ASKD/seen.json" ] && { PCS=1; break; }; sleep "${NAP:-3}"; done
if [ "$PCS" = 1 ]; then say "[5/6] your PC is connected: it asked the new door just now"
else say "[5/6] the door is ready, but your PC has not asked yet. Run D:\\Downloads\\margsync\\PublishAgent\\SETUP_AND_PUBLISH.bat on the PC once, or check that it is on and logged in."; fi
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). From now on type here:  publish      Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1435.sh"
