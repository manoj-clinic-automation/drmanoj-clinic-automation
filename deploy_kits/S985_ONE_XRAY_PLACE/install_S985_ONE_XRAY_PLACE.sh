#!/bin/bash
# install_S985_ONE_XRAY_PLACE.sh -- S985 (the parent, S549, 29-Nov-2026; D1120, his "Ok" 00:39 IST on the X-ray screen).
#   ONE owner page, X-rays (https://followup.dr-manoj.in/finance/slips/xray): Today . Film & stock . X-ray list . Costs . Prices &
#   films per X-ray -- each tab the page's own code. His old /finance/slips/film/log and /finance/slips/lists/xray open the new tabs
#   (his login only; staff and Dr Bhawna unchanged). Tiles: NEW 'X-rays'; 'X-ray & procedures' -> 'Procedures'.
#   FILES: /root/finance/xray_film.py 8f2f9080 -> TO . clinic_lists.py 58d754fb -> TO . NEW /root/finance/xray_place.py .
#          /root/portal/portal.py 9061ac17 -> TO.  The Scan App's assets.db is read READ ONLY; no Scan App file changes.
#   [1/6] kit sums  [2/6] the FROMs  [3/6] make_s985 remakes the TOs from the live bytes; the walk green on the TO, red on the live
#   code (a COPY of the database; pages by hash and status only)  [4/6] backups, swap, read-back  [5/6] restart finance + portal,
#   health, the X-rays door, the logs clean  [6/6] ON.  Any red after [4/6] began, or the run killed: all put back.  DRY=1: [1]-[3].
#   --undo: every file back (xray_place.py removed), both services restarted.
#   cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s985kit && \cp -rp /root/deploy/repo/deploy_kits/S985_ONE_XRAY_PLACE /tmp/s985kit && bash /tmp/s985kit/install_S985_ONE_XRAY_PLACE.sh
set -u
KIT="S985_ONE_XRAY_PLACE"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; PD="${PD:-$ROOT/portal}"
VPY="${VPY:-$ROOT/wa/venv/bin/python3}"; ASSETS="${ASSETS:-$ROOT/assetapp/assets.db}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; OFFSW="${OFFSW:-/root/deploy/_off/DOCTOR_AUTO_OFF}"
FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; PPORT="${PPORT:-8099}"; PSVC="${PSVC:-clinic-portal}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; LIVE_DB="${LIVE_DB:-$FD/finance.db}"
NAMES="xray_film clinic_lists xray_place portal"
path_of() { case "$1" in portal) echo "$PD/portal.py";; *) echo "$FD/$1.py";; esac; }
from_of() { case "$1" in xray_film) echo 8f2f908009ac533068c0dee43628b5e2;; clinic_lists) echo 58d754fb8145a44685ed777b6cd612bc;; portal) echo 9061ac17c1cc96757ceec3c81a5fde44;; xray_place) echo ABSENT;; esac; }
to_of() { awk -v n="to/$1.py" '$2==n{print $1}' "$KDIR/TO_PINS.md5"; }
SCR="$(mktemp -d /tmp/s985_inst.XXXXXX)"; chmod 700 "$SCR"; TOOK_LOCK=0; OFF_MINE=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
bak_of() { local f; f="$(from_of "$1")"; echo "$(path_of "$1").bak_S985_${f:0:8}"; }
hget() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" -u "$PSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hget "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release() { [ "$OFF_MINE" = 1 ] && rm -f "$OFFSW"; OFF_MINE=0; [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"
  if [ ! -e "$OFFSW" ]; then mkdir -p "$(dirname "$OFFSW")" && echo "$KIT $(date '+%F %T')" > "$OFFSW" && OFF_MINE=1; fi; }
swap_in() { local t="$(dirname "$1")/.$(basename "$1").s985" ref="$1"; [ -f "$1" ] || ref="$3"
  \cp "$2" "$t" && chmod --reference="$ref" "$t" && chown --reference="$ref" "$t" && mv -f "$t" "$1"; }
put_back() { local n p f bad=0
  for n in $NAMES; do p="$(path_of "$n")"; f="$(from_of "$n")"
    [ "$(m5 "$p")" = "$f" ] && continue
    if [ "$f" = ABSENT ]; then rm -f "$p"; [ -f "$p" ] && { say "   !! $n.py NOT removed"; bad=1; } || say "   $n.py removed"; continue; fi
    if [ "$(m5 "$(bak_of "$n")")" = "$f" ] && swap_in "$p" "$(bak_of "$n")" "$p" && [ "$(m5 "$p")" = "$f" ]; then say "   $n.py back: ${f:0:8}"
    else say "   !! $n.py NOT back: $(m8 "$p") (backup $(m8 "$(bak_of "$n")"))"; bad=1; fi
  done; [ "$bad" = 0 ] && CHANGED=0; return $bad; }
