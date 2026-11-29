#!/bin/bash
# install_S1002_XRAY_NO_SLIP.sh -- S1002 (the parent, S562, 29-Nov-2026; D1109 screen 4 of the six, his "ok" 13:42 28-Nov, FINAL):
#   "X-RAY HUA, PARCHI NAHI" ON SHAVEZ'S SLIP DESK. A patient whose X-ray photo (today or yesterday) reached the server with no
#   X-ray slip that day gets one card (name, study, time, what Docterz shows) with three taps: "X-ray parchi likho" (the ID goes
#   into the X-ray slip), "Free X-ray", "Kisi aur parchi ka hai" -- the last two close the same X-ray on Check karein and on his
#   lists too. Next morning, more films used than X-ray slips + Free X-rays (the film log's count) makes one card:
#   "Film kharab / dobara li" / "Photo baad mein aayegi".
#   FILES (the parent's): /root/finance/parchi_desk.py 7dfc0aab -> TO_PINS.md5 (one box, two doors mounted) .
#   /root/finance/xray_noslip.py NEW. One table (xray_noslip_answer) on first write. clinic-finance is restarted (seconds).
#   [1/6] kit sums  [2/6] the ground  [3/6] make_s1002.py remakes the desk from the live bytes; walk_s1002 green on the live code with
#   the TO laid over it, RED on the live code as it is (the control) -- both on a COPY of the live database (made-up photos, slips
#   and film counts on future days, counts only)  [4/6] backup, place, read back  [5/6] clinic-finance restarted, healthz 200, the
#   desk and its new door answer, the log clean, the box's own status  [6/6] ON.
#   Any red after [4/6] began: both files put back.  DRY=1: [1]-[3] only.  --undo: both back (the table stays, unread).
#   cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1002kit && \cp -rp /root/deploy/repo/deploy_kits/S1002_XRAY_NO_SLIP /tmp/s1002kit && bash /tmp/s1002kit/install_S1002_XRAY_NO_SLIP.sh
set -u
KIT="S1002_XRAY_NO_SLIP"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"
VPY="${VPY:-$ROOT/wa/venv/bin/python3}"; APY="${APY:-/usr/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
LIVE_DB="${LIVE_DB:-$FD/finance.db}"
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
FILES="parchi_desk.py xray_noslip.py"
declare -A FROM=( [parchi_desk.py]=7dfc0aab [xray_noslip.py]=ABSENT )
SCR="$(mktemp -d /tmp/s1002_inst.XXXXXX)"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8 | sed 's/^ABSENT.*/ABSENT/'; }
say() { echo "$@"; }
bak() { echo "$FD/$1.bak_S1002_${FROM[$1]}"; }
fhz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD /finance/healthz; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$FIN_PORT/finance/healthz"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$FIN_PORT$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(fhz); [ "$h" = 200 ] && break; done; echo "$h"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$1")/.$(basename "$1").s1002" ref="$1"; [ -f "$ref" ] || ref="$FD/parchi_desk.py"
  \cp "$2" "$t" && chmod --reference="$ref" "$t" && chown --reference="$ref" "$t" && mv -f "$t" "$1"; }
put_back() { local bad=0 f
  for f in $FILES; do
    [ "$(m8 "$FD/$f")" = "${FROM[$f]}" ] && continue
    if [ "${FROM[$f]}" = ABSENT ]; then rm -f "$FD/$f"; [ -f "$FD/$f" ] && { say "   !! $f NOT removed"; bad=1; } || say "   $f removed"; continue; fi
    if [ "$(m8 "$(bak "$f")")" = "${FROM[$f]}" ] && swap_in "$FD/$f" "$(bak "$f")" && [ "$(m8 "$FD/$f")" = "${FROM[$f]}" ]; then say "   $f back: ${FROM[$f]}"
    else say "   !! $f NOT back: $(m8 "$FD/$f")"; bad=1; fi; done
  [ "$bad" = 0 ] && CHANGED=0; return $bad; }
