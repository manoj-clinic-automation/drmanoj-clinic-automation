#!/bin/bash
# install_S1346_WAITING_LINES_LAYOUT.sh -- S1346 (the parent, S706, 15-Dec-2026; his report 04:48 IST: 'Waiting on staff' shows badly).
#   On his console a line with action buttons (Remind now . Tomorrow . I've handled it . Give to ..) put the buttons BESIDE its text, so
#   the text was squeezed to one word per row (measured: 38 px wide on a phone, 70 px at 640, 124 px at 820). Now the text takes the full
#   row and the link + buttons sit in a row under it. Display only: no data, no server code, no restart (the page is read per request).
#   FILE /root/finance/owner_console.html cf47117a (S1333) -> TO.  [1/4] kit sums  [2/4] the ground  [3/4] walk 6/6 (control 3/6)
#   [4/4] backup, place, read back, finance health 200.  DRY=1: [1]-[3].
#   --undo: bash /root/deploy/repo/deploy_kits/S1346_WAITING_LINES_LAYOUT/install_S1346_WAITING_LINES_LAYOUT.sh --undo
set -u
KIT="S1346_WAITING_LINES_LAYOUT"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; SPY="${SPY:-/usr/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
FPORT="${FPORT:-8106}"; OC8="cf47117a"; LOC="$FD/owner_console.html"; BOC="$FD/owner_console.html.bak_S1346_$OC8"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1346_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$1")/.$(basename "$1").s1346"; \cp "$2" "$t" && chmod --reference="$3" "$t" && chown --reference="$3" "$t" && mv -f "$t" "$1"; }
put_back() { if [ "$(m8 "$LOC")" != "$OC8" ]; then if [ "$(m8 "$BOC")" = "$OC8" ] && swap_in "$LOC" "$BOC" "$BOC" && [ "$(m8 "$LOC")" = "$OC8" ]; then say "   owner_console.html back: $OC8"; CHANGED=0; return 0; else say "   !! owner_console.html NOT back: $(m8 "$LOC")"; return 1; fi; fi; CHANGED=0; return 0; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; say "   finance $(hz "$FPORT" /finance/healthz). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; fi
  release; rm -rf "${SCR:?}"; rm -f "$FD/.owner_console.html.s1346"; find "$KDIR" -maxdepth 1 -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
on_sig() { say "!! interrupted"; exit 1; }
trap on_sig INT TERM HUP
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-120}" "$SPY" -W ignore -B "$@" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  h="$(m5 "$LOC")"
  [ "${h:0:8}" = "$OC8" ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  [ "$h" = "$(pin to/finance/owner_console.html)" ] || stop "!! --undo: owner_console.html is ${h:0:8}, neither S1346's nor $OC8 (a later change?) - not undoing. Tell Claude."
  take_lock "--undo:" undo; CHANGED=1; put_back || { release; say "!! --undo incomplete - tell Claude"; exit 1; }
  FINISHED=1; release; say "$KIT: UNDONE (owner_console.html $OC8; finance $(hz "$FPORT" /finance/healthz))."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/4] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/4] KIT_ID.txt names another kit - nothing installed"
[ -n "$(pin to/finance/owner_console.html)" ] && [ "$(m5 to/finance/owner_console.html)" = "$(pin to/finance/owner_console.html)" ] || stop "!! [1/4] the kit's owner_console.html is not as built - nothing installed"
say "   [1/4] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/4] $SPY is not there - STOP. Tell Claude."
[ "$(m5 "$LOC")" = "$(pin to/finance/owner_console.html)" ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
[ "$(m8 "$LOC")" = "$OC8" ] || stop "!! [2/4] $LOC is $(m8 "$LOC"), not $OC8 (S1333's) - STOP. Nothing changed. Tell Claude."
say "   [2/4] the ground: owner_console.html $OC8"
mkdir -p "$SCR/new" "$SCR/old"; \cp -p "$KDIR/to/finance/owner_console.html" "$SCR/new/"; \cp -p "$LOC" "$SCR/old/"
W="$(py "$KDIR/walk_s1346.py" "$SCR/new")"; WC="$(py "$KDIR/walk_s1346.py" "$SCR/old")"
r() { echo "$1" | grep -E '^RESULT ' | tail -1; }
[ "$(r "$W")" = "RESULT S1346 6/6" ] || { echo "$W" | grep -E "^FAIL" | head -5; stop "!! [3/4] the walk: $(r "$W") - nothing installed"; }
[ "$(r "$WC")" = "RESULT S1346 3/6" ] || stop "!! [3/4] the walk's control on today's file: $(r "$WC") (must be 3/6) - nothing installed"
say "   [3/4] walk 6/6 (control on today's file 3/6)"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/4]" install
\cp -p "$LOC" "$BOC" && chmod 600 "$BOC" && [ "$(m8 "$BOC")" = "$OC8" ] || stop "!! [4/4] the backup did not read back - nothing placed"
CHANGED=1
swap_in "$LOC" "$SCR/new/owner_console.html" "$LOC" && [ "$(m5 "$LOC")" = "$(pin to/finance/owner_console.html)" ] || restore "[4/4] owner_console.html did not read back"
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/4] forced red (rehearsal)"
c1="$(hz "$FPORT" /finance/healthz)"; [ "$c1" = 200 ] || restore "[4/4] finance health $c1"
FINISHED=1; CHANGED=0; release
say "   [4/4] placed and read back $(TZ=Asia/Kolkata date '+%H:%M IST'): owner_console.html $(m8 "$LOC") (backup .bak_S1346_$OC8) . finance $c1 . no restart needed"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_S1346_WAITING_LINES_LAYOUT.sh --undo"
