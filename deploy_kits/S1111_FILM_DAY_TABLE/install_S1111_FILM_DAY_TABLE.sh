#!/bin/bash
# install_S1111_FILM_DAY_TABLE.sh -- S1111 (the parent, S622, 06-Dec-2026). THE S620 PLAN K3, his rulings 08:33 IST (a count is the
#   morning's opening, whenever typed) and his OK 08:43 on mock-up v1.1.
#   X-rays > Film & stock opens on a day-by-day table of both film sizes (billed . his wastage . the machine's reading . the gap when a
#   count closes); his wastage form (his login only; staff see the gap net of it, "kharab film n (Dr Manoj ne likha)"); the S981
#   table folded below as "Machine check -- count to count"; the Excel opens on the same table. Today's month card counts only spans
#   that start this month (a span across the 1st is its own line). The X-ray list's day line says wasted + the machine reading.
#   Income & costs: a "Films wasted" information line. "Morning counts saved" one line per save.
#   FILES (the parent's): /root/finance/xray_film.py 75daa7b7 -> TO (one block appended; NEW table xf_waste made on the first
#   request) . xray_place.py 57c9fe9e -> TO (five exact edits + one block) . clinic_lists.py b6a0e88a -> TO (one exact edit + one
#   block) . xray_noslip.py 7539343a -> TO (one exact edit: Shavez's card B never asks about films he wrote off). clinic-finance is restarted (seconds). No crontab, no setting.
#   [1/6] kit sums  [2/6] the ground  [3/6] make_s1111.py remakes the TOs from the live bytes; walk_s1111 green on a copy of the
#   live database, RED on the live code (the control)  [4/6] backups, place, read back  [5/6] restart, healthz, the doors, the log
#   ('xray_film mounted S1111')  [6/6] ON. Any red after [4/6] began: every file put back. DRY=1: [1]-[3] only.
#   --undo (bash /root/deploy/repo/deploy_kits/S1111_FILM_DAY_TABLE/install_S1111_FILM_DAY_TABLE.sh --undo): the files back; the
#   xf_waste table stays (nothing reads it then).
#   cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1111kit && \cp -rp /root/deploy/repo/deploy_kits/S1111_FILM_DAY_TABLE /tmp/s1111kit && bash /tmp/s1111kit/install_S1111_FILM_DAY_TABLE.sh
set -u
KIT="S1111_FILM_DAY_TABLE"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"
APY="${APY:-/usr/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
LIVE_DB="${LIVE_DB:-$FD/finance.db}"
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
FILES="xray_film.py xray_place.py clinic_lists.py xray_noslip.py"
declare -A FROM=( [xray_film.py]=75daa7b7 [xray_place.py]=57c9fe9e [clinic_lists.py]=b6a0e88a [xray_noslip.py]=7539343a )
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1111_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
live() { echo "$FD/$1"; }
bak() { echo "$FD/$1.bak_S1111_${FROM[$1]}"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
BADRE='S1111|/(xray_film|xray_place|clinic_lists|xray_noslip)\.py", line|(xray_place|xray_noslip) NOT mounted'
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$1")/.$(basename "$1").s1111"
  \cp "$2" "$t" && chmod --reference="$1" "$t" && chown --reference="$1" "$t" && mv -f "$t" "$1"; }
put_back() { local bad=0 f
  for f in $FILES; do
    [ "$(m8 "$(live "$f")")" = "${FROM[$f]}" ] && continue
    if [ "$(m8 "$(bak "$f")")" = "${FROM[$f]}" ] && swap_in "$(live "$f")" "$(bak "$f")" && [ "$(m8 "$(live "$f")")" = "${FROM[$f]}" ]; then say "   $f back: ${FROM[$f]}"
    else say "   !! $f NOT back: $(m8 "$(live "$f")")"; bad=1; fi; done
  [ "$bad" = 0 ] && CHANGED=0; return $bad; }
