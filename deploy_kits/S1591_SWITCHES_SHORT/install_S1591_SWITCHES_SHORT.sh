#!/bin/bash
# =============================================================================
#  install_S1591_SWITCHES_SHORT.sh · kit S1591 (24-Dec-2026, Scan App session 763) · his 06:58: the Switches card made short
#   /root/assetapp/switches.py de3b978b -> 76e5721f alone: the OFF switches first with one tap, every area folded with its count, the
#   descriptions small, a tap changes a switch in place; the finance app's and 'What went out' folded. Same keys, same tap door.
#  (DRY=1 before bash: NOTHING written.)
# =============================================================================
set -u
KIT="S1591_SWITCHES_SHORT"
FROM_OT="de3b978b2aa693aca61f6c84738a0e1b"; TO_OT="76e5721f1705bbc1471fc6f34c749c78"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
AR="$ROOT/assetapp/asset_register.py"; OT="$ROOT/assetapp/switches.py"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1591_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
BAK="$OT.bak_S1591_${FROM_OT:0:8}"; STG="$ROOT/assetapp/.switches.py.s1591"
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
walk() { apy "$KDIR/walk_s1591.py" --live "$ROOT/assetapp" --files "$1" --mode kit; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  [ -f "$BAK" ] && \cp -p "$BAK" "$OT"; "$SYSTEMCTL" restart "$ASVC" || true
  say "   switches.py $(m5 "$OT" | cut -c1-8) (expected ${FROM_OT:0:8}); scan app $(wait200 "$A_PORT" /healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/5] KIT_ID.txt names another kit - nothing installed"; exit 1; }
[ "$(m5 "$KDIR/switches.py")" = "$TO_OT" ] || { say "!! [1/5] the kit's switches.py is not at its pin - nothing installed"; exit 1; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
LIVE=$(m5 "$OT")
if [ "$LIVE" = "$TO_OT" ]; then say "$KIT: ALREADY INSTALLED (switches.py ${TO_OT:0:8})"; exit 0; fi
[ "$LIVE" = "$FROM_OT" ] || stop "!! [1/5] $OT is ${LIVE:0:8}, expected ${FROM_OT:0:8} - changed after this kit was built. STOP, nothing installed. Tell Claude."
if [ "${DRY:-0}" = 1 ]; then say "[1/5] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/5] kit gates green; the build lock taken by $KIT"
else say "!! [1/5] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
mkdir -p "$SCR/to" "$SCR/was"
\cp -p "$AR" "$SCR/to/asset_register.py"; \cp -p "$KDIR/switches.py" "$SCR/to/switches.py"
\cp -p "$AR" "$SCR/was/asset_register.py"; \cp -p "$OT" "$SCR/was/switches.py"
for f in "$SCR/to/switches.py" "$KDIR/walk_s1591.py"; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$f" || stop "!! [2/5] $(basename "$f") does not compile - nothing installed"; done
say "[2/5] everything compiles"
WK=$(walk "$SCR/to"); FK=$(echo "$WK" | awk '/^FAILS /{print $2}' | tail -1)
[ "${FK:-x}" = 0 ] || { echo "$WK" | grep -E "^FAIL|Traceback|Error" | head -8 | cut -c1-220; stop "!! [3/5] the walk with the new file: ${FK:-?} red - nothing installed. Send a photo of this screen to Claude."; }
FO=$(walk "$SCR/was" | awk '/^FAILS /{print $2}' | tail -1)
[ "${FO:-0}" -ge 1 ] || stop "!! [3/5] the control (the live file) fails ${FO:-?} (at least 1 expected) - nothing installed"
say "[3/5] the walk on the real app: $(echo "$WK" | awk '/^FAILS /{print $4}' | tail -1) green with the new file; the live file (the control) red"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walks green; NOTHING written"; exit 0; fi
a0=$(hz "$A_PORT" /healthz); [ "$a0" = 200 ] || stop "!! [4/5] before the install scan app healthz $a0 - nothing installed"
{ \cp -p "$OT" "$BAK" && [ "$(m5 "$BAK")" = "$FROM_OT" ]; } || stop "!! [4/5] could not write the backup of switches.py - nothing placed"
PLACING=1
{ cat "$KDIR/switches.py" > "$STG" && chmod --reference="$OT" "$STG" 2>/dev/null; chown --reference="$OT" "$STG" 2>/dev/null; [ "$(m5 "$STG")" = "$TO_OT" ]; } || restore "staging switches.py"
mv -f "$STG" "$OT" && [ "$(m5 "$OT")" = "$TO_OT" ] || restore "the read back of switches.py"
EN=$(cd "$ROOT/assetapp" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$APY" -W ignore -B -c "import switches as s; print('loads:', 'S1591' if getattr(s, 'S1591', False) else s.VERSION)" 2>&1 | tail -1)
[ "$EN" = "loads: S1591" ] || restore "the new file does not load: $EN"
T0=$(date +%s); "$SYSTEMCTL" restart "$ASVC" || restore "the restart of $ASVC"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/5]"
c2=$(wait200 "$A_PORT" /healthz); [ "$c2" = 200 ] || restore "scan app healthz $c2 after the restart"
o2=$(hz "$A_PORT" /desk/month); case "$o2" in 302|401|403) ;; *) restore "/desk/month answered $o2 after the restart";; esac
sleep "${NAP:-3}"; bad=$(alog | awk '/Starting gunicorn/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}' | grep -iE "NOT mounted|NOT opened|NOT bound|Traceback|S1247 card|S1591" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/5]"
PLACING=0
say "[4/5] switches.py ${TO_OT:0:8} placed (backup $BAK); $ASVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c2, /desk/month $o2, the log clean"
say "[5/5] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). The Switches card is short now: what is off first, the rest folded by area. Undo: bash $KDIR/undo_s1591.sh"
