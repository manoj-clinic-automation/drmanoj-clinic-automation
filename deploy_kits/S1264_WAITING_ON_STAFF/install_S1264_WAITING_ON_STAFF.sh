#!/bin/bash
# install_S1264_WAITING_ON_STAFF.sh -- S1264 (the parent, S688, 13-Dec-2026). K1 of the console build, on his FINAL 15:32 IST
# (mock-up Gf3dwM8bLqctqmjaw7ZrU5) and his word of 15:42 IST (the hour runs from the actual punch; auto-refresh).
#   NEW  /root/finance/escalate.py                 the cadence: late staff lines flagged 1 h after the punch, one push per person a day
#   /root/finance/owner_console.py d841c472 -> TO  one appended block: the section 'Waiting on staff' + the act door
#   /root/finance/owner_console.html 1662c51a -> TO  his five buttons, '#w-<person>' landing, a fresh reading every 2 minutes
#   crontab: one line # S1264_ESCALATE (every 5 min, 08:00-20:55, Mon-Sat). clinic-finance restarted (the act door).
#   [1/6] kit sums  [2/6] the ground  [3/6] TOs remade from the live bytes; walk green, control red; a dry run on a copy of the database
#   [4/6] backups, place, read back, compile  [5/6] finance restarted, health, the act door answers, the log clean
#   [6/6] the cron line; a dry run on the live database (nothing is pushed). DRY=1: [1]-[3] only.
#   --undo: bash /root/deploy/repo/deploy_kits/S1264_WAITING_ON_STAFF/install_S1264_WAITING_ON_STAFF.sh --undo
set -u
KIT="S1264_WAITING_ON_STAFF"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; FDB="${FDB:-$FD/finance.db}"
VPY="${VPY:-$ROOT/wa/venv/bin/python3}"; SPY="${SPY:-/usr/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; FPORT="${FPORT:-8106}"; FSVC="${FSVC:-clinic-finance}"
CRONTAB="${CRONTAB:-crontab}"; TAG="# S1264_ESCALATE"
CRON="*/5 8-20 * * 1-6 cd $FD && TZ=Asia/Kolkata flock -n /tmp/s1264_escalate.lock $VPY -B escalate.py --run >> $FD/escalate.log 2>&1 $TAG"
declare -A FROM=( [owner_console.py]=d841c472 [owner_console.html]=1662c51a )
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1264_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
bak() { echo "$FD/$1.bak_S1264_${FROM[$1]}"; }
hz() { if [ -n "${HZ_CMD:-}" ]; then $HZ_CMD "$@"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "$@"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "http://127.0.0.1:$FPORT/finance/healthz"); [ "$h" = 200 ] && break; done; echo "$h"; }
BADRE='owner_console\.py", line|escalate\.py", line|S1264'
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$1")/.$(basename "$1").s1264"
  \cp "$2" "$t" && chmod --reference="$FD/owner_console.py" "$t" && chown --reference="$FD/owner_console.py" "$t" && mv -f "$t" "$1"; }
cron_off() { local n0; "$CRONTAB" -l > "$SCR/cron.old" 2>/dev/null || return 1; n0=$(wc -l < "$SCR/cron.old")
  grep -vF "$TAG" "$SCR/cron.old" > "$SCR/cron.new"; [ "$(wc -l < "$SCR/cron.new")" = "$((n0-1))" ] || return 1; "$CRONTAB" "$SCR/cron.new"; }
put_back() { local ok=0 f
  for f in owner_console.py owner_console.html; do
    [ "$(m8 "$FD/$f")" = "${FROM[$f]}" ] && continue
    if [ "$(m8 "$(bak "$f")")" = "${FROM[$f]}" ] && swap_in "$FD/$f" "$(bak "$f")" && [ "$(m8 "$FD/$f")" = "${FROM[$f]}" ]; then say "   $f back: ${FROM[$f]}"
    else say "   !! $f NOT back: $(m8 "$FD/$f")"; ok=1; fi
  done
  if [ -f "$FD/escalate.py" ]; then mv -f "$FD/escalate.py" "$FD/escalate.py.removed_S1264" && say "   escalate.py set aside (escalate.py.removed_S1264)"; fi
  if "$CRONTAB" -l 2>/dev/null | grep -qF "$TAG"; then cron_off && say "   the cron line removed"; fi
  [ "$ok" = 0 ] && CHANGED=0; return $ok; }