restart() { "$SYSTEMCTL" restart "$FSVC"; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restart || true
  say "   restarted: finance $(wait200 "$FIN_PORT" /finance/healthz). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restart || true; fi
  release; rm -rf "${SCR:?}"; for f in $FILES; do rm -f "$FD/.$f.s1111"; done
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
py() { local p="$1"; shift; (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-900}" "$p" -W ignore -B "$@" 2>&1); }
allgreen() { echo "$1" | grep -E '^RESULT ' | tail -1 | awk '{split($3,a,"/"); exit !(a[1]==a[2] && a[2]>0)}'; }
lay() { mkdir -p "$1/finance"; \cp -p "$FD"/*.py "$FD"/*.html "$FD"/*.json "$1/finance/" 2>/dev/null
  find "$1" -maxdepth 2 \( -iname '*config*' -o -iname '*secret*' -o -name '*.db' \) -type f -delete; }

if [ "${1:-}" = "--undo" ]; then
  any=0
  for f in $FILES; do h="$(m5 "$(live "$f")")"; [ "${h:0:8}" = "${FROM[$f]}" ] && continue; any=1
    [ "$h" = "$(pin "to/$f")" ] || stop "!! --undo: $f ${h:0:8} is not S1111's (a later change?) - not undoing. Tell Claude."
    [ "$(m8 "$(bak "$f")")" = "${FROM[$f]}" ] || stop "!! --undo: the backup of $f is not its FROM - not undoing. Tell Claude."; done
  [ "$any" = 1 ] || { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  take_lock "--undo:" undo; CHANGED=1; put_back || { restart || true; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  T0="$(date +%s)"; restart || { release; say "!! --undo: the restart failed - tell Claude"; exit 1; }
  h1="$(wait200 "$FIN_PORT" /finance/healthz)"; sleep "${NAP:-3}"
  bad=$(flog | grep -E "$BADRE" | grep -v "xray_film mounted S1111" | head -1); FINISHED=1; release
  [ "$h1" = 200 ] && [ -z "$bad" ] || { say "!! --undo: the files are back but finance $h1 ${bad:+/ log: $(echo "$bad" | cut -c1-100)} - send a photo of this screen to Claude."; exit 1; }
  say "$KIT: UNDONE (finance restarted, healthz $h1, the log clean). The film log is as it was; xf_waste kept, unread."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/6] KIT_ID.txt names another kit - nothing installed"
for f in $FILES; do [ -n "$(pin "to/$f")" ] && [ "$(m5 "to/$f")" = "$(pin "to/$f")" ] || stop "!! [1/6] the kit's $f is not as built - nothing installed"; done
say "   [1/6] kit sums ok"
[ -x "$APY" ] || stop "!! [2/6] $APY is not there - STOP. Tell Claude."
[ -f "$LIVE_DB" ] || stop "!! [2/6] the database is missing - STOP. Tell Claude."
done_n=0
for f in $FILES; do [ "$(m5 "$(live "$f")")" = "$(pin "to/$f")" ] && done_n=$((done_n+1)); done
[ "$done_n" = 4 ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
for f in $FILES; do h="$(m8 "$(live "$f")")"; [ "$h" = "${FROM[$f]}" ] || stop "!! [2/6] $(live "$f") is $h, not ${FROM[$f]} - it changed after this kit was built: STOP. Tell Claude."; done
say "   [2/6] the ground: xray_film.py ${FROM[xray_film.py]} . xray_place.py ${FROM[xray_place.py]} . clinic_lists.py ${FROM[clinic_lists.py]} . xray_noslip.py ${FROM[xray_noslip.py]}"
py "$APY" "$KDIR/make_s1111.py" "$(live xray_film.py)" "$(live xray_place.py)" "$(live clinic_lists.py)" "$(live xray_noslip.py)" "$SCR/remade" > "$SCR/make.txt" || { cat "$SCR/make.txt"; stop "!! [3/6] make_s1111.py refused the live files - nothing installed"; }
for f in $FILES; do [ "$(m5 "$SCR/remade/$f")" = "$(pin "to/$f")" ] || stop "!! [3/6] $f remade from the live bytes is not the kit's TO - nothing installed"; done
lay "$SCR/new"; lay "$SCR/old"
[ -f "$SCR/old/finance/xray_film.py" ] && [ -f "$SCR/old/finance/finance_app.py" ] || stop "!! [3/6] could not lay out the walk - nothing installed"
for f in $FILES; do \cp "$KDIR/to/$f" "$SCR/new/finance/"
  (cd "$SCR" && "$APY" -c 'import py_compile,sys
py_compile.compile(sys.argv[2], cfile=sys.argv[1], doraise=True)' "$SCR/x.pyc" "$SCR/new/finance/$f") || stop "!! [3/6] $f does not compile - nothing installed"; done
if [ -n "${WALK_CMD:-}" ]; then W="$($WALK_CMD new)"; WC="$($WALK_CMD old)"; else
  export WALK_FIN_PY="$APY"
  W="$(py "$APY" "$KDIR/walk_s1111.py" "$SCR/new" "$SCR/old" "$LIVE_DB" "$SCR/wn")"
  WC="$(py "$APY" "$KDIR/walk_s1111.py" "$SCR/old" "$SCR/old" "$LIVE_DB" "$SCR/wo")"; fi
allgreen "$W" || { echo "$W" | grep -E "FAIL|Error|HALF" | head -8; stop "!! [3/6] walk_s1111 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/6] the control (the walk on the live code as it is) did not go red - nothing installed"
say "   [3/6] walk $(echo "$W" | grep '^RESULT' | tail -1); control red ($(echo "$WC" | grep '^RESULT' | tail -1)); TOs remade from the live bytes"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/6]" install
f0=$(hz "$FIN_PORT" /finance/healthz); [ "$f0" = 200 ] || stop "!! [4/6] before the install finance healthz $f0 - nothing installed"
for f in $FILES; do \cp -p "$(live "$f")" "$(bak "$f")" && chmod 600 "$(bak "$f")" && [ "$(m8 "$(bak "$f")")" = "${FROM[$f]}" ] || stop "!! [4/6] the backup of $f did not read back - nothing placed"; done
CHANGED=1
for f in $FILES; do swap_in "$(live "$f")" "$KDIR/to/$f" && [ "$(m5 "$(live "$f")")" = "$(pin "to/$f")" ] || restore "[4/6] $f did not read back"; done
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/6] forced red (rehearsal)"
say "   [4/6] placed and read back: xray_film.py $(m8 "$(live xray_film.py)") . xray_place.py $(m8 "$(live xray_place.py)") . clinic_lists.py $(m8 "$(live clinic_lists.py)") . xray_noslip.py $(m8 "$(live xray_noslip.py)") (backups kept)"
T0="$(date +%s)"; restart || restore "the restart of $FSVC"
c1=$(wait200 "$FIN_PORT" /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
for u in /finance/slips/xray /finance/slips/xray/api/healthz /finance/slips/film/log /finance/slips/film/subah /finance/slips/lists/xray; do
  d=$(door "$FIN_PORT" "$u"); case "$d" in 404|000|5*) restore "$u answered $d";; esac; done
sleep "${NAP:-3}"; bad=$(flog | grep -E "$BADRE" | grep -v "xray_film mounted S1111" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
flog | grep -q "xray_film mounted S1111" || restore "the finance log does not say 'xray_film mounted S1111'"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/6] forced red (rehearsal)"
say "   [5/6] $FSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): healthz $c1 . X-rays, the film log, the morning count and the X-ray list answer (login-gated) . the log clean"
FINISHED=1; CHANGED=0; release
say "   [6/6] ON: https://followup.dr-manoj.in/finance/slips/xray?tab=film opens on the daily table"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_S1111_FILM_DAY_TABLE.sh --undo"
