#!/bin/bash
# =============================================================================
#  install_S1692_SCANAPP_ARCHIVE_FOLDER.sh · kit S1692 (27-Dec-2026, Scan App session 805) · plan card c2h, tidy-up 8 of 8:
#   the seven files of /root/assetapp that nothing uses (an old backup, three one-time patchers, three one-time tools) moved into
#   /root/assetapp/_archive_S1692/ -- kept, not deleted. No code changes; the scan app restarted once.   (DRY=1: NOTHING written.)
# =============================================================================
set -u
KIT="S1692_SCANAPP_ARCHIVE_FOLDER"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
AD="$ROOT/assetapp"; ARC="$AD/_archive_S1692"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1692_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
SEVEN="asset_register_BACKUP_S158_pre_sso.py patch_assetapp_prefix_s222.py patch_pharma_lane_s219.py patch_lane_sizeprior_s219.py delete_test_assets.py diag_sarvam.py inspect_assets.py"
say() { echo "$@"; }
m5() { md5sum "$1" 2>/dev/null | cut -d' ' -f1; }
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/FILES.md5"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
alog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$ASVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
apy() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 900 "$APY" -u -W ignore -B "$@" 2>&1); }
fails() { awk '/^FAILS /{n=$2} END{print (n==""?"x":n)}'; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after moving ($1) - putting them back"
  for f in $SEVEN; do [ -f "$ARC/$f" ] && [ ! -e "$AD/$f" ] && mv "$ARC/$f" "$AD/$f"; done; rmdir "$ARC" 2>/dev/null
  "$SYSTEMCTL" restart "$ASVC" || true
  n=0; for f in $SEVEN; do [ -f "$AD/$f" ] && n=$((n+1)); done
  say "   back: $n of 7 files in $AD; scan app $(wait200 "$A_PORT" /healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while moving"; fi; say "!! interrupted - nothing moved"; release_lock; exit 1; }
trap on_sig HUP INT TERM

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing moved"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing moved"; exit 1; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing moved"; exit 1; }
inn=0; out=0; for f in $SEVEN; do [ -f "$ARC/$f" ] && [ "$(m5 "$ARC/$f")" = "$(pin $f)" ] && [ ! -e "$AD/$f" ] && inn=$((inn+1)); [ -f "$AD/$f" ] && out=$((out+1)); done
if [ "$inn" = 7 ]; then say "$KIT: ALREADY INSTALLED (the seven files in $ARC)"; exit 0; fi
[ "$out" = 7 ] && [ "$inn" = 0 ] || stop "!! [1/6] $out of 7 files in $AD, $inn already in $ARC - not the state this kit was built on. STOP, nothing moved. Tell Claude."
for f in $SEVEN; do [ "$(m5 "$AD/$f")" = "$(pin $f)" ] || stop "!! [1/6] $f is $(m5 "$AD/$f" | cut -c1-8), expected $(pin $f | cut -c1-8) - changed since. STOP, nothing moved. Tell Claude."; done
NAMES=$(echo "$SEVEN" | sed 's/\.py//g; s/ /|/g')
HITS=$( { grep -rlE --exclude-dir=uploads --exclude-dir=_archive_S1692 --include="*.py" --include="*.sh" --include="*.json" --include="*.service" --include="*.timer" --include="*.conf" "$NAMES" "$ROOT/assetapp" "$ROOT/finance" "$ROOT/portal" "$ROOT/shared" "$ROOT/wa" "$ROOT/state_backup" "${ETC_DIR:-/etc/systemd/system}" 2>/dev/null; \
          (crontab -l 2>/dev/null | grep -qE "$NAMES") && echo "root's crontab"; } | grep -vE "/($NAMES)\.py$|\.bak|/_archive_|\.log$|__pycache__" | head -5)
[ -z "$HITS" ] || stop "!! [1/6] something on the box still names one of the seven: $(echo "$HITS" | tr '\n' ' ') - STOP, nothing moved. Tell Claude."
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green, the seven as pinned, nothing on the box names them; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green, the seven as pinned, nothing on the box names them; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing moved. Run it again in five minutes."; exit 3; fi
PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$KDIR/walk_s1692.py" || stop "!! [2/6] the walk does not compile - nothing moved"
say "[2/6] the walk compiles"
WK=$(apy "$KDIR/walk_s1692.py" --live "$AD"); FK=$(echo "$WK" | fails)
[ "$FK" = 0 ] || { echo "$WK" | grep -E "^FAIL|Traceback|Error" | head -6 | cut -c1-220; stop "!! [3/6] the walk without the seven: $FK red - nothing moved. Send a photo of this screen to Claude."; }
NP=$(echo "$WK" | sed -n 's/^PASS every GET page.*: \([0-9]*\), as before/\1/p')
FO=$(apy "$KDIR/walk_s1692.py" --live "$AD" --without-also asset_machine.py | fails)
[ "$FO" != x ] && [ "$FO" -ge 1 ] || stop "!! [3/6] the control (a file the app does use taken away too) fails ${FO} (at least 1 expected) - nothing moved"
say "[3/6] the walk without the seven: the route table, the modules and ${NP} GET answers as before, none of the seven imported; the control ${FO} red"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walk green; NOTHING moved"; exit 0; fi
a0=$(hz "$A_PORT" /healthz); [ "$a0" = 200 ] || stop "!! [4/6] before the move scan app healthz $a0 - nothing moved"
mkdir -p "$ARC" || stop "!! [4/6] could not make $ARC - nothing moved"
PLACING=1
for f in $SEVEN; do mv "$AD/$f" "$ARC/$f" && [ "$(m5 "$ARC/$f")" = "$(pin $f)" ] || restore "moving $f"; done
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red after moving"
say "[4/6] the seven moved into $ARC (each read back by its md5)"
T0=$(date +%s); "$SYSTEMCTL" restart "$ASVC" || restore "the restart of $ASVC"
c2=$(wait200 "$A_PORT" /healthz); [ "$c2" = 200 ] || restore "scan app healthz $c2 after the restart"
for u in / /licences /procroom /stationery /rm /ot/store/admin; do o=$(hz "$A_PORT" "$u"); case "$o" in 200|302|401|403) ;; *) restore "$u answered $o after the restart";; esac; done
sleep "${NAP:-3}"; bad=$(alog | awk '/Starting gunicorn/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}' | grep -iE "NOT mounted|Traceback|No module named" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
PLACING=0
say "[5/6] $ASVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c2, six pages answer as signed-out pages do, the log clean"
say "[6/6] no data step in this kit"
say "$KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash $KDIR/undo_s1692.sh"
