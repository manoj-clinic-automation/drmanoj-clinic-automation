#!/bin/bash
# install_S1267_EVERY_DAY_WORKING.sh -- S1267 (the parent, S688, 13-Dec-2026). His word 16:02 IST: "Sundays are also working days, and
# practically all days are working except very occasional holidays."
#   /root/finance/escalate.py 7dab1e87 -> TO   every day counts; a day on which nobody has punched (a holiday) flags nothing
#   crontab: the # S1264_ESCALATE line runs every day (was Mon-Sat). clinic-finance restarted (the act door's "Tomorrow").
#   [1/5] kit sums  [2/5] the ground  [3/5] walk green, control (the live file) red, a dry run on a copy of the database
#   [4/5] backup, place, read back, compile, the cron line swapped (count kept)  [5/5] restart, health, the log clean, a dry run live
#   --undo: bash /root/deploy/repo/deploy_kits/S1267_EVERY_DAY_WORKING/install_S1267_EVERY_DAY_WORKING.sh --undo
set -u
KIT="S1267_EVERY_DAY_WORKING"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; FDB="${FDB:-$FD/finance.db}"
VPY="${VPY:-$ROOT/wa/venv/bin/python3}"; SPY="${SPY:-/usr/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; FPORT="${FPORT:-8106}"; FSVC="${FSVC:-clinic-finance}"
CRONTAB="${CRONTAB:-crontab}"; TAG="# S1264_ESCALATE"
OLDC="*/5 8-20 * * 1-6 cd $FD && TZ=Asia/Kolkata flock -n /tmp/s1264_escalate.lock $VPY -B escalate.py --run >> $FD/escalate.log 2>&1 $TAG"
NEWC="*/5 8-20 * * * cd $FD && TZ=Asia/Kolkata flock -n /tmp/s1264_escalate.lock $VPY -B escalate.py --run >> $FD/escalate.log 2>&1 $TAG"
FROM=7dab1e87; F="$FD/escalate.py"; BAK="$FD/escalate.py.bak_S1267_$FROM"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1267_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
TO="$(awk '$2=="to/finance/escalate.py"{print $1}' "$KDIR/TO_PINS.md5")"
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
hz() { if [ -n "${HZ_CMD:-}" ]; then $HZ_CMD "$@"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "$@"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "http://127.0.0.1:$FPORT/finance/healthz"); [ "$h" = 200 ] && break; done; echo "$h"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$FD/.escalate.py.s1267"; \cp "$2" "$t" && chmod --reference="$1" "$t" && chown --reference="$1" "$t" && mv -f "$t" "$1"; }
cron_swap() {   # $1 = the line now, $2 = the line wanted: exactly one line changes, the count is kept
  local n0; "$CRONTAB" -l > "$SCR/cron.old" 2>/dev/null || return 1; n0=$(wc -l < "$SCR/cron.old")
  [ "$(grep -cxF "$1" "$SCR/cron.old")" = 1 ] || return 2
  awk -v a="$1" -v b="$2" '$0==a{print b; next}{print}' "$SCR/cron.old" > "$SCR/cron.new"
  [ "$(wc -l < "$SCR/cron.new")" = "$n0" ] && [ "$(grep -cxF "$2" "$SCR/cron.new")" = 1 ] || return 1
  "$CRONTAB" "$SCR/cron.new" && [ "$("$CRONTAB" -l 2>/dev/null | grep -cxF "$2")" = 1 ] && [ "$("$CRONTAB" -l 2>/dev/null | wc -l)" = "$n0" ]; }
put_back() { local ok=0
  if [ "$(m8 "$F")" != "$FROM" ]; then
    if [ "$(m8 "$BAK")" = "$FROM" ] && swap_in "$F" "$BAK" && [ "$(m8 "$F")" = "$FROM" ]; then say "   escalate.py back: $FROM"; else say "   !! escalate.py NOT back: $(m8 "$F")"; ok=1; fi; fi
  if "$CRONTAB" -l 2>/dev/null | grep -qxF "$NEWC"; then cron_swap "$NEWC" "$OLDC" && say "   the cron line back to Mon-Sat" || { say "   !! the cron line NOT put back"; ok=1; }; fi
  [ "$ok" = 0 ] && CHANGED=0; return $ok; }
