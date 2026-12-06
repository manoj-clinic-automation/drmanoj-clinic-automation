#!/bin/bash
# install_S1110_PATIENTS_FOLDER.sh -- S1110 (the parent, S622, 06-Dec-2026). THE S620 PLAN K1, his rulings 08:33 IST ("I don't like Hindi
#   names in my portal"; the slip desk and the check ONE tile) and his OK 08:43 on mock-up v1.1.
#   His Patients folder goes from 11 tiles to 6: X-rays . Procedures . Patient records . Slip desk . Online booking . Vitals & Plan.
#   NEW Slip desk (https://followup.dr-manoj.in/finance/slips/deskplace): the parchi desk and his X-ray photos & lab reports page as two
#   tabs, his login only. Every name on his home in English (display only). Every page stays live; staff homes untouched.
#   FILES (the parent's): /root/portal/portal.py 23505ad4 -> TO (one block before __main__) . /root/portal/tile_grants.json v50 325a7655
#   -> v51 (manoj: six names masked, Slip desk granted) . /root/finance/parchi_desk.py 374a818b -> TO (one block appended: mounts the page)
#   . NEW /root/finance/desk_place.py. clinic-finance and clinic-portal are restarted (seconds). No table, no crontab, no setting.
#   [1/6] kit sums  [2/6] the ground  [3/6] make_s1110.py remakes the three TOs from the live bytes; walk_s1110 green on copies (the real
#   portal, the real desk on a copy of the live database), RED on the live code (the control)  [4/6] backups, place, read back
#   [5/6] restart both, healthz, the doors, the log clean  [6/6] ON. Any red after [4/6] began: every file put back, desk_place.py
#   taken out.  DRY=1: [1]-[3] only.  --undo (bash /root/deploy/repo/deploy_kits/S1110_PATIENTS_FOLDER/install_S1110_PATIENTS_FOLDER.sh
#   --undo): the three files back, desk_place.py set aside.
#   cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1110kit && \cp -rp /root/deploy/repo/deploy_kits/S1110_PATIENTS_FOLDER /tmp/s1110kit && bash /tmp/s1110kit/install_S1110_PATIENTS_FOLDER.sh
set -u
KIT="S1110_PATIENTS_FOLDER"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; PD="${PD:-$ROOT/portal}"; WD="${WD:-$ROOT/wa}"
VPY="${VPY:-$ROOT/wa/venv/bin/python3}"; APY="${APY:-/usr/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; PPORT="${PPORT:-8099}"; PSVC="${PSVC:-clinic-portal}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
LIVE_DB="${LIVE_DB:-$FD/finance.db}"
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
FILES="portal.py tile_grants.json parchi_desk.py desk_place.py"
declare -A FROM=( [portal.py]=23505ad4 [tile_grants.json]=325a7655 [parchi_desk.py]=374a818b [desk_place.py]=ABSENT )
dir_of() { case "$1" in portal.py|tile_grants.json) echo "$PD";; *) echo "$FD";; esac; }
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1110_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
live() { echo "$(dir_of "$1")/$1"; }
bak() { echo "$(dir_of "$1")/$1.bak_S1110_${FROM[$1]}"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" -u "$PSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$1")/.$(basename "$1").s1110"
  if [ -f "$1" ]; then \cp "$2" "$t" && chmod --reference="$1" "$t" && chown --reference="$1" "$t" && mv -f "$t" "$1"
  else \cp "$2" "$t" && chmod --reference="$(live parchi_desk.py)" "$t" && chown --reference="$(live parchi_desk.py)" "$t" && mv -f "$t" "$1"; fi; }
put_back() { local bad=0 f
  for f in $FILES; do
    [ "$(m8 "$(live "$f")")" = "${FROM[$f]}" ] && continue
    if [ "${FROM[$f]}" = ABSENT ]; then
      mv -f "$(live "$f")" "$(live "$f").bak_S1110_undone" 2>/dev/null && [ ! -f "$(live "$f")" ] && say "   $f taken out (kept as $f.bak_S1110_undone)" || { say "   !! $f NOT taken out"; bad=1; }
      continue; fi
    if [ "$(m8 "$(bak "$f")")" = "${FROM[$f]}" ] && swap_in "$(live "$f")" "$(bak "$f")" && [ "$(m8 "$(live "$f")")" = "${FROM[$f]}" ]; then say "   $f back: ${FROM[$f]}"
    else say "   !! $f NOT back: $(m8 "$(live "$f")")"; bad=1; fi; done
  [ "$bad" = 0 ] && CHANGED=0; return $bad; }
