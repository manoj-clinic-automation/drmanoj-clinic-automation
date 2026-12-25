#!/bin/bash
# install_S1615_PETROL_PAST_FILLS.sh -- S1615 (the parent, S767, 25-Dec-2026; his 12:18 IST): his two petrol fills that the broken staff page
#   refused (S1613 repaired it): 20-Dec scooty Rs 200, 23-Dec bike Rs 200 -- written into /root/assetapp/assets.db as the page writes a fill
#   (rm_vfuel + rm_audit, by 'owner (S1615)'). Data only: no code, no restart.
#   Phone or PC, in Termius:  publish S1615
#   After a double-click of PUBLISH_ALL.bat:  cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1615_PETROL_PAST_FILLS/install_S1615_PETROL_PAST_FILLS.sh
#   [1/4] kit sums  [2/4] the ground  [3/4] the walk (made-up db) + a dry run on a copy of the live db  [4/4] a backup of assets.db, the two fills.
#   --undo at the end of the line: the two fills voided (kept, marked).
set -u
KIT="S1615_PETROL_PAST_FILLS"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; ADB="${ADB:-$ROOT/assetapp/assets.db}"; APY="${APY:-/usr/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1615.XXXXXX")"; chmod 700 "$SCR"; TOOK=0
say() { echo "$@"; }
release() { [ "$TOOK" = 1 ] && { rm -f "$LOCK/owner"; rmdir "$LOCK" 2>/dev/null; TOOK=0; }; return 0; }
stop() { say "$1"; release; rm -rf "${SCR:?}"; exit 1; }
trap 'release; rm -rf "${SCR:?}"' EXIT
cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/4] SUMS.md5 gate failed - kit corrupt, nothing written"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/4] KIT_ID.txt names another kit - nothing written"
say "   [1/4] kit sums ok"
[ -x "$APY" ] && [ -s "$ADB" ] || stop "!! [2/4] $APY or $ADB is not there - nothing written. Tell Claude."
say "   [2/4] the ground: assets.db there"
W="$(cd "$SCR" && "$APY" -B "$KDIR/walk_s1615.py" "$KDIR/fills_s1615.py" 2>&1 | grep '^RESULT' | tail -1)"
[ "$W" = "RESULT S1615 9/9" ] || stop "!! [3/4] the walk: ${W:-no result} - nothing written. Send a photo to Claude."
"$APY" -B -c 'import sqlite3,sys; a=sqlite3.connect("file:%s?mode=ro"%sys.argv[1],uri=True); b=sqlite3.connect(sys.argv[2]); a.backup(b)' "$ADB" "$SCR/copy.db" || stop "!! [3/4] the copy - nothing written"
if [ "${1:-}" = "--undo" ]; then D="$("$APY" -B "$KDIR/fills_s1615.py" "$SCR/copy.db" --undo 2>&1 | tail -1)"; else D="$("$APY" -B "$KDIR/fills_s1615.py" "$SCR/copy.db" --dry 2>&1 | tail -1)"; fi
case "$D" in "S1615 DRY "*|"S1615 UNDONE "*) ;; *) stop "!! [3/4] the try on a copy said: ${D:-nothing} - nothing written. Send a photo to Claude.";; esac
say "   [3/4] walk 9/9; on a copy of today's assets.db: $D"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing written"; exit 0; }
[ -d "$(dirname "$LOCK")" ] || stop "!! [4/4] $(dirname "$LOCK") does not exist - STOP. Tell Claude."
mkdir "$LOCK" 2>/dev/null || stop "!! [4/4] another build holds $LOCK - try again in five minutes. Nothing written."; TOOK=1; echo "$KIT" > "$LOCK/owner"
B="$ADB.bak_S1615_$(date +%Y%m%d%H%M%S)"
"$APY" -B -c 'import sqlite3,sys; a=sqlite3.connect(sys.argv[1]); b=sqlite3.connect(sys.argv[2]); a.backup(b); b.close(); print(sqlite3.connect(sys.argv[2]).execute("PRAGMA integrity_check").fetchone()[0])' "$ADB" "$B" | grep -qx ok || stop "!! [4/4] the backup did not check - nothing written"
chmod 600 "$B"
if [ "${1:-}" = "--undo" ]; then O="$("$APY" -B "$KDIR/fills_s1615.py" "$ADB" --undo 2>&1)"; else O="$("$APY" -B "$KDIR/fills_s1615.py" "$ADB" 2>&1)"; fi
echo "$O" | sed 's/^/   /'
echo "$O" | tail -1 | grep -qE '^S1615 (WRITTEN|UNDONE) ' || stop "!! [4/4] the write did not finish (backup $B) - send a photo to Claude"
release
say "   [4/4] backup $B"
say "$KIT: $( [ "${1:-}" = "--undo" ] && echo UNDONE || echo DONE ). Undo: the same line with --undo at its end"
