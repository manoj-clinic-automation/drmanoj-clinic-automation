#!/bin/bash
# install_S1181_FOLLOWUP_LOG_NUDGE.sh -- S1181 (the parent, S645, 07-Dec-2026; his words 22:30-22:44 IST).
#   Reception + Shavez get two evening messages: the moment an evening consultation report of today is on the server and the
#   follow-up log is not -- "Consultation report aa gayi / Ab Follow-up log export kijiye"; when the log comes -- "dono Docterz report
#   aa gayi -- PC band kar sakte hain". Never "PC band" while the log is missing. His own "Docterz reports received" message says
#   "same as the 2:53 pm export, no new patients" for an evening re-export with the same bytes.
#   FILES (the parent's): /root/finance/evening_check.py 738a824f -> TO . /root/portal/docterz_taken_notice.py 0c301689 -> TO.
#   Both run from cron (and evening_check is spawned per export): NO service restart. No crontab change. One table of its own
#   (evening_fu_nudge) made on first use. Off: EVCHK_FU=0 in /root/finance/config.env (the evening as it was), or --undo.
#   [1/6] kit sums  [2/6] the ground  [3/6] make_s1181.py remakes the TOs from the live bytes; walk_s1181 green on a copy of the live
#   database, RED on the live code  [4/6] backups, place, read back  [5/6] both import; --status, a read-only look at today and --probe answer
#   [6/6] ON. Any red after [4/6] began: the files put back. DRY=1: [1]-[3] only.
#   --undo: bash /root/deploy/repo/deploy_kits/S1181_FOLLOWUP_LOG_NUDGE/install_S1181_FOLLOWUP_LOG_NUDGE.sh --undo
set -u
KIT="S1181_FOLLOWUP_LOG_NUDGE"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; PD="${PD:-$ROOT/portal}"
APY="${APY:-/root/wa/venv/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
LIVE_DB="${LIVE_DB:-$FD/finance.db}"
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
NAMES="evening_check.py docterz_taken_notice.py"
live() { case "$1" in docterz_taken_notice.py) echo "$PD/$1";; *) echo "$FD/$1";; esac; }
from8() { case "$1" in evening_check.py) echo 738a824f;; docterz_taken_notice.py) echo 0c301689;; esac; }
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1181_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
bak() { echo "$(live "$1").bak_S1181_$(from8 "$1")"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$1")/.$(basename "$1").s1181"
  \cp "$2" "$t" && chmod --reference="$1" "$t" && chown --reference="$1" "$t" && mv -f "$t" "$1"; }
