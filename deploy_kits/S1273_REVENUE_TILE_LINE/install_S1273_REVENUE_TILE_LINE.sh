#!/bin/bash
# =============================================================================
#  install_S1273_REVENUE_TILE_LINE.sh · kit S1273 (the parent, S690, 13-Dec-2026) · his FINAL mock-up Gf3dwM8bLqctqmjaw7ZrU5 (board
#   PortalTiles) and his 'Go' 17:23 IST: THE DOCTERZ REVENUE TILE'S LINE on his portal home -- 'Sat 12-Dec ₹25,400 · report in 20:58',
#   red on a rose tile when the report is late ('Mon 14-Dec report not in — 21:45 alert sent').
#   portal/portal.py 3cc83689        one block before __main__: the tile's script (S1224/S1245's shape)
#   finance/owner_console.py 1cd41b85 one block before __main__: the door /finance/console/api/revenue-tile (his login alone)
#   clinic-portal and clinic-finance restarted. No data step, no crontab change.
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1273_REVENUE_TILE_LINE/install_S1273_REVENUE_TILE_LINE.sh
#  (DRY=1 before bash: every gate, the walk and the control; NOTHING written. Undo: the same script with --undo.)
# =============================================================================
set -u
KIT="S1273_REVENUE_TILE_LINE"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"
VPY="${VPY:-$ROOT/wa/venv/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
PPORT="${PPORT:-8099}"; PSVC="${PSVC:-clinic-portal}"; FPORT="${FPORT:-8106}"; FSVC="${FSVC:-clinic-finance}"
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
FILES="portal/portal.py finance/owner_console.py"
declare -A FROM=( [portal/portal.py]=3cc83689 [finance/owner_console.py]=1cd41b85 )
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1273_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
live() { echo "$ROOT/$1"; }
bak() { echo "$ROOT/$1.bak_S1273_${FROM[$1]}"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$PSVC" -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
BADRE='/portal\.py", line|portal S1273|owner_console\.py", line|S1273 revenue tile door NOT mounted'
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$1")/.$(basename "$1").s1273"
  \cp "$2" "$t" && chmod --reference="$1" "$t" && chown --reference="$1" "$t" && mv -f "$t" "$1"; }
put_back() { local ok=0 f
  for f in $FILES; do
    [ "$(m8 "$(live "$f")")" = "${FROM[$f]}" ] && continue
    if [ "$(m8 "$(bak "$f")")" = "${FROM[$f]}" ] && swap_in "$(live "$f")" "$(bak "$f")" && [ "$(m8 "$(live "$f")")" = "${FROM[$f]}" ]; then say "   $f back: ${FROM[$f]}"
    else say "   !! $f NOT back: $(m8 "$(live "$f")")"; ok=1; fi
  done; [ "$ok" = 0 ] && CHANGED=0; return $ok; }
