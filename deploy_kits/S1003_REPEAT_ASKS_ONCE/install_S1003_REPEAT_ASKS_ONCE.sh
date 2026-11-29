#!/bin/bash
# install_S1003_REPEAT_ASKS_ONCE.sh -- S1003 (the parent, S562, 29-Nov-2026; D1109 screen 5 of the six, his "ok" 13:42 28-Nov, FINAL):
#   A REPEATED LINE ON ONE SLIP ASKS ONCE. On Shavez's X-ray / Proc slip, the same X-ray or procedure written a second time asks one
#   question before Save -- a study with sides: "Yeh line do baar hai -- dono taraf ka X-ray hua?" [Haan -- Left + Right] [Ek hi tha
#   -- doosri hatao]; with no sides: "... do baar hua?" [Haan -- do baar] [Ek hi tha -- doosri hatao]. Save stays grey until it is
#   answered. "Haan -- Left + Right" writes Left and Right on the slip, so the next morning's match takes a double Docterz bill as
#   right with no question to anyone.
#   FILE (the parent's): /root/finance/parchi_desk.py fd60dc09 -> TO_PINS.md5 (the page's own script and words only). No table, no
#   setting. clinic-finance is restarted (seconds).
#   [1/6] kit sums  [2/6] the ground  [3/6] make_s1003.py remakes the desk from the live bytes; walk_s1003 green on the live code with
#   the TO laid over it, RED on the live code as it is (the control) -- the page rendered from a COPY of the live database (nothing
#   written); the taps themselves were walked in a browser engine on the device VM (walk_s1003_browser.js)  [4/6] backup, place,
#   read back  [5/6] clinic-finance restarted, healthz 200, the desk answers, the log clean  [6/6] ON.
#   Any red after [4/6] began: the file put back.  DRY=1: [1]-[3] only.  --undo: the file back.
#   cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1003kit && \cp -rp /root/deploy/repo/deploy_kits/S1003_REPEAT_ASKS_ONCE /tmp/s1003kit && bash /tmp/s1003kit/install_S1003_REPEAT_ASKS_ONCE.sh
set -u
KIT="S1003_REPEAT_ASKS_ONCE"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"
VPY="${VPY:-$ROOT/wa/venv/bin/python3}"; APY="${APY:-/usr/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
LIVE_DB="${LIVE_DB:-$FD/finance.db}"
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
FILES="parchi_desk.py"
declare -A FROM=( [parchi_desk.py]=fd60dc09 )
SCR="$(mktemp -d /tmp/s1003_inst.XXXXXX)"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
bak() { echo "$FD/$1.bak_S1003_${FROM[$1]}"; }
fhz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD /finance/healthz; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$FIN_PORT/finance/healthz"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$FIN_PORT$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(fhz); [ "$h" = 200 ] && break; done; echo "$h"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$1")/.$(basename "$1").s1003"
  \cp "$2" "$t" && chmod --reference="$1" "$t" && chown --reference="$1" "$t" && mv -f "$t" "$1"; }
put_back() { local bad=0 f
  for f in $FILES; do
    [ "$(m8 "$FD/$f")" = "${FROM[$f]}" ] && continue
    if [ "$(m8 "$(bak "$f")")" = "${FROM[$f]}" ] && swap_in "$FD/$f" "$(bak "$f")" && [ "$(m8 "$FD/$f")" = "${FROM[$f]}" ]; then say "   $f back: ${FROM[$f]}"
    else say "   !! $f NOT back: $(m8 "$FD/$f")"; bad=1; fi; done
  [ "$bad" = 0 ] && CHANGED=0; return $bad; }
