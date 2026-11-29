#!/bin/bash
# install_S992_XRAY_REFINED_COSTING.sh -- S992 (the parent, S555, 29-Nov-2026; D1133 his rulings 09:58-12:00 on the FINAL mock-ups, D1134).
#   His X-rays page refined (a white header card, Portal a solid pill, icon tabs, every action a rounded button, 1440 px wide) and the
#   X-ray costing on Income & costs and Today: variable and fixed costs in one place (the Scan App's bills by its read-only feed +
#   his own running costs), the real cost of one X-ray and the break-even; 'My X-ray costs' (owner only, audited).
#   FILE: /root/finance/xray_place.py   374139dd (S988) -> TO  (the parent's). NEW finance.db tables xray_cost_setting + xray_cost_audit,
#   made by the module's own ensure_cost and seeded ONCE from the design's defaults (who='seed').
#   [1/6] kit sums  [2/6] the FROM  [3/6] on a COPY of the database: S985's walk + check_s992 green on the TO, check_s992 red on the
#   live file -- THE PROOF THAT THE PAGES DRAW (signed in as manoj, in a test app)  [4/6] backup, swap, read-back, his settings seeded
#   [5/6] restart, health, the addresses mounted (unsigned probes: 302/403/405 means mounted, not drawn), the log clean  [6/6] ON.
#   Any red after [4/6] began: the file put back (the two tables are kept -- nothing reads them without the TO).  DRY=1: [1]-[3].
#   --undo: the file back (his settings kept for a reinstall).
#   cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s992kit && \cp -rp /root/deploy/repo/deploy_kits/S992_XRAY_REFINED_COSTING /tmp/s992kit && bash /tmp/s992kit/install_S992_XRAY_REFINED_COSTING.sh
set -u
KIT="S992_XRAY_REFINED_COSTING"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; AD="${AD:-$ROOT/assetapp}"
VPY="${VPY:-$ROOT/wa/venv/bin/python3}"; ASSETS="${ASSETS:-$AD/assets.db}"; LIVE_DB="${LIVE_DB:-$FD/finance.db}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; OFFSW="${OFFSW:-/root/deploy/_off/DOCTOR_AUTO_OFF}"
FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
P="$FD/xray_place.py"; P_FROM="374139ddf40a71d1d2c5eee69a280442"; P_TO="$(awk '$2=="to/xray_place.py"{print $1}' "$KDIR/TO_PINS.md5")"
PBAK="$P.bak_S992_${P_FROM:0:8}"
SCR="$(mktemp -d /tmp/s992_inst.XXXXXX)"; chmod 700 "$SCR"; TOOK_LOCK=0; OFF_MINE=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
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
swap_in() { local t="$(dirname "$1")/.$(basename "$1").s992"; \cp "$2" "$t" && chmod --reference="$1" "$t" && chown --reference="$1" "$t" && mv -f "$t" "$1"; }
put_back() { [ "$(m5 "$P")" = "$P_FROM" ] && { CHANGED=0; return 0; }
  if [ "$(m5 "$PBAK")" = "$P_FROM" ] && swap_in "$P" "$PBAK" && [ "$(m5 "$P")" = "$P_FROM" ]; then say "   xray_place.py back: ${P_FROM:0:8}"; CHANGED=0; return 0; fi
  say "   !! xray_place.py NOT back: $(m8 "$P") (backup $(m8 "$PBAK"))"; return 1; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; "$SYSTEMCTL" restart "$FSVC" || true
  say "   $FSVC restarted, finance healthz $(wait200 "$FIN_PORT" /finance/healthz). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; "$SYSTEMCTL" restart "$FSVC" || true; fi
  release; rm -rf "${SCR:?}"; rm -f "$FD/.xray_place.py.s992"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
trap 'exit 130' INT TERM HUP
py() { local x="$1"; shift; (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-900}" "$x" -W ignore -B "$@" 2>&1); }
seed() { (cd "$SCR" && PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata "$VPY" -B -c '
import sys, sqlite3
sys.path.insert(0, sys.argv[1])
import xray_film, xray_place
xray_place.XF = xray_film
c = sqlite3.connect(sys.argv[2], timeout=30)
xray_place.ensure_cost(c)
s = c.execute("SELECT COUNT(*) FROM xray_cost_setting").fetchone()[0]; a = c.execute("SELECT COUNT(*) FROM xray_cost_audit").fetchone()[0]
w = c.execute("SELECT COUNT(*) FROM xray_cost_audit WHERE who<>\"seed\"").fetchone()[0]; c.close()
print("SEED settings %d . audit %d . his own saves %d" % (s, a, w))' "$FD" "$LIVE_DB" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  hp="$(m5 "$P")"
  [ "$hp" = "$P_FROM" ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  [ "$hp" = "$P_TO" ] || stop "!! --undo: xray_place ${hp:0:8} is not S992's (a later kit?) - not undoing. Tell Claude."
  [ "$(m5 "$PBAK")" = "$P_FROM" ] || stop "!! --undo: the backup is not the FROM bytes - not undoing. Tell Claude."
  take_lock "--undo:" undo; CHANGED=1
  put_back || { "$SYSTEMCTL" restart "$FSVC" || true; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  "$SYSTEMCTL" restart "$FSVC" || true; h1=$(wait200 "$FIN_PORT" /finance/healthz); release
  [ "$h1" = 200 ] || { say "!! UNDONE but finance healthz $h1 - send a photo of this screen to Claude."; exit 1; }
  say "$KIT: UNDONE ($FSVC restarted, healthz $h1; the X-rays page as S988 left it; his cost settings kept in finance.db)"; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/6] KIT_ID.txt names another kit - nothing installed"
[ -n "$P_TO" ] && [ "$(m5 "$KDIR/to/xray_place.py")" = "$P_TO" ] || stop "!! [1/6] the kit's TO file is not as built - nothing installed"
say "   [1/6] kit sums ok"
[ -x "$VPY" ] || stop "!! [2/6] $VPY is not there - STOP. Tell Claude."
[ "$(m5 "$P")" = "$P_TO" ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
[ "$(m5 "$P")" = "$P_FROM" ] || stop "!! [2/6] $P is $(m8 "$P"), not ${P_FROM:0:8} (S988) - STOP. Tell Claude."
[ -f "$LIVE_DB" ] || stop "!! [2/6] $LIVE_DB is missing - STOP. Tell Claude."
FEED_PY="$AD/xray_costs.py"; FEED_OK="d8448894e4bab84834f410624e7901d8"
[ "${SKIP_FEED_GATE:-0}" = 1 ] || [ "$(m5 "$FEED_PY")" = "$FEED_OK" ] || stop "!! [2/6] the Scan App's $FEED_PY is $(m8 "$FEED_PY"), not ${FEED_OK:0:8} (S988's feed) - STOP. Tell Claude."
A="$ASSETS"; [ -f "$A" ] || A="/nonexistent"
say "   [2/6] the ground: xray_place ${P_FROM:0:8}"
mkdir -p "$SCR/new" "$SCR/live" "$SCR/old" "$SCR/pn" "$SCR/pl"
\cp -p "$FD"/*.py "$SCR/new/" && \cp -p "$FD"/*.py "$SCR/live/" && \cp -p "$FD"/*.py "$SCR/old/" && \cp "$KDIR/to/xray_place.py" "$SCR/new/" \
  && \cp "$KDIR/s985from/xray_film.py" "$KDIR/s985from/clinic_lists.py" "$SCR/old/" && rm -f "$SCR/old/xray_place.py" \
  || stop "!! [3/6] could not lay out the walks - nothing installed"
"$VPY" -c 'import sqlite3,sys; s=sqlite3.connect(sys.argv[1]); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close()' "$LIVE_DB" "$SCR/db.copy" && chmod 600 "$SCR/db.copy" \
  || stop "!! [3/6] could not copy the database into the scratch - nothing installed"
(cd "$SCR" && "$VPY" -c 'import py_compile,sys; py_compile.compile(sys.argv[2], cfile=sys.argv[1], doraise=True)' "$SCR/x.pyc" "$SCR/new/xray_place.py") \
  || stop "!! [3/6] the file does not compile - nothing installed"
if [ -n "${WALK_CMD:-}" ]; then W="$($WALK_CMD walk)"; K="$($WALK_CMD new)"; KR="$($WALK_CMD old)"; else
  W="$(py "$VPY" "$KDIR/walk_s985.py" "$SCR/old" "$SCR/new" "$SCR/db.copy" "$A")"
  K="$(py "$VPY" "$KDIR/check_s992.py" "$SCR/new" "$SCR/db.copy" "$A" "$SCR/pn")"
  KR="$(py "$VPY" "$KDIR/check_s992.py" "$SCR/live" "$SCR/db.copy" "$A" "$SCR/pl")"; fi
rm -rf "$SCR/db.copy" "$SCR/pn" "$SCR/pl"
echo "$W" | tail -1 | grep -q ", 0 FAIL$" || { echo "$W" | grep FAIL | head -6; stop "!! [3/6] S985's walk is not all green on the new file - nothing installed. Send a photo to Claude."; }
echo "$K" | tail -1 | grep -q ", 0 FAIL$" || { echo "$K" | grep FAIL | head -6; stop "!! [3/6] check_s992 is not green on the new file - nothing installed. Send a photo to Claude."; }
echo "$KR" | tail -1 | grep -q ", 0 FAIL$" && stop "!! [3/6] the control (check_s992 on the live file) did not go red - nothing installed"
say "   [3/6] $(echo "$W" | tail -1); $(echo "$K" | tail -1); control red ($(echo "$KR" | tail -1 | sed 's/^CHECK S992: //'))"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/6]" install
f0=$(hget "$FIN_PORT" /finance/healthz); [ "$f0" = 200 ] || stop "!! [4/6] finance healthz $f0 before the install - nothing installed"
\cp -p "$P" "$PBAK" && chmod 600 "$PBAK" && [ "$(m5 "$PBAK")" = "$P_FROM" ] || stop "!! [4/6] the backup did not read back - nothing placed"
CHANGED=1
swap_in "$P" "$KDIR/to/xray_place.py" && [ "$(m5 "$P")" = "$P_TO" ] || restore "[4/6] xray_place.py did not read back"
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
SD="$(seed)"; echo "$SD" | grep -qE "^SEED settings 1[0-9] \. audit [0-9]+" || restore "[4/6] his settings could not be seeded: $(echo "$SD" | tail -1 | cut -c1-120)"
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/6] forced red (rehearsal)"
say "   [4/6] placed and read back: xray_place $(m8 "$P"); $(echo "$SD" | tail -1 | sed 's/^SEED //')"
T0="$(date +%s)"; "$SYSTEMCTL" restart "$FSVC" || restore "the finance service did not restart"
c1=$(wait200 "$FIN_PORT" /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
d1=$(hget "$FIN_PORT" "/finance/slips/xray?tab=costs"); case "$d1" in 404|000|5*) restore "the X-rays page answers $d1";; esac
d2=$(hget "$FIN_PORT" "/finance/slips/xray/costs/settings"); case "$d2" in 404|000|5*) restore "the settings door answers $d2";; esac
sleep "${NAP:-3}"
bad=$(flog "$FSVC" | grep -E "Traceback|SyntaxError|xray_place NOT mounted|xray_film NOT mounted" | head -3)
[ -z "$bad" ] || restore "the finance log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/6] forced red (rehearsal)"
say "   [5/6] $FSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c1, X-rays mounted $d1, settings door mounted $d2; the log clean (the pages drew at [3/6])"
FINISHED=1; CHANGED=0; release
say "   [6/6] ON: the refined X-rays page with the costing (Income & costs, Today); 'My X-ray costs' seeded from the design's defaults."
say "$KIT: INSTALLED. Undo: bash $KDIR/install_S992_XRAY_REFINED_COSTING.sh --undo"