restart() { "$SYSTEMCTL" restart "$FSVC"; local a=$?; "$SYSTEMCTL" restart "$PSVC"; local b=$?; [ $a = 0 ] && [ $b = 0 ]; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restart || true
  say "   restarted: finance $(wait200 "$FIN_PORT" /finance/healthz), portal $(wait200 "$PPORT" /portal/health). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restart || true; fi
  release; rm -rf "${SCR:?}"; for f in $FILES; do rm -f "$(dirname "$(live "$f")")/.$f.s1110"; done
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
trap 'exit 130' INT TERM HUP
py() { local p="$1"; shift; (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-600}" "$p" -W ignore -B "$@" 2>&1); }
allgreen() { echo "$1" | grep -E '^RESULT ' | tail -1 | awk '{split($3,a,"/"); exit !(a[1]==a[2] && a[2]>0)}'; }
lay() { # $1 = a walk root: the code as it is live (never a config, a user store or a database)
  mkdir -p "$1/portal" "$1/finance" "$1/wa"
  \cp -p "$PD"/*.py "$PD/tile_grants.json" "$1/portal/" 2>/dev/null; \cp -p "$FD"/*.py "$FD"/*.html "$FD"/*.json "$1/finance/" 2>/dev/null
  \cp -p "$WD"/*.py "$1/wa/" 2>/dev/null
  find "$1" -maxdepth 2 \( -iname '*config*' -o -iname '*secret*' -o -name 'clinic_users.json' -o -name '*.db' \) -type f -delete; }

if [ "${1:-}" = "--undo" ]; then
  any=0
  for f in $FILES; do h="$(m5 "$(live "$f")")"; [ "${h:0:8}" = "${FROM[$f]}" ] && continue; any=1
    [ "$h" = "$(pin "to/$f")" ] || stop "!! --undo: $f ${h:0:8} is not S1110's (a later change?) - not undoing. Tell Claude."
    [ "${FROM[$f]}" = ABSENT ] || [ "$(m8 "$(bak "$f")")" = "${FROM[$f]}" ] || stop "!! --undo: the backup of $f is not its FROM - not undoing. Tell Claude."; done
  [ "$any" = 1 ] || { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  take_lock "--undo:" undo; CHANGED=1; put_back || { restart || true; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  T0="$(date +%s)"; restart || { release; say "!! --undo: a service did not restart - tell Claude"; exit 1; }
  h1="$(wait200 "$FIN_PORT" /finance/healthz)"; h2="$(wait200 "$PPORT" /portal/health)"; sleep "${NAP:-3}"
  bad=$(flog | grep -E 'desk_place|S1110|/(portal|parchi_desk)\.py", line' | grep -v "desk_place mounted S1110" | head -1); FINISHED=1; release
  [ "$h1" = 200 ] && [ "$h2" = 200 ] && [ -z "$bad" ] || { say "!! --undo: the files are back but finance $h1, portal $h2 ${bad:+/ log: $(echo "$bad" | cut -c1-100)} - send a photo of this screen to Claude."; exit 1; }
  say "$KIT: UNDONE (both restarted, finance $h1, portal $h2, the log clean). His Patients folder is as it was."; exit 0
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
[ "$done_n" = 4 ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
for f in $FILES; do h="$(m8 "$(live "$f")")"; [ "$h" = "${FROM[$f]}" ] || stop "!! [2/6] $(live "$f") is $h, not ${FROM[$f]} - it changed after this kit was built: STOP. Tell Claude."; done
say "   [2/6] the ground: portal.py ${FROM[portal.py]} . tile_grants.json ${FROM[tile_grants.json]} (v50) . parchi_desk.py ${FROM[parchi_desk.py]} . desk_place.py not there"
py "$APY" "$KDIR/make_s1110.py" "$(live portal.py)" "$(live tile_grants.json)" "$(live parchi_desk.py)" "$SCR/remade" > "$SCR/make.txt" || { cat "$SCR/make.txt"; stop "!! [3/6] make_s1110.py refused the live files - nothing installed"; }
for f in portal.py tile_grants.json parchi_desk.py; do [ "$(m5 "$SCR/remade/$f")" = "$(pin "to/$f")" ] || stop "!! [3/6] $f remade from the live bytes is not the kit's TO - nothing installed"; done
lay "$SCR/new"; lay "$SCR/old"
[ -f "$SCR/old/portal/portal.py" ] && [ -f "$SCR/old/finance/parchi_desk.py" ] && [ -f "$SCR/old/portal/tile_grants.json" ] || stop "!! [3/6] could not lay out the walk - nothing installed"
\cp "$KDIR/to/portal.py" "$KDIR/to/tile_grants.json" "$SCR/new/portal/"; \cp "$KDIR/to/parchi_desk.py" "$KDIR/to/desk_place.py" "$SCR/new/finance/"
for x in "$APY" "$VPY"; do for f in "$SCR/new/portal/portal.py" "$SCR/new/finance/parchi_desk.py" "$SCR/new/finance/desk_place.py"; do
  (cd "$SCR" && "$x" -c 'import py_compile,sys
py_compile.compile(sys.argv[2], cfile=sys.argv[1], doraise=True)' "$SCR/x.pyc" "$f") || stop "!! [3/6] $(basename "$f") does not compile under $x - nothing installed"; done; done
"$APY" -c 'import json,sys; json.load(open(sys.argv[1]))' "$KDIR/to/tile_grants.json" || stop "!! [3/6] the kit's tile_grants.json does not read - nothing installed"
if [ -n "${WALK_CMD:-}" ]; then W="$($WALK_CMD new)"; WC="$($WALK_CMD old)"; else
  export WALK_FIN_PY="$APY"
  W="$(py "$VPY" "$KDIR/walk_s1110.py" "$SCR/new" "$SCR/old" "$LIVE_DB" "$SCR/wn")"
  WC="$(py "$VPY" "$KDIR/walk_s1110.py" "$SCR/old" "$SCR/old" "$LIVE_DB" "$SCR/wo")"; fi
allgreen "$W" || { echo "$W" | grep -E "FAIL|Error|HALF" | head -8; stop "!! [3/6] walk_s1110 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/6] the control (the walk on the live code as it is) did not go red - nothing installed"
say "   [3/6] walk $(echo "$W" | grep '^RESULT' | tail -1); control red ($(echo "$WC" | grep '^RESULT' | tail -1)); TOs remade from the live bytes"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/6]" install
f0=$(hz "$FIN_PORT" /finance/healthz); p0=$(hz "$PPORT" /portal/health)
[ "$f0" = 200 ] && [ "$p0" = 200 ] || stop "!! [4/6] before the install finance healthz $f0, portal $p0 - nothing installed"
for f in portal.py tile_grants.json parchi_desk.py; do \cp -p "$(live "$f")" "$(bak "$f")" && chmod 600 "$(bak "$f")" && [ "$(m8 "$(bak "$f")")" = "${FROM[$f]}" ] || stop "!! [4/6] the backup of $f did not read back - nothing placed"; done
CHANGED=1
for f in desk_place.py parchi_desk.py tile_grants.json portal.py; do swap_in "$(live "$f")" "$KDIR/to/$f" && [ "$(m5 "$(live "$f")")" = "$(pin "to/$f")" ] || restore "[4/6] $f did not read back"; done
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/6] forced red (rehearsal)"
say "   [4/6] placed and read back: portal.py $(m8 "$(live portal.py)") . tile_grants.json $(m8 "$(live tile_grants.json)") (v51) . parchi_desk.py $(m8 "$(live parchi_desk.py)") . desk_place.py $(m8 "$(live desk_place.py)") (backups kept)"
T0="$(date +%s)"; restart || restore "the restart of $FSVC / $PSVC"
c1=$(wait200 "$FIN_PORT" /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
c2=$(wait200 "$PPORT" /portal/health); [ "$c2" = 200 ] || restore "portal health $c2 after the restart"
for u in /finance/slips/deskplace /finance/slips/deskplace/api/healthz /finance/slips/desk /finance/records/xray-check; do
  d=$(door "$FIN_PORT" "$u"); case "$d" in 404|000|5*) restore "$u answered $d";; esac; done
for u in /portal /portal/login; do d=$(door "$PPORT" "$u"); case "$d" in 404|000|5*) restore "$u answered $d";; esac; done
sleep "${NAP:-3}"; bad=$(flog | grep -E 'desk_place|S1110|/(portal|parchi_desk|desk_place)\.py", line' | grep -v "desk_place mounted S1110" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
flog | grep -q "desk_place mounted S1110" || restore "the finance log does not say 'desk_place mounted S1110'"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/6] forced red (rehearsal)"
say "   [5/6] $FSVC + $PSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): finance $c1 . portal $c2 . the Slip desk, the desk, the photos page and the portal answer (login-gated) . the log clean"
FINISHED=1; CHANGED=0; release
say "   [6/6] ON: his Patients folder is six tiles; Slip desk at https://followup.dr-manoj.in/finance/slips/deskplace"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_S1110_PATIENTS_FOLDER.sh --undo"
