#!/bin/bash
# install_S1618_CAUSE_READER.sh -- S1618 (the parent, S773, 25-Dec-2026; the clinic doctor plan's D2, D1659). WHY each refused or failed page
#   happened, on his page https://followup.dr-manoj.in/finance/packs/errors and in the notification:
#   * /root/finance/error_watch.py cb277f5b (S1616) -> TO: also reads the journals of clinic-finance, clinic-portal, assetapp, staff-register
#     (each traceback's error and last frame in the clinic's code, by page; no request text, nothing after '?') and the refusal log;
#   * /root/portal/home_frame.py 39e77e21 -> TO: after() -- already run by the finance app, the portal and the staff register -- writes one
#     line per refused or failed answer to /root/finance/logs/refused.log, so a 400 is DESIGNED (the app's own words) or a CRASH. The
#     answers themselves are never changed. Switch: /root/finance/_off/S1618.
#   No crontab change (S1616's 06:40 line runs it). No NK Pathology, Sanjeevni or Scan App file is touched.
#   [1/6] kit sums  [2/6] the ground  [3/6] walk_s1618 green on the TO, RED on the live files; walk_s1616 still green  [4/6] backup, place,
#   read back, compile (both pythons)  [5/6] the three services restarted, health, their logs clean, the refusal log begun in all three, the
#   doors  [6/6] the first run (remembers, tells nothing) and the look-back with its causes.  Any red after [4/6]: both files put back.
#   DRY=1: [1]-[3].  --undo: bash /root/deploy/repo/deploy_kits/S1618_CAUSE_READER/install_S1618_CAUSE_READER.sh --undo
set -u
KIT="S1618_CAUSE_READER"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; PD="${PD:-$ROOT/portal}"
SPY="${SPY:-$ROOT/wa/venv/bin/python3}"; FPY="${FPY:-/usr/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
FPORT="${FPORT:-8106}"; PPORT="${PPORT:-8099}"; RPORT="${RPORT:-8044}"
FSVC="${FSVC:-clinic-finance}"; PSVC="${PSVC:-clinic-portal}"; RSVC="${RSVC:-staff-register}"
G="$FD/error_watch.py"; GFROM=cb277f5b; H="$PD/home_frame.py"; HFROM=39e77e21; RL="$FD/logs/refused.log"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1618_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
GTO="$(awk '$2=="error_watch.py"{print $1}' "$KDIR/TO_PINS.md5")"; HTO="$(awk '$2=="home_frame.py"{print $1}' "$KDIR/TO_PINS.md5")"
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
py() { "$SPY" -B "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" -u "$PSVC" -u "$RSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$3")/.$(basename "$3").s1618"; \cp "$1" "$t" && chmod --reference="$2" "$t" && chown --reference="$2" "$t" && mv -f "$t" "$3"; }
back_one() { # $1 file $2 from
  if [ "$(m8 "$1")" != "$2" ]; then
    if [ "$(m8 "$1.bak_S1618_$2")" = "$2" ] && swap_in "$1.bak_S1618_$2" "$1.bak_S1618_$2" "$1" && [ "$(m8 "$1")" = "$2" ]; then say "   $(basename "$1") back: $2"; else say "   !! $(basename "$1") NOT back: $(m8 "$1")"; return 1; fi; fi; return 0; }