put_back() { local ok=0 x
  for x in $NAMES; do
    [ "$(m8 "$(live "$x")")" = "$(from8 "$x")" ] && continue
    if [ "$(m8 "$(bak "$x")")" = "$(from8 "$x")" ] && swap_in "$(live "$x")" "$(bak "$x")" && [ "$(m8 "$(live "$x")")" = "$(from8 "$x")" ]; then say "   $x back: $(from8 "$x")"
    else say "   !! $x NOT back: $(m8 "$(live "$x")")"; ok=1; fi; done
  [ "$ok" = 0 ] && CHANGED=0; return $ok; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; say "   Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; fi
  release; rm -rf "${SCR:?}"; for x in $NAMES; do rm -f "$(dirname "$(live "$x")")/.$x.s1181"; done; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
py() { local p="$1"; shift; (cd "$SCR" && FINANCE_DB="$LIVE_DB" TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-600}" "$p" -W ignore -B "$@" 2>&1); }
allgreen() { echo "$1" | grep -E '^RESULT ' | tail -1 | awk '{split($2,a,"/"); exit !(a[1]==a[2] && a[2]>0)}'; }
lay() { mkdir -p "$1/finance" "$1/portal"; \cp -p "$FD"/*.py "$FD"/*.json "$1/finance/" 2>/dev/null; \cp -p "$PD"/*.py "$1/portal/" 2>/dev/null
  find "$1" -maxdepth 2 \( -iname '*config*' -o -iname '*secret*' -o -name '*.db' \) -type f -delete; }
proof() {   # the live files: both import; the evening check's status and a read-only look at today answer; the notice's probe answers
  local o
  o="$(cd "$SCR" && PYTHONDONTWRITEBYTECODE=1 "$APY" -B -c 'import sys; sys.path.insert(0, sys.argv[1]); sys.path.insert(1, sys.argv[2])
import evening_check as E, docterz_taken_notice as T
assert E.S1181_VERSION and T.S1181_VERSION and callable(E.s1181_step) and callable(T.s1181_same_line)
print("IMPORT OK")' "$FD" "$PD" 2>&1 | tail -1)"; [ "$o" = "IMPORT OK" ] || { echo "import: $o"; return 1; }
  o="$(py "$APY" "$FD/evening_check.py" --status | tail -1)"; case "$o" in EVENING*) ;; *) echo "status: $o"; return 1;; esac
  o="$(cd "$SCR" && PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata "$APY" -B -c 'import sys, sqlite3; sys.path.insert(0, sys.argv[1]); sys.path.insert(1, sys.argv[2])
import evening_check as E
c = sqlite3.connect("file:%s?mode=ro" % sys.argv[3], uri=True); c.row_factory = sqlite3.Row
print("STEP [%s]" % E.s1181_step(c, push=False))' "$FD" "$PD" "$LIVE_DB" 2>&1 | tail -1)"; case "$o" in "STEP ["*) ;; *) echo "step: $o"; return 1;; esac
  o="$(py "$APY" "$PD/docterz_taken_notice.py" --probe | tail -1)"; case "$o" in "PROBE OK"*) ;; *) echo "probe: $o"; return 1;; esac
  o="$(py "$APY" "$PD/docterz_taken_notice.py" --dry | tail -1)"; echo "$o" | grep -qiE "error|traceback" && { echo "dry: $o"; return 1; }
  return 0; }

if [ "${1:-}" = "--undo" ]; then
  all_from=1; for x in $NAMES; do [ "$(m8 "$(live "$x")")" = "$(from8 "$x")" ] || all_from=0; done
  [ "$all_from" = 1 ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  for x in $NAMES; do h="$(m5 "$(live "$x")")"; [ "${h:0:8}" = "$(from8 "$x")" ] || [ "$h" = "$(pin "to/$x")" ] || stop "!! --undo: $x ${h:0:8} is not S1181's (a later change?) - not undoing. Tell Claude."
    [ "${h:0:8}" = "$(from8 "$x")" ] || [ "$(m8 "$(bak "$x")")" = "$(from8 "$x")" ] || stop "!! --undo: the backup of $x is not its FROM - not undoing. Tell Claude."; done
  take_lock "--undo:" undo
  CHANGED=1; put_back || { release; say "!! --undo incomplete - tell Claude"; exit 1; }
  FINISHED=1; release
  say "$KIT: UNDONE (both files back; the evening and his message as before; the table evening_fu_nudge stays, unread)."; exit 0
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
say "   [2/6] the ground: evening_check.py 738a824f . docterz_taken_notice.py 0c301689"
py "$APY" "$KDIR/make_s1181.py" "$FD" "$PD" "$SCR/remade" > "$SCR/make.txt" || { cat "$SCR/make.txt"; stop "!! [3/6] make_s1181.py refused the live files - nothing installed"; }
for x in $NAMES; do [ "$(m5 "$SCR/remade/$x")" = "$(pin "to/$x")" ] || stop "!! [3/6] $x remade from the live bytes is not the kit's TO - nothing installed"; done
lay "$SCR/new"; lay "$SCR/old"
\cp "$KDIR/to/evening_check.py" "$SCR/new/finance/"; \cp "$KDIR/to/docterz_taken_notice.py" "$SCR/new/portal/"
for f in "$SCR/new/finance/evening_check.py" "$SCR/new/portal/docterz_taken_notice.py"; do (cd "$SCR" && "$APY" -c 'import py_compile,sys
py_compile.compile(sys.argv[2], cfile=sys.argv[1], doraise=True)' "$SCR/x.pyc" "$f") || stop "!! [3/6] $f does not compile - nothing installed"; done
if [ -n "${WALK_CMD:-}" ]; then W="$($WALK_CMD new)"; WC="$($WALK_CMD old)"; else
  W="$(py "$APY" "$KDIR/walk_s1181.py" "$SCR/new/finance" "$SCR/new/portal" "$LIVE_DB" new "$SCR")"
  WC="$(py "$APY" "$KDIR/walk_s1181.py" "$SCR/old/finance" "$SCR/old/portal" "$LIVE_DB" old "$SCR")"; fi
allgreen "$W" || { echo "$W" | grep -E "FAIL|Error" | head -8; stop "!! [3/6] walk_s1181 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/6] the control (the walk on the live code as it is) did not go red - nothing installed"
say "   [3/6] walk $(echo "$W" | grep '^RESULT' | tail -1); control red ($(echo "$WC" | grep '^RESULT' | tail -1)); TOs remade from the live bytes"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/6]" install
for x in $NAMES; do \cp -p "$(live "$x")" "$(bak "$x")" && chmod 600 "$(bak "$x")" && [ "$(m8 "$(bak "$x")")" = "$(from8 "$x")" ] || stop "!! [4/6] the backup of $x did not read back - nothing placed"; done
CHANGED=1
for x in $NAMES; do swap_in "$(live "$x")" "$KDIR/to/$x" && [ "$(m5 "$(live "$x")")" = "$(pin "to/$x")" ] || restore "[4/6] $x did not read back"; done
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/6] forced red (rehearsal)"
say "   [4/6] placed and read back: evening_check.py $(m8 "$FD/evening_check.py") . docterz_taken_notice.py $(m8 "$PD/docterz_taken_notice.py") (backups .bak_S1181_*)"
if [ -n "${PROOF_CMD:-}" ]; then PR="$($PROOF_CMD)"; PRS=$?; else PR="$(proof)"; PRS=$?; fi
[ "$PRS" = 0 ] || restore "[5/6] $PR"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/6] forced red (rehearsal)"
say "   [5/6] $(TZ=Asia/Kolkata date '+%H:%M IST'): both import; the evening check's status and a read-only look at today answer; the notice's probe and dry run answer"
FINISHED=1; CHANGED=0; release
say "   [6/6] ON: from the next evening export -- reception and Shavez asked for the follow-up log at once, told to close the PC when it comes"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_S1181_FOLLOWUP_LOG_NUDGE.sh --undo"
