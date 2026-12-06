#!/bin/bash
# install_S1128_FILM_ADD_SAFE.sh -- S1128 (the parent, S626, 06-Dec-2026; his words 12:37-12:50 'build both').
#   (1) X-rays > Film & stock (his login): the 'Correct a morning count' form ignores the Enter key -- a button must be tapped (an
#   Enter sent 'Save correction' for a missing morning); 'no count on that day' names 'Add as a missing morning'.
#   (2) The morning count page (staff, and his): when the films on the slips since the last count ran past the films left, that
#   size's card carries one amber line with the worked-out figure and the new-box tick is set already. Nothing is written by itself.
#   FILE (the parent's): /root/finance/xray_film.py df7eb5d9 (S1123's TO) -> TO (one block appended). clinic-finance restarted.
#   [1/6] kit sums  [2/6] the ground  [3/6] make_s1128.py remakes the TO from the live bytes; walk_s1128 green on a copy of the live
#   database, RED on the live code (the control)  [4/6] backup, place, read back  [5/6] restart, healthz, the doors, the log
#   [6/6] ON. Any red after [4/6] began: the file put back. DRY=1: [1]-[3] only.
#   --undo: bash /root/deploy/repo/deploy_kits/S1128_FILM_ADD_SAFE/install_S1128_FILM_ADD_SAFE.sh --undo
#   cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1128kit && \cp -rp /root/deploy/repo/deploy_kits/S1128_FILM_ADD_SAFE /tmp/s1128kit && bash /tmp/s1128kit/install_S1128_FILM_ADD_SAFE.sh
set -u
KIT="S1128_FILM_ADD_SAFE"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"
APY="${APY:-/usr/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
LIVE_DB="${LIVE_DB:-$FD/finance.db}"
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
F="xray_film.py"; FROM8="df7eb5d9"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1128_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
LIVE="$FD/$F"; BAK="$FD/$F.bak_S1128_$FROM8"
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
BADRE='/(xray_place|xray_film)\.py", line|xray_place NOT mounted|S11(11|23|28) .*NOT (drawn|mounted)'
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$1")/.$(basename "$1").s1128"
  \cp "$2" "$t" && chmod --reference="$1" "$t" && chown --reference="$1" "$t" && mv -f "$t" "$1"; }
put_back() { [ "$(m8 "$LIVE")" = "$FROM8" ] && { CHANGED=0; return 0; }
  if [ "$(m8 "$BAK")" = "$FROM8" ] && swap_in "$LIVE" "$BAK" && [ "$(m8 "$LIVE")" = "$FROM8" ]; then say "   $F back: $FROM8"; CHANGED=0; return 0; fi
  say "   !! $F NOT back: $(m8 "$LIVE")"; return 1; }