restart() { "$SYSTEMCTL" restart "$FSVC"; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restart || true
  say "   $FSVC restarted, finance healthz $(wait200). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restart || true; fi
  release; rm -rf "${SCR:?}"; for f in $FILES; do rm -f "$FD/.$f.s1003"; done
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
trap 'exit 130' INT TERM HUP
py() { local p="$1"; shift; (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-600}" "$p" -W ignore -B "$@" 2>&1); }
allgreen() { echo "$1" | grep -E '^RESULT ' | tail -1 | awk '{split($3,a,"/"); exit !(a[1]==a[2] && a[2]>0)}'; }

if [ "${1:-}" = "--undo" ]; then
  f=parchi_desk.py; h="$(m5 "$FD/$f")"
  [ "${h:0:8}" = "${FROM[$f]}" ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  [ "$h" = "$(pin "to/$f")" ] || stop "!! --undo: $f ${h:0:8} is not S1003's (a later change?) - not undoing. Tell Claude."
  [ "$(m8 "$(bak "$f")")" = "${FROM[$f]}" ] || stop "!! --undo: the backup of $f is not its FROM - not undoing. Tell Claude."
  take_lock "--undo:" undo; CHANGED=1; put_back || { restart || true; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  T0="$(date +%s)"; restart || { release; say "!! --undo: $FSVC did not restart - tell Claude"; exit 1; }
  h="$(wait200)"; sleep "${NAP:-3}"; bad=$(flog | grep -E "Traceback|NOT mounted" | head -1); FINISHED=1; release
  [ "$h" = 200 ] && [ -z "$bad" ] || { say "!! --undo: the file is back but finance healthz $h ${bad:+/ log: $(echo "$bad" | cut -c1-100)} - send a photo of this screen to Claude."; exit 1; }
  say "$KIT: UNDONE ($FSVC restarted, finance healthz $h, the log clean). The slip desk is S1002's again."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/6] KIT_ID.txt names another kit - nothing installed"
for f in $FILES; do [ -n "$(pin "to/$f")" ] && [ "$(m5 "to/$f")" = "$(pin "to/$f")" ] || stop "!! [1/6] the kit's $f is not as built - nothing installed"; done
say "   [1/6] kit sums ok"
for x in "$APY" "$VPY"; do [ -x "$x" ] || stop "!! [2/6] $x is not there - STOP. Tell Claude."; done
[ -f "$LIVE_DB" ] && [ -f "$FD/slip_log.py" ] && [ -f "$FD/xray_noslip.py" ] || stop "!! [2/6] the database, the slip log or S1002 is missing - STOP. Tell Claude."
f=parchi_desk.py
[ "$(m5 "$FD/$f")" = "$(pin "to/$f")" ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
h="$(m8 "$FD/$f")"; [ "$h" = "${FROM[$f]}" ] || stop "!! [2/6] $FD/$f is $h, not ${FROM[$f]} - it changed after this kit was built: STOP. Tell Claude."
say "   [2/6] the ground: parchi_desk ${FROM[$f]}"
mkdir -p "$SCR/new" "$SCR/old" "$SCR/remade" "$SCR/db"
\cp -p "$FD"/*.py "$SCR/new/" && \cp -p "$FD"/*.py "$SCR/old/" || stop "!! [3/6] could not lay out the walk - nothing installed"
py "$APY" "$KDIR/make_s1003.py" "$FD/$f" "$SCR/remade/$f" > "$SCR/make.txt" || { cat "$SCR/make.txt"; stop "!! [3/6] make_s1003.py refused the live file - nothing installed"; }
[ "$(m5 "$SCR/remade/$f")" = "$(pin "to/$f")" ] || stop "!! [3/6] $f remade from the live bytes is not the kit's TO - nothing installed"
\cp "$KDIR/to/$f" "$SCR/new/$f"
for x in "$APY" "$VPY"; do (cd "$SCR" && "$x" -c 'import py_compile,sys
py_compile.compile(sys.argv[2], cfile=sys.argv[1], doraise=True)' "$SCR/x.pyc" "$SCR/new/$f") || stop "!! [3/6] $f does not compile under $x - nothing installed"; done
if [ -n "${WALK_CMD:-}" ]; then W="$($WALK_CMD new)"; WC="$($WALK_CMD old)"; else
  W="$(py "$VPY" "$KDIR/walk_s1003.py" "$SCR/new" "$LIVE_DB" new "$SCR/db")"
  WC="$(py "$VPY" "$KDIR/walk_s1003.py" "$SCR/old" "$LIVE_DB" old "$SCR/db")"
  fi
allgreen "$W" || { echo "$W" | grep -E "FAIL|Error" | head -8; stop "!! [3/6] walk_s1003 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/6] the control (the walk on the live code as it is) did not go red - nothing installed"
say "   [3/6] walk $(echo "$W" | grep '^RESULT' | tail -1); control red ($(echo "$WC" | grep '^RESULT' | tail -1)); the desk remade from the live bytes"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/6]" install
f0=$(fhz); [ "$f0" = 200 ] || stop "!! [4/6] finance healthz $f0 before the install - nothing installed"
\cp -p "$FD/$f" "$(bak "$f")" && chmod 600 "$(bak "$f")" && [ "$(m8 "$(bak "$f")")" = "${FROM[$f]}" ] || stop "!! [4/6] the backup of $f did not read back - nothing placed"
CHANGED=1
swap_in "$FD/$f" "$KDIR/to/$f" && [ "$(m5 "$FD/$f")" = "$(pin "to/$f")" ] || restore "[4/6] $f did not read back"
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/6] forced red (rehearsal)"
say "   [4/6] placed and read back: parchi_desk $(m8 "$FD/$f") (backup kept)"
T0="$(date +%s)"; restart || restore "$FSVC did not restart"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
d1=$(door /finance/slips/desk/api/xns); case "$d1" in 404|000|5*) restore "the X-ray box's door answers $d1";; esac
d2=$(door /finance/slips/desk); case "$d2" in 404|000|5*) restore "the slip desk answers $d2";; esac
sleep "${NAP:-3}"; bad=$(flog | grep -E "Traceback|NOT mounted" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/6] forced red (rehearsal)"
say "   [5/6] $FSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): healthz $c1 . the X-ray box's door $d1 . the desk $d2 (login-gated) . the log clean"
FINISHED=1; CHANGED=0; release
say "   [6/6] ON: a repeated line on the X-ray / Proc slip asks once before Save (https://followup.dr-manoj.in/finance/slips/desk)"
say "$KIT: INSTALLED. Undo: bash $KDIR/install_S1003_REPEAT_ASKS_ONCE.sh --undo"
