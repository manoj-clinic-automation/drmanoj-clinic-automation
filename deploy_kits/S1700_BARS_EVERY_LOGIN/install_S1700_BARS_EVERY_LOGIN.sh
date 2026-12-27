#!/bin/bash
# install_S1700_BARS_EVERY_LOGIN.sh -- S1700 (the parent, S804, 27-Dec-2026; answers Sanjeevni S769 and NK S801 on S1694): every staff login
#   that has no bar of its own (Amir, Vikky, reception, Bhati, Awdhesh, Arjundev, any new login) gets Wapas / Home / Aage on its pages.
#   /root/portal/home_frame.py 1b3b2152 (S1694) -> TO. [1/5] kit sums [2/5] the ground [3/5] walk_s1700 green, the live file red; S1694's walk
#   kept [4/5] backup, place, read back, compile [5/5] finance, portal, register and the ledger restarted (seconds each), health, the logs.
#   Switch: /root/finance/_off/S1694 (as S1694).  DRY=1: [1]-[3].
#   --undo: bash /root/deploy/repo/deploy_kits/S1700_BARS_EVERY_LOGIN/install_S1700_BARS_EVERY_LOGIN.sh --undo
set -u
KIT="S1700_BARS_EVERY_LOGIN"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; SPY="${SPY:-$ROOT/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
SVCS="${SVCS:-clinic-finance:8106:/finance/healthz clinic-portal:8099:/portal/health staff-register:8044:/register/login staff-ledger:8043:/ledger/login}"
G="$ROOT/portal/home_frame.py"; GFROM=1b3b2152; GTO="$(awk '$2=="home_frame.py"{print $1}' "$KDIR/TO_PINS.md5")"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1700_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else for s in $SVCS; do journalctl -u "${s%%:*}" --since "@$T0" --no-pager 2>/dev/null; done; fi; }
wait2() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); case "$h" in 200|302) break;; esac; done; echo "$h"; }
healths() { local o="" s n p u; for s in $SVCS; do n="${s%%:*}"; p="${s#*:}"; u="${p#*:}"; p="${p%%:*}"; o="$o $n $(wait2 "$p" "$u")"; done; echo "${o# }"; }
restarts() { local s; for s in $SVCS; do "$SYSTEMCTL" restart "${s%%:*}" || true; done; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$3")/.$(basename "$3").s1700"; \cp "$1" "$t" && chmod --reference="$2" "$t" && chown --reference="$2" "$t" && mv -f "$t" "$3"; }
put_back() { if [ "$(m8 "$G")" != "$GFROM" ]; then
    if [ "$(m8 "$G.bak_S1700_$GFROM")" = "$GFROM" ] && swap_in "$G.bak_S1700_$GFROM" "$G.bak_S1700_$GFROM" "$G" && [ "$(m8 "$G")" = "$GFROM" ]; then say "   home_frame.py back: $GFROM"; else say "   !! home_frame.py NOT back: $(m8 "$G")"; return 1; fi; fi
  CHANGED=0; return 0; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restarts; say "   restarted: $(healths). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restarts; fi
  release; rm -rf "${SCR:?}"; rm -f "$ROOT/portal/.home_frame.py.s1700"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
trap 'say "!! interrupted"; exit 1' INT TERM HUP
allgreen() { local r; r="$(echo "$1" | grep -E '^RESULT ' | tail -1)"; [ -n "$r" ] || return 1; echo "$r" | awk '{split($3,a,"/"); exit !(a[1]==a[2] && a[2]>0)}'; }
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout 600 "$SPY" -W ignore -B "$@" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  h="$(m5 "$G")"; [ "${h:0:8}" = "$GFROM" ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  [ "$h" = "$GTO" ] || stop "!! --undo: home_frame.py is ${h:0:8}, neither S1700's nor the one before it - not undoing. Tell Claude."
  [ "$(m8 "$G.bak_S1700_$GFROM")" = "$GFROM" ] || stop "!! --undo: the backup is not $GFROM - not undoing. Tell Claude."
  take_lock "--undo:" undo; CHANGED=1; put_back || { restarts; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  restarts; HH="$(healths)"; FINISHED=1; release; say "$KIT: UNDONE (home_frame.py back: $GFROM; $HH)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] KIT_ID.txt names another kit - nothing installed"
[ -n "$GTO" ] && [ "$(m5 "$KDIR/to/home_frame.py")" = "$GTO" ] || stop "!! [1/5] the kit's file is not as built - nothing installed"
say "   [1/5] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/5] $SPY is not there - STOP. Tell Claude."
[ "$(m5 "$G")" = "$GTO" ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
[ "$(m8 "$G")" = "$GFROM" ] || stop "!! [2/5] $G is $(m8 "$G"), not $GFROM - it changed after this kit was built. Nothing changed. Tell Claude."
say "   [2/5] the ground: home_frame.py $GFROM (S1694)"
py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$KDIR/to/home_frame.py" "$SCR/c.pyc" >/dev/null || stop "!! [3/5] the new file does not compile here - nothing installed"
W="$(py "$KDIR/walk_s1700.py" "$KDIR/to/home_frame.py")"; WC="$(py "$KDIR/walk_s1700.py" "$G")"
R="$(py "$KDIR/walk_s1694.py" "$KDIR/to/home_frame.py" "$ROOT/portal/login_walk.py")"
allgreen "$W" || { echo "$W" | grep FAIL | head -4 | cut -c1-200; stop "!! [3/5] walk_s1700 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/5] the control (walk_s1700 on the live file) did not go red - nothing installed"
allgreen "$R" || { echo "$R" | grep FAIL | head -4 | cut -c1-200; stop "!! [3/5] S1694's walk is not green on the new file - nothing installed"; }
say "   [3/5] $(echo "$W" | grep '^RESULT' | tail -1 | awk '{print $2" "$3}') on the new file, the live one red; $(echo "$R" | grep '^RESULT' | tail -1 | awk '{print $2" "$3}') kept"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }
take_lock "[4/5]" install
\cp -p "$G" "$G.bak_S1700_$GFROM" && chmod 600 "$G.bak_S1700_$GFROM" && [ "$(m8 "$G.bak_S1700_$GFROM")" = "$GFROM" ] || stop "!! [4/5] the backup did not read back - nothing placed"
CHANGED=1
swap_in "$KDIR/to/home_frame.py" "$G" "$G" && [ "$(m5 "$G")" = "$GTO" ] || restore "[4/5] home_frame.py did not read back"
py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$G" "$SCR/c.pyc" >/dev/null || restore "[4/5] home_frame.py does not compile in place"
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/5] forced red (rehearsal)"
say "   [4/5] placed and read back: home_frame.py $(m8 "$G") (backup .bak_S1700_$GFROM)"
T0="$(date +%s)"; restarts; HH="$(healths)"
echo "$HH" | grep -qE " (000|5[0-9][0-9]|404)( |$)" && restore "[5/5] after the restarts: $HH"
sleep "${NAP:-3}"
bad=$(slog | grep -iE "Traceback|home_frame NOT loaded|dialogs NOT loaded" | head -3)
[ -z "$bad" ] || restore "[5/5] a service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/5] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
say "   [5/5] restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): $HH . the logs clean"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
