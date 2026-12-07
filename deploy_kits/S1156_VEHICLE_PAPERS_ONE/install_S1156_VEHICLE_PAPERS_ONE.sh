#!/bin/bash
# install_S1156_VEHICLE_PAPERS_ONE.sh -- S1156 (the parent, S641, 07-Dec-2026; F-2045; his 'final' 06:30 on the mock-up).
#   ONE RECORD for the vehicle papers: the Renewals list. Darpan's Kaagaz ki yaad, his Monthly jobs page, the month view and Darpan's
#   Aaj-ka-kaam line read the Renewals rows; his page shows them read-only with "Open ›" to the vehicle; his one-time join page
#   (/finance/monthjobs/owner/papers) settles the dates typed on 1 Nov (kept as history). NO data step at install.
#   FILES (the parent's): /root/finance/month_jobs.py 33fa557f -> TO . month_read.py 6611215f -> TO . aaj_duties.json 9c9d3a2e -> TO
#   . NEW veh_papers.py. clinic-finance restarted (seconds). It READS /root/assetapp/assets.db; it WRITES there only when he answers
#   "Use" / "Add" on the join page, through the Scan App's own fix_expiry / add_vehicle_row (renewals_one.py, untouched).
#   [1/6] kit sums  [2/6] the ground + gate_s1156 (READ-ONLY: every live vehicle found on the Renewals side, >=10 papers dated)  [3/6] make_s1156.py remakes the TOs from the live bytes; walk_s1156 green on a copy of the live
#   database (a made-up assets.db), RED on the live code  [4/6] backups, place, read back  [5/6] restart, health, doors, log
#   [6/6] ON. Any red after [4/6] began: the files put back. DRY=1: [1]-[3] only.
#   --undo: bash /root/deploy/repo/deploy_kits/S1156_VEHICLE_PAPERS_ONE/install_S1156_VEHICLE_PAPERS_ONE.sh --undo
#   (undo puts the three files back and sets veh_papers.py aside; Renewals rows he added on the join page stay -- they are his dates)
#   cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1156kit && \cp -rp /root/deploy/repo/deploy_kits/S1156_VEHICLE_PAPERS_ONE /tmp/s1156kit && bash /tmp/s1156kit/install_S1156_VEHICLE_PAPERS_ONE.sh
set -u
KIT="S1156_VEHICLE_PAPERS_ONE"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; AD="${AD:-$ROOT/assetapp}"
APY="${APY:-/usr/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
LIVE_DB="${LIVE_DB:-$FD/finance.db}"; ADB_LIVE="${ADB_LIVE:-$AD/assets.db}"; RO_PY="${RO_PY:-$AD/renewals_one.py}"
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
NAMES="month_jobs.py month_read.py aaj_duties.json veh_papers.py"
live() { echo "$FD/$1"; }
from8() { case "$1" in month_jobs.py) echo 33fa557f;; month_read.py) echo 6611215f;; aaj_duties.json) echo 9c9d3a2e;; veh_papers.py) echo ABSENT;; esac; }
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1156_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
bak() { echo "$(live "$1").bak_S1156_$(from8 "$1")"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD "$1"; else journalctl -u "$1" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
FBAD='/month_jobs\.py", line|/month_read\.py", line|/veh_papers\.py", line|month_jobs NOT mounted|vehicle papers NOT S1156|aaj_kaam NOT mounted'
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$1")/.$(basename "$1").s1156" ref="$1"; [ -f "$ref" ] || ref="$FD/month_jobs.py"
  \cp "$2" "$t" && chmod --reference="$ref" "$t" && chown --reference="$ref" "$t" && mv -f "$t" "$1"; }
# the new file goes back by being set aside (never deleted): veh_papers.py -> veh_papers.py.off_S1156
put_back() { local ok=0 x
  for x in $NAMES; do
    if [ "$x" = veh_papers.py ]; then
      [ -f "$(live "$x")" ] || continue
      if mv -f "$(live "$x")" "$(live "$x").off_S1156"; then say "   $x set aside"; else say "   !! $x NOT set aside"; ok=1; fi; continue; fi
    [ "$(m8 "$(live "$x")")" = "$(from8 "$x")" ] && continue
    if [ "$(m8 "$(bak "$x")")" = "$(from8 "$x")" ] && swap_in "$(live "$x")" "$(bak "$x")" && [ "$(m8 "$(live "$x")")" = "$(from8 "$x")" ]; then say "   $x back: $(from8 "$x")"
    else say "   !! $x NOT back: $(m8 "$(live "$x")")"; ok=1; fi; done
  [ "$ok" = 0 ] && CHANGED=0; return $ok; }
