#!/bin/bash
# install_S1448_CALL_LIST_LIVE.sh -- S1448 (the parent, S733, 18-Dec-2026; the owner's FINAL 08:16 IST). THE CALL LIST ON HIS CALL CONSOLE AND THE STAFF CALL PAGE.
#   New: /root/portal/call_list_page.py . Whole files: /root/portal/call_rules.py, calls_console.py, calls_staff.py . /root/wa/recordings-archive/call_facts.py.
#   No cron, no table of finance.db. clinic-portal restarted. Needs S1447.
#   [1/5] kit sums  [2/5] the ground  [3/5] walk 127/127 and 77/77  [4/5] backup, place, read back, compile  [5/5] restart, health, log, THE PROOF: the old list beside the
#   new one on the live data; every patient who differs has his reason -> the new screens are on. One without -> the old screens stay (the file OFF) and it says so.
#   Then the calls of the last 45 days are read for 'what did he say next' in the background.
#   DRY=1: [1]-[3].   --undo: bash /root/deploy/repo/deploy_kits/S1448_CALL_LIST_LIVE/install_S1448_CALL_LIST_LIVE.sh --undo
#   The old screens back at once, nothing undone: mkdir -p /root/portal/_off && touch /root/portal/_off/S1448_CALL_LIST
set -u
KIT="S1448_CALL_LIST_LIVE"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; PD="${PD:-$ROOT/portal}"; WA="${WA:-$ROOT/wa}"; RA="${RA:-$WA/recordings-archive}"
SPY="${SPY:-$ROOT/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
RPORT="${RPORT:-8099}"; RSVC="${RSVC:-clinic-portal}"
FILES="$PD/call_list_page.py:ABSENT $PD/call_rules.py:d308dcb3 $RA/call_facts.py:8ff89e60 $PD/calls_console.py:84c4452d $PD/calls_staff.py:b22bc390"     # the new one first: what calls it comes after
OFFF="${OFFF:-$PD/_off/S1448_CALL_LIST}"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1448_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
pin() { awk -v f="$(basename "$1")" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$RSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
tmpn() { echo "$(dirname "$1")/.$(basename "$1").s1448"; }
swap_in() { local t; t="$(tmpn "$1")"; \cp "$2" "$t" && { if [ -f "$3" ]; then chmod --reference="$3" "$t" && chown --reference="$3" "$t"; else chmod 600 "$t"; fi; } && mv -f "$t" "$1"; }
put_back() { local r=0 e f p b x=""
  for e in $FILES; do x="$e $x"; done                          # the callers first, then what they call
  for e in $x; do f="${e%:*}"; p="${e##*:}"; b="$f.bak_S1448_$p"; [ "$(m8 "$f")" = "$p" ] && continue
    if [ "$p" = ABSENT ]; then mv -f "$f" "$f.undone_S1448" && say "   $(basename "$f") taken away (kept as .undone_S1448)" || r=1; continue; fi
    if [ "$(m8 "$b")" = "$p" ] && swap_in "$f" "$b" "$b" && [ "$(m8 "$f")" = "$p" ]; then say "   $(basename "$f") back: $p"; else say "   !! $(basename "$f") NOT back: $(m8 "$f")"; r=1; fi; done
  [ $r = 0 ] && CHANGED=0; return $r; }
restarts() { "$SYSTEMCTL" restart "$RSVC" || true; }
healths() { echo "portal $(wait200 "$RPORT" /portal/health)"; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restarts; say "   restarted: $(healths). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restarts; fi
  release; rm -rf "${SCR:?}"; for e in $FILES; do rm -f "$(tmpn "${e%:*}")"; done
  find "$KDIR" -maxdepth 1 -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
on_sig() { say "!! interrupted"; exit 1; }
trap on_sig INT TERM HUP
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-600}" "$SPY" -W ignore -B "$@" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  same=1; for e in $FILES; do f="${e%:*}"; p="${e##*:}"; h="$(m5 "$f")"; [ "${h:0:8}" = "$p" ] || same=0
    [ "${h:0:8}" = "$p" ] || [ "$h" = "$(pin "$f")" ] || stop "!! --undo: $(basename "$f") is ${h:0:8}, neither S1448's nor the one before it - not undoing. Tell Claude."; done
  [ $same = 1 ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  take_lock "--undo:" undo; CHANGED=1; put_back || { restarts; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  restarts; H="$(healths)"; FINISHED=1; release
  echo "$H" | grep -qE "portal [^2]" && { say "!! --undo: files back but $H - tell Claude"; exit 1; }
  say "$KIT: UNDONE (the files back; $H)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] KIT_ID.txt names another kit - nothing installed"
for e in $FILES; do [ -n "$(pin "${e%:*}")" ] || stop "!! [1/5] no pin for ${e%:*} - nothing installed"; done
say "   [1/5] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/5] $SPY is not there - STOP. Tell Claude."
"$SPY" -c 'import flask, requests' >/dev/null 2>&1 || stop "!! [2/5] $SPY does not answer with flask and requests - nothing changed. Tell Claude."
all=1; for e in $FILES; do [ "$(m5 "${e%:*}")" = "$(pin "${e%:*}")" ] || all=0; done
[ $all = 1 ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
for e in $FILES; do f="${e%:*}"; h="$(m8 "$f")"; [ "$h" = "${e##*:}" ] || stop "!! [2/5] $(basename "$f") is $h, not ${e##*:} - it changed after this kit was built. Nothing changed. Tell Claude."; done
say "   [2/5] the ground: four files at their pins, the new one not there yet"
mkdir -p "$SCR/new"
for e in $FILES; do n="$(basename "${e%:*}")"; \cp "$KDIR/$n" "$SCR/new/"; [ "$(m5 "$SCR/new/$n")" = "$(pin "$n")" ] || stop "!! [3/5] $n is not as pinned - nothing installed"; done
W="$(py "$KDIR/walk_s1448.py" "$PD" "$SCR/new" "$SCR/walk" "$WA/portal_console.py")"
r() { echo "$1" | grep -E '^RESULT S1448 ' | tail -1; }
[ "$(r "$W")" = "RESULT S1448 127/127" ] || { echo "$W" | grep -E "^FAIL|Error" | head -5 | cut -c1-200; stop "!! [3/5] the walk: $(r "$W") - nothing installed. Send a photo of this screen to Claude."; }
F="$(py "$SCR/new/call_facts.py" --selftest | tail -1)"; [ "$F" = "SELFTEST S1447_FACTS 9/9" ] || stop "!! [3/5] call_facts: $F - nothing installed. Tell Claude."
say "   [3/5] walk 127/127 on made-up patients . call_facts 9/9"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/5]" install
for e in $FILES; do f="${e%:*}"; p="${e##*:}"; b="$f.bak_S1448_$p"; [ "$p" = ABSENT ] && continue; \cp -p "$f" "$b" && chmod 600 "$b" && [ "$(m8 "$b")" = "$p" ] || stop "!! [4/5] the $(basename "$f") backup did not read back - nothing placed"; done
CHANGED=1
for e in $FILES; do f="${e%:*}"; n="$(basename "$f")"; swap_in "$f" "$SCR/new/$n" "$f" && [ "$(m5 "$f")" = "$(pin "$n")" ] || restore "[4/5] $n did not read back"
  case "$n" in *.py) :;; *) continue;; esac
  py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$f" "$SCR/c.pyc" >/dev/null || restore "[4/5] $n does not compile in place"; done
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/5] forced red (rehearsal)"
say "   [4/5] placed and read back: $(for e in $FILES; do printf '%s %s . ' "$(basename "${e%:*}")" "$(m8 "${e%:*}")"; done)(backups .bak_S1448_*)"
mkdir -p "$(dirname "$OFFF")" && touch "$OFFF" || restore "[5/5] the OFF file could not be made"      # the old screens until the proof
T0="$(date +%s)"; restarts; H="$(healths)"
echo "$H" | grep -qE "portal [^2]" && restore "[5/5] after the restart: $H"
sleep "${NAP:-3}"; bad=$(slog | grep -iE "Traceback|NOT mounted|NOT loaded" | head -3)
[ -z "$bad" ] || restore "[5/5] the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/5] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
say "   [5/5] restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): $H . the log clean"
C="$(if [ -n "${COMPARE_CMD:-}" ]; then $COMPARE_CMD; exit; fi; cd "$SCR" && PYTHONDONTWRITEBYTECODE=1 PORTAL_DIR="$PD" timeout 120 "$SPY" -W ignore -B "$PD/call_rules.py" --compare 2>&1)"; CR=$?
echo "$C" | grep -E "^COMPARE S1448|_patients:|unexplained:" | cut -c1-600
if [ $CR = 0 ]; then rm -f "${OFFF:?}"; LIVE=1; say "   [5/5] every patient who differs has his reason: THE NEW SCREENS ARE ON"
  [ -n "${PLAN_CMD:-}" ] && $PLAN_CMD || "$SPY" -B "$ROOT/finance/cleanup_plan.py" --done p14 --kit "$KIT" 2>&1 | tail -1 | cut -c1-160
else LIVE=0; echo "$C" | tail -2 | cut -c1-200; say "   [5/5] NOT every patient is explained yet: the OLD screens stay on, nothing is lost. Claude reads the lines above."; fi
T="$(cd "$SCR" && PYTHONDONTWRITEBYTECODE=1 timeout 240 "$SPY" -W ignore -B "$RA/call_facts.py" --test 2>&1)"; TL="$(echo "$T" | grep '^TEST S1447' | tail -1)"
case "$TL" in
  "TEST S1447 8/9"|"TEST S1447 9/9") say "   the nine made-up calls through the model: ${TL#TEST S1447 }"
    BF="cd $RA && PYTHONDONTWRITEBYTECODE=1 $SPY -W ignore -B $RA/call_facts.py --backfill 45 >> $WA/call_facts_backfill.log 2>&1"
    if [ -n "${BACKFILL_CMD:-}" ]; then $BACKFILL_CMD; elif systemd-run --unit="s1448-facts-$(date +%s)" --collect --quiet /bin/bash -c "$BF" >/dev/null 2>&1; then :; else setsid nohup /bin/bash -c "$BF" >/dev/null 2>&1 < /dev/null & fi
    say "   the last 45 days' calls are being read in the background, about 30 minutes: $WA/call_facts_backfill.log";;
  *) say "   NOTE for Claude: the nine made-up calls through the model gave '${TL:-no answer}' - the old calls are not read; everything else is in place"
     echo "$T" | grep -E "^ *NO |Error|ERROR" | head -6 | cut -c1-160;; esac
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