restart() { "$SYSTEMCTL" restart "$FSVC"; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restart || true
  say "   restarted: finance $(wait200). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restart || true; fi
  release; rm -rf "${SCR:?}"; rm -f "$FD/.owner_console.py.s1264" "$FD/.owner_console.html.s1264" "$FD/.escalate.py.s1264"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
on_sig() { say "!! interrupted"; exit 1; }
trap on_sig INT TERM HUP
py() { local p="$1"; shift; (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-300}" "$p" -W ignore -B "$@" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  for f in owner_console.py owner_console.html; do h="$(m5 "$FD/$f")"; [ "${h:0:8}" = "${FROM[$f]}" ] || [ "$h" = "$(pin "to/finance/$f")" ] \
    || stop "!! --undo: $f ${h:0:8} is not S1264's (a later change?) - not undoing. Tell Claude."; done
  take_lock "--undo:" undo; CHANGED=1; put_back || { restart || true; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  T0="$(date +%s)"; restart || { release; say "!! --undo: the restart failed - tell Claude"; exit 1; }
  h=$(wait200); FINISHED=1; release; say "$KIT: UNDONE (both console files back, escalate.py set aside, the cron line removed; finance $h)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/6] KIT_ID.txt names another kit - nothing installed"
for f in owner_console.py owner_console.html escalate.py; do [ -n "$(pin "to/finance/$f")" ] && [ "$(m5 "to/finance/$f")" = "$(pin "to/finance/$f")" ] \
  || stop "!! [1/6] the kit's $f is not as built - nothing installed"; done
say "   [1/6] kit sums ok"
[ -x "$VPY" ] && [ -x "$SPY" ] || stop "!! [2/6] $VPY or $SPY is not there - STOP. Tell Claude."
all=1; for f in owner_console.py owner_console.html escalate.py; do [ "$(m5 "$FD/$f")" = "$(pin "to/finance/$f")" ] || all=0; done
"$CRONTAB" -l 2>/dev/null | grep -qF "$TAG" || all=0
[ "$all" = 1 ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
for f in owner_console.py owner_console.html; do h="$(m8 "$FD/$f")"; [ "$h" = "${FROM[$f]}" ] || stop "!! [2/6] $FD/$f is $h, not ${FROM[$f]} - it changed after this kit was built: STOP. Tell Claude."; done
[ -f "$FD/escalate.py" ] && stop "!! [2/6] $FD/escalate.py is already there and is not this kit's - STOP. Tell Claude."
"$CRONTAB" -l 2>/dev/null | grep -qF "$TAG" && stop "!! [2/6] a $TAG line is already in the crontab - STOP. Tell Claude."
say "   [2/6] the ground: owner_console.py ${FROM[owner_console.py]} . owner_console.html ${FROM[owner_console.html]} . escalate.py not there . no cron line"
mkdir -p "$SCR/new" "$SCR/old"
py "$SPY" "$KDIR/make_s1264.py" "$FD/owner_console.py" "$FD/owner_console.html" "$KDIR/to/finance/escalate.py" "$SCR/new" > "$SCR/make.txt" \
  || { cat "$SCR/make.txt"; stop "!! [3/6] make_s1264.py refused the live files - nothing installed"; }
for f in owner_console.py owner_console.html escalate.py; do [ "$(m5 "$SCR/new/$f")" = "$(pin "to/finance/$f")" ] || stop "!! [3/6] $f remade from the live bytes is not the kit's TO - nothing installed"; done
\cp -p "$FD/owner_console.py" "$FD/owner_console.html" "$SCR/old/"
W="$(py "$SPY" "$KDIR/walk_s1264.py" "$SCR/new" "$SCR/wn")"; WC="$(py "$SPY" "$KDIR/walk_s1264.py" "$SCR/old" "$SCR/wo")"
WL="$(echo "$W" | grep -E '^RESULT ' | tail -1)"; CL="$(echo "$WC" | grep -E '^RESULT ' | tail -1)"
[ "$WL" = "RESULT S1264 36/36" ] || { echo "$W" | grep -E "FAIL|Error" | head -8 | cut -c1-200; stop "!! [3/6] the walk: ${WL:-no result} - nothing installed. Send a photo to Claude."; }
[ "$CL" = "RESULT S1264 1/36" ] || { echo "$WC" | tail -3 | cut -c1-200; stop "!! [3/6] the control on the live code: ${CL:-no result} (must be 1/36) - nothing installed"; }
mkdir -p "$SCR/fin"; \cp -p "$FD"/*.py "$FD"/*.json "$FD"/*.html "$SCR/fin/" 2>/dev/null; \cp -p "$SCR/new"/* "$SCR/fin/"
py "$SPY" -c "import sqlite3,sys
s = sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True, timeout=30); d = sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$FDB" "$SCR/f.db" \
  || stop "!! [3/6] could not copy the finance database for the dry run - nothing installed"
DR="$(cd "$SCR/fin" && ESC_FINANCE_DB="$SCR/f.db" ESC_PORTAL_DIR=/nonexistent PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout 300 "$VPY" -W ignore -B escalate.py --run --dry 2>&1)" \
  || { echo "$DR" | tail -4 | cut -c1-200; stop "!! [3/6] the dry run on a copy of the database failed - nothing installed"; }
rm -f "$SCR/f.db"
say "   [3/6] walk 36/36; control 1/36 red as it must; the TOs remade from the live bytes; dry run on a copy: $(echo "$DR" | grep -c ' jobs\? late') person(s) would be told now"
[ "${DRY:-0}" = 1 ] && { echo "$DR" | tail -8 | cut -c1-160; say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/6]" install
f0=$(hz "http://127.0.0.1:$FPORT/finance/healthz"); [ "$f0" = 200 ] || stop "!! [4/6] before the install finance $f0 - nothing installed"
for f in owner_console.py owner_console.html; do \cp -p "$FD/$f" "$(bak "$f")" && chmod 600 "$(bak "$f")" && [ "$(m8 "$(bak "$f")")" = "${FROM[$f]}" ] \
  || stop "!! [4/6] the backup of $f did not read back - nothing placed"; done
CHANGED=1
for f in escalate.py owner_console.html owner_console.py; do
  swap_in "$FD/$f" "$KDIR/to/finance/$f" && [ "$(m5 "$FD/$f")" = "$(pin "to/finance/$f")" ] || restore "[4/6] $f did not read back"; done
for f in escalate.py owner_console.py; do py "$SPY" -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$FD/$f" "$SCR/c.pyc" >/dev/null \
  || restore "[4/6] $f does not compile in place"; done
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/6] forced red (rehearsal)"
say "   [4/6] placed and read back: escalate.py $(m8 "$FD/escalate.py") (new) . owner_console.py $(m8 "$FD/owner_console.py") . owner_console.html $(m8 "$FD/owner_console.html") (backups .bak_S1264_*)"
T0="$(date +%s)"; restart || restore "the restart"
c2=$(wait200); [ "$c2" = 200 ] || restore "finance healthz $c2 after the restart"
ad=$(hz -X POST -H 'Content-Type: application/json' -d '{}' "http://127.0.0.1:$FPORT/finance/console/api/act"); [ "$ad" != 404 ] && [ "$ad" != 000 ] || restore "the act door is not there ($ad)"
sleep "${NAP:-3}"; bad=$(slog | awk '/Starting gunicorn/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}' | grep -E "$BADRE|Traceback" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/6] forced red (rehearsal)"
say "   [5/6] $FSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): finance $c2 . the act door answers $ad without a login . the log clean"
"$CRONTAB" -l > "$SCR/cron.old" 2>/dev/null || restore "[6/6] the crontab could not be read - not touched"
N0=$(wc -l < "$SCR/cron.old"); \cp "$SCR/cron.old" "$FD/.crontab.bak_S1264"; chmod 600 "$FD/.crontab.bak_S1264"
(cat "$SCR/cron.old"; echo "$CRON") > "$SCR/cron.new" && "$CRONTAB" "$SCR/cron.new" || restore "[6/6] the cron line could not be written"
[ "$("$CRONTAB" -l 2>/dev/null | grep -cF "$TAG")" = 1 ] && [ "$("$CRONTAB" -l 2>/dev/null | wc -l)" = "$((N0+1))" ] \
  || { "$CRONTAB" "$FD/.crontab.bak_S1264"; restore "[6/6] the crontab did not read back as before + one line (put back)"; }
LV="$(cd "$FD" && PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout 300 "$VPY" -W ignore -B escalate.py --run --dry 2>&1)" || restore "[6/6] the dry run on the live database failed: $(echo "$LV" | tail -1 | cut -c1-120)"
FINISHED=1; CHANGED=0; release
say "   [6/6] the cron line is in (every 5 minutes, 08:00-20:55, Mon-Sat). A dry run now, nothing pushed:"
echo "$LV" | tail -8 | cut -c1-160 | sed 's/^/         /'
say "$KIT: INSTALLED. Your console: https://followup.dr-manoj.in/finance/console  Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_S1264_WAITING_ON_STAFF.sh --undo"
