#!/bin/bash
# install_S1496_NO_PUNCH_ON_THE_1ST.sh -- S1496 (the parent, S741, 19-Dec-2026; his word 20:52). The days without a punch come on the 1st of the next month.
#   Phone or PC, in Termius:  publish S1496
#   After a double-click of PUBLISH_ALL.bat:  cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1496_NO_PUNCH_ON_THE_1ST/install_S1496_NO_PUNCH_ON_THE_1ST.sh
#   [1/4] kit sums and the ground  [2/4] the walk on made-up staff, today's file red  [3/4] backup, place, read back  [4/4] staff-register restarted, health, log.
#   DRY=1: [1]-[2].   --undo at the end of the line: the file back.
set -u
KIT="S1496_NO_PUNCH_ON_THE_1ST"; KDIR="$(cd "$(dirname "$0")" && pwd)"; N="S1496"
ROOT="${ROOT:-/root}"; RD="${RD:-$ROOT/staff_register}"; F="$RD/no_punch.py"; FROM8="372c703d"; GREEN="WALK NP: 26 of 26 green"
SPY="${SPY:-$ROOT/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; GPORT="${GPORT:-8044}"; GSVC="${GSVC:-staff-register}"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/$N.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"; B="$F.bak_$N"; T="$RD/.no_punch.py.$N"
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
TO="$(awk 'NR==1{print $1}' "$KDIR/TO_PINS.md5")"
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$GPORT$1"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$GSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
health() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz /register/login); [ "$h" = 200 ] && break; done; echo "$h"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { mkdir "$LOCK" 2>/dev/null || stop "!! another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $1" > "$LOCK/owner"; }
swap_in() { \cp "$1" "$T" && chmod --reference="$F" "$T" && chown --reference="$F" "$T" && mv -f "$T" "$F"; }
put_back() { if swap_in "$B" && [ "$(m5 "$F" | cut -c1-8)" = "$FROM8" ]; then CHANGED=0; say "   no_punch.py back: $FROM8"; else say "   !! no_punch.py NOT back"; return 1; fi; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; "$SYSTEMCTL" restart "$GSVC"; say "   restarted: register $(health). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP; if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; "$SYSTEMCTL" restart "$GSVC"; fi
  release; rm -rf "${SCR:?}"; rm -f "$T"; }
trap on_exit EXIT
on_sig() { say "!! interrupted"; exit 1; }
trap on_sig INT TERM HUP
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout 600 "$SPY" -W ignore -B "$@" 2>&1); }
if [ "${1:-}" = "--undo" ]; then
  [ "$(m5 "$F")" = "$TO" ] || { [ "$(m5 "$F" | cut -c1-8)" = "$FROM8" ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }; stop "!! --undo: no_punch.py is neither $N's nor the one before it - not undoing. Tell Claude."; }
  [ "$(m5 "$B" | cut -c1-8)" = "$FROM8" ] || stop "!! --undo: the backup is not there - not undoing. Tell Claude."
  take_lock undo; CHANGED=1; put_back || exit 1; "$SYSTEMCTL" restart "$GSVC"; H="$(health)"; FINISHED=1; release; say "$KIT: UNDONE (register $H)."; [ "$H" = 200 ]; exit $?
fi
cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 && [ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] && [ "$(m5 no_punch.py)" = "$TO" ] || stop "!! [1/4] the kit's sums are not right - nothing installed"
[ "$(m5 "$F")" = "$TO" ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
[ "$(m5 "$F" | cut -c1-8)" = "$FROM8" ] || stop "!! [1/4] no_punch.py is $(m5 "$F" | cut -c1-8), not $FROM8 - it changed after this kit was built. Nothing changed. Tell Claude."
say "   [1/4] kit sums ok; no_punch.py at $FROM8"
for x in old new; do mkdir -p "$SCR/$x/staff_register"; for f in att_month_report.py att_core.py att_scenario.py staff_ledger.py; do \cp "$ROOT/$f" "$SCR/$x/" || stop "!! [2/4] $f is not there - nothing installed"; done
  for f in "$RD"/*.py; do case "$f" in *.bak*) ;; *) \cp "$f" "$SCR/$x/staff_register/";; esac; done; done
\cp no_punch.py "$SCR/new/staff_register/no_punch.py"
W="$(py "$KDIR/walk_np.py" "$SCR/new")"; echo "$W" | grep -qxF "$GREEN" || { echo "$W" | grep -E "^RED|Error" | head -6 | cut -c1-200; stop "!! [2/4] the walk is not green - nothing installed. Send a photo of this screen to Claude."; }
py "$KDIR/walk_np.py" "$SCR/old" | grep -qxF "$GREEN" && stop "!! [2/4] the control (today's file) is green too - nothing installed. Tell Claude."
say "   [2/4] walk 26/26 on made-up staff; today's file red, as it must"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }
take_lock install
\cp -p "$F" "$B" && chmod 600 "$B" && [ "$(m5 "$B")" = "$(m5 "$F")" ] || stop "!! [3/4] the backup did not read back - nothing placed"
CHANGED=1; swap_in "$KDIR/no_punch.py" && [ "$(m5 "$F")" = "$TO" ] || restore "[3/4] no_punch.py did not read back"
[ "${FORCE_RED_AT:-}" = 3 ] && restore "[3/4] forced red (rehearsal)"
say "   [3/4] placed and read back (backup .bak_$N)"
T0="$(date +%s)"; "$SYSTEMCTL" restart "$GSVC"; H="$(health)"; [ "$H" = 200 ] || restore "[4/4] after the restart: register $H"
J="$(hz /register/nopunch.js)"; [ "$J" = 200 ] || restore "[4/4] the script does not answer: $J"
bad="$(slog | grep -iE "Traceback|not installed" | head -1)"; [ -z "$bad" ] || restore "[4/4] the service log: $(echo "$bad" | cut -c1-140)"
FINISHED=1; CHANGED=0; release
say "   [4/4] restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): register $H . the log clean"
say "$KIT: INSTALLED. Undo: the same line with --undo at its end"
