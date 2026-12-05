#!/bin/bash
# install_S1096_AFTERNOON_CHECK.sh -- S1096 (the parent, S606, 05-Dec-2026). THE OWNER, 20:3x IST: "Staff exports consultation
#   report in afternoon, so they need a server check then also, as in evening."
#   THE AFTERNOON CHECK. A consultation report of today that reaches the server on a weekday from 11:00 to 17:00 is now checked as
#   the evening's is -- slips not in Docterz, the money lines, the refunds -- and Shavez and reception get the same push, beginning
#   "Dopahar:"; the slip desk's box says "Dopahar ka check". Only slips written (and last changed) 5 minutes before the export are
#   judged; the rest is the evening's. The evening is told afresh ("... PC band kar sakte hain") even after a clean afternoon. Sunday
#   unchanged. His 21:45 / 08:15 missing-export alert counts the consultation report as come only when one reached the server from
#   17:00 (or his not-sitting mark), and names an afternoon-only report.
#   FILES (the parent's): /root/finance/evening_check.py 1b6c79b5 -> TO_PINS.md5 . /root/portal/docterz_missing_alert.py 226ef57b
#   -> TO_PINS.md5. No table, no column, no cron line. clinic-finance is restarted (seconds).
#   [1/6] kit sums  [2/6] the ground  [3/6] make_s1096.py remakes both TOs from the live bytes; walk_s1096 green on the live code with
#   the TOs laid over it, RED on the live code as it is (the control) -- both on a COPY of the live database (made-up slips on future
#   days, counts only); shape_s1096: the last 45 real days read the same by FROM and TO  [4/6] backups, place, read back  [5/6]
#   clinic-finance restarted, healthz 200, the desk and its evening door answer, the log clean, the evening's status, the alert's probe
#   [6/6] ON. Any red after [4/6] began: both files put back.  DRY=1: [1]-[3] only.  --undo: both files back.  EVCHK_NOON=0 (portal
#   config or the environment): the afternoon round off, the S1001 evening exactly as it was.
#   cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1096kit && \cp -rp /root/deploy/repo/deploy_kits/S1096_AFTERNOON_CHECK /tmp/s1096kit && bash /tmp/s1096kit/install_S1096_AFTERNOON_CHECK.sh
set -u
KIT="S1096_AFTERNOON_CHECK"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; PD="${PD:-$ROOT/portal}"
VPY="${VPY:-$ROOT/wa/venv/bin/python3}"; APY="${APY:-/usr/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
LIVE_DB="${LIVE_DB:-$FD/finance.db}"
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
FILES="evening_check.py docterz_missing_alert.py"
declare -A FROM=( [evening_check.py]=1b6c79b5 [docterz_missing_alert.py]=226ef57b )
dir_of() { [ "$1" = docterz_missing_alert.py ] && echo "$PD" || echo "$FD"; }
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1096_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
live() { echo "$(dir_of "$1")/$1"; }
bak() { echo "$(dir_of "$1")/$1.bak_S1096_${FROM[$1]}"; }
fhz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD /finance/healthz; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$FIN_PORT/finance/healthz"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$FIN_PORT$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(fhz); [ "$h" = 200 ] && break; done; echo "$h"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$1")/.$(basename "$1").s1096"
  \cp "$2" "$t" && chmod --reference="$1" "$t" && chown --reference="$1" "$t" && mv -f "$t" "$1"; }
put_back() { local bad=0 f
  for f in $FILES; do
    [ "$(m8 "$(live "$f")")" = "${FROM[$f]}" ] && continue
    if [ "$(m8 "$(bak "$f")")" = "${FROM[$f]}" ] && swap_in "$(live "$f")" "$(bak "$f")" && [ "$(m8 "$(live "$f")")" = "${FROM[$f]}" ]; then say "   $f back: ${FROM[$f]}"
    else say "   !! $f NOT back: $(m8 "$(live "$f")")"; bad=1; fi; done
  [ "$bad" = 0 ] && CHANGED=0; return $bad; }