restart() { "$SYSTEMCTL" restart "$FSVC" && "$SYSTEMCTL" restart "$PSVC"; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restart || true
  say "   restarted: finance $(wait200 "$FIN_PORT" /finance/healthz), portal $(wait200 "$PPORT" /portal/health). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restart || true; fi
  release; rm -rf "${SCR:?}"; rm -f "$FD"/.*.py.s985 "$PD"/.portal.py.s985; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
trap 'exit 130' INT TERM HUP
py() { local x="$1"; shift; (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-900}" "$x" -W ignore -B "$@" 2>&1); }
all_to() { local n; for n in $NAMES; do [ "$(m5 "$(path_of "$n")")" = "$(to_of "$n")" ] || return 1; done; return 0; }

if [ "${1:-}" = "--undo" ]; then
  all_from=1; for n in $NAMES; do [ "$(m5 "$(path_of "$n")")" = "$(from_of "$n")" ] || all_from=0; done
  [ "$all_from" = 1 ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  for n in $NAMES; do h="$(m5 "$(path_of "$n")")"
    [ "$h" = "$(to_of "$n")" ] || [ "$h" = "$(from_of "$n")" ] || stop "!! --undo: $n.py is ${h:0:8}, neither S985's nor its FROM (a later kit?) - not undoing. Tell Claude."
    f="$(from_of "$n")"; [ "$f" = ABSENT ] || [ "$h" = "$f" ] || [ "$(m5 "$(bak_of "$n")")" = "$f" ] || stop "!! --undo: the backup of $n.py is not its FROM - not undoing. Tell Claude."
  done
  take_lock "--undo:" undo; CHANGED=1
  put_back || { restart || true; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  restart || true; h1=$(wait200 "$FIN_PORT" /finance/healthz); h2=$(wait200 "$PPORT" /portal/health); release
  [ "$h1" = 200 ] && [ "$h2" = 200 ] || { say "!! UNDONE but finance $h1, portal $h2 - send a photo of this screen to Claude."; exit 1; }
  say "$KIT: UNDONE (finance $h1, portal $h2; the film log, the lists and the tiles as before)"; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/6] KIT_ID.txt names another kit - nothing installed"
for n in $NAMES; do [ -n "$(to_of "$n")" ] && [ "$(m5 "$KDIR/to/$n.py")" = "$(to_of "$n")" ] || stop "!! [1/6] the kit's $n.py is not as built - nothing installed"; done
say "   [1/6] kit sums ok"
[ -x "$VPY" ] || stop "!! [2/6] $VPY is not there - STOP. Tell Claude."
all_to && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
for n in $NAMES; do h="$(m5 "$(path_of "$n")")"; [ "$h" = "$(from_of "$n")" ] || stop "!! [2/6] $(path_of "$n") is ${h:0:8}, not $(from_of "$n" | cut -c1-8) - it changed after this kit was built: STOP. Tell Claude."; done
for n in "$FD/owner_sheets.py" "$LIVE_DB" "$PD/tile_grants.json"; do [ -f "$n" ] || stop "!! [2/6] $n is missing - STOP. Tell Claude."; done
say "   [2/6] the ground: xray_film 8f2f9080 . clinic_lists 58d754fb . portal 9061ac17 . xray_place absent"
mkdir -p "$SCR/new" "$SCR/old" "$SCR/live_from" "$SCR/remade"
\cp -p "$FD"/*.py "$SCR/old/" && \cp -p "$FD"/*.py "$SCR/new/" && \cp -p "$FD/xray_film.py" "$FD/clinic_lists.py" "$PD/portal.py" "$SCR/live_from/" \
  || stop "!! [3/6] could not lay out the walk - nothing installed"
"$VPY" -c 'import sqlite3,sys; s=sqlite3.connect(sys.argv[1]); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close()' "$LIVE_DB" "$SCR/db.copy" && chmod 600 "$SCR/db.copy" \
  || stop "!! [3/6] could not copy the database into the scratch - nothing installed"
py "$VPY" "$KDIR/make_s985.py" "$SCR/live_from" "$SCR/remade" > "$SCR/make.txt" || { cat "$SCR/make.txt"; stop "!! [3/6] make_s985.py refused the live files - nothing installed"; }
for n in xray_film clinic_lists portal; do [ "$(m5 "$SCR/remade/$n.py")" = "$(to_of "$n")" ] || stop "!! [3/6] $n.py remade from the live bytes is not the kit's TO - nothing installed"; done
\cp "$KDIR/to/xray_film.py" "$KDIR/to/clinic_lists.py" "$KDIR/to/xray_place.py" "$SCR/new/"
for f in "$SCR/new/xray_film.py" "$SCR/new/clinic_lists.py" "$SCR/new/xray_place.py" "$KDIR/to/portal.py"; do
  (cd "$SCR" && "$VPY" -c 'import py_compile,sys; py_compile.compile(sys.argv[2], cfile=sys.argv[1], doraise=True)' "$SCR/x.pyc" "$f") \
    || stop "!! [3/6] $(basename "$f") does not compile under $VPY - nothing installed"; done
if [ -n "${WALK_CMD:-}" ]; then W="$($WALK_CMD new)"; else W="$(py "$VPY" "$KDIR/walk_s985.py" "$SCR/old" "$SCR/new" "$SCR/db.copy" "$ASSETS")"; fi
echo "$W" | tail -1 | grep -q ", 0 FAIL$" || { echo "$W" | grep -E "FAIL" | head -8; stop "!! [3/6] the walk is not all green here - nothing installed. Send a photo to Claude."; }
if [ -n "${WALK_CMD:-}" ]; then WC="$($WALK_CMD old)"; else WC="$(py "$VPY" "$KDIR/walk_s985.py" "$SCR/old" "$SCR/old" "$SCR/db.copy")"; fi
echo "$WC" | tail -1 | grep -q ", 0 FAIL$" && stop "!! [3/6] the control (the walk on the live code as it is) did not go red - nothing installed"
rm -f "$SCR/db.copy"
say "   [3/6] $(echo "$W" | tail -1); control red ($(echo "$WC" | tail -1 | sed 's/^WALK S985: //')); the TOs remade from the live bytes"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/6]" install
f0=$(hget "$FIN_PORT" /finance/healthz); p0=$(hget "$PPORT" /portal/health)
[ "$f0" = 200 ] && [ "$p0" = 200 ] || stop "!! [4/6] health before the install: finance $f0, portal $p0 - nothing installed"
for n in xray_film clinic_lists portal; do b="$(bak_of "$n")"; \cp -p "$(path_of "$n")" "$b" && chmod 600 "$b" && [ "$(m5 "$b")" = "$(from_of "$n")" ] \
  || stop "!! [4/6] the backup of $n.py did not read back - nothing placed"; done
CHANGED=1
for n in $NAMES; do swap_in "$(path_of "$n")" "$KDIR/to/$n.py" "$FD/xray_film.py" && [ "$(m5 "$(path_of "$n")")" = "$(to_of "$n")" ] || restore "[4/6] $n.py did not read back"; done
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/6] forced red (rehearsal)"
restart || restore "a service did not restart"
c1=$(wait200 "$FIN_PORT" /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
c2=$(wait200 "$PPORT" /portal/health); [ "$c2" = 200 ] || restore "portal health $c2 after the restart"
d1=$(hget "$FIN_PORT" /finance/slips/xray); case "$d1" in 404|000|5*) restore "the X-rays page answers $d1";; esac
d2=$(hget "$FIN_PORT" /finance/slips/film/log); case "$d2" in 404|000|5*) restore "the film log answers $d2";; esac
sleep "${NAP:-3}"; bad=$(flog | grep -E "Traceback|SyntaxError|xray_place NOT mounted|xray_film NOT mounted|clinic_lists NOT mounted" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/6] forced red (rehearsal)"
say "   [4/6] placed and read back: xray_film $(m8 "$FD/xray_film.py") . clinic_lists $(m8 "$FD/clinic_lists.py") . xray_place $(m8 "$FD/xray_place.py") . portal $(m8 "$PD/portal.py")"
say "   [5/6] $FSVC + $PSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): finance $c1, portal $c2, X-rays $d1 . film log $d2 (login-gated); the logs clean"
FINISHED=1; CHANGED=0; release
say "   [6/6] ON: the X-rays tile opens https://followup.dr-manoj.in/finance/slips/xray"
say "$KIT: INSTALLED. Undo: bash $KDIR/install_S985_ONE_XRAY_PLACE.sh --undo"
