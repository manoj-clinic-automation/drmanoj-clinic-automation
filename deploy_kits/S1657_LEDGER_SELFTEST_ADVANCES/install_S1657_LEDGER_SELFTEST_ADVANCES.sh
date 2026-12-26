#!/bin/bash
# install_S1657_LEDGER_SELFTEST_ADVANCES.sh -- S1657 (the parent, S788, 26-Dec-2026; F-2436). /root/staff_ledger.py a2f0984b -> TO_PINS:
#   (1) the selftest's advances checks (85 and SL6's two) read the old page at ?view=all, where S1335 moved it; one new check reads S1335's
#       one-person page when ledger_advances.py is beside the ledger -- 343 checks, green with it and without it;
#   (2) loans_view(): every person's 'corrected entries not counted' count (the line sat outside its loop: only the last person got it,
#       and with no tranche at all it raised, so S1335's page fell back to the old one).
#   No route, rule or saved data changes. NO RESTART: the running ledger keeps its copy until its next restart; (1) is never run by the
#   service and (2) only changes a small note on the Loans view. The nightly self-test (03:55, the doctor's 'selftests') reads the file new.
#   [1/5] kit sums  [2/5] the ground  [3/5] walk_s1657 green on the new file, red on the live one  [4/5] backup, place, read back, compile
#   [5/5] the nightly proves it.   DRY=1: [1]-[3].   --undo: bash /root/deploy/repo/deploy_kits/S1657_LEDGER_SELFTEST_ADVANCES/install_S1657_LEDGER_SELFTEST_ADVANCES.sh --undo
set -u
KIT="S1657_LEDGER_SELFTEST_ADVANCES"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOTD="${ROOTD:-/root}"; PY="${PY:-/root/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
F="$ROOTD/staff_ledger.py"; ADV="$ROOTD/ledger_advances.py"; FROM=a2f0984b
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1657_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0
TO="$(awk '$2=="staff_ledger.py"{print $1}' "$KDIR/TO_PINS.md5")"
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$3")/.$(basename "$3").s1657"; \cp "$1" "$t" && chmod --reference="$2" "$t" && chown --reference="$2" "$t" && mv -f "$t" "$3"; }
put_back() { [ "$(m8 "$F")" = "$FROM" ] && { CHANGED=0; return 0; }
  if [ "$(m8 "$F.bak_S1657_$FROM")" = "$FROM" ] && swap_in "$F.bak_S1657_$FROM" "$F.bak_S1657_$FROM" "$F" && [ "$(m8 "$F")" = "$FROM" ]; then
    say "   staff_ledger.py back: $FROM"; CHANGED=0; return 0; fi
  say "   !! staff_ledger.py NOT back: $(m8 "$F")"; return 1; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; say "   Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; fi
  release; rm -rf "${SCR:?}"; rm -f "$ROOTD/.staff_ledger.py.s1657"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
trap 'say "!! interrupted"; exit 1' INT TERM HUP
allgreen() { local r; r="$(echo "$1" | grep -E '^RESULT ' | tail -1)"; [ -n "$r" ] || return 1      # no RESULT line is never green (F-2459)
  echo "$r" | awk '{split($3,a,"/"); exit !(a[1]==a[2] && a[2]>0)}'; }
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-1200}" nice -n 10 "$PY" -W ignore -B "$@" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  [ "$(m8 "$F")" = "$FROM" ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  [ "$(m8 "$F.bak_S1657_$FROM")" = "$FROM" ] || stop "!! --undo: the backup of staff_ledger.py is not $FROM - not undoing. Tell Claude."
  take_lock "--undo:" undo; CHANGED=1
  put_back || { release; say "!! --undo incomplete - tell Claude"; exit 1; }
  FINISHED=1; release; say "$KIT: UNDONE (staff_ledger.py $FROM back; no restart needed)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] KIT_ID.txt names another kit - nothing installed"
[ -n "$TO" ] && [ "$(m5 "$KDIR/to/staff_ledger.py")" = "$TO" ] || stop "!! [1/5] to/staff_ledger.py is not as built - nothing installed"
say "   [1/5] kit sums ok"
[ -x "$PY" ] || stop "!! [2/5] $PY is not there - STOP. Tell Claude."
[ -f "$ADV" ] || stop "!! [2/5] $ADV is not there - STOP. Nothing changed. Tell Claude."
[ "$(m5 "$F")" = "$TO" ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
[ "$(m8 "$F")" = "$FROM" ] || stop "!! [2/5] $F is $(m8 "$F"), not $FROM - it changed after this kit was built. Nothing changed. Tell Claude."
say "   [2/5] the ground: staff_ledger.py $FROM . ledger_advances.py $(m8 "$ADV")"
py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$KDIR/to/staff_ledger.py" "$SCR/c.pyc" >/dev/null || stop "!! [3/5] to/staff_ledger.py does not compile here - nothing installed"
W="$(py "$KDIR/walk_s1657.py" "$KDIR/to/staff_ledger.py" "$ADV")"; WC="$(py "$KDIR/walk_s1657.py" "$F" "$ADV")"
allgreen "$W" || { echo "$W" | grep -E "FAIL" | head -4 | cut -c1-200; stop "!! [3/5] walk_s1657 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/5] the control (walk_s1657 on the live file) did not go red - nothing installed"
say "   [3/5] $(echo "$W" | grep '^RESULT' | tail -1) on the new file; control $(echo "$WC" | grep '^RESULT' | tail -1 | awk '{print $3}') (red)"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/5]" install
\cp -p "$F" "$F.bak_S1657_$FROM" && chmod 600 "$F.bak_S1657_$FROM" && [ "$(m8 "$F.bak_S1657_$FROM")" = "$FROM" ] || stop "!! [4/5] the backup of staff_ledger.py did not read back - nothing placed"
CHANGED=1
swap_in "$KDIR/to/staff_ledger.py" "$F" "$F" && [ "$(m5 "$F")" = "$TO" ] || restore "[4/5] staff_ledger.py did not read back"
py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$F" "$SCR/c.pyc" >/dev/null || restore "[4/5] staff_ledger.py does not compile in place"
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/5] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
say "   [4/5] placed and read back: staff_ledger.py $(m8 "$F") (backup .bak_S1657_$FROM); no restart"
say "   [5/5] the nightly self-test (03:55) reads it: 343 checks on the Doctor card's 'selftests'"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
