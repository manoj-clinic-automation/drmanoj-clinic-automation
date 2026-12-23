#!/bin/bash
# install_S1579_CASEPACK_PREOP_DISCHARGE.sh -- S1579 (the parent, S765, 23-Dec-2026; D1636, kit 3 of 3; his 'Go' 23:07 IST).
#   From his OT library (kit S1575): the pre-op tab gets the investigations, pre-op orders and THR checklist for the kind (editable; WhatsApp, Copy,
#   Print, into the pre-op sheet); a new Discharge tab with his discharge sets and their Hindi lines (editable for the patient; WhatsApp, Print).
#   FILE: /root/wa/casepack/casepack_page.html c91fcc7c (S1578's) -> TO (one more style + script block before </body>). Needs S1575 (ot_library.py 16dd9657).
#   No restart (the page is read from disk on every request). No database, no crontab, no setting.
#   [1/5] kit sums  [2/5] the ground  [3/5] make_s1579.py remakes the TO from the live bytes; walk_s1579 green on it, RED on the live page (the control)
#   [4/5] backup, place, read back  [5/5] the portal answers the case pack, the log clean. DRY=1: [1]-[3].
#   --undo: bash /root/deploy/repo/deploy_kits/S1579_CASEPACK_PREOP_DISCHARGE/install_S1579_CASEPACK_PREOP_DISCHARGE.sh --undo   (back to S1578's page)
set -u
KIT="S1579_CASEPACK_PREOP_DISCHARGE"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; CP="${CP:-$ROOT/wa/casepack}"; LP="$CP/casepack_page.html"; FD="${FD:-$ROOT/finance}"
SPY="${SPY:-$ROOT/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
PPORT="${PPORT:-8099}"; PSVC="${PSVC:-clinic-portal}"
FROM=c91fcc7c; OTL=16dd9657
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1579_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$PSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$CP/.casepack_page.html.s1579"; \cp "$1" "$t" && chmod --reference="$LP" "$t" && chown --reference="$LP" "$t" && mv -f "$t" "$LP"; }
put_back() { [ "$(m8 "$LP")" = "$FROM" ] && { CHANGED=0; return 0; }
  if [ "$(m8 "$LP.bak_S1579_$FROM")" = "$FROM" ] && swap_in "$LP.bak_S1579_$FROM" && [ "$(m8 "$LP")" = "$FROM" ]; then say "   casepack_page.html back: $FROM"; CHANGED=0; return 0; fi
  say "   !! casepack_page.html NOT back: $(m8 "$LP")"; return 1; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; say "   Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP; if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; fi
  release; rm -rf "${SCR:?}"; rm -f "$CP/.casepack_page.html.s1579"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
on_sig() { say "!! interrupted"; exit 1; }
trap on_sig INT TERM HUP
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-600}" "$SPY" -W ignore -B "$@" 2>&1); }
allgreen() { echo "$1" | grep -E '^RESULT ' | tail -1 | awk '{split($3,a,"/"); exit !(a[1]==a[2] && a[2]>0)}'; }

