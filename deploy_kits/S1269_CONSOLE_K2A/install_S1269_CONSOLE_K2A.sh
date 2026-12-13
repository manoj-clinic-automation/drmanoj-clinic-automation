#!/bin/bash
# install_S1269_CONSOLE_K2A.sh -- S1269 (the parent, S688, 13-Dec-2026). K2 part a of the console build (his FINAL mock-up
# Gf3dwM8bLqctqmjaw7ZrU5; his 'proceed with next build' 16:11 IST).
#   /root/finance/owner_console.py dbcd4e96 -> TO    Needs you: new vs older than 7 days; the X-ray folder line linked
#   /root/finance/owner_console.html 8f4aeaac -> TO  every button names its page ('Open Morning match')
#   crontab: one line # S1269_CONSOLE_FRESH -- a fresh console reading every 4 minutes, 07:00-22:56, so the home tile and the page
#            always show the same reading, a few minutes old at most (F-2138). No restart (the builder and the page are read fresh).
#   [1/5] kit sums  [2/5] the ground  [3/5] TOs remade from the live bytes; walk green, control red; a whole reading built on a copy
#   [4/5] backups, place, read back, compile, the cron line (count +1)  [5/5] a reading built live, its order and Needs you read
#   --undo: bash /root/deploy/repo/deploy_kits/S1269_CONSOLE_K2A/install_S1269_CONSOLE_K2A.sh --undo
set -u
KIT="S1269_CONSOLE_K2A"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; FDB="${FDB:-$FD/finance.db}"; SPY="${SPY:-/usr/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; CRONTAB="${CRONTAB:-crontab}"; TAG="# S1269_CONSOLE_FRESH"
SNAP="$FD/console_reading.dat"
LK="$SNAP.lock"; CLOG="$FD/console_build_cron.log"
# the cron build takes the page's OWN lock (made exclusively, as the page's builder does), so the page never starts a second build beside it;
# a lock older than 3 minutes is a killed build's and is cleared first; the log is emptied past 2 MB
CRON="*/4 7-22 * * * cd $FD && find $LK -mmin +3 -delete 2>/dev/null; [ \"\$(stat -c\\%s $CLOG 2>/dev/null || echo 0)\" -lt 2000000 ] || : > $CLOG; ( set -C; echo cron > $LK ) 2>/dev/null && TZ=Asia/Kolkata $SPY -W ignore -B owner_console.py --build --db $FDB --out $SNAP --lock $LK >> $CLOG 2>&1 $TAG"
declare -A FROM=( [owner_console.py]=dbcd4e96 [owner_console.html]=8f4aeaac )
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1269_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
bak() { echo "$FD/$1.bak_S1269_${FROM[$1]}"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$1")/.$(basename "$1").s1269"
  \cp "$2" "$t" && chmod --reference="$1" "$t" && chown --reference="$1" "$t" && mv -f "$t" "$1"; }
cron_off() { local n0; "$CRONTAB" -l > "$SCR/cron.old" 2>/dev/null || return 1; n0=$(wc -l < "$SCR/cron.old")
  grep -vF "$TAG" "$SCR/cron.old" > "$SCR/cron.new"; [ "$(wc -l < "$SCR/cron.new")" = "$((n0-1))" ] || return 1; "$CRONTAB" "$SCR/cron.new"; }