restart() { "$SYSTEMCTL" restart "$FSVC"; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restart || true
  say "   $FSVC restarted, finance healthz $(wait200). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restart || true; fi
  release; rm -rf "${SCR:?}"; for f in $FILES; do rm -f "$(dirname "$(live "$f")")/.$f.s1096"; done
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
trap 'exit 130' INT TERM HUP
py() { local p="$1"; shift; (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-600}" "$p" -W ignore -B "$@" 2>&1); }
allgreen() { echo "$1" | grep -E '^RESULT ' | tail -1 | awk '{split($3,a,"/"); exit !(a[1]==a[2] && a[2]>0)}'; }

if [ "${1:-}" = "--undo" ]; then
  any=0
  for f in $FILES; do h="$(m5 "$(live "$f")")"; [ "${h:0:8}" = "${FROM[$f]}" ] && continue; any=1
    [ "$h" = "$(pin "to/$f")" ] || stop "!! --undo: $f ${h:0:8} is not S1096's (a later change?) - not undoing. Tell Claude."
    [ "$(m8 "$(bak "$f")")" = "${FROM[$f]}" ] || stop "!! --undo: the backup of $f is not its FROM - not undoing. Tell Claude."; done
  [ "$any" = 1 ] || { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  take_lock "--undo:" undo; CHANGED=1; put_back || { restart || true; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  T0="$(date +%s)"; restart || { release; say "!! --undo: $FSVC did not restart - tell Claude"; exit 1; }
  h="$(wait200)"; sleep "${NAP:-3}"; bad=$(flog | grep -E "Traceback|NOT mounted" | head -1); FINISHED=1; release
  [ "$h" = 200 ] && [ -z "$bad" ] || { say "!! --undo: the files are back but finance healthz $h ${bad:+/ log: $(echo "$bad" | cut -c1-100)} - send a photo of this screen to Claude."; exit 1; }
  say "$KIT: UNDONE ($FSVC restarted, finance healthz $h, the log clean). The evening is S1001's again."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/6] KIT_ID.txt names another kit - nothing installed"
for f in $FILES; do [ -n "$(pin "to/$f")" ] && [ "$(m5 "to/$f")" = "$(pin "to/$f")" ] || stop "!! [1/6] the kit's $f is not as built - nothing installed"; done
say "   [1/6] kit sums ok"
for x in "$APY" "$VPY"; do [ -x "$x" ] || stop "!! [2/6] $x is not there - STOP. Tell Claude."; done
[ -f "$LIVE_DB" ] && [ -f "$FD/parchi_desk.py" ] && [ -f "$FD/slip_adjust.py" ] || stop "!! [2/6] the database or the desk is missing - STOP. Tell Claude."
done_n=0
for f in $FILES; do [ "$(m5 "$(live "$f")")" = "$(pin "to/$f")" ] && done_n=$((done_n+1)); done
[ "$done_n" = 2 ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
for f in $FILES; do h="$(m8 "$(live "$f")")"; [ "$h" = "${FROM[$f]}" ] || stop "!! [2/6] $(live "$f") is $h, not ${FROM[$f]} - it changed after this kit was built: STOP. Tell Claude."; done
say "   [2/6] the ground: evening_check ${FROM[evening_check.py]} . docterz_missing_alert ${FROM[docterz_missing_alert.py]}"
mkdir -p "$SCR/new/fin" "$SCR/new/por" "$SCR/old/fin" "$SCR/old/por" "$SCR/remade" "$SCR/dbn" "$SCR/dbo"
\cp -p "$FD"/*.py "$SCR/new/fin/" && \cp -p "$FD"/*.py "$SCR/old/fin/" && \cp -p "$PD"/*.py "$SCR/new/por/" && \cp -p "$PD"/*.py "$SCR/old/por/" \
  || stop "!! [3/6] could not lay out the walk - nothing installed"
py "$APY" "$KDIR/make_s1096.py" "$(live evening_check.py)" "$(live docterz_missing_alert.py)" "$SCR/remade" > "$SCR/make.txt" || { cat "$SCR/make.txt"; stop "!! [3/6] make_s1096.py refused the live files - nothing installed"; }
for f in $FILES; do [ "$(m5 "$SCR/remade/$f")" = "$(pin "to/$f")" ] || stop "!! [3/6] $f remade from the live bytes is not the kit's TO - nothing installed"; done
\cp "$KDIR/to/evening_check.py" "$SCR/new/fin/evening_check.py"; \cp "$KDIR/to/docterz_missing_alert.py" "$SCR/new/por/docterz_missing_alert.py"
for f in fin/evening_check.py por/docterz_missing_alert.py; do for x in "$APY" "$VPY"; do (cd "$SCR" && "$x" -c 'import py_compile,sys
py_compile.compile(sys.argv[2], cfile=sys.argv[1], doraise=True)' "$SCR/x.pyc" "$SCR/new/$f") || stop "!! [3/6] $f does not compile under $x - nothing installed"; done; done
if [ -n "${WALK_CMD:-}" ]; then W="$($WALK_CMD new)"; WC="$($WALK_CMD old)"; SH="$($WALK_CMD shape)"; else
  W="$(py "$VPY" "$KDIR/walk_s1096.py" "$SCR/new/fin" "$SCR/new/por" "$LIVE_DB" new "$SCR/dbn")"
  WC="$(py "$VPY" "$KDIR/walk_s1096.py" "$SCR/old/fin" "$SCR/old/por" "$LIVE_DB" old "$SCR/dbo")"
  SH="$(py "$VPY" "$KDIR/shape_s1096.py" "$SCR/old/fin" "$SCR/old/por" "$SCR/new/fin" "$SCR/new/por" "$LIVE_DB")"; fi
allgreen "$W" || { echo "$W" | grep -E "FAIL|Error" | head -8; stop "!! [3/6] walk_s1096 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/6] the control (the walk on the live code as it is) did not go red - nothing installed"
echo "$SH" | grep -q "^SHAPE1096 PASS" || { echo "$SH" | tail -3; stop "!! [3/6] the real days are not read the same - nothing installed. Send a photo to Claude."; }
say "   [3/6] walk $(echo "$W" | grep '^RESULT' | tail -1); control red ($(echo "$WC" | grep '^RESULT' | tail -1)); TOs remade from the live bytes; $(echo "$SH" | grep '^SHAPE1096' | cut -c1-170)"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/6]" install
f0=$(fhz); [ "$f0" = 200 ] || stop "!! [4/6] finance healthz $f0 before the install - nothing installed"
for f in $FILES; do \cp -p "$(live "$f")" "$(bak "$f")" && chmod 600 "$(bak "$f")" && [ "$(m8 "$(bak "$f")")" = "${FROM[$f]}" ] || stop "!! [4/6] the backup of $f did not read back - nothing placed"; done
CHANGED=1
for f in $FILES; do swap_in "$(live "$f")" "$KDIR/to/$f" && [ "$(m5 "$(live "$f")")" = "$(pin "to/$f")" ] || restore "[4/6] $f did not read back"; done
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/6] forced red (rehearsal)"
say "   [4/6] placed and read back: evening_check $(m8 "$(live evening_check.py)") . docterz_missing_alert $(m8 "$(live docterz_missing_alert.py)") (backups kept)"
T0="$(date +%s)"; restart || restore "$FSVC did not restart"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
d1=$(door /finance/slips/desk/api/evening); case "$d1" in 404|000|5*) restore "the desk's evening door answers $d1";; esac
d2=$(door /finance/slips/desk); case "$d2" in 404|000|5*) restore "the slip desk answers $d2";; esac
sleep "${NAP:-3}"; bad=$(flog | grep -E "Traceback|NOT mounted" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
st="$(cd "$SCR" && "$VPY" -B "$(live evening_check.py)" --status --db "$LIVE_DB" 2>&1 | tail -1 | cut -c1-160)"
echo "$st" | grep -q "^EVENING S1096" || restore "the evening's own status: $(echo "$st" | cut -c1-100)"
pr="$(cd "$SCR" && FINANCE_DB="$LIVE_DB" "$VPY" -B "$(live docterz_missing_alert.py)" --probe 2>&1 | tail -1 | cut -c1-120)"
echo "$pr" | grep -q "^PROBE exports=ok" || restore "the alert's probe: $(echo "$pr" | cut -c1-100)"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/6] forced red (rehearsal)"
say "   [5/6] $FSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): healthz $c1 . the evening door $d1 . the desk $d2 (login-gated) . the log clean . $st . $(echo "$pr" | cut -c1-40)"
FINISHED=1; CHANGED=0; release
say "   [6/6] ON: the next weekday export from 11:00 is checked ('Dopahar:' push; https://followup.dr-manoj.in/finance/slips/desk)"
say "$KIT: INSTALLED. Undo: bash $KDIR/install_S1096_AFTERNOON_CHECK.sh --undo"