if [ "${1:-}" = "--undo" ]; then
  h="$(m5 "$LP")"; [ "${h:0:8}" = "$FROM" ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  [ "$h" = "$(pin casepack_page.html)" ] || stop "!! --undo: the page is ${h:0:8}, neither S1579's nor the one before it - not undoing. Tell Claude."
  take_lock "--undo:" undo; CHANGED=1; put_back || { release; say "!! --undo incomplete - tell Claude"; exit 1; }
  FINISHED=1; release; say "$KIT: UNDONE (the case pack is back at S1578's page; no restart needed)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] KIT_ID.txt names another kit - nothing installed"
[ "$(m5 to/casepack_page.html)" = "$(pin casepack_page.html)" ] || stop "!! [1/5] the kit's page is not as built - nothing installed"
say "   [1/5] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/5] $SPY is not there - STOP. Tell Claude."
[ "$(m5 "$LP")" = "$(pin casepack_page.html)" ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
[ "$(m8 "$LP")" = "$FROM" ] || stop "!! [2/5] $LP is $(m8 "$LP"), not $FROM - it changed after this kit was built. Nothing changed. Tell Claude."
[ "$(m8 "$FD/ot_library.py")" = "$OTL" ] || stop "!! [2/5] the OT library (kit S1575) is not in place ($FD/ot_library.py $(m8 "$FD/ot_library.py")) - install S1575 first. Nothing changed."
say "   [2/5] the ground: casepack_page.html $FROM . ot_library.py $OTL (S1575)"
M="$(py "$KDIR/make_s1579.py" "$LP" "$KDIR/block_casepack_s1579.html" "$SCR/page.html")"
echo "$M" | grep -q '^MADE ' || { echo "$M" | tail -2; stop "!! [3/5] make_s1579.py refused the live page - nothing installed"; }
[ "$(m5 "$SCR/page.html")" = "$(pin casepack_page.html)" ] || stop "!! [3/5] the page remade from the live bytes is not the kit's - nothing installed"
"$SPY" -B -c 'import sqlite3,sys; a=sqlite3.connect("file:%s?mode=ro"%sys.argv[1],uri=True); b=sqlite3.connect(sys.argv[2]); a.backup(b)' "$FD/finance.db" "$SCR/copy.db" || stop "!! [3/5] the database copy - nothing installed"
mkdir -p "$SCR/fin"; \cp -p "$FD/ot_library.py" "$FD/ot_library_seed.py" "$SCR/fin/"
if [ -n "${WALK_CMD:-}" ]; then W="$($WALK_CMD new)"; WC="$($WALK_CMD old)"; else
  W="$(py "$KDIR/walk_s1579.py" "$KDIR/to/casepack_page.html" "$LP" "$SCR/fin" "$SCR/copy.db")"; WC="$(py "$KDIR/walk_s1579.py" "$LP" "$LP")"; fi
rm -f "$SCR"/copy.db*
allgreen "$W" || { echo "$W" | grep -E "FAIL|Error" | head -6 | cut -c1-200; stop "!! [3/5] walk_s1579 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/5] the control (the walk on the live page) did not go red - nothing installed"
say "   [3/5] $(echo "$W" | grep '^RESULT' | tail -1); control red; the page remade from the live bytes"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/5]" install
\cp -p "$LP" "$LP.bak_S1579_$FROM" && chmod 600 "$LP.bak_S1579_$FROM" && [ "$(m8 "$LP.bak_S1579_$FROM")" = "$FROM" ] || stop "!! [4/5] the backup did not read back - nothing placed"
CHANGED=1
swap_in "$KDIR/to/casepack_page.html" && [ "$(m5 "$LP")" = "$(pin casepack_page.html)" ] || restore "[4/5] the page did not read back"
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/5] forced red (rehearsal)"
say "   [4/5] placed and read back: casepack_page.html $(m8 "$LP") (backup .bak_S1579_$FROM)"
T0="$(date +%s)"; sleep "${NAP:-2}"
h=$(hz "$PPORT" /portal/health); [ "$h" = 200 ] || restore "[5/5] portal health $h"
c=$(hz "$PPORT" /portal/casepack); case "$c" in 404|5??|000) restore "[5/5] /portal/casepack answered $c";; esac
bad=$(slog | grep -iE "Traceback|casepack" | grep -iE "error|Traceback" | head -1); [ -z "$bad" ] || restore "[5/5] the portal log: $(echo "$bad" | cut -c1-120)"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/5] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
say "   [5/5] $(TZ=Asia/Kolkata date '+%H:%M IST'): portal health $h . the case pack answers ($c without a sign-in) . the log clean"
say "   ON: https://followup.dr-manoj.in/portal/casepack -- the case window, tabs 'Pre-op orders' and 'Discharge'"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
