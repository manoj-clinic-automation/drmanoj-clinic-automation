#!/bin/bash
# install_S1272_CONSOLE_K2B.sh -- S1272 (the parent, S690, 13-Dec-2026). K2 part b of the console build (his FINAL mock-up
# Gf3dwM8bLqctqmjaw7ZrU5): the summary cards (bank SMS + MPR email, who punched in), two columns, Yesterday at a glance, Needs you's
# order, the money wording, no line twice, Sanjeevni folded, no confirm dialog. Needs S1264 + S1269.
#   /root/finance/owner_console.py   c993e18d -> TO   one appended block (S1272), placed before the file's __main__ lines
#   /root/finance/owner_console.html e9bf5ce5 -> TO   the page, whole
#   No crontab change, no restart (the builder and the page are read fresh on each reading).
#   [1/5] kit sums  [2/5] the ground  [3/5] the TOs remade from the live bytes; walk green, control red; a whole reading built on a copy
#   [4/5] backups, place, read back, compile  [5/5] a reading built live, its order, its cards and its two new sections read
#   --undo: bash /root/deploy/repo/deploy_kits/S1272_CONSOLE_K2B/install_S1272_CONSOLE_K2B.sh --undo
set -u
KIT="S1272_CONSOLE_K2B"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; FDB="${FDB:-$FD/finance.db}"; SPY="${SPY:-/usr/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
SNAP="$FD/console_reading.dat"
declare -A FROM=( [owner_console.py]=c993e18d [owner_console.html]=e9bf5ce5 )
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1272_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
bak() { echo "$FD/$1.bak_S1272_${FROM[$1]}"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$1")/.$(basename "$1").s1272"
  \cp "$2" "$t" && chmod --reference="$1" "$t" && chown --reference="$1" "$t" && mv -f "$t" "$1"; }