restart() { "$SYSTEMCTL" restart "$FSVC"; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restart || true
  say "   restarted: finance $(wait200 "$FIN_PORT" /finance/healthz). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restart || true; fi
  release; rm -rf "${SCR:?}"; rm -f "$FD/.$F.s1128"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
py() { local p="$1"; shift; (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-900}" "$p" -W ignore -B "$@" 2>&1); }
allgreen() { echo "$1" | grep -E '^RESULT ' | tail -1 | awk '{split($3,a,"/"); exit !(a[1]==a[2] && a[2]>0)}'; }
lay() { mkdir -p "$1/finance"; \cp -p "$FD"/*.py "$FD"/*.html "$FD"/*.json "$1/finance/" 2>/dev/null
  find "$1" -maxdepth 2 \( -iname '*config*' -o -iname '*secret*' -o -name '*.db' \) -type f -delete; }

if [ "${1:-}" = "--undo" ]; then
  h="$(m5 "$LIVE")"; [ "${h:0:8}" = "$FROM8" ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  [ "$h" = "$(pin "to/$F")" ] || stop "!! --undo: $F ${h:0:8} is not S1128's (a later change?) - not undoing. Tell Claude."
  [ "$(m8 "$BAK")" = "$FROM8" ] || stop "!! --undo: the backup of $F is not its FROM - not undoing. Tell Claude."
  take_lock "--undo:" undo; CHANGED=1; put_back || { restart || true; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  T0="$(date +%s)"; restart || { release; say "!! --undo: the restart failed - tell Claude"; exit 1; }
  h1="$(wait200 "$FIN_PORT" /finance/healthz)"; sleep "${NAP:-3}"
  bad=$(flog | grep -E "$BADRE" | head -1); FINISHED=1; release
  [ "$h1" = 200 ] && [ -z "$bad" ] || { say "!! --undo: the file is back but finance $h1 ${bad:+/ log: $(echo "$bad" | cut -c1-100)} - send a photo of this screen to Claude."; exit 1; }
  say "$KIT: UNDONE (finance restarted, healthz $h1, the log clean)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/6] KIT_ID.txt names another kit - nothing installed"
[ -n "$(pin "to/$F")" ] && [ "$(m5 "to/$F")" = "$(pin "to/$F")" ] || stop "!! [1/6] the kit's $F is not as built - nothing installed"
say "   [1/6] kit sums ok"
[ -x "$APY" ] || stop "!! [2/6] $APY is not there - STOP. Tell Claude."
[ -f "$LIVE_DB" ] || stop "!! [2/6] the database is missing - STOP. Tell Claude."
[ "$(m5 "$LIVE")" = "$(pin "to/$F")" ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
h="$(m8 "$LIVE")"; [ "$h" = "$FROM8" ] || stop "!! [2/6] $LIVE is $h, not $FROM8 - it changed after this kit was built: STOP. Tell Claude."
say "   [2/6] the ground: $F $FROM8"
py "$APY" "$KDIR/make_s1128.py" "$LIVE" "$SCR/remade" > "$SCR/make.txt" || { cat "$SCR/make.txt"; stop "!! [3/6] make_s1128.py refused the live file - nothing installed"; }
[ "$(m5 "$SCR/remade/$F")" = "$(pin "to/$F")" ] || stop "!! [3/6] $F remade from the live bytes is not the kit's TO - nothing installed"
lay "$SCR/new"; lay "$SCR/old"
[ -f "$SCR/old/finance/xray_place.py" ] && [ -f "$SCR/old/finance/xray_film.py" ] || stop "!! [3/6] could not lay out the walk - nothing installed"
\cp "$KDIR/to/$F" "$SCR/new/finance/"
(cd "$SCR" && "$APY" -c 'import py_compile,sys
py_compile.compile(sys.argv[2], cfile=sys.argv[1], doraise=True)' "$SCR/x.pyc" "$SCR/new/finance/$F") || stop "!! [3/6] $F does not compile - nothing installed"
if [ -n "${WALK_CMD:-}" ]; then W="$($WALK_CMD new)"; WC="$($WALK_CMD old)"; else
  W="$(py "$APY" "$KDIR/walk_s1128.py" "$SCR/new" "$SCR/old" "$LIVE_DB" "$SCR/wn")"
  WC="$(py "$APY" "$KDIR/walk_s1128.py" "$SCR/old" "$SCR/old" "$LIVE_DB" "$SCR/wo")"; fi
allgreen "$W" || { echo "$W" | grep -E "FAIL|Error|HALF" | head -8; stop "!! [3/6] walk_s1128 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/6] the control (the walk on the live code as it is) did not go red - nothing installed"
say "   [3/6] walk $(echo "$W" | grep '^RESULT' | tail -1); control red ($(echo "$WC" | grep '^RESULT' | tail -1)); TO remade from the live bytes"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/6]" install
f0=$(hz "$FIN_PORT" /finance/healthz); [ "$f0" = 200 ] || stop "!! [4/6] before the install finance healthz $f0 - nothing installed"
\cp -p "$LIVE" "$BAK" && chmod 600 "$BAK" && [ "$(m8 "$BAK")" = "$FROM8" ] || stop "!! [4/6] the backup of $F did not read back - nothing placed"
CHANGED=1
swap_in "$LIVE" "$KDIR/to/$F" && [ "$(m5 "$LIVE")" = "$(pin "to/$F")" ] || restore "[4/6] $F did not read back"
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/6] forced red (rehearsal)"
say "   [4/6] placed and read back: $F $(m8 "$LIVE") (backup kept: $BAK)"
T0="$(date +%s)"; restart || restore "the restart of $FSVC"
c1=$(wait200 "$FIN_PORT" /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
for u in /finance/slips/xray /finance/slips/xray/api/healthz /finance/slips/film/log /finance/slips/film/subah; do
  d=$(door "$FIN_PORT" "$u"); case "$d" in 404|000|5*) restore "$u answered $d";; esac; done
sleep "${NAP:-3}"; bad=$(flog | grep -E "$BADRE" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
flog | grep -q "xray_film mounted S1128" || restore "the finance log does not say 'xray_film mounted S1128'"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/6] forced red (rehearsal)"
say "   [5/6] $FSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): healthz $c1 . X-rays, the film log and the morning count answer (login-gated) . the log clean"
FINISHED=1; CHANGED=0; release
say "   [6/6] ON: https://followup.dr-manoj.in/finance/slips/film/subah -- the new-box line; Film & stock: Enter no longer saves a correction"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_S1128_FILM_ADD_SAFE.sh --undo"
