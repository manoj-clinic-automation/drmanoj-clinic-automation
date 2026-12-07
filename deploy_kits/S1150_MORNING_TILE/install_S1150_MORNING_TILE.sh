#!/bin/bash
# install_S1150_MORNING_TILE.sh -- S1150 (the parent, S641, 07-Dec-2026; mock-up v6 FINAL; his 'build' 05:51). Needs S1145 installed.
#   The staff home's blue tile carries "Subah ki entry . N baaki" above "Aaj ka kaam"; inside Aaj ka kaam the morning lines sit at the
#   top; his Vehicles tile shows today's scooty / bike / genset; the film line's '1 baaki' goes. The seven old lines doing the card's
#   job default to OFF in the seed (his panel shows them off with their switch; NOTHING is saved -- no data step, undo = the files back).
#   FILES (the parent's): /root/portal/portal.py d8761c35 -> TO . /root/finance/aaj_kaam.py f3b4d8f9 -> TO . morning_entry.py 0dc51d11
#   -> TO. clinic-portal and clinic-finance restarted (seconds).
#   [1/6] kit sums  [2/6] the ground  [3/6] make_s1150.py remakes the TOs from the live bytes; walk_s1150 green on a copy of the live
#   database, RED on the live code  [4/6] backups, place, read back  [5/6] restarts, health, doors, logs  [6/6] ON (the two panels'
#   state said). Any red after [4/6] began: the files put back. DRY=1: [1]-[3] only.
#   --undo: bash /root/deploy/repo/deploy_kits/S1150_MORNING_TILE/install_S1150_MORNING_TILE.sh --undo
#   cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1150kit && \cp -rp /root/deploy/repo/deploy_kits/S1150_MORNING_TILE /tmp/s1150kit && bash /tmp/s1150kit/install_S1150_MORNING_TILE.sh
set -u
KIT="S1150_MORNING_TILE"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; PD="${PD:-$ROOT/portal}"
APY="${APY:-/usr/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; PPORT="${PPORT:-8099}"; PSVC="${PSVC:-clinic-portal}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
LIVE_DB="${LIVE_DB:-$FD/finance.db}"
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
NAMES="portal.py aaj_kaam.py morning_entry.py"
live() { case "$1" in portal.py) echo "$PD/$1";; *) echo "$FD/$1";; esac; }
from8() { case "$1" in portal.py) echo d8761c35;; aaj_kaam.py) echo f3b4d8f9;; morning_entry.py) echo 0dc51d11;; esac; }
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1150_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
bak() { echo "$(live "$1").bak_S1150_$(from8 "$1")"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD "$1"; else journalctl -u "$1" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
FBAD='/aaj_kaam\.py", line|/morning_entry\.py", line|morning_entry NOT mounted|aaj_kaam NOT mounted|morning box NOT added'
PBAD='/portal\.py", line|portal S1150|portal S1144'
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$1")/.$(basename "$1").s1150"
  \cp "$2" "$t" && chmod --reference="$1" "$t" && chown --reference="$1" "$t" && mv -f "$t" "$1"; }
put_back() { local ok=0 x
  for x in $NAMES; do
    [ "$(m8 "$(live "$x")")" = "$(from8 "$x")" ] && continue
    if [ "$(m8 "$(bak "$x")")" = "$(from8 "$x")" ] && swap_in "$(live "$x")" "$(bak "$x")" && [ "$(m8 "$(live "$x")")" = "$(from8 "$x")" ]; then say "   $x back: $(from8 "$x")"
    else say "   !! $x NOT back: $(m8 "$(live "$x")")"; ok=1; fi; done
  [ "$ok" = 0 ] && CHANGED=0; return $ok; }