restart() { "$SYSTEMCTL" restart "$FSVC"; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restart || true
  say "   restarted: finance $(wait200). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restart || true; fi
  release; rm -rf "${SCR:?}"; rm -f "$FD/.escalate.py.s1267"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
on_sig() { say "!! interrupted"; exit 1; }
trap on_sig INT TERM HUP
py() { local p="$1"; shift; (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-300}" "$p" -W ignore -B "$@" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  h="$(m5 "$F")"; [ "${h:0:8}" = "$FROM" ] || [ "$h" = "$TO" ] || stop "!! --undo: escalate.py ${h:0:8} is not S1267's (a later change?) - not undoing. Tell Claude."
  take_lock "--undo:" undo; CHANGED=1; put_back || { restart || true; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  T0="$(date +%s)"; restart || { release; say "!! --undo: the restart failed - tell Claude"; exit 1; }
  h=$(wait200); FINISHED=1; release; say "$KIT: UNDONE (escalate.py back to $FROM, the cron line back to Mon-Sat; finance $h)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] KIT_ID.txt names another kit - nothing installed"
[ -n "$TO" ] && [ "$(m5 to/finance/escalate.py)" = "$TO" ] || stop "!! [1/5] the kit's escalate.py is not as built - nothing installed"
say "   [1/5] kit sums ok"
[ -x "$VPY" ] && [ -x "$SPY" ] || stop "!! [2/5] $VPY or $SPY is not there - STOP. Tell Claude."
if [ "$(m5 "$F")" = "$TO" ] && "$CRONTAB" -l 2>/dev/null | grep -qxF "$NEWC"; then say "$KIT: ALREADY in place - nothing to do"; exit 0; fi
[ "$(m8 "$F")" = "$FROM" ] || stop "!! [2/5] $F is $(m8 "$F"), not $FROM (S1264) - STOP. Tell Claude."
[ "$("$CRONTAB" -l 2>/dev/null | grep -cxF "$OLDC")" = 1 ] || stop "!! [2/5] S1264's cron line is not in the crontab exactly once - STOP. Tell Claude."
say "   [2/5] the ground: escalate.py $FROM (S1264) . its cron line Mon-Sat"
mkdir -p "$SCR/new" "$SCR/old"
\cp -p "$FD/owner_console.py" "$FD/owner_console.html" "$SCR/new/"; \cp -p "$FD/owner_console.py" "$FD/owner_console.html" "$F" "$SCR/old/"
\cp -p "$KDIR/to/finance/escalate.py" "$SCR/new/"
W="$(py "$SPY" "$KDIR/walk_s1267.py" "$SCR/new" "$SCR/wn")"; WC="$(py "$SPY" "$KDIR/walk_s1267.py" "$SCR/old" "$SCR/wo")"
WL="$(echo "$W" | grep -E '^RESULT ' | tail -1)"; CL="$(echo "$WC" | grep -E '^RESULT ' | tail -1)"
[ "$WL" = "RESULT S1267 37/37" ] || { echo "$W" | grep -E "FAIL|Error" | head -8 | cut -c1-200; stop "!! [3/5] the walk: ${WL:-no result} - nothing installed. Send a photo to Claude."; }
[ "$CL" = "RESULT S1267 33/37" ] || { echo "$WC" | grep FAIL | head -6 | cut -c1-200; stop "!! [3/5] the control on the live file: ${CL:-no result} (must be 33/37) - nothing installed"; }
mkdir -p "$SCR/fin"; \cp -p "$FD"/*.py "$FD"/*.json "$FD"/*.html "$SCR/fin/" 2>/dev/null; \cp -p "$KDIR/to/finance/escalate.py" "$SCR/fin/"
py "$SPY" -c "import sqlite3,sys
s = sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True, timeout=30); d = sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$FDB" "$SCR/f.db" \
  || stop "!! [3/5] could not copy the finance database for the dry run - nothing installed"
DR="$(cd "$SCR/fin" && ESC_FINANCE_DB="$SCR/f.db" ESC_PORTAL_DIR=/nonexistent PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout 300 "$VPY" -W ignore -B escalate.py --run --dry 2>&1)" \
  || { echo "$DR" | tail -4 | cut -c1-200; stop "!! [3/5] the dry run on a copy of the database failed - nothing installed"; }
rm -f "$SCR/f.db"
say "   [3/5] walk 37/37; control 33/37 (the four day-rule checks red on the live file, as they must); dry run on a copy: $(echo "$DR" | grep -c ' jobs\? late') person(s) would be told now"
[ "${DRY:-0}" = 1 ] && { echo "$DR" | tail -8 | cut -c1-160; say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/5]" install
f0=$(hz "http://127.0.0.1:$FPORT/finance/healthz"); [ "$f0" = 200 ] || stop "!! [4/5] before the install finance $f0 - nothing installed"
\cp -p "$F" "$BAK" && chmod 600 "$BAK" && [ "$(m8 "$BAK")" = "$FROM" ] || stop "!! [4/5] the backup did not read back - nothing placed"
CHANGED=1
swap_in "$F" "$KDIR/to/finance/escalate.py" && [ "$(m5 "$F")" = "$TO" ] || restore "[4/5] escalate.py did not read back"
py "$SPY" -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$F" "$SCR/c.pyc" >/dev/null || restore "[4/5] escalate.py does not compile in place"
cron_swap "$OLDC" "$NEWC" || restore "[4/5] the cron line could not be swapped (the crontab is as it was, or put back)"
\cp "$SCR/cron.old" "$FD/.crontab.bak_S1267" 2>/dev/null
"$CRONTAB" -l > "$FD/.crontab.bak_S1267_after" 2>/dev/null; chmod 600 "$FD"/.crontab.bak_S1267* 2>/dev/null
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/5] forced red (rehearsal)"
say "   [4/5] placed and read back: escalate.py $(m8 "$F") (backup .bak_S1267_$FROM) . the cron line now every day"
T0="$(date +%s)"; restart || restore "the restart"
c2=$(wait200); [ "$c2" = 200 ] || restore "finance healthz $c2 after the restart"
sleep "${NAP:-3}"; bad=$(slog | awk '/Starting gunicorn/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}' | grep -E 'escalate\.py", line|S1264|Traceback' | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
LV="$(cd "$FD" && PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout 300 "$VPY" -W ignore -B escalate.py --run --dry 2>&1)" || restore "[5/5] the dry run on the live database failed: $(echo "$LV" | tail -1 | cut -c1-120)"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/5] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
say "   [5/5] $FSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): finance $c2 . the log clean. A dry run now, nothing pushed:"
echo "$LV" | tail -8 | cut -c1-160 | sed 's/^/         /'
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_S1267_EVERY_DAY_WORKING.sh --undo"
