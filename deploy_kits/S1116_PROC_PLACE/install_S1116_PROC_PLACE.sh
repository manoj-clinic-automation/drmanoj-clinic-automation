#!/bin/bash
# install_S1116_PROC_PLACE.sh -- S1116 (the parent, S622, 06-Dec-2026). THE S620 PLAN v1.1 K2 (his OK 08:43 IST on mock-up v1.1: "Procedures
#   becomes one place (3 tabs)").
#   NEW his Procedures place (https://followup.dr-manoj.in/finance/slips/proc), his login only: List (his procedure list inside + a month
#   strip) . Prices & consumables (his rate page's procedure half inside) . Procedure room (the Scan App's own tiles, read in his browser
#   from its page /scanapp/procroom; a card to Shavez's morning screen). The old address /finance/slips/lists/proc sends him there; his
#   Procedures tile opens it and reads "List . prices & consumables . procedure room" (display only, his login). Staff untouched.
#   FILES (the parent's): /root/finance/clinic_lists.py 46efe805 -> TO (one redirect line + one block appended: mounts the page)
#   . NEW /root/finance/proc_place.py . /root/portal/portal.py a092b105 -> TO (one block before __main__). owner_sheets.py and every Scan
#   App file untouched. clinic-finance and clinic-portal are restarted (seconds). No table, no crontab, no setting.
#   [1/6] kit sums  [2/6] the ground  [3/6] make_s1116.py remakes the two TOs from the live bytes; walk_s1116 green on copies (the real
#   portal, the real list + rate page on a copy of the live database), RED on the live code (the control)  [4/6] backups, place, read back
#   [5/6] restart both, healthz, the doors, the log clean  [6/6] ON. Any red after [4/6] began: every file put back, proc_place.py
#   taken out.  DRY=1: [1]-[3] only.  --undo (bash /root/deploy/repo/deploy_kits/S1116_PROC_PLACE/install_S1116_PROC_PLACE.sh --undo):
#   the two files back, proc_place.py set aside.
#   cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1116kit && \cp -rp /root/deploy/repo/deploy_kits/S1116_PROC_PLACE /tmp/s1116kit && bash /tmp/s1116kit/install_S1116_PROC_PLACE.sh
set -u
KIT="S1116_PROC_PLACE"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; PD="${PD:-$ROOT/portal}"; WD="${WD:-$ROOT/wa}"
VPY="${VPY:-$ROOT/wa/venv/bin/python3}"; APY="${APY:-/usr/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; PPORT="${PPORT:-8099}"; PSVC="${PSVC:-clinic-portal}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
LIVE_DB="${LIVE_DB:-$FD/finance.db}"
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
FILES="portal.py clinic_lists.py proc_place.py"
declare -A FROM=( [portal.py]=a092b105 [clinic_lists.py]=46efe805 [proc_place.py]=ABSENT )
dir_of() { case "$1" in portal.py) echo "$PD";; *) echo "$FD";; esac; }
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1116_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
live() { echo "$(dir_of "$1")/$1"; }
bak() { echo "$(dir_of "$1")/$1.bak_S1116_${FROM[$1]}"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" -u "$PSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$1")/.$(basename "$1").s1116"
  if [ -f "$1" ]; then \cp "$2" "$t" && chmod --reference="$1" "$t" && chown --reference="$1" "$t" && mv -f "$t" "$1"
  else \cp "$2" "$t" && chmod --reference="$(live clinic_lists.py)" "$t" && chown --reference="$(live clinic_lists.py)" "$t" && mv -f "$t" "$1"; fi; }
put_back() { local bad=0 f
  for f in $FILES; do
    [ "$(m8 "$(live "$f")")" = "${FROM[$f]}" ] && continue
    if [ "${FROM[$f]}" = ABSENT ]; then
      mv -f "$(live "$f")" "$(live "$f").bak_S1116_undone" 2>/dev/null && [ ! -f "$(live "$f")" ] && say "   $f taken out (kept as $f.bak_S1116_undone)" || { say "   !! $f NOT taken out"; bad=1; }
      continue; fi
    if [ "$(m8 "$(bak "$f")")" = "${FROM[$f]}" ] && swap_in "$(live "$f")" "$(bak "$f")" && [ "$(m8 "$(live "$f")")" = "${FROM[$f]}" ]; then say "   $f back: ${FROM[$f]}"
    else say "   !! $f NOT back: $(m8 "$(live "$f")")"; bad=1; fi; done
  [ "$bad" = 0 ] && CHANGED=0; return $bad; }
