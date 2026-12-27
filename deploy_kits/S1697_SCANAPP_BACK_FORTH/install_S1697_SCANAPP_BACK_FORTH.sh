#!/bin/bash
# =============================================================================
#  install_S1697_SCANAPP_BACK_FORTH.sh · kit S1697 (27-Dec-2026, Scan App session 805) · the parent's note parent_S804_to_scanapp_back_forth
#   (his word 13:30 'back and forth flow shd be everywhere', 14:52 'check and do what is required'): Back / Home / Forward on every scan-app page.
#   /root/assetapp/portal_bar.py 7d622677 -> TO: the staff's green 'Portal home' bar gains Wapas / Aage (Dr Bhawna: Back / Forward); a login
#   with no bar gets a small Wapas / Home / Aage pill at the foot-left. The restart also loads the parent's S1694 home_frame, so his own pages
#   get the parent's Back / Home / Forward pill through owner_boxes.py. No data step.   (DRY=1: NOTHING written.)
#   Off: touch /root/finance/_off/S1694 (the parent's switch, every page, no restart).
# =============================================================================
set -u
KIT="S1697_SCANAPP_BACK_FORTH"
FROM="portal_bar.py:7d6226773a109df0e0efa94ea708e4d1"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
AD="$ROOT/assetapp"; HF="${HOME_FRAME:-$ROOT/portal/home_frame.py}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1697_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
say() { echo "$@"; }
m5() { md5sum "$1" 2>/dev/null | cut -d' ' -f1; }
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/SUMS.md5"; }
BAK="$AD/portal_bar.py.bak_S1697_7d622677"
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
alog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$ASVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$AD"/.*.py.s1697; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
apy() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 900 "$APY" -u -W ignore -B "$@" 2>&1); }
inapp() { (cd "$AD" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 300 "$APY" -W ignore -B "$@" 2>&1); }
fails() { awk '/^FAILS /{n=$2} END{print (n==""?"x":n)}'; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  [ -f "$BAK" ] && \cp -p "$BAK" "$AD/portal_bar.py"
  find "$AD" -maxdepth 2 -name "portal_bar*.pyc" -delete 2>/dev/null
  "$SYSTEMCTL" restart "$ASVC" || true
  say "   back: portal_bar.py $(m5 "$AD/portal_bar.py" | cut -c1-8) (expected 7d622677); scan app $(wait200 "$A_PORT" /healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
place() { local src="$1" dst="$2" p="$3" ref="$4" stg; stg="$AD/.$(basename "$dst").s1697"
  { cat "$src" > "$stg" && chmod --reference="$ref" "$stg" 2>/dev/null; chown --reference="$ref" "$stg" 2>/dev/null; [ "$(m5 "$stg")" = "$p" ]; } || restore "staging $(basename "$dst")"
  mv -f "$stg" "$dst" && [ "$(m5 "$dst")" = "$p" ] || restore "the read back of $(basename "$dst")"; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
[ -n "$(pin portal_bar.py)" ] && [ -n "$(pin control_portal_bar.py)" ] && [ -n "$(pin walk_s1697.py)" ] || { say "!! [1/6] SUMS.md5 has no pin for a kit file - nothing installed"; exit 1; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
[ "$(pin control_portal_bar.py)" = "${FROM##*:}" ] || { say "!! [1/6] the control copy is not the live bytes - kit wrong, nothing installed"; exit 1; }
if [ "$(m5 "$AD/portal_bar.py")" = "$(pin portal_bar.py)" ]; then say "$KIT: ALREADY INSTALLED (portal_bar.py $(pin portal_bar.py | cut -c1-8))"; exit 0; fi
[ "$(m5 "$AD/portal_bar.py")" = "${FROM##*:}" ] || stop "!! [1/6] portal_bar.py $(m5 "$AD/portal_bar.py" | cut -c1-8), expected 7d622677 - changed since. STOP, nothing installed. Tell Claude."
[ -f "$HF" ] && grep -q "^def nav_pair(" "$HF" && grep -q "^def nav_js(" "$HF" && grep -q "^def owner_nav(" "$HF" || stop "!! [1/6] the parent's $HF has no Back / Forward pieces (S1694) - STOP, nothing installed. Tell Claude."
[ -f "$AD/owner_boxes.py" ] || stop "!! [1/6] $AD/owner_boxes.py is not there (S1680) - STOP, nothing installed. Tell Claude."
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
mkdir -p "$SCR/to" "$SCR/ctl"
\cp -p "$KDIR/portal_bar.py" "$SCR/to/"; \cp -p "$KDIR/control_portal_bar.py" "$SCR/ctl/portal_bar.py"
for f in "$SCR/to/portal_bar.py" "$KDIR/walk_s1697.py"; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$f" || stop "!! [2/6] $(basename "$f") does not compile - nothing installed"; done
say "[2/6] everything compiles"
WK=$(apy "$KDIR/walk_s1697.py" --live "$AD" --files "$SCR/to" --home-frame "$HF"); FK=$(echo "$WK" | fails)
[ "$FK" = 0 ] || { echo "$WK" | grep -E "^FAIL|Traceback|Error" | head -8 | cut -c1-220; stop "!! [3/6] the walk with the new files: $FK red - nothing installed. Send a photo of this screen to Claude."; }
FO=$(apy "$KDIR/walk_s1697.py" --live "$AD" --files "$SCR/ctl" --home-frame "$HF" | fails)
[ "$FO" != x ] && [ "$FO" -ge 1 ] || stop "!! [3/6] the control (the live portal_bar.py) fails ${FO} (at least 1 expected) - nothing installed"
say "[3/6] the walk: no login and his answers as before (his pages with the parent's pill once); the staff's bar with Wapas / Aage, the pill for a login with no bar; JSON, files and saves as before; every logged-in page has a way back; the switch off and home_frame missing: all as before; the control ${FO} red"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walk green; NOTHING written"; exit 0; fi
a0=$(hz "$A_PORT" /healthz); [ "$a0" = 200 ] || stop "!! [4/6] before the install scan app healthz $a0 - nothing installed"
{ \cp -p "$AD/portal_bar.py" "$BAK" && [ "$(m5 "$BAK")" = "${FROM##*:}" ]; } || stop "!! [4/6] could not write the backup of portal_bar.py - nothing placed"
PLACING=1
place "$KDIR/portal_bar.py" "$AD/portal_bar.py" "$(pin portal_bar.py)" "$BAK"
EN=$(inapp -c "import portal_bar as p; print('loads:', p.VERSION, p.S1697)" | tail -1)
[ "$EN" = "loads: S1324 S1697" ] || restore "the new file does not load: $EN"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red after placing"
say "[4/6] portal_bar.py $(pin portal_bar.py | cut -c1-8) placed (backup $(basename "$BAK")); it loads"
T0=$(date +%s); "$SYSTEMCTL" restart "$ASVC" || restore "the restart of $ASVC"
c2=$(wait200 "$A_PORT" /healthz); [ "$c2" = 200 ] || restore "scan app healthz $c2 after the restart"
o2=$(hz "$A_PORT" /procroom); case "$o2" in 302|401|403) ;; *) restore "/procroom answered $o2 after the restart";; esac
o3=$(hz "$A_PORT" /stationery); case "$o3" in 302|401|403) ;; *) restore "/stationery answered $o3 after the restart";; esac
sleep "${NAP:-3}"; bad=$(alog | awk '/Starting gunicorn/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}' | grep -iE "NOT mounted|Traceback|NOT opened|NOT bound|S1697 |S1324 portal bar" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
PLACING=0
say "[5/6] $ASVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c2, /procroom $o2, /stationery $o3, the log clean"
say "[6/6] no data step in this kit"
say "$KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Off: touch /root/finance/_off/S1694 . Undo: bash $KDIR/undo_s1697.sh"
