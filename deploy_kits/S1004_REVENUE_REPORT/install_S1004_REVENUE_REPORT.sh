#!/bin/bash
# install_S1004_REVENUE_REPORT.sh -- S1004 (the parent, S563, 29-Nov-2026; D1109 screen 6, his "ok" 13:42 28-Nov on the six screens):
#   HIS REVENUE REPORT. Every discount and refund of a day as a line -- the slip, the head, the amount, who gave it, who approved
#   it (himself within his limit, or you); billed, discounts, refunds and revenue; by person; the month so far; the own limits:
#   https://followup.dr-manoj.in/finance/slips/revenue . The month page counts a part given back in cash as a refund, not a
#   discount. His evening line on his own phone (21:30). F-1814 (add_opd_discount refuses over a live cash refund) and F-1816
#   (the desk's words after a part refund: "Docterz mein kuch badalna nahi").
#   FILES (the parent's): NEW /root/finance/revenue_report.py . slip_adjust.py fe1d6c29 . desk_money.py 54ba2a00 (TO_PINS.md5)
#   . crontab + one line '# S1004_REVENUE_EVENING'. clinic-finance is restarted (seconds). Any hour. Adds on first use: the
#   table revenue_evening (sums only). No data is changed by this installer.
#   [1/6] kit sums  [2/6] the ground (each FROM, no revenue_report.py, no S1004 cron line)  [3/6] make_s1004.py remakes the two
#   TOs from the live bytes; walk_s1004 green on the live code with the TO laid over it, RED on the live code with only the new
#   file beside it (the control); live_s1004 on a COPY of the live database (read; counts only; nothing pushed)  [4/6] backups,
#   place, read back, the cron line  [5/6] clinic-finance restarted, healthz 200, the page answers, the log clean  [6/6] ON.
#   Any red after [4/6] began: every file and the crontab put back.  DRY=1: [1]-[3] only.  --undo: the files back,
#   revenue_report taken out, the cron line removed (its table kept, unread).
#   cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1004kit && \cp -rp /root/deploy/repo/deploy_kits/S1004_REVENUE_REPORT /tmp/s1004kit && bash /tmp/s1004kit/install_S1004_REVENUE_REPORT.sh
set -u
KIT="S1004_REVENUE_REPORT"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"
VPY="${VPY:-$ROOT/wa/venv/bin/python3}"; APY="${APY:-/usr/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
CRONTAB="${CRONTAB:-crontab}"; LIVE_DB="${LIVE_DB:-$FD/finance.db}"
N="$FD/revenue_report.py"
MARK="# S1004_REVENUE_EVENING"
CLINE="30,45 21 * * * [ -e /root/finance/_off/ALL_OFF ] || TZ=Asia/Kolkata /root/wa/venv/bin/python3 -B /root/finance/revenue_report.py --evening >> /root/finance/logs/revenue_report.log 2>&1 $MARK his evening line: the day's revenue, discounts and refunds to his own devices (21:30; 21:45 again only if no device took it)"
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
N_TO="$(pin to/revenue_report.py)"
FILES="slip_adjust.py desk_money.py"
declare -A FROM=( [slip_adjust.py]=fe1d6c29 [desk_money.py]=54ba2a00 )
SCR="$(mktemp -d /tmp/s1004_inst.XXXXXX)"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
CBAK="$FD/crontab.bak_S1004"
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
bak() { echo "$FD/$1.bak_S1004_${FROM[$1]}"; }
NOFF="$N.off_S1004"
has_cron() { "$CRONTAB" -l 2>/dev/null | grep -qF "$MARK"; }
fhz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD /finance/healthz; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$FIN_PORT/finance/healthz"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$FIN_PORT$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(fhz); [ "$h" = 200 ] && break; done; echo "$h"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$1")/.$(basename "$1").s1004"
  \cp "$2" "$t" && { if [ -f "$1" ]; then chmod --reference="$1" "$t" && chown --reference="$1" "$t"; else chmod --reference="$FD/slip_adjust.py" "$t" && chown --reference="$FD/slip_adjust.py" "$t"; fi; } && mv -f "$t" "$1"; }
cron_out() { has_cron || return 0; { "$CRONTAB" -l 2>/dev/null | grep -vF "$MARK" || true; } > "$SCR/cron.out" && "$CRONTAB" "$SCR/cron.out" && ! has_cron && say "   the S1004 cron line removed"; }
put_back() { local bad=0 f
  for f in $FILES; do
    [ "$(m8 "$FD/$f")" = "${FROM[$f]}" ] && continue
    if [ "$(m8 "$(bak "$f")")" = "${FROM[$f]}" ] && swap_in "$FD/$f" "$(bak "$f")" && [ "$(m8 "$FD/$f")" = "${FROM[$f]}" ]; then say "   $f back: ${FROM[$f]}"
    else say "   !! $f NOT back: $(m8 "$FD/$f")"; bad=1; fi; done
  if [ -f "$N" ]; then mv -f "$N" "$NOFF" && say "   revenue_report.py taken out (kept as $(basename "$NOFF"))" || { say "   !! revenue_report.py still in place"; bad=1; }; fi
  cron_out || { say "   !! the S1004 cron line is still in the crontab"; bad=1; }
  [ "$bad" = 0 ] && CHANGED=0; return $bad; }
