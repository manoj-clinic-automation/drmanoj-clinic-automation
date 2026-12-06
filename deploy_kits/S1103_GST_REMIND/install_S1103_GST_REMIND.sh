#!/bin/bash
# install_S1103_GST_REMIND.sh -- S1103 (the parent, S606, 06-Dec-2026). THE OWNER, 06:41-07:14 IST: Sanjeevni's GST on the packs page --
#   CMP-08 each quarter (Marg's report + the paid challan, due the 18th after the quarter) and GSTR-4 each year (the acknowledgement, due
#   30 June); from the 7th of the due month a WhatsApp to Hemant Maurya every day at 10:00 from the reception phone, in his words, and
#   his own reminder with it, until he marks the line 'Done' or 'Done -- papers to come' (or the GST department's SMS says it was filed).
#   The first lines: CMP-08 Oct-Dec 2026 (Hemant from 07-Jan-2027) and GSTR-4 FY 2026-27 (from 07-Jun-2027) -- nothing past is chased.
#   FILES (the parent's): /root/finance/packs.py b3a4cc97 (S1100) -> TO_PINS.md5 (one appended block: tables gst_task / gst_paper /
#   gst_log, five routes, s1103_daily) . /root/finance/packs.html cc0e15ff (S1100) -> TO_PINS.md5 (the GST section). + ONE crontab line
#   # S1103_GST_REMIND (10:00 IST daily). Writes rows into supplier_msg (Sanjeevni's queue, kind 'gst' -- PLANNED on the board).
#   clinic-finance is restarted (seconds). S1100 must be installed first (its TO is this kit's ground).
#   [1/6] kit sums  [2/6] the ground + the crontab read  [3/6] make_s1103.py remakes both TOs from the live bytes; walk_s1103 green on a
#   copy of the live database, RED on the live code (the control)  [4/6] backups, place, read back  [5/6] restart, healthz, the packs
#   door, the log clean, then the crontab line  [6/6] ON. Any red: files and crontab put back.  DRY=1: [1]-[3] only.  --undo: both.
#   cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1103kit && \cp -rp /root/deploy/repo/deploy_kits/S1103_GST_REMIND /tmp/s1103kit && bash /tmp/s1103kit/install_S1103_GST_REMIND.sh
set -u
KIT="S1103_GST_REMIND"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; PD="${PD:-$ROOT/portal}"
VPY="${VPY:-$ROOT/wa/venv/bin/python3}"; APY="${APY:-/usr/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; CRONTAB="${CRONTAB:-crontab}"
TAG="# S1103_GST_REMIND"
CLINE="0 10 * * * [ -e $FD/_off/ALL_OFF ] || (cd $FD && mkdir -p logs && TZ=Asia/Kolkata flock -n /tmp/s1103_gst.lock $VPY -B -c 'import packs; packs.s1103_daily()' >> $FD/logs/gst_remind.log 2>&1) $TAG"
CRON_CHANGED=0
cron_n() { "$CRONTAB" -l 2>/dev/null | grep -c -F -- "$TAG"; }
cron_has() { "$CRONTAB" -l 2>/dev/null | grep -q -x -F -- "$CLINE"; }
cron_out() { "$CRONTAB" -l > "$SCR/cron.u" 2>/dev/null && [ -s "$SCR/cron.u" ] || return 1
  grep -v -F -- "$TAG" "$SCR/cron.u" > "$SCR/cron.u2"
  [ "$(( $(wc -l < "$SCR/cron.u") - $(wc -l < "$SCR/cron.u2") ))" = "$(grep -c -F -- "$TAG" "$SCR/cron.u")" ] || return 1
  "$CRONTAB" - < "$SCR/cron.u2"; }
cron_back() { [ "$CRON_CHANGED" = 1 ] && [ -s "$SCR/cron.before" ] && "$CRONTAB" - < "$SCR/cron.before" && say "   the crontab is back as it was"; CRON_CHANGED=0; }
LIVE_DB="${LIVE_DB:-$FD/finance.db}"
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
FILES="packs.py packs.html"
declare -A FROM=( [packs.py]=b3a4cc97 [packs.html]=cc0e15ff )
dir_of() { echo "$FD"; }
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1103_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
live() { echo "$(dir_of "$1")/$1"; }
bak() { echo "$(dir_of "$1")/$1.bak_S1103_${FROM[$1]}"; }
fhz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD /finance/healthz; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$FIN_PORT/finance/healthz"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$FIN_PORT$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(fhz); [ "$h" = 200 ] && break; done; echo "$h"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$1")/.$(basename "$1").s1103"
  \cp "$2" "$t" && chmod --reference="$1" "$t" && chown --reference="$1" "$t" && mv -f "$t" "$1"; }
