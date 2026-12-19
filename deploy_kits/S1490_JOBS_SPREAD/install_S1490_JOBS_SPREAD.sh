#!/bin/bash
# install_S1490_JOBS_SPREAD.sh -- S1490 (the parent, S738, 19-Dec-2026; F-2316; the owner's word 15:34 and 15:36). About 35 repeating jobs started in the same second.
#   (a) root's crontab: each repeating job waits its own seconds first ('sleep N; ' in front); the medicine-order jobs rest from 9 pm to 9 am. What and why: spread_cron.py.
#   (b) /root/finance/mark_watch.py (the recorder) watches the whole ten minutes, until 20-Dec 21:35. Read: /finance/freshness?marks=1.
#   No service is restarted, no page changes.
#   [1/5] sums [2/5] the ground [3/5] walk 13/13 on a copy of the live crontab [4/5] the crontab placed and read back [5/5] the recorder.   DRY=1: [1]-[3].
#   --undo: bash /root/deploy/repo/deploy_kits/S1490_JOBS_SPREAD/install_S1490_JOBS_SPREAD.sh --undo   (line by line: a line that came later stays)
set -u
KIT="S1490_JOBS_SPREAD"; KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"
SPY="${SPY:-$ROOT/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SC="${SYSTEMCTL:-systemctl}"; SRUN="${SYSTEMD_RUN:-systemd-run}"; CRON="${CRONTAB_CMD:-crontab}"
KEEP="$(dirname "$LOCK")"; LINES="$KEEP/s1490_lines.json"; W="$FD/mark_watch.py"; FROM=bb6b921b; BAK="$W.bak_S1490_$FROM"; OLDRUN=s1479-mark-watch; RUN=s1490-mark-watch; UNTIL="${UNTIL:-2026-12-20 21:35}"
CRONB="$KEEP/crontab_before_S1490_$(TZ=Asia/Kolkata date +%Y%m%d_%H%M%S).txt"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1490_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK=0; CHANGED=0; FINISHED=0
m5() { [ -f "$1" ] && md5sum "$1" | awk '{print $1}' || echo ABSENT; }
m8() { m5 "$1" | cut -c1-8; }
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
release() { [ "$TOOK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK=0; }
stop() { echo "$1"; release; exit 1; }
take() { mkdir "$LOCK" 2>/dev/null || stop "!! another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK=1; echo "$KIT $1" > "$LOCK/owner"; }
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout 120 "$SPY" -B "$@" 2>&1); }
swap_w() { local t="$FD/.mark_watch.py.s1490"; \cp "$1" "$t" && chmod --reference="$W" "$t" && chown --reference="$W" "$t" && mv -f "$t" "$W"; }
cron_back() { [ -s "$LINES" ] || return 0; $CRON -l > "$SCR/live" 2>/dev/null; [ -s "$SCR/live" ] || { echo "   !! the crontab could not be read"; return 1; }
  [ -s "$CRONB" ] && cmp -s "$SCR/live" "$CRONB" && { rm -f "${LINES:?}"; return 0; }          # never changed
  local u; py "$KDIR/spread_cron.py" undo "$SCR/live" "$SCR/back" "$LINES"; u=$?; { [ "$u" = 0 ] || [ "$u" = 3 ]; } && [ -s "$SCR/back" ] && $CRON "$SCR/back" && $CRON -l > "$SCR/chk" && cmp -s "$SCR/chk" "$SCR/back" || return 1
  [ "$u" = 0 ] && rm -f "${LINES:?}"; }
put_back() { local r=0; cron_back || r=1; $SC stop "$RUN" >/dev/null 2>&1; [ "$(m8 "$W")" = "$FROM" ] || [ ! -f "$BAK" ] || swap_w "$BAK"; [ "$(m8 "$W")" = "$FROM" ] || r=1; [ "$r" = 0 ] && CHANGED=0; echo "   put back: $([ "$r" = 0 ] && echo "the crontab and the recorder's file as before" || echo "NOT whole - the crontab of before is in $KEEP")"; return $r; }
restore() { trap '' INT TERM HUP; echo "!! RED ($1) - putting back"; put_back; echo "   Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP; [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ] && { echo "!! the run ended before its proof"; put_back; }; release; rm -rf "${SCR:?}"; rm -f "$FD/.mark_watch.py.s1490"; }
trap on_exit EXIT; trap 'echo "!! interrupted"; exit 1' INT TERM HUP

if [ "${1:-}" = "--undo" ]; then
  [ -s "$LINES" ] || { echo "-- $KIT is not installed; nothing to undo"; exit 0; }
  take undo; CHANGED=1; put_back || exit 1; FINISHED=1; echo "$KIT: UNDONE. Every job starts as before."; exit 0
fi
cd "$KDIR" || exit 1
md5sum -c SUMS.md5 >/dev/null 2>&1 && [ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] && [ "$(m5 spread_cron.py)" = "$(pin spread_cron.py)" ] && [ "$(m5 mark_watch.py)" = "$(pin mark_watch.py)" ] || stop "!! [1/5] the kit is not whole - nothing installed"
echo "   [1/5] kit sums ok"
$CRON -l > "$SCR/cron.now" 2>/dev/null; [ -s "$SCR/cron.now" ] || stop "!! [2/5] the crontab could not be read - nothing changed. Tell Claude."
[ -s "$LINES" ] && [ "$(m5 "$W")" = "$(pin mark_watch.py)" ] && { echo "$KIT: ALREADY in place - nothing to do"; exit 0; }
[ ! -e "$LINES" ] && [ "$(m8 "$W")" = "$FROM" ] && [ -f "$FD/job_pulse.py" ] || stop "!! [2/5] mark_watch.py is $(m8 "$W"), not $FROM, or an earlier run left $LINES - nothing changed. Tell Claude."
echo "   [2/5] the ground: $(grep -cE '^[0-9*]' "$SCR/cron.now") lines in the crontab, the recorder at its pin"
R="$(py "$KDIR/walk_s1490.py" "$KDIR" "$SCR/cron.now" "$FD/job_pulse.py")"
[ "$(echo "$R" | tail -1)" = "RESULT S1490 13/13" ] || { echo "$R" | grep -E "^FAIL|Error" | head -4 | cut -c1-260; stop "!! [3/5] the walk: $(echo "$R" | tail -1 | cut -c1-100) - nothing installed. Send a photo of this screen to Claude."; }
P="$(py "$KDIR/spread_cron.py" plan "$SCR/cron.now" "$SCR/cron.new" "$SCR/lines.json")" && [ -s "$SCR/cron.new" ] && [ -s "$SCR/lines.json" ] || stop "!! [3/5] $P - nothing installed. Tell Claude."
echo "   [3/5] walk 13/13 on a copy of the live crontab. $P"
[ "${DRY:-0}" = 1 ] && { echo "$KIT: DRY ok - nothing changed"; exit 0; }
take install
$CRON -l > "$CRONB" 2>/dev/null; chmod 600 "$CRONB"; cmp -s "$CRONB" "$SCR/cron.now" || { rm -f "${CRONB:?}"; stop "!! [4/5] the crontab changed while this ran - nothing placed. Run the same line again."; }
CHANGED=1; \cp "$SCR/lines.json" "$LINES" && chmod 600 "$LINES" && $CRON "$SCR/cron.new" || restore "[4/5] the crontab did not take it"
$CRON -l > "$SCR/chk" 2>/dev/null; cmp -s "$SCR/chk" "$SCR/cron.new" || restore "[4/5] the crontab did not read back"
[ "${FORCE_RED_AT:-}" = 4 ] && restore "[4/5] forced red (rehearsal)"
echo "   [4/5] the crontab placed and read back (the one before: $CRONB)"
\cp -p "$W" "$BAK" && chmod 600 "$BAK" && [ "$(m8 "$BAK")" = "$FROM" ] && swap_w "$KDIR/mark_watch.py" && [ "$(m5 "$W")" = "$(pin mark_watch.py)" ] || restore "[5/5] the recorder's file"
[ "$($SC is-active crond)" = active ] || restore "[5/5] crond is not running"
$SC stop "$OLDRUN" >/dev/null 2>&1; $SC reset-failed "$RUN" >/dev/null 2>&1; $SRUN --unit="$RUN" --collect -p CPUWeight=100 -p WorkingDirectory=/ --setenv=TZ=Asia/Kolkata "$SPY" -B "$W" --span 585 --until "$UNTIL" >/dev/null 2>&1; sleep "${NAP:-2}"
[ "$($SC is-active "$RUN")" = active ] || restore "[5/5] the recorder did not start"
[ "${FORCE_RED_AT:-}" = 5 ] && restore "[5/5] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
echo "   [5/5] crond is running; the recorder watches until $UNTIL, then ends by itself"
echo "$KIT: INSTALLED $(TZ=Asia/Kolkata date '+%H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