put_back() { local ok=0 f
  for f in owner_console.py owner_console.html; do
    [ "$(m8 "$FD/$f")" = "${FROM[$f]}" ] && continue
    if [ "$(m8 "$(bak "$f")")" = "${FROM[$f]}" ] && swap_in "$FD/$f" "$(bak "$f")" && [ "$(m8 "$FD/$f")" = "${FROM[$f]}" ]; then say "   $f back: ${FROM[$f]}"
    else say "   !! $f NOT back: $(m8 "$FD/$f")"; ok=1; fi
  done
  [ "$ok" = 0 ] && CHANGED=0; return $ok; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; say "   Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; fi
  release; rm -rf "${SCR:?}"; rm -f "$FD/.owner_console.py.s1272" "$FD/.owner_console.html.s1272"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
on_sig() { say "!! interrupted"; exit 1; }
trap on_sig INT TERM HUP
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-300}" "$SPY" -W ignore -B "$@" 2>&1); }
readsnap() { py -c "import json,sys; s=json.load(open(sys.argv[1])); x=s['sections']; li=s.get('lists') or {}; c=x.get('cards') or {}
print('ORDER', ','.join(s['order']), '| CARDS', len(c.get('cards') or []), '| GLANCE', 'ok' if (x.get('glance') or {}).get('ok') else 'NOT READ',
      '| LISTS', 'ok' if (li.get('engine') and not li.get('err')) else 'NOT READ', '| FAILED', ','.join(s.get('failed') or []) or 'none')" "$1"; }

if [ "${1:-}" = "--undo" ]; then
  for f in owner_console.py owner_console.html; do h="$(m5 "$FD/$f")"; [ "${h:0:8}" = "${FROM[$f]}" ] || [ "$h" = "$(pin "to/finance/$f")" ] \
    || stop "!! --undo: $f ${h:0:8} is not S1272's (a later change?) - not undoing. Tell Claude."; done
  take_lock "--undo:" undo; CHANGED=1; put_back || { release; say "!! --undo incomplete - tell Claude"; exit 1; }
  FINISHED=1; release; say "$KIT: UNDONE (both console files back as S1269 left them)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] KIT_ID.txt names another kit - nothing installed"
for f in owner_console.py owner_console.html; do [ -n "$(pin "to/finance/$f")" ] && [ "$(m5 "to/finance/$f")" = "$(pin "to/finance/$f")" ] \
  || stop "!! [1/5] the kit's $f is not as built - nothing installed"; done
say "   [1/5] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/5] $SPY is not there - STOP. Tell Claude."
all=1; for f in owner_console.py owner_console.html; do [ "$(m5 "$FD/$f")" = "$(pin "to/finance/$f")" ] || all=0; done
[ "$all" = 1 ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
for f in owner_console.py owner_console.html; do h="$(m8 "$FD/$f")"; [ "$h" = "${FROM[$f]}" ] || stop "!! [2/5] $FD/$f is $h, not ${FROM[$f]} - it changed after this kit was built: STOP. Tell Claude."; done
[ -f "$FD/escalate.py" ] || stop "!! [2/5] $FD/escalate.py is not there (S1264 first) - STOP. Tell Claude."
say "   [2/5] the ground: owner_console.py ${FROM[owner_console.py]} . owner_console.html ${FROM[owner_console.html]} . escalate.py there"
mkdir -p "$SCR/new" "$SCR/old"
py "$KDIR/make_s1272.py" "$FD/owner_console.py" "$FD/owner_console.html" "$SCR/new" > "$SCR/make.txt" || { cat "$SCR/make.txt"; stop "!! [3/5] make_s1272.py refused the live files - nothing installed"; }
for f in owner_console.py owner_console.html; do [ "$(m5 "$SCR/new/$f")" = "$(pin "to/finance/$f")" ] || stop "!! [3/5] $f remade from the live bytes is not the kit's TO - nothing installed"; done
\cp -p "$FD/owner_console.py" "$FD/owner_console.html" "$SCR/old/"; \cp -p "$FD/escalate.py" "$SCR/new/"; \cp -p "$FD/escalate.py" "$SCR/old/"
W="$(py "$KDIR/walk_s1272.py" "$SCR/new")"; WC="$(py "$KDIR/walk_s1272.py" "$SCR/old")"
WL="$(echo "$W" | grep -E '^RESULT ' | tail -1)"; CL="$(echo "$WC" | grep -E '^RESULT ' | tail -1)"
[ "$WL" = "RESULT S1272 29/29" ] || { echo "$W" | grep -E "FAIL|Error" | head -8 | cut -c1-200; stop "!! [3/5] the walk: ${WL:-no result} - nothing installed. Send a photo to Claude."; }
[ "$CL" = "RESULT S1272 1/29" ] || { echo "$WC" | tail -3 | cut -c1-200; stop "!! [3/5] the control on the live files: ${CL:-no result} (must be 1/29) - nothing installed"; }
mkdir -p "$SCR/fin"; \cp -p "$FD"/*.py "$FD"/*.json "$FD"/*.html "$SCR/fin/" 2>/dev/null; \cp -p "$SCR/new"/owner_console.* "$SCR/fin/"
B="$(cd "$SCR/fin" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout 170 "$SPY" -W ignore -B owner_console.py --build --db "$FDB" --out "$SCR/r.dat" 2>&1 | tail -1)"
[ -f "$SCR/r.dat" ] || stop "!! [3/5] a reading could not be built with the new files: $(echo "$B" | cut -c1-140) - nothing installed"
RS="$(readsnap "$SCR/r.dat")"
echo "$RS" | grep -q "CARDS 4 | GLANCE ok | LISTS ok | FAILED none" || stop "!! [3/5] the reading built with the new files is not whole: $RS - nothing installed"
say "   [3/5] walk 29/29; control 1/29 red as it must; the TOs remade from the live bytes; a whole reading built on a copy: $RS"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/5]" install
for f in owner_console.py owner_console.html; do \cp -p "$FD/$f" "$(bak "$f")" && chmod 600 "$(bak "$f")" && [ "$(m8 "$(bak "$f")")" = "${FROM[$f]}" ] \
  || stop "!! [4/5] the backup of $f did not read back - nothing placed"; done
CHANGED=1
for f in owner_console.html owner_console.py; do swap_in "$FD/$f" "$KDIR/to/finance/$f" && [ "$(m5 "$FD/$f")" = "$(pin "to/finance/$f")" ] || restore "[4/5] $f did not read back"; done
py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$FD/owner_console.py" "$SCR/c.pyc" >/dev/null || restore "[4/5] owner_console.py does not compile in place"
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/5] forced red (rehearsal)"
say "   [4/5] placed and read back: owner_console.py $(m8 "$FD/owner_console.py") . owner_console.html $(m8 "$FD/owner_console.html") (backups .bak_S1272_*)"
B="$(cd "$FD" && PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout 170 "$SPY" -W ignore -B owner_console.py --build --db "$FDB" --out "$SNAP" 2>&1 | tail -1)"
RS="$(readsnap "$SNAP")"; echo "$RS" | grep -q "CARDS 4 | GLANCE ok | LISTS ok | FAILED none" || restore "[5/5] the live reading: $RS ($(echo "$B" | cut -c1-100))"
echo "$RS" | grep -q "ORDER needs,waiting," || restore "[5/5] the live reading's order is not Needs you, Waiting on staff: $RS"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/5] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
say "   [5/5] a fresh reading built live $(TZ=Asia/Kolkata date '+%H:%M IST'): $RS"
say "$KIT: INSTALLED. Your console: https://followup.dr-manoj.in/finance/console  Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_S1272_CONSOLE_K2B.sh --undo"