put_back() { local ok=0 f
  for f in owner_console.py owner_console.html; do
    [ "$(m8 "$FD/$f")" = "${FROM[$f]}" ] && continue
    if [ "$(m8 "$(bak "$f")")" = "${FROM[$f]}" ] && swap_in "$FD/$f" "$(bak "$f")" && [ "$(m8 "$FD/$f")" = "${FROM[$f]}" ]; then say "   $f back: ${FROM[$f]}"
    else say "   !! $f NOT back: $(m8 "$FD/$f")"; ok=1; fi
  done
  if "$CRONTAB" -l 2>/dev/null | grep -qF "$TAG"; then cron_off && say "   the cron line removed" || { say "   !! the cron line NOT removed"; ok=1; }; fi
  [ "$ok" = 0 ] && CHANGED=0; return $ok; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; say "   Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; fi
  release; rm -rf "${SCR:?}"; rm -f "$FD/.owner_console.py.s1269" "$FD/.owner_console.html.s1269"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
on_sig() { say "!! interrupted"; exit 1; }
trap on_sig INT TERM HUP
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-300}" "$SPY" -W ignore -B "$@" 2>&1); }
readsnap() { py -c "import json,sys; s=json.load(open(sys.argv[1])); n=s['sections']['needs']; li=s.get('lists') or {}
print('ORDER', ','.join(s['order']), '| NEEDS', n.get('chip'), '|', n.get('word'), '| LISTS', 'ok' if (li.get('engine') and not li.get('err')) else 'NOT READ', '| FAILED', ','.join(s.get('failed') or []) or 'none')" "$1"; }

if [ "${1:-}" = "--undo" ]; then
  for f in owner_console.py owner_console.html; do h="$(m5 "$FD/$f")"; [ "${h:0:8}" = "${FROM[$f]}" ] || [ "$h" = "$(pin "to/finance/$f")" ] \
    || stop "!! --undo: $f ${h:0:8} is not S1269's (a later change?) - not undoing. Tell Claude."; done
  take_lock "--undo:" undo; CHANGED=1; put_back || { release; say "!! --undo incomplete - tell Claude"; exit 1; }
  FINISHED=1; release; say "$KIT: UNDONE (both console files back, the cron line removed)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] KIT_ID.txt names another kit - nothing installed"
for f in owner_console.py owner_console.html; do [ -n "$(pin "to/finance/$f")" ] && [ "$(m5 "to/finance/$f")" = "$(pin "to/finance/$f")" ] \
  || stop "!! [1/5] the kit's $f is not as built - nothing installed"; done
say "   [1/5] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/5] $SPY is not there - STOP. Tell Claude."
all=1; for f in owner_console.py owner_console.html; do [ "$(m5 "$FD/$f")" = "$(pin "to/finance/$f")" ] || all=0; done
"$CRONTAB" -l 2>/dev/null | grep -qF "$TAG" || all=0
[ "$all" = 1 ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
for f in owner_console.py owner_console.html; do h="$(m8 "$FD/$f")"; [ "$h" = "${FROM[$f]}" ] || stop "!! [2/5] $FD/$f is $h, not ${FROM[$f]} - it changed after this kit was built: STOP. Tell Claude."; done
"$CRONTAB" -l 2>/dev/null | grep -qF "$TAG" && stop "!! [2/5] a $TAG line is already in the crontab - STOP. Tell Claude."
[ -f "$FD/escalate.py" ] || stop "!! [2/5] $FD/escalate.py is not there (S1264 first) - STOP. Tell Claude."
say "   [2/5] the ground: owner_console.py ${FROM[owner_console.py]} . owner_console.html ${FROM[owner_console.html]} . no cron line"
mkdir -p "$SCR/new" "$SCR/old"
py "$KDIR/make_s1269.py" "$FD/owner_console.py" "$FD/owner_console.html" "$SCR/new" > "$SCR/make.txt" || { cat "$SCR/make.txt"; stop "!! [3/5] make_s1269.py refused the live files - nothing installed"; }
for f in owner_console.py owner_console.html; do [ "$(m5 "$SCR/new/$f")" = "$(pin "to/finance/$f")" ] || stop "!! [3/5] $f remade from the live bytes is not the kit's TO - nothing installed"; done
\cp -p "$FD/owner_console.py" "$FD/owner_console.html" "$SCR/old/"; \cp -p "$FD/escalate.py" "$SCR/new/"; \cp -p "$FD/escalate.py" "$SCR/old/"
W="$(py "$KDIR/walk_s1269.py" "$SCR/new")"; WC="$(py "$KDIR/walk_s1269.py" "$SCR/old")"
WL="$(echo "$W" | grep -E '^RESULT ' | tail -1)"; CL="$(echo "$WC" | grep -E '^RESULT ' | tail -1)"
[ "$WL" = "RESULT S1269 12/12" ] || { echo "$W" | grep -E "FAIL|Error" | head -8 | cut -c1-200; stop "!! [3/5] the walk: ${WL:-no result} - nothing installed. Send a photo to Claude."; }
[ "$CL" = "RESULT S1269 2/12" ] || { echo "$WC" | tail -3 | cut -c1-200; stop "!! [3/5] the control on the live files: ${CL:-no result} (must be 2/12) - nothing installed"; }
mkdir -p "$SCR/fin"; \cp -p "$FD"/*.py "$FD"/*.json "$FD"/*.html "$SCR/fin/" 2>/dev/null; \cp -p "$SCR/new"/owner_console.* "$SCR/fin/"
B="$(cd "$SCR/fin" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout 170 "$SPY" -W ignore -B owner_console.py --build --db "$FDB" --out "$SCR/r.dat" 2>&1 | tail -1)"
[ -f "$SCR/r.dat" ] || stop "!! [3/5] a reading could not be built with the new files: $(echo "$B" | cut -c1-140) - nothing installed"
RS="$(readsnap "$SCR/r.dat")"; echo "$RS" | grep -q "LISTS ok | FAILED none" || stop "!! [3/5] the reading built with the new files lost a section: $RS - nothing installed"
say "   [3/5] walk 12/12; control 2/12 red as it must; the TOs remade from the live bytes; a whole reading built on a copy: $RS"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/5]" install
for f in owner_console.py owner_console.html; do \cp -p "$FD/$f" "$(bak "$f")" && chmod 600 "$(bak "$f")" && [ "$(m8 "$(bak "$f")")" = "${FROM[$f]}" ] \
  || stop "!! [4/5] the backup of $f did not read back - nothing placed"; done
CHANGED=1
for f in owner_console.html owner_console.py; do swap_in "$FD/$f" "$KDIR/to/finance/$f" && [ "$(m5 "$FD/$f")" = "$(pin "to/finance/$f")" ] || restore "[4/5] $f did not read back"; done
py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$FD/owner_console.py" "$SCR/c.pyc" >/dev/null || restore "[4/5] owner_console.py does not compile in place"
"$CRONTAB" -l > "$SCR/cron.old" 2>/dev/null || restore "[4/5] the crontab could not be read - not touched"
N0=$(wc -l < "$SCR/cron.old"); \cp "$SCR/cron.old" "$FD/.crontab.bak_S1269"; chmod 600 "$FD/.crontab.bak_S1269"
(cat "$SCR/cron.old"; echo "$CRON") > "$SCR/cron.new" && "$CRONTAB" "$SCR/cron.new" || restore "[4/5] the cron line could not be written"
[ "$("$CRONTAB" -l 2>/dev/null | grep -cF "$TAG")" = 1 ] && [ "$("$CRONTAB" -l 2>/dev/null | wc -l)" = "$((N0+1))" ] \
  || { "$CRONTAB" "$FD/.crontab.bak_S1269"; restore "[4/5] the crontab did not read back as before + one line (put back)"; }
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/5] forced red (rehearsal)"
say "   [4/5] placed and read back: owner_console.py $(m8 "$FD/owner_console.py") . owner_console.html $(m8 "$FD/owner_console.html") (backups .bak_S1269_*) . the cron line in"
B="$(cd "$FD" && PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout 170 "$SPY" -W ignore -B owner_console.py --build --db "$FDB" --out "$SNAP" 2>&1 | tail -1)"
RS="$(readsnap "$SNAP")"; echo "$RS" | grep -q "LISTS ok | FAILED none" || restore "[5/5] the live reading: $RS ($(echo "$B" | cut -c1-100))"
echo "$RS" | grep -q "ORDER needs,waiting," || restore "[5/5] the live reading's order is not Needs you, Waiting on staff: $RS"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/5] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
say "   [5/5] a fresh reading built live $(TZ=Asia/Kolkata date '+%H:%M IST'): $RS"
say "$KIT: INSTALLED. Your console: https://followup.dr-manoj.in/finance/console  Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_S1269_CONSOLE_K2A.sh --undo"