restart() { "$SYSTEMCTL" restart "$FSVC"; local a=$?; "$SYSTEMCTL" restart "$PSVC"; local b=$?; [ $a = 0 ] && [ $b = 0 ]; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restart || true
  say "   restarted: finance $(wait200 "$FIN_PORT" /finance/healthz), portal $(wait200 "$PPORT" /portal/health). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restart || true; fi
  release; rm -rf "${SCR:?}"; for f in $FILES; do rm -f "$(dirname "$(live "$f")")/.$f.s1116"; done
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
    [ "$h" = "$(pin "to/$f")" ] || stop "!! --undo: $f ${h:0:8} is not S1116's (a later change?) - not undoing. Tell Claude."
    [ "${FROM[$f]}" = ABSENT ] || [ "$(m8 "$(bak "$f")")" = "${FROM[$f]}" ] || stop "!! --undo: the backup of $f is not its FROM - not undoing. Tell Claude."; done
  [ "$any" = 1 ] || { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  take_lock "--undo:" undo; CHANGED=1; put_back || { restart || true; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  T0="$(date +%s)"; restart || { release; say "!! --undo: a service did not restart - tell Claude"; exit 1; }
  h1="$(wait200 "$FIN_PORT" /finance/healthz)"; h2="$(wait200 "$PPORT" /portal/health)"; sleep "${NAP:-3}"
  bad=$(flog | grep -E 'proc_place|S1116|/(portal|clinic_lists|proc_place)\.py", line' | grep -v "proc_place mounted S1116" | head -1); FINISHED=1; release
  [ "$h1" = 200 ] && [ "$h2" = 200 ] && [ -z "$bad" ] || { say "!! --undo: the files are back but finance $h1, portal $h2 ${bad:+/ log: $(echo "$bad" | cut -c1-100)} - send a photo of this screen to Claude."; exit 1; }
  say "$KIT: UNDONE (both restarted, finance $h1, portal $h2, the log clean). His Procedures tile and list are as they were."; exit 0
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
[ "$done_n" = 3 ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
for f in $FILES; do h="$(m8 "$(live "$f")")"; [ "$h" = "${FROM[$f]}" ] || stop "!! [2/6] $(live "$f") is $h, not ${FROM[$f]} - it changed after this kit was built: STOP. Tell Claude."; done
say "   [2/6] the ground: portal.py ${FROM[portal.py]} . clinic_lists.py ${FROM[clinic_lists.py]} . proc_place.py not there"
mkdir -p "$SCR/from" "$SCR/remade"; \cp -p "$(live portal.py)" "$(live clinic_lists.py)" "$SCR/from/"
py "$APY" "$KDIR/make_s1116.py" "$SCR/from" "$SCR/remade" > "$SCR/make.txt" || { cat "$SCR/make.txt"; stop "!! [3/6] make_s1116.py refused the live files - nothing installed"; }
for f in portal.py clinic_lists.py; do [ "$(m5 "$SCR/remade/$f")" = "$(pin "to/$f")" ] || stop "!! [3/6] $f remade from the live bytes is not the kit's TO - nothing installed"; done
lay "$SCR/new"; lay "$SCR/old"
[ -f "$SCR/old/portal/portal.py" ] && [ -f "$SCR/old/finance/clinic_lists.py" ] && [ -f "$SCR/old/finance/owner_sheets.py" ] || stop "!! [3/6] could not lay out the walk - nothing installed"
\cp "$KDIR/to/portal.py" "$SCR/new/portal/"; \cp "$KDIR/to/clinic_lists.py" "$KDIR/to/proc_place.py" "$SCR/new/finance/"
for x in "$APY" "$VPY"; do for f in "$SCR/new/portal/portal.py" "$SCR/new/finance/clinic_lists.py" "$SCR/new/finance/proc_place.py"; do
  (cd "$SCR" && "$x" -c 'import py_compile,sys
py_compile.compile(sys.argv[2], cfile=sys.argv[1], doraise=True)' "$SCR/x.pyc" "$f") || stop "!! [3/6] $(basename "$f") does not compile under $x - nothing installed"; done; done
if [ -n "${WALK_CMD:-}" ]; then W="$($WALK_CMD new)"; WC="$($WALK_CMD old)"; else
  export WALK_FIN_PY="$APY"
  W="$(py "$VPY" "$KDIR/walk_s1116.py" "$SCR/new" "$SCR/old" "$LIVE_DB" "$SCR/wn")"
  WC="$(py "$VPY" "$KDIR/walk_s1116.py" "$SCR/old" "$SCR/old" "$LIVE_DB" "$SCR/wo")"; fi
allgreen "$W" || { echo "$W" | grep -E "FAIL|Error|HALF" | head -8; stop "!! [3/6] walk_s1116 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/6] the control (the walk on the live code as it is) did not go red - nothing installed"
say "   [3/6] walk $(echo "$W" | grep '^RESULT' | tail -1); control red ($(echo "$WC" | grep '^RESULT' | tail -1)); TOs remade from the live bytes"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/6]" install
f0=$(hz "$FIN_PORT" /finance/healthz); p0=$(hz "$PPORT" /portal/health)
[ "$f0" = 200 ] && [ "$p0" = 200 ] || stop "!! [4/6] before the install finance healthz $f0, portal $p0 - nothing installed"
for f in portal.py clinic_lists.py; do \cp -p "$(live "$f")" "$(bak "$f")" && chmod 600 "$(bak "$f")" && [ "$(m8 "$(bak "$f")")" = "${FROM[$f]}" ] || stop "!! [4/6] the backup of $f did not read back - nothing placed"; done
CHANGED=1
for f in proc_place.py clinic_lists.py portal.py; do swap_in "$(live "$f")" "$KDIR/to/$f" && [ "$(m5 "$(live "$f")")" = "$(pin "to/$f")" ] || restore "[4/6] $f did not read back"; done
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/6] forced red (rehearsal)"
say "   [4/6] placed and read back: portal.py $(m8 "$(live portal.py)") . clinic_lists.py $(m8 "$(live clinic_lists.py)") . proc_place.py $(m8 "$(live proc_place.py)") (backups kept)"
T0="$(date +%s)"; restart || restore "the restart of $FSVC / $PSVC"
c1=$(wait200 "$FIN_PORT" /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
c2=$(wait200 "$PPORT" /portal/health); [ "$c2" = 200 ] || restore "portal health $c2 after the restart"
for u in /finance/slips/proc /finance/slips/proc/api/healthz /finance/slips/lists/proc /finance/clinic/sheets; do
  d=$(door "$FIN_PORT" "$u"); case "$d" in 404|000|5*) restore "$u answered $d";; esac; done
for u in /portal /portal/login; do d=$(door "$PPORT" "$u"); case "$d" in 404|000|5*) restore "$u answered $d";; esac; done
sleep "${NAP:-3}"; bad=$(flog | grep -E 'proc_place|S1116|/(portal|clinic_lists|proc_place)\.py", line' | grep -v "proc_place mounted S1116" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
flog | grep -q "proc_place mounted S1116" || restore "the finance log does not say 'proc_place mounted S1116'"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/6] forced red (rehearsal)"
say "   [5/6] $FSVC + $PSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): finance $c1 . portal $c2 . the doors answer (none 404 or 5xx; the front gate stands before them) . the mount proven by the log line . the log clean"
FINISHED=1; CHANGED=0; release
say "   [6/6] ON: his Procedures place at https://followup.dr-manoj.in/finance/slips/proc"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_S1116_PROC_PLACE.sh --undo"
