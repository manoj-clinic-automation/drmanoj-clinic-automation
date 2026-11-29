#!/bin/bash
# install_S987_XRAY_TODAY_MONTH.sh -- S987 (the parent, S549, 29-Nov-2026; his word 07:32 IST: "should be from 1st of the month").
#   The X-rays page's Today count card runs from the 1st of the month (all counted mornings ending this month added up; the first
#   count named when it came after the 1st -- this month 06-Nov, the first count ever). Display only.
#   FILE: /root/finance/xray_place.py d299a540 (S985) -> TO.  [1/5] kit sums  [2/5] the FROM  [3/5] S985's walk + check_s987 green
#   on the TO, check_s987 red on the live file (a COPY of the database)  [4/5] backup, swap, read-back, restart, health, the log clean
#   [5/5] ON.  Any red after [4/5] began: put back.  DRY=1: [1]-[3].  --undo: the file back (S985's).
#   cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s987kit && \cp -rp /root/deploy/repo/deploy_kits/S987_XRAY_TODAY_MONTH /tmp/s987kit && bash /tmp/s987kit/install_S987_XRAY_TODAY_MONTH.sh
set -u
KIT="S987_XRAY_TODAY_MONTH"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; VPY="${VPY:-$ROOT/wa/venv/bin/python3}"; ASSETS="${ASSETS:-$ROOT/assetapp/assets.db}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; OFFSW="${OFFSW:-/root/deploy/_off/DOCTOR_AUTO_OFF}"
FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; LIVE_DB="${LIVE_DB:-$FD/finance.db}"
B="$FD/xray_place.py"; B_FROM="d299a5402468713651cb32fc582988cf"; B_TO="$(awk '$2=="to/xray_place.py"{print $1}' "$KDIR/TO_PINS.md5")"
SCR="$(mktemp -d /tmp/s987_inst.XXXXXX)"; chmod 700 "$SCR"; TOOK_LOCK=0; OFF_MINE=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
BAK="$B.bak_S987_${B_FROM:0:8}"
hget() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hget "$FIN_PORT" /finance/healthz); [ "$h" = 200 ] && break; done; echo "$h"; }
release() { [ "$OFF_MINE" = 1 ] && rm -f "$OFFSW"; OFF_MINE=0; [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"
  if [ ! -e "$OFFSW" ]; then mkdir -p "$(dirname "$OFFSW")" && echo "$KIT $(date '+%F %T')" > "$OFFSW" && OFF_MINE=1; fi; }
swap_in() { local t="$(dirname "$1")/.$(basename "$1").s987"; \cp "$2" "$t" && chmod --reference="$1" "$t" && chown --reference="$1" "$t" && mv -f "$t" "$1"; }
put_back() { [ "$(m5 "$B")" = "$B_FROM" ] && { CHANGED=0; return 0; }
  if [ "$(m5 "$BAK")" = "$B_FROM" ] && swap_in "$B" "$BAK" && [ "$(m5 "$B")" = "$B_FROM" ]; then say "   xray_place.py back: ${B_FROM:0:8}"; CHANGED=0; return 0; fi
  say "   !! xray_place.py NOT back: $(m8 "$B") (backup $(m8 "$BAK"))"; return 1; }
restart() { "$SYSTEMCTL" restart "$FSVC"; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restart || true
  say "   $FSVC restarted, healthz $(wait200). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restart || true; fi
  release; rm -rf "${SCR:?}"; rm -f "$FD/.xray_place.py.s987"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
trap 'exit 130' INT TERM HUP
py() { local x="$1"; shift; (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-900}" "$x" -W ignore -B "$@" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  h="$(m5 "$B")"; [ "$h" = "$B_FROM" ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  [ "$h" = "$B_TO" ] || stop "!! --undo: $B is ${h:0:8}, not S987's (a later kit?) - not undoing. Tell Claude."
  [ "$(m5 "$BAK")" = "$B_FROM" ] || stop "!! --undo: the backup is not the FROM bytes - not undoing. Tell Claude."
  take_lock "--undo:" undo; CHANGED=1
  put_back || { restart || true; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  restart || true; h=$(wait200); release
  [ "$h" = 200 ] || { say "!! UNDONE but finance healthz $h - send a photo of this screen to Claude."; exit 1; }
  say "$KIT: UNDONE ($FSVC restarted, healthz $h; the Today card as S985 left it)"; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] KIT_ID.txt names another kit - nothing installed"
[ -n "$B_TO" ] && [ "$(m5 "$KDIR/to/xray_place.py")" = "$B_TO" ] || stop "!! [1/5] the kit's TO file is not as built - nothing installed"
say "   [1/5] kit sums ok"
[ -x "$VPY" ] || stop "!! [2/5] $VPY is not there - STOP. Tell Claude."
[ "$(m5 "$B")" = "$B_TO" ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
[ "$(m5 "$B")" = "$B_FROM" ] || stop "!! [2/5] $B is $(m8 "$B"), not ${B_FROM:0:8} (S985) - STOP. Tell Claude."
[ -f "$LIVE_DB" ] || stop "!! [2/5] $LIVE_DB is missing - STOP. Tell Claude."
say "   [2/5] the ground: xray_place ${B_FROM:0:8}"
mkdir -p "$SCR/new" "$SCR/live" "$SCR/old"
\cp -p "$FD"/*.py "$SCR/new/" && \cp -p "$FD"/*.py "$SCR/live/" && \cp -p "$FD"/*.py "$SCR/old/" && \cp "$KDIR/to/xray_place.py" "$SCR/new/" \
  && \cp "$KDIR/s985from/xray_film.py" "$KDIR/s985from/clinic_lists.py" "$SCR/old/" && rm -f "$SCR/old/xray_place.py" || stop "!! [3/5] could not lay out the walk - nothing installed"
"$VPY" -c 'import sqlite3,sys; s=sqlite3.connect(sys.argv[1]); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close()' "$LIVE_DB" "$SCR/db.copy" && chmod 600 "$SCR/db.copy" \
  || stop "!! [3/5] could not copy the database into the scratch - nothing installed"
(cd "$SCR" && "$VPY" -c 'import py_compile,sys; py_compile.compile(sys.argv[2], cfile=sys.argv[1], doraise=True)' "$SCR/x.pyc" "$SCR/new/xray_place.py") \
  || stop "!! [3/5] the file does not compile under $VPY - nothing installed"
if [ -n "${WALK_CMD:-}" ]; then W="$($WALK_CMD walk)"; C="$($WALK_CMD new)"; CR="$($WALK_CMD old)"; else
  W="$(py "$VPY" "$KDIR/walk_s985.py" "$SCR/old" "$SCR/new" "$SCR/db.copy" "$ASSETS")"
  C="$(py "$VPY" "$KDIR/check_s987.py" "$SCR/new" "$SCR/db.copy" "$ASSETS")"
  CR="$(py "$VPY" "$KDIR/check_s987.py" "$SCR/live" "$SCR/db.copy" "$ASSETS")"; fi
echo "$W" | tail -1 | grep -q ", 0 FAIL$" || { echo "$W" | grep FAIL | head -6; stop "!! [3/5] S985's walk is not all green on the new file - nothing installed. Send a photo to Claude."; }
echo "$C" | tail -1 | grep -q ", 0 FAIL$" || { echo "$C" | grep FAIL | head -4; stop "!! [3/5] check_s987 is not green on the new file - nothing installed. Send a photo to Claude."; }
echo "$CR" | tail -1 | grep -q ", 0 FAIL$" && stop "!! [3/5] the control (check_s987 on the live file) did not go red - nothing installed"
rm -f "$SCR/db.copy"
say "   [3/5] $(echo "$W" | tail -1); $(echo "$C" | tail -1); control red ($(echo "$CR" | tail -1 | sed 's/^CHECK S987: //'))"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/5]" install
f0=$(hget "$FIN_PORT" /finance/healthz); [ "$f0" = 200 ] || stop "!! [4/5] finance healthz $f0 before the install - nothing installed"
\cp -p "$B" "$BAK" && chmod 600 "$BAK" && [ "$(m5 "$BAK")" = "$B_FROM" ] || stop "!! [4/5] the backup did not read back - nothing placed"
CHANGED=1
swap_in "$B" "$KDIR/to/xray_place.py" && [ "$(m5 "$B")" = "$B_TO" ] || restore "[4/5] xray_place.py did not read back"
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/5] forced red (rehearsal)"
restart || restore "$FSVC did not restart"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
d1=$(hget "$FIN_PORT" /finance/slips/xray); case "$d1" in 404|000|5*) restore "the X-rays page answers $d1";; esac
sleep "${NAP:-3}"; bad=$(flog | grep -E "Traceback|SyntaxError|xray_place NOT mounted|xray_film NOT mounted" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/5] forced red (rehearsal)"
say "   [4/5] placed and read back: xray_place $(m8 "$B"); $FSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c1, X-rays $d1; the log clean"
FINISHED=1; CHANGED=0; release
say "   [5/5] ON: Today's count card runs from the 1st of the month."
say "$KIT: INSTALLED. Undo: bash $KDIR/install_S987_XRAY_TODAY_MONTH.sh --undo"
