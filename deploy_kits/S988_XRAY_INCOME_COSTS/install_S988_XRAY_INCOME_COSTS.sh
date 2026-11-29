#!/bin/bash
# install_S988_XRAY_INCOME_COSTS.sh -- S988 (the parent, S551, 29-Nov-2026; D1124, his "mockups ok" 07:43 IST on the Income & costs screen).
#   The X-rays page's Costs tab becomes "Income & costs": the year from April, month by month, closed rows -- income from the X-ray
#   list's own figures, costs from the Scan App's own figures through ONE new read-only route of the Scan App, /xray/api/fy. Display only.
#   FILES: /root/finance/xray_place.py   07dc6007 (S987) -> TO  (the parent's)
#          /root/assetapp/xray_costs.py  0a296116        -> TO  (the Scan App's; PLANNED on the board, D646; one route added, nothing else)
#   [1/6] kit sums  [2/6] the FROMs  [3/6] finance: S985's walk + check_s987 + check_s988 green on the TO, check_s988 red on the live file
#   (a COPY of the database)  [4/6] the Scan App: walk_s988_app green on the TO (a COPY of the real assets.db, and a fresh one), red on
#   the live file; S633's walk green on the TO  [5/6] backups, swap, read-back, restart both, health, the doors, both logs clean  [6/6] ON.
#   Any red after [5/6] began: both put back.  DRY=1: [1]-[4].  --undo: both files back.
#   cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s988kit && \cp -rp /root/deploy/repo/deploy_kits/S988_XRAY_INCOME_COSTS /tmp/s988kit && bash /tmp/s988kit/install_S988_XRAY_INCOME_COSTS.sh
set -u
KIT="S988_XRAY_INCOME_COSTS"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; AD="${AD:-$ROOT/assetapp}"; SH="${SH:-$ROOT/shared}"
VPY="${VPY:-$ROOT/wa/venv/bin/python3}"; APY="${APY:-/usr/bin/python3}"; ASSETS="${ASSETS:-$AD/assets.db}"; LIVE_DB="${LIVE_DB:-$FD/finance.db}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; OFFSW="${OFFSW:-/root/deploy/_off/DOCTOR_AUTO_OFF}"
FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; A_PORT="${A_PORT:-8030}"; ASVC="${ASVC:-assetapp}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
P="$FD/xray_place.py"; P_FROM="07dc60072c0b5d62255c0c28ef7d6925"; P_TO="$(awk '$2=="to/xray_place.py"{print $1}' "$KDIR/TO_PINS.md5")"
C="$AD/xray_costs.py"; C_FROM="0a2961166fc4df56b702ac7a0052d2ff"; C_TO="$(awk '$2=="to/xray_costs.py"{print $1}' "$KDIR/TO_PINS.md5")"
PBAK="$P.bak_S988_${P_FROM:0:8}"; CBAK="$C.bak_S988_${C_FROM:0:8}"
SCR="$(mktemp -d /tmp/s988_inst.XXXXXX)"; chmod 700 "$SCR"; TOOK_LOCK=0; OFF_MINE=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
hget() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$1" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hget "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release() { [ "$OFF_MINE" = 1 ] && rm -f "$OFFSW"; OFF_MINE=0; [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"
  if [ ! -e "$OFFSW" ]; then mkdir -p "$(dirname "$OFFSW")" && echo "$KIT $(date '+%F %T')" > "$OFFSW" && OFF_MINE=1; fi; }
swap_in() { local t="$(dirname "$1")/.$(basename "$1").s988"; \cp "$2" "$t" && chmod --reference="$1" "$t" && chown --reference="$1" "$t" && mv -f "$t" "$1"; }
back1() { [ "$(m5 "$1")" = "$2" ] && return 0
  if [ "$(m5 "$3")" = "$2" ] && swap_in "$1" "$3" && [ "$(m5 "$1")" = "$2" ]; then say "   $(basename "$1") back: ${2:0:8}"; return 0; fi
  say "   !! $(basename "$1") NOT back: $(m8 "$1") (backup $(m8 "$3"))"; return 1; }
put_back() { local r=0; back1 "$P" "$P_FROM" "$PBAK" || r=1; back1 "$C" "$C_FROM" "$CBAK" || r=1; [ "$r" = 0 ] && CHANGED=0; return $r; }
restart() { "$SYSTEMCTL" restart "$FSVC" && "$SYSTEMCTL" restart "$ASVC"; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restart || true
  say "   $FSVC + $ASVC restarted, finance healthz $(wait200 "$FIN_PORT" /finance/healthz), scan app healthz $(wait200 "$A_PORT" /healthz). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restart || true; fi
  release; rm -rf "${SCR:?}"; rm -f "$FD/.xray_place.py.s988" "$AD/.xray_costs.py.s988"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
trap 'exit 130' INT TERM HUP
py() { local x="$1"; shift; (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-900}" "$x" -W ignore -B "$@" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  hp="$(m5 "$P")"; hc="$(m5 "$C")"
  [ "$hp" = "$P_FROM" ] && [ "$hc" = "$C_FROM" ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  { [ "$hp" = "$P_TO" ] || [ "$hp" = "$P_FROM" ]; } && { [ "$hc" = "$C_TO" ] || [ "$hc" = "$C_FROM" ]; } \
    || stop "!! --undo: xray_place ${hp:0:8} / xray_costs ${hc:0:8} are not S988's (a later kit?) - not undoing. Tell Claude."
  { [ "$hp" = "$P_FROM" ] || [ "$(m5 "$PBAK")" = "$P_FROM" ]; } && { [ "$hc" = "$C_FROM" ] || [ "$(m5 "$CBAK")" = "$C_FROM" ]; } \
    || stop "!! --undo: a backup is not the FROM bytes - not undoing. Tell Claude."
  take_lock "--undo:" undo; CHANGED=1
  put_back || { restart || true; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  restart || true; h1=$(wait200 "$FIN_PORT" /finance/healthz); h2=$(wait200 "$A_PORT" /healthz); release
  { [ "$h1" = 200 ] && [ "$h2" = 200 ]; } || { say "!! UNDONE but healthz finance $h1 / scan app $h2 - send a photo of this screen to Claude."; exit 1; }
  say "$KIT: UNDONE ($FSVC + $ASVC restarted, healthz $h1 / $h2; the Costs tab and the Scan App as before)"; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/6] KIT_ID.txt names another kit - nothing installed"
[ -n "$P_TO" ] && [ "$(m5 "$KDIR/to/xray_place.py")" = "$P_TO" ] && [ -n "$C_TO" ] && [ "$(m5 "$KDIR/to/xray_costs.py")" = "$C_TO" ] \
  || stop "!! [1/6] the kit's TO files are not as built - nothing installed"
say "   [1/6] kit sums ok"
[ -x "$VPY" ] && [ -x "$APY" ] || stop "!! [2/6] $VPY or $APY is not there - STOP. Tell Claude."
[ "$(m5 "$P")" = "$P_TO" ] && [ "$(m5 "$C")" = "$C_TO" ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
[ "$(m5 "$P")" = "$P_FROM" ] || stop "!! [2/6] $P is $(m8 "$P"), not ${P_FROM:0:8} (S987) - STOP. Tell Claude."
[ "$(m5 "$C")" = "$C_FROM" ] || stop "!! [2/6] $C is $(m8 "$C"), not ${C_FROM:0:8} - STOP (the Scan App's file changed; settle with its chat). Tell Claude."
[ -f "$LIVE_DB" ] && [ -f "$ASSETS" ] || stop "!! [2/6] $LIVE_DB or $ASSETS is missing - STOP. Tell Claude."
say "   [2/6] the ground: xray_place ${P_FROM:0:8} . xray_costs ${C_FROM:0:8}"
mkdir -p "$SCR/new" "$SCR/live" "$SCR/old" "$SCR/ato" "$SCR/afrom"
\cp -p "$FD"/*.py "$SCR/new/" && \cp -p "$FD"/*.py "$SCR/live/" && \cp -p "$FD"/*.py "$SCR/old/" && \cp "$KDIR/to/xray_place.py" "$SCR/new/" \
  && \cp "$KDIR/s985from/xray_film.py" "$KDIR/s985from/clinic_lists.py" "$SCR/old/" && rm -f "$SCR/old/xray_place.py" \
  && \cp "$KDIR/to/xray_costs.py" "$SCR/ato/" && \cp -p "$C" "$SCR/afrom/" || stop "!! [3/6] could not lay out the walks - nothing installed"
"$VPY" -c 'import sqlite3,sys; s=sqlite3.connect(sys.argv[1]); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close()' "$LIVE_DB" "$SCR/db.copy" && chmod 600 "$SCR/db.copy" \
  || stop "!! [3/6] could not copy the database into the scratch - nothing installed"
(cd "$SCR" && "$VPY" -c 'import py_compile,sys; py_compile.compile(sys.argv[2], cfile=sys.argv[1], doraise=True)' "$SCR/x.pyc" "$SCR/new/xray_place.py") \
  && (cd "$SCR" && "$APY" -c 'import py_compile,sys; py_compile.compile(sys.argv[2], cfile=sys.argv[1], doraise=True)' "$SCR/y.pyc" "$SCR/ato/xray_costs.py") \
  || stop "!! [3/6] a file does not compile - nothing installed"
if [ -n "${WALK_CMD:-}" ]; then W="$($WALK_CMD walk)"; K7="$($WALK_CMD k987)"; K8="$($WALK_CMD new)"; K8R="$($WALK_CMD old)"; else
  W="$(py "$VPY" "$KDIR/walk_s985.py" "$SCR/old" "$SCR/new" "$SCR/db.copy" "$ASSETS")"
  K7="$(py "$VPY" "$KDIR/check_s987.py" "$SCR/new" "$SCR/db.copy" "$ASSETS")"
  K8="$(py "$VPY" "$KDIR/check_s988.py" "$SCR/new" "$SCR/db.copy" "$ASSETS" "$SCR/page.html")"
  K8R="$(py "$VPY" "$KDIR/check_s988.py" "$SCR/live" "$SCR/db.copy" "$ASSETS" "$SCR/page0.html")"; fi
rm -f "$SCR/db.copy" "$SCR/page.html" "$SCR/page0.html"
echo "$W" | tail -1 | grep -q ", 0 FAIL$" || { echo "$W" | grep FAIL | head -6; stop "!! [3/6] S985's walk is not all green on the new file - nothing installed. Send a photo to Claude."; }
echo "$K7" | tail -1 | grep -q ", 0 FAIL$" || { echo "$K7" | grep FAIL | head -4; stop "!! [3/6] check_s987 is not green on the new file - nothing installed. Send a photo to Claude."; }
echo "$K8" | tail -1 | grep -q ", 0 FAIL$" || { echo "$K8" | grep FAIL | head -6; stop "!! [3/6] check_s988 is not green on the new file - nothing installed. Send a photo to Claude."; }
echo "$K8R" | tail -1 | grep -q ", 0 FAIL$" && stop "!! [3/6] the control (check_s988 on the live file) did not go red - nothing installed"
say "   [3/6] $(echo "$W" | tail -1); $(echo "$K7" | tail -1); $(echo "$K8" | tail -1); control red ($(echo "$K8R" | tail -1 | sed 's/^CHECK S988: //'))"
if [ -n "${WALK_CMD:-}" ]; then A1="$($WALK_CMD app)"; A2="$($WALK_CMD appfresh)"; A0="$($WALK_CMD appold)"; A3="$($WALK_CMD s633)"; else
  A1="$(py "$APY" "$KDIR/walk_s988_app.py" --live "$AD" --shared "$SH" --files "$SCR/ato" --db "$ASSETS")"
  A2="$(py "$APY" "$KDIR/walk_s988_app.py" --live "$AD" --shared "$SH" --files "$SCR/ato")"
  A0="$(py "$APY" "$KDIR/walk_s988_app.py" --live "$AD" --shared "$SH" --files "$SCR/afrom" --expect-red)"
  A3="$(SHARED_LIB_DIR="$SH" py "$APY" "$KDIR/walk_s633_app.py" --live "$AD" --files "$SCR/ato")"; fi
echo "$A1" | tail -1 | grep -q ", 0 FAIL$" || { echo "$A1" | grep "^RED" | head -6; stop "!! [4/6] the feed's walk on the real assets.db (a copy) is not green - nothing installed. Send a photo to Claude."; }
echo "$A2" | tail -1 | grep -q ", 0 FAIL$" || { echo "$A2" | grep "^RED" | head -6; stop "!! [4/6] the feed's walk on made-up rows is not green - nothing installed. Send a photo to Claude."; }
echo "$A0" | tail -1 | grep -q ", 0 FAIL$" && stop "!! [4/6] the control (the feed's walk on the live file) did not go red - nothing installed"
echo "$A3" | tail -1 | grep -q ", 0 red$" || { echo "$A3" | grep "^RED" | head -4; stop "!! [4/6] S633's walk is not green on the new file - nothing installed. Send a photo to Claude."; }
say "   [4/6] real copy $(echo "$A1" | tail -1 | sed 's/^WALK S988 APP: //'); made-up $(echo "$A2" | tail -1 | sed 's/^WALK S988 APP: //'); control red; $(echo "$A3" | tail -1)"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[5/6]" install
f0=$(hget "$FIN_PORT" /finance/healthz); a0=$(hget "$A_PORT" /healthz); { [ "$f0" = 200 ] && [ "$a0" = 200 ]; } || stop "!! [5/6] healthz finance $f0 / scan app $a0 before the install - nothing installed"
\cp -p "$P" "$PBAK" && chmod 600 "$PBAK" && [ "$(m5 "$PBAK")" = "$P_FROM" ] && \cp -p "$C" "$CBAK" && chmod 600 "$CBAK" && [ "$(m5 "$CBAK")" = "$C_FROM" ] \
  || stop "!! [5/6] a backup did not read back - nothing placed"
CHANGED=1
swap_in "$C" "$KDIR/to/xray_costs.py" && [ "$(m5 "$C")" = "$C_TO" ] || restore "[5/6] xray_costs.py did not read back"
swap_in "$P" "$KDIR/to/xray_place.py" && [ "$(m5 "$P")" = "$P_TO" ] || restore "[5/6] xray_place.py did not read back"
[ "${FORCE_KILL_AT:-}" = "5" ] && kill -TERM $$
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/6] forced red (rehearsal)"
T0="$(date +%s)"; restart || restore "a service did not restart"
c1=$(wait200 "$FIN_PORT" /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
c2=$(wait200 "$A_PORT" /healthz); [ "$c2" = 200 ] || restore "scan app healthz $c2 after the restart"
d1=$(hget "$FIN_PORT" "/finance/slips/xray?tab=costs"); case "$d1" in 404|000|5*) restore "the X-rays page answers $d1";; esac
d2=$(hget "$A_PORT" /xray/api/fy); case "$d2" in 404|000|5*) restore "the Scan App's feed answers $d2";; esac
sleep "${NAP:-3}"
bad=$(flog "$FSVC" | grep -E "Traceback|SyntaxError|xray_place NOT mounted|xray_film NOT mounted" | head -3)
[ -z "$bad" ] || restore "the finance log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
abad=$(flog "$ASVC" | grep -E "Traceback|SyntaxError|NOT mounted|File \".*/xray_costs\.py\"" | head -3)
[ -z "$abad" ] || restore "the Scan App log after the restart: $(echo "$abad" | head -1 | cut -c1-120)"
[ "${FORCE_RED_AT:-}" = "6" ] && restore "[6/6] forced red (rehearsal)"
say "   [5/6] placed and read back: xray_place $(m8 "$P") . xray_costs $(m8 "$C"); $FSVC + $ASVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c1 / $c2, X-rays $d1, feed $d2; both logs clean"
FINISHED=1; CHANGED=0; release
say "   [6/6] ON: the X-rays page's Income & costs tab (the Scan App's costs read through /scanapp/xray/api/fy)."
say "$KIT: INSTALLED. Undo: bash $KDIR/install_S988_XRAY_INCOME_COSTS.sh --undo"