restart() { "$SYSTEMCTL" restart "$FSVC"; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restart || true
  say "   restarted: finance $(wait200 "$FIN_PORT" /finance/healthz). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restart || true; fi
  release; rm -rf "${SCR:?}"; for x in $NAMES; do rm -f "$FD/.$x.s1156"; done; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
py() { local p="$1"; shift; (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-900}" "$p" -W ignore -B "$@" 2>&1); }
allgreen() { echo "$1" | grep -E '^RESULT ' | tail -1 | awk '{split($2,a,"/"); exit !(a[1]==a[2] && a[2]>0)}'; }
lay() { mkdir -p "$1/finance"; \cp -p "$FD"/*.py "$FD"/*.html "$FD"/*.json "$1/finance/" 2>/dev/null
  find "$1" -maxdepth 2 \( -iname '*config*' -o -iname '*secret*' -o -name '*.db' \) -type f -delete; }

if [ "${1:-}" = "--undo" ]; then
  all_from=1; for x in $NAMES; do [ "$(m8 "$(live "$x")")" = "$(from8 "$x")" ] || all_from=0; done
  [ "$all_from" = 1 ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  for x in $NAMES; do h="$(m5 "$(live "$x")")"; [ "${h:0:8}" = "$(from8 "$x")" ] || [ "$h" = "$(pin "to/$x")" ] || stop "!! --undo: $x ${h:0:8} is not S1156's (a later change?) - not undoing. Tell Claude."
    [ "$x" = veh_papers.py ] || [ "${h:0:8}" = "$(from8 "$x")" ] || [ "$(m8 "$(bak "$x")")" = "$(from8 "$x")" ] || stop "!! --undo: the backup of $x is not its FROM - not undoing. Tell Claude."; done
  take_lock "--undo:" undo
  CHANGED=1; put_back || { restart || true; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  T0="$(date +%s)"; restart || { release; say "!! --undo: the restart failed - tell Claude"; exit 1; }
  h1="$(wait200 "$FIN_PORT" /finance/healthz)"; sleep "${NAP:-3}"
  bad="$(flog "$FSVC" | grep -E "$FBAD" | head -1)"; FINISHED=1; release
  [ "$h1" = 200 ] && [ -z "$bad" ] || { say "!! --undo: the files are back but finance $h1 ${bad:+/ log: $(echo "$bad" | cut -c1-100)} - send a photo of this screen to Claude."; exit 1; }
  say "$KIT: UNDONE (finance restarted, health $h1, the log clean; the typed dates are read again; Renewals rows added on the join page stay)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/6] KIT_ID.txt names another kit - nothing installed"
for x in $NAMES; do [ -n "$(pin "to/$x")" ] && [ "$(m5 "to/$x")" = "$(pin "to/$x")" ] || stop "!! [1/6] the kit's $x is not as built - nothing installed"; done
say "   [1/6] kit sums ok"
[ -x "$APY" ] || stop "!! [2/6] $APY is not there - STOP. Tell Claude."
[ -f "$LIVE_DB" ] || stop "!! [2/6] the database is missing - STOP. Tell Claude."
[ -f "$RO_PY" ] || stop "!! [2/6] $RO_PY (the Scan App's Renewals functions) is not there - STOP. Tell Claude."
(cd "$SCR" && "$APY" -B -c 'import sqlite3, sys
c = sqlite3.connect("file:%s?mode=ro" % sys.argv[1], uri=True)
have = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type=\"table\"")}
sys.exit(0 if {"renewal_item", "rm_vehicle", "renewal_fix"} <= have else 1)' "$ADB_LIVE") || stop "!! [2/6] $ADB_LIVE has no Renewals / vehicle tables - STOP. Tell Claude."
grep -q "^def add_vehicle_row" "$RO_PY" && grep -q "^def fix_expiry" "$RO_PY" && grep -q "^def vehicle_rows" "$RO_PY" || stop "!! [2/6] renewals_one.py lacks a function this kit calls - STOP. Tell Claude."
done_all=1; for x in $NAMES; do [ "$(m5 "$(live "$x")")" = "$(pin "to/$x")" ] || done_all=0; done
[ "$done_all" = 1 ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
SU="$("$SYSTEMCTL" show -p User --value "$FSVC" 2>/dev/null)"
[ -z "$SU" ] || [ "$SU" = root ] || stop "!! [2/6] $FSVC runs as '$SU', not root: it could not write the Renewals rows - STOP. Tell Claude."
if [ -n "${GATE_CMD:-}" ]; then GATE="$($GATE_CMD)"; GR=$?; else GATE="$(py "$APY" "$KDIR/gate_s1156.py" "$LIVE_DB" "$ADB_LIVE" "$RO_PY" "$KDIR/to/veh_papers.py" "${MIN_DATED:-10}")"; GR=$?; fi
[ "$GR" = 0 ] || { echo "$GATE" | tail -3; stop "!! [2/6] the live Renewals rows do not read as expected for every vehicle - nothing installed. Send a photo to Claude."; }
for x in $NAMES; do h="$(m8 "$(live "$x")")"; [ "$h" = "$(from8 "$x")" ] || stop "!! [2/6] $(live "$x") is $h, not $(from8 "$x") - it changed after this kit was built: STOP. Tell Claude."; done
say "   [2/6] the ground: month_jobs.py 33fa557f . month_read.py 6611215f . aaj_duties.json 9c9d3a2e . veh_papers.py absent"
say "         $(echo "$GATE" | tail -1)"
py "$APY" "$KDIR/make_s1156.py" "$FD" "$SCR/remade" > "$SCR/make.txt" || { cat "$SCR/make.txt"; stop "!! [3/6] make_s1156.py refused the live files - nothing installed"; }
for x in $NAMES; do [ "$(m5 "$SCR/remade/$x")" = "$(pin "to/$x")" ] || stop "!! [3/6] $x remade from the live bytes is not the kit's TO - nothing installed"; done
lay "$SCR/new"; lay "$SCR/old"
for x in $NAMES; do \cp "$KDIR/to/$x" "$SCR/new/finance/"; done; \cp "$KDIR/to/veh_papers.py" "$SCR/old/finance/"
for f in month_jobs.py month_read.py veh_papers.py; do (cd "$SCR" && "$APY" -c 'import py_compile,sys
py_compile.compile(sys.argv[2], cfile=sys.argv[1], doraise=True)' "$SCR/x.pyc" "$SCR/new/finance/$f") || stop "!! [3/6] $f does not compile - nothing installed"; done
if [ -n "${WALK_CMD:-}" ]; then W="$($WALK_CMD new)"; WC="$($WALK_CMD old)"; else
  W="$(py "$APY" "$KDIR/walk_s1156.py" "$SCR/new/finance" "$LIVE_DB" "$RO_PY")"
  WC="$(py "$APY" "$KDIR/walk_s1156.py" "$SCR/old/finance" "$LIVE_DB" "$RO_PY")"; fi
allgreen "$W" || { echo "$W" | grep -E "FAIL|Error" | head -8; stop "!! [3/6] walk_s1156 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/6] the control (the walk on the live code as it is) did not go red - nothing installed"
say "   [3/6] walk $(echo "$W" | grep '^RESULT' | tail -1); control red ($(echo "$WC" | grep '^RESULT' | tail -1)); TOs remade from the live bytes"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/6]" install
f0=$(hz "$FIN_PORT" /finance/healthz); [ "$f0" = 200 ] || stop "!! [4/6] before the install finance $f0 - nothing installed"
for x in $NAMES; do [ "$x" = veh_papers.py ] && continue
  \cp -p "$(live "$x")" "$(bak "$x")" && chmod 600 "$(bak "$x")" && [ "$(m8 "$(bak "$x")")" = "$(from8 "$x")" ] || stop "!! [4/6] the backup of $x did not read back - nothing placed"; done
CHANGED=1
for x in veh_papers.py month_jobs.py month_read.py aaj_duties.json; do swap_in "$(live "$x")" "$KDIR/to/$x" && [ "$(m5 "$(live "$x")")" = "$(pin "to/$x")" ] || restore "[4/6] $x did not read back"; done
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/6] forced red (rehearsal)"
say "   [4/6] placed and read back: month_jobs.py $(m8 "$FD/month_jobs.py") . month_read.py $(m8 "$FD/month_read.py") . aaj_duties.json $(m8 "$FD/aaj_duties.json") . veh_papers.py $(m8 "$FD/veh_papers.py") (backups .bak_S1156_*)"
T0="$(date +%s)"; restart || restore "the restart"
c1=$(wait200 "$FIN_PORT" /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
for u in /finance/monthjobs/owner /finance/monthjobs/owner/papers /finance/monthjobs/kaagaz /finance/monthjobs/kaagaz/api/open /finance/aaj /finance/console/month; do
  d=$(door "$FIN_PORT" "$u"); case "$d" in 404|000|5*) restore "$u answered $d";; esac; done
sleep "${NAP:-3}"; bad="$(flog "$FSVC" | grep -E "$FBAD" | head -1)"
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
flog "$FSVC" | grep -q "month_jobs vehicle papers S1156" || restore "the finance log does not say 'month_jobs vehicle papers S1156'"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/6] forced red (rehearsal)"
say "   [5/6] restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): finance $c1 . Monthly jobs, the join page, Kaagaz ki yaad, its count door, Aaj ka kaam, the month view answer . the log clean"
FINISHED=1; CHANGED=0; release
say "   [6/6] ON: the paper dates are read from the Renewals list; on Monthly jobs the button 'One record for the vehicle papers' waits for him"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_S1156_VEHICLE_PAPERS_ONE.sh --undo"
