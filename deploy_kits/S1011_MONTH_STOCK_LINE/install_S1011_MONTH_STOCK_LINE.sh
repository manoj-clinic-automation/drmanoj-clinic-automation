#!/bin/bash
# install_S1011_MONTH_STOCK_LINE.sh -- S1011 (the parent, S568, 30-Nov-2026; F-1768): his month page's Sanjeevni head gains ONE line,
#   "STOCK bills (the batch swap, no cash)" -- Darpan's STOCK sale off, the STOCK return put back, by the Hub's own rule
#   (sanjeevni_cash.month_rows). A matched pair nets to 0 and is shown with its two figures; a lone STOCK sale is never income.
#   FILE (the parent's; TO_PINS.md5): /root/finance/month_read.py 5fe72275 -> cd7db9eb. Read only by owner_console.py --build, a
#   fresh process each time: NO service restart. No table, no data written. Any hour.
#   [1/6] kit sums  [2/6] the ground (the FROM)  [3/6] on a COPY of the live database: walk_s1011 green with the TO, RED with the
#   live file as it is (the control); the whole month reading FROM vs TO equal but the one line  [4/6] backup, place, read back
#   [5/6] the walk again on the placed file  [6/6] ON.  Any red after [4/6] began: the file put back.  DRY=1: [1]-[3].  --undo.
#   cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1011kit && \cp -rp /root/deploy/repo/deploy_kits/S1011_MONTH_STOCK_LINE /tmp/s1011kit && bash /tmp/s1011kit/install_S1011_MONTH_STOCK_LINE.sh
set -u
KIT="S1011_MONTH_STOCK_LINE"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"
VPY="${VPY:-$ROOT/wa/venv/bin/python3}"; APY="${APY:-/usr/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
LIVE_DB="${LIVE_DB:-$FD/finance.db}"
F="month_read.py"; FROM8="5fe72275"; FROM5="5fe722758a34e00df687407f6d30c99c"; AT="$FD/$F"; BAK="$FD/$F.bak_S1011_$FROM8"
TO5="$(awk '$2=="to/month_read.py"{print $1}' "$KDIR/TO_PINS.md5")"
SCR="$(mktemp -d /tmp/s1011_inst.XXXXXX)"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$1")/.$(basename "$1").s1011"
  \cp "$2" "$t" && chmod --reference="$1" "$t" && chown --reference="$1" "$t" && mv -f "$t" "$1"; }
