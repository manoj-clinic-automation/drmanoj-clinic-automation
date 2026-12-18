#!/bin/bash
# install_S1477_DOCTERZ_SHORT_LOCK.sh -- S1477 (the parent, S736, 18-Dec-2026; the owner's 19:22). /root/finance/docterz_ingest.py, whole file. No service is
# restarted: cron runs the job every ten minutes. [1/5] kit sums [2/5] the ground [3/5] walk 14/14, then a dry run on a COPY of the database
# [4/5] backup, place, read back, compile [5/5] two real runs one after the other: the second must read no file again and hold the database under a second.
# DRY=1: [1]-[3].  --undo: bash /root/deploy/repo/deploy_kits/S1477_DOCTERZ_SHORT_LOCK/install_S1477_DOCTERZ_SHORT_LOCK.sh --undo
set -u
KIT="S1477_DOCTERZ_SHORT_LOCK"; KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"
SPY="${SPY:-$ROOT/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; JLOCK="${JLOCK:-/tmp/docterz_ingest.lock}"
F="$FD/docterz_ingest.py"; FROM=4c7c055e; BAK="$F.bak_S1477_$FROM"; LOG="$FD/logs/docterz_ingest.log"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1477_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK=0; CHANGED=0; FINISHED=0
m5() { [ -f "$1" ] && md5sum "$1" | awk '{print $1}' || echo ABSENT; }
m8() { m5 "$1" | cut -c1-8; }
TO="$(awk '$2=="docterz_ingest.py"{print $1}' "$KDIR/TO_PINS.md5")"
release() { [ "$TOOK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK=0; }
stop() { echo "$1"; release; exit 1; }
take() { mkdir "$LOCK" 2>/dev/null || stop "!! another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK=1; echo "$KIT $1" > "$LOCK/owner"; }
swap_in() { local t="$FD/.docterz_ingest.py.s1477"; \cp "$1" "$t" && chmod --reference="$F" "$t" && chown --reference="$F" "$t" && mv -f "$t" "$F"; }
put_back() { swap_in "$BAK" && [ "$(m8 "$F")" = "$FROM" ] && CHANGED=0 && echo "   docterz_ingest.py back: $FROM" || echo "   !! NOT back: $(m8 "$F") - tell Claude"; }
restore() { trap '' INT TERM HUP; echo "!! RED ($1) - putting back"; put_back; echo "   Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP; [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ] && { echo "!! the run ended before its proof - putting back"; put_back; }; release; rm -rf "${SCR:?}"; rm -f "$FD/.docterz_ingest.py.s1477"; }
trap on_exit EXIT; trap 'echo "!! interrupted"; exit 1' INT TERM HUP
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-400}" "$SPY" -B "$@" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  [ "$(m8 "$F")" = "$FROM" ] && { echo "-- $KIT is not installed; nothing to undo"; exit 0; }
  [ "$(m5 "$F")" = "$TO" ] && [ "$(m8 "$BAK")" = "$FROM" ] || stop "!! --undo: docterz_ingest.py is $(m8 "$F"), or its backup is not there - not undoing. Tell Claude."
  take undo; put_back; [ "$(m8 "$F")" = "$FROM" ] || exit 1; FINISHED=1; echo "$KIT: UNDONE."; exit 0
fi
cd "$KDIR" || exit 1
md5sum -c SUMS.md5 >/dev/null 2>&1 && [ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] && [ -n "$TO" ] && [ "$(m5 "$KDIR/docterz_ingest.py")" = "$TO" ] || stop "!! [1/5] the kit is not whole - nothing installed"
echo "   [1/5] kit sums ok"
[ "$(m5 "$F")" = "$TO" ] && { echo "$KIT: ALREADY in place - nothing to do"; exit 0; }
[ "$(m8 "$F")" = "$FROM" ] || stop "!! [2/5] docterz_ingest.py is $(m8 "$F"), not $FROM - it changed after this kit was built. Nothing changed. Tell Claude."
[ -x "$SPY" ] || stop "!! [2/5] $SPY is not there - nothing changed"
echo "   [2/5] the ground: docterz_ingest.py at its pin"
\cp "$F" "$SCR/old.py"; \cp "$KDIR/docterz_ingest.py" "$SCR/new.py"; \cp "$FD/docterz_day.py" "$SCR/" 2>/dev/null
W="$(py "$KDIR/walk_s1477.py" "$SCR/old.py" "$SCR/new.py")"
[ "$(echo "$W" | tail -1)" = "RESULT S1477 14/14" ] || { echo "$W" | grep -E "^FAIL|Error" | head -4 | cut -c1-220; stop "!! [3/5] the walk: $(echo "$W" | tail -1 | cut -c1-120) - nothing installed. Send a photo of this screen to Claude."; }
py -c 'import sqlite3,sys; a=sqlite3.connect("file:%s?mode=ro"%sys.argv[1],uri=True); b=sqlite3.connect(sys.argv[2]); a.backup(b); b.close()' "${FINDB:-$FD/finance.db}" "$SCR/copy.db" >/dev/null && [ -s "$SCR/copy.db" ] || stop "!! [3/5] the database could not be copied - nothing installed"
\cp "$FD/docterz_nosheet.json" "$SCR/nosheet.json" 2>/dev/null
D="$(DOCTERZ_SEEN_FILE="$SCR/seen.json" DOCTERZ_NOSHEET_FILE="$SCR/nosheet.json" py "$SCR/new.py" --db "$SCR/copy.db")"; RC=$?; rm -f "$SCR/copy.db"
echo "$D" | tail -1 | grep -q "the database held" || { echo "$D" | tail -3 | cut -c1-200; stop "!! [3/5] the run on a copy ended with $RC - nothing installed. Send a photo of this screen to Claude."; }
echo "   [3/5] walk 14/14 . on a copy: $(echo "$D" | tail -1 | cut -c1-230)"
[ "${DRY:-0}" = 1 ] && { echo "$KIT: DRY ok - nothing changed"; exit 0; }
take install
\cp -p "$F" "$BAK" && chmod 600 "$BAK" && [ "$(m8 "$BAK")" = "$FROM" ] || stop "!! [4/5] the backup did not read back - nothing placed"
CHANGED=1; swap_in "$KDIR/docterz_ingest.py"; [ "$(m5 "$F")" = "$TO" ] || restore "[4/5] did not read back"
py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$F" "$SCR/c.pyc" >/dev/null || restore "[4/5] does not compile"
[ "${FORCE_RED_AT:-}" = 4 ] && restore "[4/5] forced red (rehearsal)"
echo "   [4/5] placed and read back: $(m8 "$F") (backup $BAK)"
# the two real runs, under the same lock cron's line uses (waits up to 4 minutes for a run of the old file to end)
run() { flock -w 240 "$JLOCK" env PYTHONDONTWRITEBYTECODE=1 timeout 400 "$SPY" -B "$F" ${FINDB:+--db "$FINDB"} > "$SCR/$1" 2>&1; local rc=$?; cat "$SCR/$1" >> "$LOG"; return $rc; }
run r1; tail -1 "$SCR/r1" | grep -q "the database held" || { tail -3 "$SCR/r1" | cut -c1-200; restore "[5/5] the first real run"; }
echo "   [5/5] first run:  $(tail -1 "$SCR/r1" | cut -c1-230)"
run r2; echo "$(tail -1 "$SCR/r2")" | grep -q "^taken 0, not taken 0" || run r2      # a file may have come in between: once more
L="$(tail -1 "$SCR/r2")"; echo "$L" | grep -qE "^taken 0, not taken 0, .*the database held 0\.00 s" || { tail -3 "$SCR/r2" | cut -c1-200; restore "[5/5] the second real run still read files"; }
[ "${FORCE_RED_AT:-}" = 5 ] && restore "[5/5] forced red (rehearsal)"
echo "         second run: $(echo "$L" | cut -c1-230)"
FINISHED=1; CHANGED=0; release
echo "$KIT: INSTALLED $(TZ=Asia/Kolkata date '+%H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