put_back() { local ok=0; back_one "$G" "$GFROM" || ok=1; back_one "$H" "$HFROM" || ok=1; [ "$ok" = 0 ] && CHANGED=0; return $ok; }
restarts() { "$SYSTEMCTL" restart "$FSVC" || true; "$SYSTEMCTL" restart "$PSVC" || true; "$SYSTEMCTL" restart "$RSVC" || true; }
healths() { echo "finance $(wait200 "$FPORT" /finance/healthz) portal $(wait200 "$PPORT" /portal/health) register $(wait200 "$RPORT" /register/health)"; }
unhealthy() { echo "$1" | grep -qE "(finance|portal|register) [^2]"; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restarts; say "   restarted: $(healths). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restarts; fi
  release; rm -rf "${SCR:?}"; rm -f "$FD/.error_watch.py.s1618" "$PD/.home_frame.py.s1618"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT; trap 'exit 1' INT TERM HUP
allgreen() { local r; r="$(echo "$1" | grep '^RESULT' | tail -1)"; [ -n "$r" ] || return 1; local k="${r##* }"; [ "${k%%/*}" = "${k##*/}" ]; }

if [ "${1:-}" = "--undo" ]; then
  gh="$(m5 "$G")"; hh="$(m5 "$H")"
  if [ "${gh:0:8}" = "$GFROM" ] && [ "${hh:0:8}" = "$HFROM" ]; then say "-- $KIT is not installed; nothing to undo"; exit 0; fi
  for p in "$G:$gh:$GTO:$GFROM" "$H:$hh:$HTO:$HFROM"; do IFS=: read -r f h t fr <<< "$p"
    [ "$h" = "$t" ] || [ "${h:0:8}" = "$fr" ] || stop "!! --undo: $(basename "$f") is ${h:0:8}, neither S1618's nor the one before it - not undoing. Tell Claude."
    [ "${h:0:8}" = "$fr" ] || [ "$(m8 "$f.bak_S1618_$fr")" = "$fr" ] || stop "!! --undo: the backup of $(basename "$f") is not $fr - not undoing. Tell Claude."; done
  take_lock "--undo:" undo; CHANGED=1; T0="$(date +%s)"; put_back || { restarts; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  restarts; HH="$(healths)"; FINISHED=1; release
  unhealthy "$HH" && { say "!! --undo: the files back but $HH - tell Claude"; exit 1; }
  say "$KIT: UNDONE (error_watch.py back: $GFROM; home_frame.py back: $HFROM; $HH). The refusal log stays as written."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/6] KIT_ID.txt names another kit - nothing installed"
[ -n "$GTO" ] && [ -n "$HTO" ] && [ "$(m5 "$KDIR/to/error_watch.py")" = "$GTO" ] && [ "$(m5 "$KDIR/to/home_frame.py")" = "$HTO" ] || stop "!! [1/6] the kit's files are not as built - nothing installed"
say "   [1/6] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/6] $SPY is not there - STOP. Tell Claude."
"$SPY" -c 'import flask' >/dev/null 2>&1 || stop "!! [2/6] $SPY does not answer with flask - nothing changed. Tell Claude."
[ -x "$FPY" ] || stop "!! [2/6] $FPY (the finance app's python) is not there - STOP. Tell Claude."
[ "$(m5 "$G")" = "$GTO" ] && [ "$(m5 "$H")" = "$HTO" ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
[ "$(m8 "$G")" = "$GFROM" ] || stop "!! [2/6] $G is $(m8 "$G"), not $GFROM - it changed after this kit was built. Nothing changed. Tell Claude."
[ "$(m8 "$H")" = "$HFROM" ] || stop "!! [2/6] $H is $(m8 "$H"), not $HFROM - it changed after this kit was built. Nothing changed. Tell Claude."
say "   [2/6] the ground: error_watch.py $GFROM . home_frame.py $HFROM"
for f in error_watch.py home_frame.py; do for p in "$SPY" "$FPY"; do
  "$p" -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$KDIR/to/$f" "$SCR/c.pyc" >/dev/null 2>&1 || stop "!! [3/6] $f does not compile under $p - nothing installed"; done; done
mkdir -p "$SCR/new" "$SCR/old" "$SCR/reg"
\cp "$KDIR/to/error_watch.py" "$KDIR/to/home_frame.py" "$SCR/new/"; \cp "$G" "$H" "$SCR/old/"
if [ -n "${WALK_CMD:-}" ]; then W="$($WALK_CMD new)"; WC="$($WALK_CMD old)"; WR="$($WALK_CMD reg)"; else
  W="$(cd "$SCR" && py "$KDIR/walk_s1618.py" "$SCR/new" 2>/dev/null)"; WC="$(cd "$SCR" && py "$KDIR/walk_s1618.py" "$SCR/old" 2>/dev/null)"
  S16="$KDIR/../S1616_ERROR_WATCH/walk_s1616.py"
  if [ -f "$S16" ]; then \cp "$KDIR/to/error_watch.py" "$FD/aaj_kaam.py" "$SCR/reg/"; WR="$(cd "$SCR" && ERROR_WATCH_JOURNAL_CMD=true ERROR_WATCH_REFUSED="$SCR/none.log" py "$S16" "$SCR/reg" 2>/dev/null)"
  else WR="RESULT S1616 (walk not in the repository) 1/1"; fi; fi
allgreen "$W" || { echo "$W" | grep -E "^FAIL" | head -6 | cut -c1-200; stop "!! [3/6] walk_s1618 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/6] the control (walk_s1618 on the live files) did not go red - nothing installed"
echo "$WC" | grep -q "^FAIL B01" && echo "$WC" | grep -q "^FAIL H01" || stop "!! [3/6] the control went red, but not for its named reasons (B01, H01) - nothing installed"
allgreen "$WR" || { echo "$WR" | grep -E "^FAIL" | head -4 | cut -c1-200; stop "!! [3/6] walk_s1616 (the S1616 watch) is no longer green on the new file - nothing installed"; }
say "   [3/6] $(echo "$W" | grep '^RESULT' | tail -1) on the new files (real tracebacks, made-up logs); control red (B01, H01); $(echo "$WR" | grep '^RESULT' | tail -1)"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/6]" install
\cp -p "$G" "$G.bak_S1618_$GFROM" && chmod 600 "$G.bak_S1618_$GFROM" && [ "$(m8 "$G.bak_S1618_$GFROM")" = "$GFROM" ] || stop "!! [4/6] the backup of error_watch.py did not read back - nothing placed"
\cp -p "$H" "$H.bak_S1618_$HFROM" && chmod 600 "$H.bak_S1618_$HFROM" && [ "$(m8 "$H.bak_S1618_$HFROM")" = "$HFROM" ] || stop "!! [4/6] the backup of home_frame.py did not read back - nothing placed"
CHANGED=1
swap_in "$KDIR/to/error_watch.py" "$G" "$G" && [ "$(m5 "$G")" = "$GTO" ] || restore "[4/6] error_watch.py did not read back"
swap_in "$KDIR/to/home_frame.py" "$H" "$H" && [ "$(m5 "$H")" = "$HTO" ] || restore "[4/6] home_frame.py did not read back"
for f in "$G" "$H"; do for p in "$SPY" "$FPY"; do
  "$p" -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$f" "$SCR/c.pyc" >/dev/null 2>&1 || restore "[4/6] $(basename "$f") does not compile in place under $p"; done; done
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/6] forced red (rehearsal)"
say "   [4/6] placed and read back: error_watch.py $(m8 "$G") . home_frame.py $(m8 "$H") (backups .bak_S1618_$GFROM, .bak_S1618_$HFROM)"
mkdir -p "$FD/logs"; N0=0; [ -f "$RL" ] && N0="$(wc -l < "$RL")"
T0="$(date +%s)"; restarts; HH="$(healths)"
unhealthy "$HH" && restore "[5/6] after the restart: $HH"
sleep "${NAP:-3}"
bad=$(slog | grep -E "Traceback|home_frame NOT loaded" | head -3)
[ -z "$bad" ] || restore "[5/6] a service's log after the restart: $(echo "$bad" | head -1 | cut -c1-160)"
for d in "$FPORT /finance/packs/errors" "$FPORT /finance/packs/errors/api" "$FPORT /finance/aaj" "$PPORT /portal/login" "$RPORT /register/login"; do
  c="$(hz $d)"; case "$c" in 404|5??|000) restore "[5/6] the door ${d#* } answers $c";; esac; done
for a in finance portal register; do
  [ -f "$RL" ] && tail -n +"$((N0 + 1))" "$RL" | grep -q "^started .* $a [0-9]*$" || restore "[5/6] the refusal log has no 'started' line from the $a app after the restart"; done
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/6] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
say "   [5/6] restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): $HH . the logs clean . the doors answer . the refusal log begun in finance, portal, register"
N1="$(cd "$FD" && TZ=Asia/Kolkata timeout 900 "$SPY" -B error_watch.py --nightly --first 2>&1 | tail -1)"
say "   [6/6] the first run: ${N1:0:400}"
say "   THE LOOK-BACK WITH ITS CAUSES (read only; the two lab pages first):"
(cd "$FD" && "$SPY" -B error_watch.py --report --saved 2>&1 | grep -A1 -E "lab/subah/api|lab/msg/next" | head -8 | cut -c1-260 | sed 's/^/     /')
(cd "$FD" && "$SPY" -B error_watch.py --report --saved 2>&1 | grep -E "  service error|why: CRASH|refusal log:" | head -24 | cut -c1-240 | sed 's/^/     /')
say "   ON: https://followup.dr-manoj.in/finance/packs/errors"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
