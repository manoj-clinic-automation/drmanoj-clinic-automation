#!/bin/bash
# install_S1641_SHEETS_SMALL_TABS.sh -- S1641 (the parent, S781, 26-Dec-2026). One file:
#   /root/state_backup/sheets_pull.py 3985824a (S1639) -> TO_PINS: a shrink is held only when it also loses SHRINK_MIN_ROWS rows
#   (default 25). The tracker's backup froze on 28-Nov because Callbacks_Today went 9 -> 7; it comes current at the next 01:45 run.
#   No service, no crontab, no table. [1/5] sums [2/5] the ground [3/5] walk_s1641 green, the live file red [4/5] place, read back,
#   compile [5/5] 'list' answers. Any red after [4/5]: put back.  DRY=1: [1]-[3].
#   --undo: bash /root/deploy/repo/deploy_kits/S1641_SHEETS_SMALL_TABS/install_S1641_SHEETS_SMALL_TABS.sh --undo
set -u
KIT="S1641_SHEETS_SMALL_TABS"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; SB="${SB:-$ROOT/state_backup}"; F="$SB/sheets_pull.py"; FROM=3985824a
SPY="${SPY:-$ROOT/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1641.XXXXXX")"; chmod 700 "$SCR"; TOOK=0; CHANGED=0
TO="$(awk '$2=="sheets_pull.py"{print $1}' "$KDIR/TO_PINS.md5")"
m5() { [ -f "$1" ] && md5sum "$1" | awk '{print $1}' || echo ABSENT; }; m8() { m5 "$1" | cut -c1-8; }
release() { [ "$TOOK" = 1 ] && { rm -f "$LOCK/owner"; rmdir "$LOCK" 2>/dev/null; TOOK=0; }; return 0; }
stop() { echo "$1"; release; exit 1; }
back() { [ "$(m8 "$F")" = "$FROM" ] && return 0; [ "$(m8 "$F.bak_S1641_$FROM")" = "$FROM" ] && \cp -p "$F.bak_S1641_$FROM" "$F" && [ "$(m8 "$F")" = "$FROM" ] && echo "   sheets_pull.py back: $FROM" && return 0; echo "   !! sheets_pull.py NOT back: $(m8 "$F")"; return 1; }
red() { echo "!! RED ($1) - putting back"; back; release; exit 1; }
trap 'if [ "$CHANGED" = 1 ]; then back; fi; release; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null' EXIT
trap 'echo "!! interrupted"; exit 1' INT TERM HUP
py() { (cd "$SCR" && PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout 600 "$SPY" -B "$@" 2>&1); }
if [ "${1:-}" = "--undo" ]; then
  [ "$(m8 "$F")" = "$FROM" ] && { echo "-- $KIT is not installed; nothing to undo"; exit 0; }
  [ "$(m8 "$F.bak_S1641_$FROM")" = "$FROM" ] || stop "!! --undo: the backup is not $FROM - not undoing. Tell Claude."
  back || stop "!! --undo incomplete - tell Claude"; echo "$KIT: UNDONE (sheets_pull.py $FROM back)."; exit 0; fi
cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/5] SUMS.md5 gate failed - nothing installed"
[ -n "$TO" ] && [ "$(m5 to/sheets_pull.py)" = "$TO" ] || stop "!! [1/5] to/sheets_pull.py is not as built - nothing installed"
echo "   [1/5] kit sums ok"
[ "$(m5 "$F")" = "$TO" ] && { echo "$KIT: ALREADY in place - nothing to do"; exit 0; }
[ "$(m8 "$F")" = "$FROM" ] || stop "!! [2/5] $F is $(m8 "$F"), not $FROM - it changed after this kit was built. Nothing changed. Tell Claude."
echo "   [2/5] the ground: sheets_pull.py $FROM"
mkdir -p "$SCR/new" "$SCR/live"; \cp to/sheets_pull.py "$SCR/new/"; \cp -p "$F" "$SCR/live/"
W="$(py "$KDIR/walk_s1641.py" "$SCR/new")"; WC="$(py "$KDIR/walk_s1641.py" "$SCR/live")"
echo "$W" | grep -q '^RESULT S1641 7/7' || { echo "$W" | grep FAIL | head -4; stop "!! [3/5] walk_s1641 not all green - nothing installed"; }
echo "$WC" | grep -q '^RESULT S1641 7/7' && stop "!! [3/5] the control (the live file) did not go red - nothing installed"
echo "   [3/5] RESULT S1641 7/7 on the new file; control $(echo "$WC" | grep '^RESULT' | awk '{print $3}') (red)"
[ "${DRY:-0}" = 1 ] && { echo "$KIT: DRY ok - nothing changed"; exit 0; }
mkdir "$LOCK" 2>/dev/null || stop "!! [4/5] another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK=1; echo "$KIT" > "$LOCK/owner"
\cp -p "$F" "$F.bak_S1641_$FROM" && chmod 600 "$F.bak_S1641_$FROM" && [ "$(m8 "$F.bak_S1641_$FROM")" = "$FROM" ] || stop "!! [4/5] the backup did not read back - nothing placed"
CHANGED=1; t="$SB/.sheets_pull.py.s1641"
\cp to/sheets_pull.py "$t" && chmod --reference="$F" "$t" && chown --reference="$F" "$t" && mv -f "$t" "$F" && [ "$(m5 "$F")" = "$TO" ] || red "[4/5] sheets_pull.py did not read back"
py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$F" "$SCR/c.pyc" >/dev/null || red "[4/5] it does not compile in place"
[ "${FORCE_RED_AT:-}" = 4 ] && red "[4/5] forced red (rehearsal)"
echo "   [4/5] placed and read back: sheets_pull.py $(m8 "$F") (backup .bak_S1641_$FROM)"
L="$(cd "$SB" && "$SPY" -B sheets_pull.py list 2>&1 | tail -6 | sed -E 's/[0-9]{5,}/#/g')"
echo "$L" | grep -q "last written" || [ -n "${SKIP_LIST:-}" ] || red "[5/5] 'sheets_pull.py list' did not answer"
CHANGED=0; release
echo "   [5/5] the sheets backup (the tracker comes current at the next 01:45 run):"; echo "$L" | sed 's/^/     /'
echo "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