put_back() { [ "$(m8 "$AT")" = "$FROM8" ] && { CHANGED=0; return 0; }
  if [ "$(m8 "$BAK")" = "$FROM8" ] && swap_in "$AT" "$BAK" && [ "$(m8 "$AT")" = "$FROM8" ]; then say "   $F back: $FROM8"; CHANGED=0; return 0; fi
  say "   !! $F NOT back: $(m8 "$AT")"; return 1; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; say "   Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; fi
  release; rm -rf "${SCR:?}"; rm -f "$FD/.$F.s1011"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
trap 'exit 130' INT TERM HUP
py() { local p="$1"; shift; (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-600}" "$p" -W ignore -B "$@" 2>&1); }
dbcopy() { py "$APY" -c 'import sqlite3,sys
s=sqlite3.connect("file:%s?mode=ro" % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); print("copied")' "$LIVE_DB" "$1"; }

if [ "${1:-}" = "--undo" ]; then
  h="$(m5 "$AT")"
  [ "${h:0:8}" = "$FROM8" ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  [ "$h" = "$TO5" ] || stop "!! --undo: $F ${h:0:8} is not S1011's (a later change?) - not undoing. Tell Claude."
  [ "$(m8 "$BAK")" = "$FROM8" ] || stop "!! --undo: the backup of $F is not its FROM - not undoing. Tell Claude."
  take_lock "--undo:" undo; CHANGED=1; put_back || { release; say "!! --undo incomplete - tell Claude"; exit 1; }
  FINISHED=1; release; say "$KIT: UNDONE ($F back to $FROM8; no restart needed)"; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/6] KIT_ID.txt names another kit - nothing installed"
[ -n "$TO5" ] && [ "$(m5 "to/$F")" = "$TO5" ] || stop "!! [1/6] the kit's $F is not as built - nothing installed"
say "   [1/6] kit sums ok"
for x in "$APY" "$VPY"; do [ -x "$x" ] || stop "!! [2/6] $x is not there - STOP. Tell Claude."; done
[ -f "$LIVE_DB" ] && [ -f "$FD/sanjeevni_cash.py" ] || stop "!! [2/6] the database or sanjeevni_cash.py is missing - STOP. Tell Claude."
[ "$(m5 "$AT")" = "$TO5" ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
h="$(m5 "$AT")"; [ "$h" = "$FROM5" ] || stop "!! [2/6] $AT is ${h:0:8}, not $FROM8 - it changed after this kit was built: STOP. Tell Claude."
say "   [2/6] the ground: month_read $FROM8"
mkdir -p "$SCR/fin" || stop "!! [3/6] no scratch - nothing installed"
\cp -p "$FD"/*.py "$SCR/fin/" || stop "!! [3/6] could not lay out the walk - nothing installed"
\cp -p "$AT" "$SCR/from_$F" && \cp -p "$KDIR/to/$F" "$SCR/to_$F" || stop "!! [3/6] could not read $F - nothing installed"
for x in "$APY" "$VPY"; do (cd "$SCR" && "$x" -c 'import py_compile,sys
py_compile.compile(sys.argv[2], cfile=sys.argv[1], doraise=True)' "$SCR/x.pyc" "$SCR/to_$F") || stop "!! [3/6] $F does not compile under $x - nothing installed"; done
o=$(dbcopy "$SCR/copy.db"); [ "$o" = copied ] || stop "!! [3/6] could not copy the database: $o - nothing installed"
W="$(py "$VPY" "$KDIR/walk_s1011.py" "$SCR/fin" "$SCR/copy.db" "$SCR/to_$F")"
WC="$(py "$VPY" "$KDIR/walk_s1011.py" "$SCR/fin" "$SCR/copy.db" "$SCR/from_$F")"
WH="$(py "$VPY" "$KDIR/whole_s1011.py" "$SCR/fin" "$SCR/copy.db" "$SCR/from_$F" "$SCR/to_$F")"
n_all="$(echo "$W" | tail -1)"
echo "$W" | grep -q "^FAIL" && { echo "$W" | grep -E "FAIL|Error|Traceback" | head -8; stop "!! [3/6] walk_s1011 is not all green here - nothing installed. Send a photo to Claude."; }
echo "$n_all" | grep -q "^WALK S1011 " || { echo "$W" | tail -5; stop "!! [3/6] walk_s1011 did not finish - nothing installed. Send a photo to Claude."; }
echo "$WC" | grep -q "^FAIL" || stop "!! [3/6] the control (the walk on the live file as it is) did not go red - nothing installed"
echo "$WH" | grep -q "the rest equal=True" || { echo "$WH" | tail -4; stop "!! [3/6] the whole month reading differs beyond the one line - nothing installed. Send a photo to Claude."; }
say "   [3/6] $n_all on a copy of the live data; control red ($(echo "$WC" | tail -1)); $(echo "$WH" | tail -1)"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/6]" install
\cp -p "$AT" "$BAK" && chmod 600 "$BAK" && [ "$(m8 "$BAK")" = "$FROM8" ] || stop "!! [4/6] the backup of $F did not read back - nothing placed"
CHANGED=1
swap_in "$AT" "$KDIR/to/$F" && [ "$(m5 "$AT")" = "$TO5" ] || restore "[4/6] $F did not read back"
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/6] forced red (rehearsal)"
say "   [4/6] placed and read back: month_read $(m8 "$AT") (backup $BAK)"
\cp -p "$AT" "$SCR/fin/$F" || restore "[5/6] could not read the placed file"
W2="$(py "$VPY" "$KDIR/walk_s1011.py" "$SCR/fin" "$SCR/copy.db" "$AT")"
echo "$W2" | grep -q "^FAIL" && restore "[5/6] the walk on the placed file: $(echo "$W2" | grep FAIL | head -1)"
echo "$W2" | tail -1 | grep -q "^WALK S1011 " || restore "[5/6] the walk on the placed file did not finish"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/6] forced red (rehearsal)"
say "   [5/6] the placed file: $(echo "$W2" | tail -1) (no restart: owner_console builds in a fresh process)"
FINISHED=1; CHANGED=0; release
say "   [6/6] ON: his month page shows the STOCK bills line under Sanjeevni at the console's next build (within 10 minutes)"
say "$KIT: INSTALLED. Undo: bash $KDIR/install_S1011_MONTH_STOCK_LINE.sh --undo"
