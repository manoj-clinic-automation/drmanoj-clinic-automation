#!/bin/bash
# =============================================================================
#  install_S1680_SCANAPP_OWNER_BOXES.sh · kit S1680 (26-Dec-2026, Scan App session 794) · the parent's note parent_S788_to_scanapp_popups:
#   his scan-app pages answer the browser's own yes/no, type-a-word and notice boxes INSIDE the page (the parent's home_frame.dialogs(),
#   as on his finance, portal, register and ledger pages since S1661) -- his login only; every staff screen exactly as it was.
#   NEW /root/assetapp/owner_boxes.py + one guarded block in /root/assetapp/switches.py init. No data step.   (DRY=1: NOTHING written.)
#   Off: touch /root/finance/_off/S1661 (the parent's switch, all his pages, no restart).
# =============================================================================
set -u
KIT="S1680_SCANAPP_OWNER_BOXES"
FROM="switches.py:76e5721f1705bbc1471fc6f34c749c78"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
AD="$ROOT/assetapp"; HF="${HOME_FRAME:-$ROOT/portal/home_frame.py}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1680_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
say() { echo "$@"; }
m5() { md5sum "$1" 2>/dev/null | cut -d' ' -f1; }
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/SUMS.md5"; }
BAK="$AD/switches.py.bak_S1680_76e5721f"
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
alog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$ASVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$AD"/.*.py.s1680; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
apy() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 900 "$APY" -u -W ignore -B "$@" 2>&1); }
inapp() { (cd "$AD" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 300 "$APY" -W ignore -B "$@" 2>&1); }
fails() { awk '/^FAILS /{n=$2} END{print (n==""?"x":n)}'; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  [ -f "$BAK" ] && \cp -p "$BAK" "$AD/switches.py"; rm -f "$AD/owner_boxes.py"
  find "$AD" -maxdepth 2 \( -name "switches*.pyc" -o -name "owner_boxes*.pyc" \) -delete 2>/dev/null
  "$SYSTEMCTL" restart "$ASVC" || true
  say "   back: switches.py $(m5 "$AD/switches.py" | cut -c1-8) (expected 76e5721f), owner_boxes.py $( [ -e "$AD/owner_boxes.py" ] && echo still there || echo gone); scan app $(wait200 "$A_PORT" /healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
place() { local src="$1" dst="$2" p="$3" ref="$4" stg; stg="$AD/.$(basename "$dst").s1680"
  { cat "$src" > "$stg" && chmod --reference="$ref" "$stg" 2>/dev/null; chown --reference="$ref" "$stg" 2>/dev/null; [ "$(m5 "$stg")" = "$p" ]; } || restore "staging $(basename "$dst")"
  mv -f "$stg" "$dst" && [ "$(m5 "$dst")" = "$p" ] || restore "the read back of $(basename "$dst")"; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
[ -n "$(pin switches.py)" ] && [ -n "$(pin owner_boxes.py)" ] && [ -n "$(pin control_s1680.py)" ] || { say "!! [1/6] SUMS.md5 has no pin for a kit file - nothing installed"; exit 1; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "$(m5 "$AD/switches.py")" = "$(pin switches.py)" ] && [ "$(m5 "$AD/owner_boxes.py")" = "$(pin owner_boxes.py)" ]; then say "$KIT: ALREADY INSTALLED (switches.py $(pin switches.py | cut -c1-8), owner_boxes.py $(pin owner_boxes.py | cut -c1-8))"; exit 0; fi
[ "$(m5 "$AD/switches.py")" = "${FROM##*:}" ] || stop "!! [1/6] switches.py $(m5 "$AD/switches.py" | cut -c1-8), expected 76e5721f - changed since. STOP, nothing installed. Tell Claude."
[ ! -e "$AD/owner_boxes.py" ] || stop "!! [1/6] $AD/owner_boxes.py is already there ($(m5 "$AD/owner_boxes.py" | cut -c1-8)) - STOP, nothing installed. Tell Claude."
[ -f "$HF" ] || stop "!! [1/6] the parent's $HF is not there - STOP, nothing installed. Tell Claude."
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
mkdir -p "$SCR/to" "$SCR/ctl"
\cp -p "$KDIR/switches.py" "$KDIR/owner_boxes.py" "$SCR/to/"; \cp -p "$KDIR/control_s1680.py" "$SCR/ctl/switches.py"; \cp -p "$KDIR/owner_boxes.py" "$SCR/ctl/"
for f in "$SCR/to/switches.py" "$SCR/to/owner_boxes.py" "$KDIR/walk_s1680.py"; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$f" || stop "!! [2/6] $(basename "$f") does not compile - nothing installed"; done
say "[2/6] everything compiles"
WK=$(apy "$KDIR/walk_s1680.py" --live "$AD" --files "$SCR/to" --home-frame "$HF"); FK=$(echo "$WK" | fails)
[ "$FK" = 0 ] || { echo "$WK" | grep -E "^FAIL|Traceback|Error" | head -8 | cut -c1-220; stop "!! [3/6] the walk with the new files: $FK red - nothing installed. Send a photo of this screen to Claude."; }
FO=$(apy "$KDIR/walk_s1680.py" --live "$AD" --files "$SCR/ctl" --home-frame "$HF" | fails)
[ "$FO" != x ] && [ "$FO" -ge 1 ] || stop "!! [3/6] the control (the live switches.py) fails ${FO} (at least 1 expected) - nothing installed"
say "[3/6] the walk: every staff and no-login answer byte for byte as before; each of his pages as before plus the one script; his JSON, files and saves as before; the switch off and home_frame missing: all as before; the control ${FO} red"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walk green; NOTHING written"; exit 0; fi
a0=$(hz "$A_PORT" /healthz); [ "$a0" = 200 ] || stop "!! [4/6] before the install scan app healthz $a0 - nothing installed"
{ \cp -p "$AD/switches.py" "$BAK" && [ "$(m5 "$BAK")" = "${FROM##*:}" ]; } || stop "!! [4/6] could not write the backup of switches.py - nothing placed"
PLACING=1
place "$KDIR/owner_boxes.py" "$AD/owner_boxes.py" "$(pin owner_boxes.py)" "$BAK"
place "$KDIR/switches.py" "$AD/switches.py" "$(pin switches.py)" "$BAK"
EN=$(inapp -c "import switches as s, owner_boxes as o; print('loads:', s.VERSION, o.VERSION)" | tail -1)
[ "$EN" = "loads: S1247 S1680" ] || restore "the new files do not load: $EN"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red after placing"
say "[4/6] owner_boxes.py $(pin owner_boxes.py | cut -c1-8) (new) and switches.py $(pin switches.py | cut -c1-8) placed (backup $(basename "$BAK")); they load"
T0=$(date +%s); "$SYSTEMCTL" restart "$ASVC" || restore "the restart of $ASVC"
c2=$(wait200 "$A_PORT" /healthz); [ "$c2" = 200 ] || restore "scan app healthz $c2 after the restart"
o2=$(hz "$A_PORT" /procroom); case "$o2" in 302|401|403) ;; *) restore "/procroom answered $o2 after the restart";; esac
o3=$(hz "$A_PORT" /stationery); case "$o3" in 302|401|403) ;; *) restore "/stationery answered $o3 after the restart";; esac
sleep "${NAP:-3}"; bad=$(alog | awk '/Starting gunicorn/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}' | grep -iE "NOT mounted|Traceback|NOT opened|NOT bound|S1680" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
PLACING=0
say "[5/6] $ASVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c2, /procroom $o2, /stationery $o3, the log clean"
say "[6/6] no data step in this kit"
say "$KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Off: touch /root/finance/_off/S1661 . Undo: bash $KDIR/undo_s1680.sh"