put_back() { local bad=0 f
  for f in $FILES; do
    [ "$(m8 "$(live "$f")")" = "${FROM[$f]}" ] && continue
    if [ "$(m8 "$(bak "$f")")" = "${FROM[$f]}" ] && swap_in "$(live "$f")" "$(bak "$f")" && [ "$(m8 "$(live "$f")")" = "${FROM[$f]}" ]; then say "   $f back: ${FROM[$f]}"
    else say "   !! $f NOT back: $(m8 "$(live "$f")")"; bad=1; fi; done
  [ "$bad" = 0 ] && CHANGED=0; return $bad; }
restart() { "$SYSTEMCTL" restart "$FSVC"; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; cron_back; restart || true
  say "   $FSVC restarted, finance healthz $(wait200). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; cron_back; restart || true; fi
  release; rm -rf "${SCR:?}"; for f in $FILES; do rm -f "$(dirname "$(live "$f")")/.$f.s1103"; done
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
trap 'exit 130' INT TERM HUP
py() { local p="$1"; shift; (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-600}" "$p" -W ignore -B "$@" 2>&1); }
allgreen() { echo "$1" | grep -E '^RESULT ' | tail -1 | awk '{split($3,a,"/"); exit !(a[1]==a[2] && a[2]>0)}'; }

if [ "${1:-}" = "--undo" ]; then
  any=0
  for f in $FILES; do h="$(m5 "$(live "$f")")"; [ "${h:0:8}" = "${FROM[$f]}" ] && continue; any=1
    [ "$h" = "$(pin "to/$f")" ] || stop "!! --undo: $f ${h:0:8} is not S1103's (a later change?) - not undoing. Tell Claude."
    [ "$(m8 "$(bak "$f")")" = "${FROM[$f]}" ] || stop "!! --undo: the backup of $f is not its FROM - not undoing. Tell Claude."; done
  if [ "$any" = 0 ]; then [ "$(cron_n)" = 0 ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
    cron_out && [ "$(cron_n)" = 0 ] || stop "!! --undo: the crontab could not be read or written cleanly - left as it was. Tell Claude."; say "$KIT: the crontab line taken out (the files were already back)"; exit 0; fi
  take_lock "--undo:" undo; CHANGED=1; put_back || { restart || true; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  if [ "$(cron_n)" != 0 ]; then cron_out && [ "$(cron_n)" = 0 ] || say "!! --undo: the crontab line did not come out (the crontab left as it was) - tell Claude"; fi
  T0="$(date +%s)"; restart || { release; say "!! --undo: $FSVC did not restart - tell Claude"; exit 1; }
  h="$(wait200)"; sleep "${NAP:-3}"; bad=$(flog | grep -E "Traceback|NOT mounted" | head -1); FINISHED=1; release
  [ "$h" = 200 ] && [ -z "$bad" ] || { say "!! --undo: the files are back but finance healthz $h ${bad:+/ log: $(echo "$bad" | cut -c1-100)} - send a photo of this screen to Claude."; exit 1; }
  say "$KIT: UNDONE ($FSVC restarted, finance healthz $h, the log clean). The packs page is S1100's again; the 10:00 line is out."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/6] KIT_ID.txt names another kit - nothing installed"
for f in $FILES; do [ -n "$(pin "to/$f")" ] && [ "$(m5 "to/$f")" = "$(pin "to/$f")" ] || stop "!! [1/6] the kit's $f is not as built - nothing installed"; done
say "   [1/6] kit sums ok"
for x in "$APY" "$VPY"; do [ -x "$x" ] || stop "!! [2/6] $x is not there - STOP. Tell Claude."; done
[ -f "$LIVE_DB" ] || stop "!! [2/6] the database is missing - STOP. Tell Claude."
done_n=0
for f in $FILES; do [ "$(m5 "$(live "$f")")" = "$(pin "to/$f")" ] && done_n=$((done_n+1)); done
if [ "$done_n" = 2 ]; then if [ "$(cron_n)" = 1 ] && cron_has; then say "$KIT: ALREADY in place - nothing to do"; exit 0; fi
  "$CRONTAB" -l > "$SCR/cron.before" 2>/dev/null && [ -s "$SCR/cron.before" ] || stop "!! the files are in but the crontab could not be read - tell Claude"
  { grep -v -F -- "$TAG" "$SCR/cron.before"; echo "$CLINE"; } > "$SCR/cron.want"; "$CRONTAB" - < "$SCR/cron.want" && [ "$(cron_n)" = 1 ] && cron_has && { say "$KIT: the files were in; the 10:00 line added"; exit 0; }
  "$CRONTAB" - < "$SCR/cron.before"; stop "!! the 10:00 line could not be added - the crontab is as it was. Tell Claude."; fi
for f in $FILES; do h="$(m8 "$(live "$f")")"; [ "$h" = "${FROM[$f]}" ] || stop "!! [2/6] $(live "$f") is $h, not ${FROM[$f]} - it changed after this kit was built: STOP. Tell Claude."; done
"$CRONTAB" -l > "$SCR/cron.before" 2>/dev/null && [ -s "$SCR/cron.before" ] || stop "!! [2/6] the crontab could not be read - it is never edited from a bad read. Nothing installed."
case "$(grep -c -F -- "$TAG" "$SCR/cron.before")" in 0|1) ;; *) stop "!! [2/6] the crontab carries $TAG more than once - nothing installed. Tell Claude.";; esac
say "   [2/6] the ground: packs.py ${FROM[packs.py]} . packs.html ${FROM[packs.html]} . the crontab read"
mkdir -p "$SCR/new" "$SCR/old" "$SCR/remade" "$SCR/dbn" "$SCR/dbo"
\cp -p "$FD"/*.py "$FD"/*.html "$SCR/new/" 2>/dev/null; \cp -p "$FD"/*.py "$FD"/*.html "$SCR/old/" 2>/dev/null
[ -f "$SCR/new/packs.py" ] && [ -f "$SCR/old/packs.html" ] || stop "!! [3/6] could not lay out the walk - nothing installed"
py "$APY" "$KDIR/make_s1103.py" "$(live packs.py)" "$(live packs.html)" "$SCR/remade" > "$SCR/make.txt" || { cat "$SCR/make.txt"; stop "!! [3/6] make_s1103.py refused the live files - nothing installed"; }
for f in $FILES; do [ "$(m5 "$SCR/remade/$f")" = "$(pin "to/$f")" ] || stop "!! [3/6] $f remade from the live bytes is not the kit's TO - nothing installed"; done
\cp "$KDIR/to/packs.py" "$SCR/new/packs.py"; \cp "$KDIR/to/packs.html" "$SCR/new/packs.html"
for x in "$APY" "$VPY"; do (cd "$SCR" && "$x" -c 'import py_compile,sys
py_compile.compile(sys.argv[2], cfile=sys.argv[1], doraise=True)' "$SCR/x.pyc" "$SCR/new/packs.py") || stop "!! [3/6] packs.py does not compile under $x - nothing installed"; done
if [ -n "${WALK_CMD:-}" ]; then W="$($WALK_CMD new)"; WC="$($WALK_CMD old)"; else
  W="$(py "$VPY" "$KDIR/walk_s1103.py" "$SCR/new" "$LIVE_DB" new "$SCR/dbn")"
  WC="$(py "$VPY" "$KDIR/walk_s1103.py" "$SCR/old" "$LIVE_DB" old "$SCR/dbo")"; fi
allgreen "$W" || { echo "$W" | grep -E "FAIL|Error" | head -8; stop "!! [3/6] walk_s1103 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/6] the control (the walk on the live code as it is) did not go red - nothing installed"
say "   [3/6] walk $(echo "$W" | grep '^RESULT' | tail -1); control red ($(echo "$WC" | grep '^RESULT' | tail -1)); TOs remade from the live bytes"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/6]" install
f0=$(fhz); [ "$f0" = 200 ] || stop "!! [4/6] finance healthz $f0 before the install - nothing installed"
for f in $FILES; do \cp -p "$(live "$f")" "$(bak "$f")" && chmod 600 "$(bak "$f")" && [ "$(m8 "$(bak "$f")")" = "${FROM[$f]}" ] || stop "!! [4/6] the backup of $f did not read back - nothing placed"; done
CHANGED=1
for f in $FILES; do swap_in "$(live "$f")" "$KDIR/to/$f" && [ "$(m5 "$(live "$f")")" = "$(pin "to/$f")" ] || restore "[4/6] $f did not read back"; done
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/6] forced red (rehearsal)"
say "   [4/6] placed and read back: packs.py $(m8 "$(live packs.py)") . packs.html $(m8 "$(live packs.html)") (backups kept)"
T0="$(date +%s)"; restart || restore "$FSVC did not restart"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
d1=$(door /finance/packs); case "$d1" in 404|000|5*) restore "the packs page answers $d1";; esac
d2=$(door /finance/packs/checklist); case "$d2" in 404|000|5*) restore "the checklist answers $d2";; esac
sleep "${NAP:-3}"; bad=$(flog | grep -E "Traceback|NOT mounted" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
{ grep -v -F -- "$TAG" "$SCR/cron.before"; echo "$CLINE"; } > "$SCR/cron.want"
[ "$(grep -v -F -- "$TAG" "$SCR/cron.before" | wc -l)" = "$(grep -v -F -- "$TAG" "$SCR/cron.want" | wc -l)" ] || restore "the new crontab would lose a line"
CRON_CHANGED=1; "$CRONTAB" - < "$SCR/cron.want" || restore "the crontab could not be written"
[ "$(cron_n)" = 1 ] && cron_has || restore "the crontab line did not read back"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/6] forced red (rehearsal)"
say "   [5/6] $FSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): healthz $c1 . the packs page $d1 . the checklist $d2 (login-gated) . the log clean"
FINISHED=1; CHANGED=0; release
say "   [6/6] ON: the GST section on https://followup.dr-manoj.in/finance/packs; the 10:00 line $TAG in (Hemant from 07-Jan-2027)"
say "$KIT: INSTALLED. Undo: bash $KDIR/install_S1103_GST_REMIND.sh --undo"