restart() { "$SYSTEMCTL" restart "$FSVC" && "$SYSTEMCTL" restart "$PSVC"; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restart || true
  say "   restarted: finance $(wait200 "$FIN_PORT" /finance/healthz) . portal $(wait200 "$PPORT" /portal/health). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restart || true; fi
  release; rm -rf "${SCR:?}"; for x in $NAMES; do rm -f "$(dirname "$(live "$x")")/.$x.s1150"; done; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
py() { local p="$1"; shift; (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-900}" "$p" -W ignore -B "$@" 2>&1); }
allgreen() { echo "$1" | grep -E '^RESULT ' | tail -1 | awk '{split($2,a,"/"); exit !(a[1]==a[2] && a[2]>0)}'; }
lay() { mkdir -p "$1/finance" "$1/portal"; \cp -p "$FD"/*.py "$FD"/*.html "$FD"/*.json "$1/finance/" 2>/dev/null; \cp -p "$PD/portal.py" "$1/portal/"
  find "$1" -maxdepth 2 \( -iname '*config*' -o -iname '*secret*' -o -name '*.db' \) -type f -delete; }
panels() { (cd "$SCR" && "$APY" -B -c 'import sqlite3, sys
c = sqlite3.connect("file:%s?mode=ro" % sys.argv[1], uri=True)
try:
    rows = {r[0]: r[1] for r in c.execute("SELECT person, edited_by FROM aaj_cfg WHERE person IN (?, ?)", ("reception", "shavez"))}
except sqlite3.Error:
    rows = {}
print(" . ".join(("%s: saved by %s -- its own switches stand" % (k, rows[k])) if k in rows else ("%s: the seven lines off by default" % k) for k in ("reception", "shavez")))' "$LIVE_DB" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  all_from=1; for x in $NAMES; do [ "$(m8 "$(live "$x")")" = "$(from8 "$x")" ] || all_from=0; done
  [ "$all_from" = 1 ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  for x in $NAMES; do h="$(m5 "$(live "$x")")"; [ "${h:0:8}" = "$(from8 "$x")" ] || [ "$h" = "$(pin "to/$x")" ] || stop "!! --undo: $x ${h:0:8} is not S1150's (a later change?) - not undoing. Tell Claude."
    [ "${h:0:8}" = "$(from8 "$x")" ] || [ "$(m8 "$(bak "$x")")" = "$(from8 "$x")" ] || stop "!! --undo: the backup of $x is not its FROM - not undoing. Tell Claude."; done
  take_lock "--undo:" undo
  CHANGED=1; put_back || { restart || true; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  T0="$(date +%s)"; restart || { release; say "!! --undo: a restart failed - tell Claude"; exit 1; }
  h1="$(wait200 "$FIN_PORT" /finance/healthz)"; h2="$(wait200 "$PPORT" /portal/health)"; sleep "${NAP:-3}"
  bad="$(flog "$FSVC" | grep -E "$FBAD" | head -1)$(flog "$PSVC" | grep -E "$PBAD" | head -1)"; FINISHED=1; release
  [ "$h1" = 200 ] && [ "$h2" = 200 ] && [ -z "$bad" ] || { say "!! --undo: the files are back but finance $h1 / portal $h2 ${bad:+/ log: $(echo "$bad" | cut -c1-100)} - send a photo of this screen to Claude."; exit 1; }
  say "$KIT: UNDONE (both restarted, health $h1 / $h2, the logs clean; the seven old lines back ON by default)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/6] KIT_ID.txt names another kit - nothing installed"
for x in $NAMES; do [ -n "$(pin "to/$x")" ] && [ "$(m5 "to/$x")" = "$(pin "to/$x")" ] || stop "!! [1/6] the kit's $x is not as built - nothing installed"; done
say "   [1/6] kit sums ok"
[ -x "$APY" ] || stop "!! [2/6] $APY is not there - STOP. Tell Claude."
[ -f "$LIVE_DB" ] || stop "!! [2/6] the database is missing - STOP. Tell Claude."
done_all=1; for x in $NAMES; do [ "$(m5 "$(live "$x")")" = "$(pin "to/$x")" ] || done_all=0; done
[ "$done_all" = 1 ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
for x in $NAMES; do h="$(m8 "$(live "$x")")"; [ "$h" = "$(from8 "$x")" ] || stop "!! [2/6] $(live "$x") is $h, not $(from8 "$x") - it changed after this kit was built: STOP. Tell Claude."; done
say "   [2/6] the ground: portal.py d8761c35 . aaj_kaam.py f3b4d8f9 . morning_entry.py 0dc51d11"
py "$APY" "$KDIR/make_s1150.py" "$FD" "$PD" "$SCR/remade" > "$SCR/make.txt" || { cat "$SCR/make.txt"; stop "!! [3/6] make_s1150.py refused the live files - nothing installed"; }
for x in $NAMES; do [ "$(m5 "$SCR/remade/$x")" = "$(pin "to/$x")" ] || stop "!! [3/6] $x remade from the live bytes is not the kit's TO - nothing installed"; done
lay "$SCR/new"; lay "$SCR/old"
\cp "$KDIR/to/portal.py" "$SCR/new/portal/"; \cp "$KDIR/to/aaj_kaam.py" "$KDIR/to/morning_entry.py" "$SCR/new/finance/"
for f in "$SCR/new/portal/portal.py" "$SCR/new/finance/aaj_kaam.py" "$SCR/new/finance/morning_entry.py"; do (cd "$SCR" && "$APY" -c 'import py_compile,sys
py_compile.compile(sys.argv[2], cfile=sys.argv[1], doraise=True)' "$SCR/x.pyc" "$f") || stop "!! [3/6] $f does not compile - nothing installed"; done
if [ -n "${WALK_CMD:-}" ]; then W="$($WALK_CMD new)"; WC="$($WALK_CMD old)"; else
  W="$(py "$APY" "$KDIR/walk_s1150.py" "$SCR/new/finance" "$SCR/new/portal" "$LIVE_DB")"
  WC="$(py "$APY" "$KDIR/walk_s1150.py" "$SCR/old/finance" "$SCR/old/portal" "$LIVE_DB")"; fi
allgreen "$W" || { echo "$W" | grep -E "FAIL|Error" | head -8; stop "!! [3/6] walk_s1150 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/6] the control (the walk on the live code as it is) did not go red - nothing installed"
say "   [3/6] walk $(echo "$W" | grep '^RESULT' | tail -1); control red ($(echo "$WC" | grep '^RESULT' | tail -1)); TOs remade from the live bytes"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/6]" install
f0=$(hz "$FIN_PORT" /finance/healthz); p0=$(hz "$PPORT" /portal/health)
[ "$f0" = 200 ] && [ "$p0" = 200 ] || stop "!! [4/6] before the install finance $f0 / portal $p0 - nothing installed"
for x in $NAMES; do \cp -p "$(live "$x")" "$(bak "$x")" && chmod 600 "$(bak "$x")" && [ "$(m8 "$(bak "$x")")" = "$(from8 "$x")" ] || stop "!! [4/6] the backup of $x did not read back - nothing placed"; done
CHANGED=1
for x in $NAMES; do swap_in "$(live "$x")" "$KDIR/to/$x" && [ "$(m5 "$(live "$x")")" = "$(pin "to/$x")" ] || restore "[4/6] $x did not read back"; done
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/6] forced red (rehearsal)"
say "   [4/6] placed and read back: portal.py $(m8 "$PD/portal.py") . aaj_kaam.py $(m8 "$FD/aaj_kaam.py") . morning_entry.py $(m8 "$FD/morning_entry.py") (backups .bak_S1150_*)"
T0="$(date +%s)"; restart || restore "a restart"
c1=$(wait200 "$FIN_PORT" /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
c2=$(wait200 "$PPORT" /portal/health); [ "$c2" = 200 ] || restore "portal health $c2 after the restart"
for u in /finance/subah /finance/subah/api/card /finance/subah/api/owner /finance/aaj /finance/aaj/api/line; do
  d=$(door "$FIN_PORT" "$u"); case "$d" in 404|000|5*) restore "$u answered $d";; esac; done
for u in /portal /portal/login; do d=$(door "$PPORT" "$u"); case "$d" in 404|000|5*) restore "$u answered $d";; esac; done
sleep "${NAP:-3}"; bad="$(flog "$FSVC" | grep -E "$FBAD" | head -1)$(flog "$PSVC" | grep -E "$PBAD" | head -1)"
[ -z "$bad" ] || restore "the service logs after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
flog "$FSVC" | grep -q "aaj_kaam morning box S1150" || restore "the finance log does not say 'aaj_kaam morning box S1150'"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/6] forced red (rehearsal)"
say "   [5/6] restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): finance $c1 . portal $c2 . the card, its owner line, Aaj ka kaam, the home and its sign-in answer . the logs clean"
FINISHED=1; CHANGED=0; release
say "   [6/6] the two panels: $(panels)"
say "   ON: the staff home's blue tile shows 'Subah ki entry'; Aaj ka kaam opens with the morning lines on top"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_S1150_MORNING_TILE.sh --undo"