restart() { "$SYSTEMCTL" restart "$PSVC" && "$SYSTEMCTL" restart "$FSVC"; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restart || true
  say "   restarted: portal $(wait200 "$PPORT" /portal/health) . finance $(wait200 "$FPORT" /finance/healthz). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restart || true; fi
  release; rm -rf "${SCR:?}"; for f in $FILES; do rm -f "$(dirname "$(live "$f")")/.$(basename "$f").s1273"; done
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
on_sig() { say "!! interrupted"; exit 1; }
trap on_sig INT TERM HUP
py() { local p="$1"; shift; (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-300}" "$p" -W ignore -B "$@" 2>&1); }
lay() { mkdir -p "$1/portal" "$1/finance" && \cp -p "$(live portal/portal.py)" "$1/portal/" && \cp -p "$(live finance/owner_console.py)" "$(live finance/escalate.py)" "$1/finance/"; }

if [ "${1:-}" = "--undo" ]; then
  all_from=1; for f in $FILES; do [ "$(m8 "$(live "$f")")" = "${FROM[$f]}" ] || all_from=0; done
  [ "$all_from" = 1 ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  for f in $FILES; do h="$(m5 "$(live "$f")")"; [ "${h:0:8}" = "${FROM[$f]}" ] || [ "$h" = "$(pin "to/$f")" ] || stop "!! --undo: $f ${h:0:8} is not S1273's (a later change?) - not undoing. Tell Claude."
    [ "$(m8 "$(bak "$f")")" = "${FROM[$f]}" ] || stop "!! --undo: the backup of $f is not its FROM - not undoing. Tell Claude."; done
  take_lock "--undo:" undo; CHANGED=1; put_back || { restart || true; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  T0="$(date +%s)"; restart || { release; say "!! --undo: a restart failed - tell Claude"; exit 1; }
  h1="$(wait200 "$PPORT" /portal/health)"; h2="$(wait200 "$FPORT" /finance/healthz)"; FINISHED=1; release
  [ "$h1" = 200 ] && [ "$h2" = 200 ] || { say "!! --undo: the files are back but portal $h1 / finance $h2 - send a photo of this screen to Claude."; exit 1; }
  say "$KIT: UNDONE (portal and finance restarted, health $h1 / $h2)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/6] KIT_ID.txt names another kit - nothing installed"
for f in $FILES; do [ -n "$(pin "to/$f")" ] && [ "$(m5 "to/$f")" = "$(pin "to/$f")" ] || stop "!! [1/6] the kit's $f is not as built - nothing installed"; done
say "   [1/6] kit sums ok"
[ -x "$VPY" ] || stop "!! [2/6] $VPY is not there - STOP. Tell Claude."
all_to=1; for f in $FILES; do [ "$(m5 "$(live "$f")")" = "$(pin "to/$f")" ] || all_to=0; done
[ "$all_to" = 1 ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
for f in $FILES; do h="$(m8 "$(live "$f")")"; [ "$h" = "${FROM[$f]}" ] || stop "!! [2/6] $(live "$f") is $h, not ${FROM[$f]} - it changed after this kit was built (S1272 first?): STOP. Tell Claude."; done
[ -f "$(live finance/escalate.py)" ] || stop "!! [2/6] $(live finance/escalate.py) is not there (S1264 first) - STOP. Tell Claude."
say "   [2/6] the ground: portal.py ${FROM[portal/portal.py]} . owner_console.py ${FROM[finance/owner_console.py]} (S1272)"
mkdir -p "$SCR/from/portal" "$SCR/from/finance" && for f in $FILES; do \cp -p "$(live "$f")" "$SCR/from/$f"; done
py "$VPY" "$KDIR/make_s1273.py" "$SCR/from" "$SCR/remade" > "$SCR/make.txt" || { cat "$SCR/make.txt"; stop "!! [3/6] make_s1273.py refused the live files - nothing installed"; }
for f in $FILES; do [ "$(m5 "$SCR/remade/$f")" = "$(pin "to/$f")" ] || stop "!! [3/6] $f remade from the live bytes is not the kit's TO - nothing installed"; done
lay "$SCR/new" && lay "$SCR/old" || stop "!! [3/6] could not lay out the walk - nothing installed"
for f in $FILES; do \cp "$KDIR/to/$f" "$SCR/new/$f"; done
for f in $FILES; do (cd "$SCR" && "$VPY" -c 'import py_compile,sys
py_compile.compile(sys.argv[2], cfile=sys.argv[1], doraise=True)' "$SCR/x.pyc" "$SCR/new/$f") || stop "!! [3/6] $f does not compile - nothing installed"; done
W="$(py "$VPY" "$KDIR/walk_s1273.py" "$SCR/new")"; WC="$(py "$VPY" "$KDIR/walk_s1273.py" "$SCR/old")"
WL="$(echo "$W" | grep -E '^RESULT ' | tail -1)"; CL="$(echo "$WC" | grep -E '^RESULT ' | tail -1)"
[ "$WL" = "RESULT S1273 12/12" ] || { echo "$W" | grep -E "FAIL|Error" | head -8 | cut -c1-200; stop "!! [3/6] the walk: ${WL:-no result} - nothing installed. Send a photo to Claude."; }
[ "$CL" = "RESULT S1273 0/12" ] || { echo "$WC" | tail -3 | cut -c1-200; stop "!! [3/6] the control on the live files: ${CL:-no result} (must be 0/12) - nothing installed"; }
say "   [3/6] walk 12/12; control 0/12 red as it must; both TOs remade from the live bytes and compiled"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/6]" install
p0=$(hz "$PPORT" /portal/health); f0=$(hz "$FPORT" /finance/healthz)
[ "$p0" = 200 ] && [ "$f0" = 200 ] || stop "!! [4/6] before the install portal $p0 / finance $f0 - nothing installed"
for f in $FILES; do \cp -p "$(live "$f")" "$(bak "$f")" && chmod 600 "$(bak "$f")" && [ "$(m8 "$(bak "$f")")" = "${FROM[$f]}" ] || stop "!! [4/6] the backup of $f did not read back - nothing placed"; done
CHANGED=1
for f in finance/owner_console.py portal/portal.py; do swap_in "$(live "$f")" "$KDIR/to/$f" && [ "$(m5 "$(live "$f")")" = "$(pin "to/$f")" ] || restore "[4/6] $f did not read back"; done
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/6] forced red (rehearsal)"
say "   [4/6] placed and read back: portal.py $(m8 "$(live portal/portal.py)") . owner_console.py $(m8 "$(live finance/owner_console.py)") (backups .bak_S1273_*)"
T0="$(date +%s)"; restart || restore "a restart"
c1=$(wait200 "$PPORT" /portal/health); [ "$c1" = 200 ] || restore "portal health $c1 after the restart"
c2=$(wait200 "$FPORT" /finance/healthz); [ "$c2" = 200 ] || restore "finance healthz $c2 after the restart"
sleep "${NAP:-3}"; bad=$( { slog | grep -E "$BADRE"; slog | awk '/Starting gunicorn/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}' | grep -E "Traceback"; } | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
d=$(hz "$FPORT" /finance/console/api/revenue-tile); case "$d" in 401|403|302) ;; *) restore "the door answered $d without a login (401, 403 or 302 expected: not mounted?)";; esac
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/6] forced red (rehearsal)"
say "   [5/6] $PSVC and $FSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): portal $c1 . finance $c2 . the log clean . the door mounted ($d without a login, as it must)"
FINISHED=1; CHANGED=0; release
say "   [6/6] ON: your portal home -- Docterz & clinic day > Docterz Revenue carries the day's line."
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_S1273_REVENUE_TILE_LINE.sh --undo"
