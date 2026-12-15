#!/bin/bash
# install_S1352_WAITING_WORDS.sh -- S1352 (the parent, S706, 15-Dec-2026; his report 04:48 and his word 05:58 'proceed with the console
#   wording fixes'). On his console's 'Waiting on staff': (1) the shared reception list is named with its people, 'Reception (Shivani .
#   Alisha)', not a bare 'Reception' beside 'Alisha'; (2) before anyone has punched, the section says 'N open . nobody has punched yet',
#   not 'N on time'; (3) the Bhati line no longer says 'for 0 days' (DUTY_MAP v33, live at the git pull -- this script checks it is there).
#   FILE /root/finance/escalate.py 0c3ad615 (S1268) -> TO. clinic-finance restarted (the console imports escalate.py); the cron reads it fresh.
#   [1/5] kit sums  [2/5] the ground (+ the pulled DUTY_MAP v33)  [3/5] walk 7/7 (control 2/6) + S1268's walk 45/45 on the new file
#   [4/5] backup, place, read back, compile  [5/5] restart, health, the log clean.  DRY=1: [1]-[3].
#   --undo: bash /root/deploy/repo/deploy_kits/S1352_WAITING_WORDS/install_S1352_WAITING_WORDS.sh --undo  (puts escalate.py back; the
#   map's wording stays -- it is only words)
set -u
KIT="S1352_WAITING_WORDS"; KDIR="$(cd "$(dirname "$0")" && pwd)"; K1268="$KDIR/../S1268_NO_OLD_BACKLOG"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; MAP="${MAP:-/root/deploy/repo/claude_code_briefs/DUTY_MAP.json}"
SPY="${SPY:-/usr/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
FPORT="${FPORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; ES8="0c3ad615"; LES="$FD/escalate.py"; BES="$FD/escalate.py.bak_S1352_$ES8"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1352_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$FPORT/finance/healthz"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz); [ "$h" = 200 ] && break; done; echo "$h"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$1")/.$(basename "$1").s1352"; \cp "$2" "$t" && chmod --reference="$3" "$t" && chown --reference="$3" "$t" && mv -f "$t" "$1"; }
put_back() { if [ "$(m8 "$LES")" != "$ES8" ]; then if [ "$(m8 "$BES")" = "$ES8" ] && swap_in "$LES" "$BES" "$BES" && [ "$(m8 "$LES")" = "$ES8" ]; then say "   escalate.py back: $ES8"; else say "   !! escalate.py NOT back: $(m8 "$LES")"; return 1; fi; fi; CHANGED=0; return 0; }
restarts() { "$SYSTEMCTL" restart "$FSVC" || true; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restarts; say "   restarted: finance $(wait200). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restarts; fi
  release; rm -rf "${SCR:?}"; rm -f "$FD/.escalate.py.s1352"; find "$KDIR" "$K1268" -maxdepth 1 -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
on_sig() { say "!! interrupted"; exit 1; }
trap on_sig INT TERM HUP
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-300}" "$SPY" -W ignore -B "$@" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  h="$(m5 "$LES")"
  [ "${h:0:8}" = "$ES8" ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  [ "$h" = "$(pin to/finance/escalate.py)" ] || stop "!! --undo: escalate.py is ${h:0:8}, neither S1352's nor $ES8 (a later change?) - not undoing. Tell Claude."
  take_lock "--undo:" undo; CHANGED=1; put_back || { restarts; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  restarts; c=$(wait200); FINISHED=1; release
  [ "$c" = 200 ] || { say "!! --undo: escalate.py back but finance $c - tell Claude"; exit 1; }
  say "$KIT: UNDONE (escalate.py $ES8; finance $c)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] KIT_ID.txt names another kit - nothing installed"
for f in to/finance/escalate.py; do [ -n "$(pin $f)" ] && [ "$(m5 $f)" = "$(pin $f)" ] || stop "!! [1/5] the kit's $f is not as built - nothing installed"; done
s="$(awk '$2=="walk_s1268.py"||$2=="./walk_s1268.py"{print $1}' "$K1268/SUMS.md5" 2>/dev/null)"; [ -n "$s" ] && [ "$(m5 "$K1268/walk_s1268.py")" = "$s" ] || stop "!! [1/5] walk_s1268.py is missing or changed - nothing installed"
say "   [1/5] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/5] $SPY is not there - STOP. Tell Claude."
[ "$(m5 "$LES")" = "$(pin to/finance/escalate.py)" ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
[ "$(m8 "$LES")" = "$ES8" ] || stop "!! [2/5] $LES is $(m8 "$LES"), not $ES8 (S1268's) - STOP. Nothing changed. Tell Claude."
[ "$(m5 "$MAP")" = "$(pin to/claude_code_briefs/DUTY_MAP.json)" ] || stop "!! [2/5] the server's DUTY_MAP.json is $(m8 "$MAP"), not v33 (did the git pull run? a later map?) - nothing changed. Tell Claude."
say "   [2/5] the ground: escalate.py $ES8 . DUTY_MAP v33 in place (from the pull)"
mkdir -p "$SCR/new" "$SCR/old"
\cp -p "$FD/owner_console.py" "$FD/owner_console.html" "$SCR/new/"; \cp -p "$FD/owner_console.py" "$FD/owner_console.html" "$LES" "$SCR/old/"
\cp -p "$KDIR/to/finance/escalate.py" "$SCR/new/"
W="$(py "$KDIR/walk_s1352.py" "$SCR/new" "$MAP")"; WC="$(py "$KDIR/walk_s1352.py" "$SCR/old")"; W2="$(py "$K1268/walk_s1268.py" "$SCR/new" "$SCR/wn")"
r() { echo "$1" | grep -E '^RESULT ' | tail -1; }
[ "$(r "$W")" = "RESULT S1352 7/7" ] || { echo "$W" | grep -E "^FAIL|Error" | head -5; stop "!! [3/5] the walk: $(r "$W") - nothing installed"; }
[ "$(r "$WC")" = "RESULT S1352 2/6" ] || stop "!! [3/5] the walk's control on today's file: $(r "$WC") (must be 2/6) - nothing installed"
[ "$(r "$W2")" = "RESULT S1268 45/45" ] || { echo "$W2" | grep -E "FAIL" | head -5 | cut -c1-200; stop "!! [3/5] S1268's walk on the new file: $(r "$W2") (must be 45/45) - nothing installed"; }
say "   [3/5] walk 7/7 (control on today's file 2/6); S1268's walk 45/45 on the new file"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/5]" install
\cp -p "$LES" "$BES" && chmod 600 "$BES" && [ "$(m8 "$BES")" = "$ES8" ] || stop "!! [4/5] the backup did not read back - nothing placed"
CHANGED=1
swap_in "$LES" "$SCR/new/escalate.py" "$LES" && [ "$(m5 "$LES")" = "$(pin to/finance/escalate.py)" ] || restore "[4/5] escalate.py did not read back"
py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$LES" "$SCR/c.pyc" >/dev/null || restore "[4/5] escalate.py does not compile in place"
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/5] forced red (rehearsal)"
say "   [4/5] placed and read back: escalate.py $(m8 "$LES") (backup .bak_S1352_$ES8)"
T0="$(date +%s)"; restarts; c=$(wait200); [ "$c" = 200 ] || restore "[5/5] finance $c after the restart"
sleep "${NAP:-3}"; bad=$(slog | grep -iE "Traceback|escalate.py not loaded|NOT mounted" | head -3)
[ -z "$bad" ] || restore "[5/5] the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/5] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
say "   [5/5] restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): finance $c . the log clean"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_S1352_WAITING_WORDS.sh --undo"