restart() { "$SYSTEMCTL" restart "$FSVC"; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restart || true
  say "   $FSVC restarted, finance healthz $(wait200). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restart || true; fi
  release; rm -rf "${SCR:?}"; for f in $FILES revenue_report.py; do rm -f "$FD/.$f.s1004"; done
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
trap 'exit 130' INT TERM HUP
py() { local p="$1"; shift; (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-600}" "$p" -W ignore -B "$@" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  all_from=1; for f in $FILES; do [ "$(m8 "$FD/$f")" = "${FROM[$f]}" ] || all_from=0; done
  [ "$all_from" = 1 ] && [ ! -f "$N" ] && ! has_cron && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  for f in $FILES; do h="$(m5 "$FD/$f")"; [ "$h" = "$(pin "to/$f")" ] || [ "${h:0:8}" = "${FROM[$f]}" ] \
      || stop "!! --undo: $f ${h:0:8} is not S1004's (a later change?) - not undoing. Tell Claude."
    [ "${h:0:8}" = "${FROM[$f]}" ] || [ "$(m8 "$(bak "$f")")" = "${FROM[$f]}" ] || stop "!! --undo: the backup of $f is not its FROM - not undoing. Tell Claude."; done
  [ ! -f "$N" ] || [ "$(m5 "$N")" = "$N_TO" ] || stop "!! --undo: revenue_report.py is not S1004's - not undoing. Tell Claude."
  take_lock "--undo:" undo; CHANGED=1; put_back || { restart || true; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  T0="$(date +%s)"; restart || { release; say "!! --undo: $FSVC did not restart - tell Claude"; exit 1; }
  h="$(wait200)"; sleep "${NAP:-3}"; bad=$(flog | grep -E "Traceback|NOT mounted" | head -1); FINISHED=1; release
  [ "$h" = 200 ] && [ -z "$bad" ] || { say "!! --undo: the files are back but finance healthz $h ${bad:+/ log: $(echo "$bad" | cut -c1-100)} - send a photo of this screen to Claude."; exit 1; }
  say "$KIT: UNDONE ($FSVC restarted, finance healthz $h, the log clean, the cron line out; the table revenue_evening stays, unread)"; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/6] KIT_ID.txt names another kit - nothing installed"
[ -n "$N_TO" ] && [ "$(m5 to/revenue_report.py)" = "$N_TO" ] || stop "!! [1/6] the kit's revenue_report.py is not as built - nothing installed"
for f in $FILES; do [ -n "$(pin "to/$f")" ] && [ "$(m5 "to/$f")" = "$(pin "to/$f")" ] || stop "!! [1/6] the kit's $f is not as built - nothing installed"; done
say "   [1/6] kit sums ok"
for x in "$APY" "$VPY"; do [ -x "$x" ] || stop "!! [2/6] $x is not there - STOP. Tell Claude."; done
[ -f "$LIVE_DB" ] && [ -f "$FD/day_check.py" ] && [ -f "$FD/clinic_register.py" ] && [ -f "$FD/slip_log.py" ] || stop "!! [2/6] the database, the day check, the register or the slips are missing - STOP. Tell Claude."
all_to=1; for f in $FILES; do [ "$(m5 "$FD/$f")" = "$(pin "to/$f")" ] || all_to=0; done
[ "$all_to" = 1 ] && [ "$(m5 "$N")" = "$N_TO" ] && has_cron && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
for f in $FILES; do h="$(m8 "$FD/$f")"; [ "$h" = "${FROM[$f]}" ] || stop "!! [2/6] $FD/$f is $h, not ${FROM[$f]} - it changed after this kit was built: STOP. Tell Claude."; done
[ -e "$N" ] && stop "!! [2/6] $N already exists ($(m8 "$N")) - STOP. Tell Claude."
has_cron && stop "!! [2/6] the crontab already holds an S1004 line - STOP. Tell Claude."
"$CRONTAB" -l > "$SCR/cron.now" 2>/dev/null || stop "!! [2/6] the crontab could not be read - STOP. Tell Claude."
say "   [2/6] the ground: slip_adjust ${FROM[slip_adjust.py]} . desk_money ${FROM[desk_money.py]} . revenue_report absent . no S1004 cron line"
mkdir -p "$SCR/new" "$SCR/old" "$SCR/remade" "$SCR/fromset"
\cp -p "$FD"/*.py "$SCR/new/" && \cp -p "$FD"/*.py "$SCR/old/" || stop "!! [3/6] could not lay out the walk - nothing installed"
for f in $FILES; do \cp -p "$FD/$f" "$SCR/fromset/$f"; done
py "$APY" "$KDIR/make_s1004.py" "$SCR/fromset" "$SCR/remade" > "$SCR/make.txt" || { cat "$SCR/make.txt"; stop "!! [3/6] make_s1004.py refused the live files - nothing installed"; }
for f in $FILES; do [ "$(m5 "$SCR/remade/$f")" = "$(pin "to/$f")" ] || stop "!! [3/6] $f remade from the live bytes is not the kit's TO - nothing installed"; done
for f in $FILES revenue_report.py; do \cp "$KDIR/to/$f" "$SCR/new/$f"; done
\cp "$KDIR/to/revenue_report.py" "$SCR/old/revenue_report.py"
for x in "$APY" "$VPY"; do for f in $FILES revenue_report.py; do (cd "$SCR" && "$x" -c 'import py_compile,sys
py_compile.compile(sys.argv[2], cfile=sys.argv[1], doraise=True)' "$SCR/x.pyc" "$SCR/new/$f") || stop "!! [3/6] $f does not compile under $x - nothing installed"; done; done
if [ -n "${WALK_CMD:-}" ]; then W="$($WALK_CMD new)"; WC="$($WALK_CMD old)"; LV="$($WALK_CMD live)"; else
  W="$(py "$VPY" "$KDIR/walk_s1004.py" "$SCR/new")"
  WC="$(py "$VPY" "$KDIR/walk_s1004.py" "$SCR/old")"
  LV="$(py "$VPY" "$KDIR/live_s1004.py" "$SCR/new" "$LIVE_DB" "$SCR")"; fi
echo "$W" | tail -1 | grep -q ", 0 FAIL$" || { echo "$W" | grep -E "FAIL|Error" | head -8; stop "!! [3/6] walk_s1004 is not all green here - nothing installed. Send a photo to Claude."; }
echo "$WC" | tail -1 | grep -q ", 0 FAIL$" && stop "!! [3/6] the control (the walk on the live code with only the new file) did not go red - nothing installed"
echo "$LV" | tail -1 | grep -q ", 0 FAIL$" || { echo "$LV" | grep -E "FAIL|LIVE1004|ERR|Error" | head -6; stop "!! [3/6] the check on a copy of the live data is not green - nothing installed. Send a photo to Claude."; }
say "   [3/6] $(echo "$W" | tail -1); control red ($(echo "$WC" | tail -1 | cut -c1-60)); TOs remade from the live bytes; $(echo "$LV" | grep '^LIVE1004' | head -1)"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/6]" install
f0=$(fhz); [ "$f0" = 200 ] || stop "!! [4/6] finance healthz $f0 before the install - nothing installed"
for f in $FILES; do \cp -p "$FD/$f" "$(bak "$f")" && chmod 600 "$(bak "$f")" && [ "$(m8 "$(bak "$f")")" = "${FROM[$f]}" ] || stop "!! [4/6] the backup of $f did not read back - nothing placed"; done
\cp "$SCR/cron.now" "$CBAK" && chmod 600 "$CBAK" || stop "!! [4/6] the crontab backup could not be written - nothing placed"
CHANGED=1
swap_in "$N" "$KDIR/to/revenue_report.py" && [ "$(m5 "$N")" = "$N_TO" ] || restore "[4/6] revenue_report.py did not read back"
for f in $FILES; do swap_in "$FD/$f" "$KDIR/to/$f" && [ "$(m5 "$FD/$f")" = "$(pin "to/$f")" ] || restore "[4/6] $f did not read back"
  [ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$; done
"$CRONTAB" -l > "$SCR/cron.again" 2>/dev/null && cmp -s "$SCR/cron.now" "$SCR/cron.again" || restore "[4/6] the crontab changed while the kit was checking - run the line again"
{ cat "$SCR/cron.now"; echo "$CLINE"; } > "$SCR/cron.new" && "$CRONTAB" "$SCR/cron.new" && has_cron || restore "[4/6] the cron line was not added"
[ "$("$CRONTAB" -l 2>/dev/null | grep -c .)" = "$(( $(grep -c . "$SCR/cron.now") + 1 ))" ] || restore "[4/6] the crontab is not the old one plus one line"
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/6] forced red (rehearsal)"
say "   [4/6] placed and read back: revenue_report $(m8 "$N") . slip_adjust $(m8 "$FD/slip_adjust.py") . desk_money $(m8 "$FD/desk_money.py") (backups kept); the cron line in (21:30, 21:45 IST)"
T0="$(date +%s)"; restart || restore "$FSVC did not restart"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
d1=$(door /finance/slips/revenue); case "$d1" in 404|000|5*) restore "the revenue page answers $d1";; esac
d2=$(door /finance/slips/discounts); case "$d2" in 404|000|5*) restore "the month page answers $d2";; esac
d3=$(door /finance/slips/desk); case "$d3" in 404|000|5*) restore "the slip desk answers $d3";; esac
sleep "${NAP:-3}"; bad=$(flog | grep -E "Traceback|NOT mounted" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/6] forced red (rehearsal)"
say "   [5/6] $FSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): healthz $c1 . the revenue page $d1 . the month page $d2 . the desk $d3 (login-gated) . the log clean"
FINISHED=1; CHANGED=0; release
say "   [6/6] ON: https://followup.dr-manoj.in/finance/slips/revenue  (his evening line from 21:30 IST tonight)"
say "$KIT: INSTALLED. Undo: bash $KDIR/install_S1004_REVENUE_REPORT.sh --undo"