restart() { "$SYSTEMCTL" restart "$FSVC"; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restart || true
  say "   $FSVC restarted, finance healthz $(wait200). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restart || true; fi
  release; rm -rf "${SCR:?}"; for f in $FILES; do rm -f "$FD/.$f.s1002"; done
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
trap 'exit 130' INT TERM HUP
py() { local p="$1"; shift; (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-600}" "$p" -W ignore -B "$@" 2>&1); }
allgreen() { echo "$1" | grep -E '^RESULT ' | tail -1 | awk '{split($3,a,"/"); exit !(a[1]==a[2] && a[2]>0)}'; }

if [ "${1:-}" = "--undo" ]; then
  all_from=1; for f in $FILES; do [ "$(m8 "$FD/$f")" = "${FROM[$f]}" ] || all_from=0; done
  [ "$all_from" = 1 ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  for f in $FILES; do h="$(m5 "$FD/$f")"; [ "$h" = "$(pin "to/$f")" ] || [ "$(m8 "$FD/$f")" = "${FROM[$f]}" ] \
      || stop "!! --undo: $f $(m8 "$FD/$f") is not S1002's (a later change?) - not undoing. Tell Claude."; done
  [ "$(m8 "$FD/parchi_desk.py")" = "${FROM[parchi_desk.py]}" ] || [ "$(m8 "$(bak parchi_desk.py)")" = "${FROM[parchi_desk.py]}" ] \
      || stop "!! --undo: the backup of parchi_desk.py is not its FROM - not undoing. Tell Claude."
  take_lock "--undo:" undo; CHANGED=1; put_back || { restart || true; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  T0="$(date +%s)"; restart || { release; say "!! --undo: $FSVC did not restart - tell Claude"; exit 1; }
  h="$(wait200)"; sleep "${NAP:-3}"; bad=$(flog | grep -E "Traceback|NOT mounted" | head -1); FINISHED=1; release
  [ "$h" = 200 ] && [ -z "$bad" ] || { say "!! --undo: the files are back but finance healthz $h ${bad:+/ log: $(echo "$bad" | cut -c1-100)} - send a photo of this screen to Claude."; exit 1; }
  say "$KIT: UNDONE ($FSVC restarted, finance healthz $h, the log clean). The desk is S998's again."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/6] KIT_ID.txt names another kit - nothing installed"
for f in $FILES; do [ -n "$(pin "to/$f")" ] && [ "$(m5 "to/$f")" = "$(pin "to/$f")" ] || stop "!! [1/6] the kit's $f is not as built - nothing installed"; done
say "   [1/6] kit sums ok"
for x in "$APY" "$VPY"; do [ -x "$x" ] || stop "!! [2/6] $x is not there - STOP. Tell Claude."; done
for f in check_screens.py records.py xray_film.py evening_check.py slip_log.py; do [ -f "$FD/$f" ] || stop "!! [2/6] $FD/$f is missing - STOP. Tell Claude."; done
[ -f "$LIVE_DB" ] || stop "!! [2/6] the database is missing - STOP. Tell Claude."
all_to=1; for f in $FILES; do [ "$(m5 "$FD/$f")" = "$(pin "to/$f")" ] || all_to=0; done
[ "$all_to" = 1 ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
for f in $FILES; do h="$(m8 "$FD/$f")"; [ "$h" = "${FROM[$f]}" ] || stop "!! [2/6] $FD/$f is $h, not ${FROM[$f]} - it changed after this kit was built: STOP. Tell Claude."; done
say "   [2/6] the ground: parchi_desk ${FROM[parchi_desk.py]} . xray_noslip absent"
mkdir -p "$SCR/new" "$SCR/old" "$SCR/remade" "$SCR/db"
\cp -p "$FD"/*.py "$SCR/new/" && \cp -p "$FD"/*.py "$SCR/old/" || stop "!! [3/6] could not lay out the walk - nothing installed"
py "$APY" "$KDIR/make_s1002.py" "$FD/parchi_desk.py" "$SCR/remade/parchi_desk.py" > "$SCR/make.txt" || { cat "$SCR/make.txt"; stop "!! [3/6] make_s1002.py refused the live file - nothing installed"; }
[ "$(m5 "$SCR/remade/parchi_desk.py")" = "$(pin "to/parchi_desk.py")" ] || stop "!! [3/6] parchi_desk.py remade from the live bytes is not the kit's TO - nothing installed"
for f in $FILES; do \cp "$KDIR/to/$f" "$SCR/new/$f"; done
for x in "$APY" "$VPY"; do for f in $FILES; do (cd "$SCR" && "$x" -c 'import py_compile,sys
py_compile.compile(sys.argv[2], cfile=sys.argv[1], doraise=True)' "$SCR/x.pyc" "$SCR/new/$f") || stop "!! [3/6] $f does not compile under $x - nothing installed"; done; done
if [ -n "${WALK_CMD:-}" ]; then W="$($WALK_CMD new)"; WC="$($WALK_CMD old)"; else
  W="$(py "$VPY" "$KDIR/walk_s1002.py" "$SCR/new" "$LIVE_DB" new "$SCR/db")"
  WC="$(py "$VPY" "$KDIR/walk_s1002.py" "$SCR/old" "$LIVE_DB" old "$SCR/db")"; fi
allgreen "$W" || { echo "$W" | grep -E "FAIL|Error" | head -8; stop "!! [3/6] walk_s1002 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/6] the control (the walk on the live code as it is) did not go red - nothing installed"
say "   [3/6] walk $(echo "$W" | grep '^RESULT' | tail -1); control red ($(echo "$WC" | grep '^RESULT' | tail -1)); the desk remade from the live bytes"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/6]" install
f0=$(fhz); [ "$f0" = 200 ] || stop "!! [4/6] finance healthz $f0 before the install - nothing installed"
\cp -p "$FD/parchi_desk.py" "$(bak parchi_desk.py)" && chmod 600 "$(bak parchi_desk.py)" && [ "$(m8 "$(bak parchi_desk.py)")" = "${FROM[parchi_desk.py]}" ] \
  || stop "!! [4/6] the backup of parchi_desk.py did not read back - nothing placed"
CHANGED=1
for f in xray_noslip.py parchi_desk.py; do swap_in "$FD/$f" "$KDIR/to/$f" && [ "$(m5 "$FD/$f")" = "$(pin "to/$f")" ] || restore "[4/6] $f did not read back"
  [ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$; done
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/6] forced red (rehearsal)"
say "   [4/6] placed and read back: parchi_desk $(m8 "$FD/parchi_desk.py") . xray_noslip $(m8 "$FD/xray_noslip.py") (backup kept)"
T0="$(date +%s)"; restart || restore "$FSVC did not restart"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
d1=$(door /finance/slips/desk); case "$d1" in 404|000|5*) restore "the slip desk answers $d1";; esac
d2=$(door /finance/slips/desk/api/xns); case "$d2" in 404|000|5*) restore "the box's door answers $d2";; esac
sleep "${NAP:-3}"; bad=$(flog | grep -E "Traceback|NOT mounted" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
st="$(cd "$SCR" && "$VPY" -B "$FD/xray_noslip.py" --status --db "$LIVE_DB" 2>&1 | tail -1 | cut -c1-160)"
echo "$st" | grep -q "^XNS S1002" || restore "the box's own status: $(echo "$st" | cut -c1-100)"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/6] forced red (rehearsal)"
say "   [5/6] $FSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): healthz $c1 . the desk $d1 . the box's door $d2 (login-gated) . the log clean . $st"
FINISHED=1; CHANGED=0; release
say "   [6/6] ON: 'X-ray hua, parchi nahi' on the slip desk (https://followup.dr-manoj.in/finance/slips/desk)"
say "$KIT: INSTALLED. Undo: bash $KDIR/install_S1002_XRAY_NO_SLIP.sh --undo"
