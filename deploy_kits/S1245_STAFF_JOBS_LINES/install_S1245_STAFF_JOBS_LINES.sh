#!/bin/bash
# =============================================================================
#  install_S1245_STAFF_JOBS_LINES.sh · kit S1245 (12-Dec-2026, the Scan App's session 683; THE PARENT'S FILES under PLANNED
#   planned_S683_staffjobs) · his OK 15:30 IST 11-Dec on the mock-up https://claude.ai/artifact/XA5FWDLgtbYxWQ7YHMdMJK (board Flow).
#   portal/portal.py bb4cbb6d + tile_grants.json v55 4467be26: his 'Staff jobs' tile in Assets & papers (/scanapp/staff-jobs) with its line.
#   finance/aaj_duties.json fdc905d5 + aaj_seed.py ce9eda9a: Sukhveer's 'महीने के काम' line, first on his list (it arrives on his panel
#   switched OFF and marked new -- the list's own rule; you switch it on there).
#   finance/owner_console.py 52e5efdd: one 'Needs you' line when one of his jobs is late or a battery problem waits.
#   Reads (pinned): the Scan App's /root/assetapp/staff_jobs.py 2ea4b7a1 (S1244). clinic-portal and clinic-finance restarted. No data step.
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1245_STAFF_JOBS_LINES/install_S1245_STAFF_JOBS_LINES.sh
#  (DRY=1 before bash: every gate, the walk and the control; NOTHING written. Undo: the same script with --undo.)
# =============================================================================
set -u
KIT="S1245_STAFF_JOBS_LINES"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; WD="${WD:-$ROOT/wa}"
VPY="${VPY:-$ROOT/wa/venv/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
PPORT="${PPORT:-8099}"; PSVC="${PSVC:-clinic-portal}"; FPORT="${FPORT:-8106}"; FSVC="${FSVC:-clinic-finance}"
FDB="${FDB:-$ROOT/finance/finance.db}"; SJ="${SJ:-$ROOT/assetapp/staff_jobs.py}"; SJ_PIN="2ea4b7a1"
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
FILES="portal/portal.py portal/tile_grants.json finance/aaj_duties.json finance/aaj_seed.py finance/owner_console.py"
declare -A FROM=( [portal/portal.py]=bb4cbb6d [portal/tile_grants.json]=4467be26 [finance/aaj_duties.json]=fdc905d5
                  [finance/aaj_seed.py]=ce9eda9a [finance/owner_console.py]=52e5efdd )
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1245_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
live() { echo "$ROOT/$1"; }
bak() { echo "$ROOT/$1.bak_S1245_${FROM[$1]}"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$PSVC" -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
BADRE='/portal\.py", line|portal S1245|ungrouped tile|owner_console\.py", line|aaj_seed\.py", line|S1245 staff jobs'
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$1")/.$(basename "$1").s1245"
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
  release; rm -rf "${SCR:?}"; for f in $FILES; do rm -f "$(dirname "$(live "$f")")/.$(basename "$f").s1245"; done
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
on_sig() { say "!! interrupted"; exit 1; }
trap on_sig INT TERM HUP
py() { local p="$1"; shift; (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-900}" "$p" -W ignore -B "$@" 2>&1); }
lay() { mkdir -p "$1/portal" "$1/wa" "$1/finance" || return 1
  \cp -p "$ROOT"/portal/*.py "$ROOT"/portal/*.html "$ROOT"/portal/*.js "$ROOT/portal/tile_grants.json" "$1/portal/" 2>/dev/null
  \cp -p "$WD"/*.py "$1/wa/" 2>/dev/null
  \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.html "$ROOT"/finance/*.json "$1/finance/" 2>/dev/null
  find "$1" -maxdepth 2 \( -iname '*config*' -o -iname '*secret*' -o -iname '*token*' -o -iname '*cred*' -o -name '*.db' -o -name 'clinic_users.json' \) -type f -delete
  [ -f "$1/portal/portal.py" ] && [ -f "$1/finance/owner_console.py" ] && [ -f "$1/finance/aaj_kaam.py" ]; }

if [ "${1:-}" = "--undo" ]; then
  all_from=1; for f in $FILES; do [ "$(m8 "$(live "$f")")" = "${FROM[$f]}" ] || all_from=0; done
  [ "$all_from" = 1 ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  for f in $FILES; do h="$(m5 "$(live "$f")")"; [ "${h:0:8}" = "${FROM[$f]}" ] || [ "$h" = "$(pin "to/$f")" ] || stop "!! --undo: $f ${h:0:8} is not S1245's (a later change?) - not undoing. Tell Claude."
    [ "$(m8 "$(bak "$f")")" = "${FROM[$f]}" ] || stop "!! --undo: the backup of $f is not its FROM - not undoing. Tell Claude."; done
  take_lock "--undo:" undo; CHANGED=1; put_back || { restart || true; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  T0="$(date +%s)"; restart || { release; say "!! --undo: a restart failed - tell Claude"; exit 1; }
  h1="$(wait200 "$PPORT" /portal/health)"; h2="$(wait200 "$FPORT" /finance/healthz)"; sleep "${NAP:-3}"
  bad=$(slog | grep -E "$BADRE" | head -1); FINISHED=1; release
  [ "$h1" = 200 ] && [ "$h2" = 200 ] && [ -z "$bad" ] || { say "!! --undo: the files are back but portal $h1 / finance $h2 ${bad:+/ log: $(echo "$bad" | cut -c1-100)} - send a photo of this screen to Claude."; exit 1; }
  say "$KIT: UNDONE (portal and finance restarted, health $h1 / $h2, the log clean). Sukhveer's seeded line stays in his saved panel only if you saved it; the list no longer names it."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/6] KIT_ID.txt names another kit - nothing installed"
for f in $FILES; do [ -n "$(pin "to/$f")" ] && [ "$(m5 "to/$f")" = "$(pin "to/$f")" ] || stop "!! [1/6] the kit's $f is not as built - nothing installed"; done
say "   [1/6] kit sums ok"
[ -x "$VPY" ] || stop "!! [2/6] $VPY is not there - STOP. Tell Claude."
all_to=1; for f in $FILES; do [ "$(m5 "$(live "$f")")" = "$(pin "to/$f")" ] || all_to=0; done
[ "$all_to" = 1 ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
for f in $FILES; do h="$(m8 "$(live "$f")")"; [ "$h" = "${FROM[$f]}" ] || stop "!! [2/6] $(live "$f") is $h, not ${FROM[$f]} - it changed after this kit was built: STOP. Tell Claude."; done
[ "$(m8 "$SJ")" = "$SJ_PIN" ] || stop "!! [2/6] $SJ is $(m8 "$SJ"), not S1244's $SJ_PIN - install S1244 first. Nothing installed."
say "   [2/6] the ground: five files at their FROM pins; the Scan App's staff_jobs.py at $SJ_PIN"
mkdir -p "$SCR/from/portal" "$SCR/from/finance" && for f in $FILES; do \cp -p "$(live "$f")" "$SCR/from/$f"; done
py "$VPY" "$KDIR/make_s1245.py" "$SCR/from" "$SCR/remade" > "$SCR/make.txt" || { cat "$SCR/make.txt"; stop "!! [3/6] make_s1245.py refused the live files - nothing installed"; }
for f in $FILES; do [ "$(m5 "$SCR/remade/$f")" = "$(pin "to/$f")" ] || stop "!! [3/6] $f remade from the live bytes is not the kit's TO - nothing installed"; done
lay "$SCR/new" && lay "$SCR/old" || stop "!! [3/6] could not lay out the walk - nothing installed"
for f in $FILES; do \cp "$KDIR/to/$f" "$SCR/new/$f"; done
for f in portal/portal.py finance/aaj_seed.py finance/owner_console.py; do
  (cd "$SCR" && "$VPY" -c 'import py_compile,sys
py_compile.compile(sys.argv[2], cfile=sys.argv[1], doraise=True)' "$SCR/x.pyc" "$SCR/new/$f") || stop "!! [3/6] $f does not compile - nothing installed"; done
for f in portal/tile_grants.json finance/aaj_duties.json; do "$VPY" -c 'import json,sys; json.load(open(sys.argv[1]))' "$KDIR/to/$f" || stop "!! [3/6] the kit's $f does not read - nothing installed"; done
"$VPY" -c "
import sqlite3, sys
s = sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True, timeout=30); d = sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$FDB" "$SCR/f.db" \
  || stop "!! [3/6] could not copy the finance database for the walk - nothing installed"
if [ -n "${WALK_CMD:-}" ]; then W="$($WALK_CMD new)"; WC="$($WALK_CMD old)"; else
  W="$(py "$VPY" "$KDIR/walk_s1245.py" "$SCR/new" "$SCR/old" "$SCR/wn" --db "$SCR/f.db" --sj "$SJ")"
  WC="$(py "$VPY" "$KDIR/walk_s1245.py" "$SCR/old" "$SCR/old" "$SCR/wo" --db "$SCR/f.db" --sj "$SJ" --control)"; fi
rm -f "$SCR/f.db"
WL="$(echo "$W" | grep -E '^S1245 walk ' | tail -1)"; CL="$(echo "$WC" | grep -E '^CONTROL' | tail -1)"
[ "$WL" = "S1245 walk 22/22" ] || { echo "$W" | grep -E "FAIL|Error|HALF|AAJ|only-new|only-today| chip:| cls:| word:| line [0-9]+ | lines:" | head -16 | cut -c1-220; stop "!! [3/6] the walk: ${WL:-no result} - nothing installed. Send a photo to Claude."; }
[ "$CL" = "CONTROL: 12 of 22 went red as they must" ] || { echo "$WC" | tail -4 | cut -c1-220; stop "!! [3/6] the control on the live code: ${CL:-no result} - nothing installed"; }
say "   [3/6] walk 22/22 (portal homes, the list's files and engine, the console on a copy of the finance database); control: 12 of 22 red as they must; the five TOs remade from the live bytes"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/6]" install
p0=$(hz "$PPORT" /portal/health); f0=$(hz "$FPORT" /finance/healthz)
[ "$p0" = 200 ] && [ "$f0" = 200 ] || stop "!! [4/6] before the install portal $p0 / finance $f0 - nothing installed"
for f in $FILES; do \cp -p "$(live "$f")" "$(bak "$f")" && chmod 600 "$(bak "$f")" && [ "$(m8 "$(bak "$f")")" = "${FROM[$f]}" ] || stop "!! [4/6] the backup of $f did not read back - nothing placed"; done
CHANGED=1
for f in portal/tile_grants.json finance/aaj_duties.json finance/aaj_seed.py finance/owner_console.py portal/portal.py; do
  swap_in "$(live "$f")" "$KDIR/to/$f" && [ "$(m5 "$(live "$f")")" = "$(pin "to/$f")" ] || restore "[4/6] $f did not read back"; done
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/6] forced red (rehearsal)"
say "   [4/6] placed and read back: portal.py $(m8 "$(live portal/portal.py)") . tile_grants.json $(m8 "$(live portal/tile_grants.json)") (v56) . aaj_duties.json $(m8 "$(live finance/aaj_duties.json)") . aaj_seed.py $(m8 "$(live finance/aaj_seed.py)") . owner_console.py $(m8 "$(live finance/owner_console.py)") (backups .bak_S1245_*)"
T0="$(date +%s)"; restart || restore "a restart"
c1=$(wait200 "$PPORT" /portal/health); [ "$c1" = 200 ] || restore "portal health $c1 after the restart"
c2=$(wait200 "$FPORT" /finance/healthz); [ "$c2" = 200 ] || restore "finance healthz $c2 after the restart"
sleep "${NAP:-3}"; bad=$(slog | awk '/Starting gunicorn/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}' | grep -E "$BADRE|Traceback" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/6] forced red (rehearsal)"
say "   [5/6] $PSVC and $FSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): portal $c1 . finance $c2 . the log clean"
FINISHED=1; CHANGED=0; release
say "   [6/6] ON: your portal home -- Assets & papers > Staff jobs; your console's Needs you (once Staff jobs is on and something is late)."
say "         Sukhveer's line 'महीने के काम' is on his panel, switched off and marked new: switch it on there."
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_S1245_STAFF_JOBS_LINES.sh --undo"
