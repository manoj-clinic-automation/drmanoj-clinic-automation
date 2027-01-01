#!/bin/bash
# =============================================================================
#  install_S1784_STOCK_SELF_REPAIR.sh . kit S1784 (1-Jan-2027, the parent session 831, D1659) . F-2566 . the owner's 'Go' 06:00
#   finance/spine/spine_build.py dbc499c3 -> TO : a Marg report that arrived after the last full build and stops the gate is set aside by itself
#   finance/doctor_core.py       33e13c91 -> TO : the card names it (treated); an hour of standstill rings his phone once; the Scan App's second
#                                                 scanner file watched (its ask of 30-Dec)
#   finance/stock_ask.py         NEW           : Amir asked on WhatsApp for the purchase pair again, once a day, 08:00-21:00
#   No table, no setting, no crontab line, no restart.  [3/6] about five minutes, on copies.
#   (DRY=1 before bash: everything on copies, NOTHING written.)
# =============================================================================
set -u
KIT="S1784_STOCK_SELF_REPAIR"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SPLOCK="${SPLOCK:-/tmp/spine.lock}"; DOCLOCK="${DOCLOCK:-/tmp/s1621_doc.lock}"
FIN="$ROOT/finance"; SP="$FIN/spine"; LIVE_DB="${LIVE_DB:-$FIN/finance.db}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1784_inst_$STAMP"; TOOK=0; PLACING=0
FILES="finance/spine/spine_build.py:dbc499c3 finance/doctor_core.py:33e13c91"
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
unlock() { [ "$TOOK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK=0; }
trap 'unlock; rm -rf "${SCR:?}"; rm -f "$SP/.spine_build.py.s1784" "$FIN/.doctor_core.py.s1784" "$FIN/.stock_ask.py.s1784"' EXIT
stop() { say "!! $1 - nothing installed. Send a photo of this screen to Claude."; exit 1; }
back() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"; ROOT="$ROOT" bash "$KDIR/undo_s1784.sh" 2>&1 | sed 's/^/   /'; say "   Send a photo of this screen to Claude."; exit 1; }
sig() { [ "$PLACING" = 1 ] && back "the session was interrupted"; say "!! interrupted - nothing placed"; exit 1; }
trap sig HUP INT TERM
cd "$KDIR" || exit 1
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "[1/6] the kit is corrupt (SUMS.md5)"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "[1/6] KIT_ID.txt names another kit"
ALL=1; for f in finance/spine/spine_build.py finance/doctor_core.py finance/stock_ask.py; do [ "$(m5 "$KDIR/to/$(basename $f)")" = "$(to $f)" ] || stop "[1/6] to/$(basename $f) is not at its pin"; [ "$(m5 "$ROOT/$f")" = "$(to $f)" ] || ALL=0; done
[ "$ALL" = 1 ] && { say "$KIT: ALREADY INSTALLED."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || stop "[1/6] cannot make $SCR"
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK=1; echo "$KIT $(date '+%F %T')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken"
else say "!! [1/6] another build holds the lock ($(cat "$LOCK/owner" 2>/dev/null)) - nothing installed. Run it again in five minutes."; exit 3; fi
for x in $FILES; do f="${x%%:*}"; p="${x##*:}"; h="$(m5 "$ROOT/$f" | cut -c1-8)"; [ "$h" = "$p" ] || stop "[2/6] $ROOT/$f is ${h:-absent}, not $p: changed after this kit was built"; done
[ -e "$FIN/stock_ask.py" ] && stop "[2/6] $FIN/stock_ask.py is already there"
for f in to/*.py walk_s1784.py mutate_s1784.py; do for p in "$APY" "$VPY"; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$p" -W ignore -m py_compile "$KDIR/$f" || stop "[2/6] $f does not compile on $p"; done; done
[ -s "$LIVE_DB" ] && [ -d "$SP/readings" ] || stop "[2/6] finance.db or the evidence store is not there"
say "[2/6] both files read at their pins; the kit compiles"
\cp -rp "$SP/readings" "$SCR/store" && "$VPY" -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro'%sys.argv[1],uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close()" "$LIVE_DB" "$SCR/w.db" 2>/dev/null; [ -s "$SCR/w.db" ] || stop "[3/6] no copy of the store or the database"
for v in old new; do mkdir -p "$SCR/$v/spine"; \cp -p "$SP"/*.py "$SP"/*.json "$SCR/$v/spine/" 2>/dev/null; \cp -p "$FIN/doctor_core.py" "$SCR/$v/"; done
\cp "$KDIR/to/spine_build.py" "$SCR/new/spine/"; \cp "$KDIR/to/doctor_core.py" "$KDIR/to/stock_ask.py" "$SCR/new/"
w() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" PYTHONHASHSEED=0 TZ=Asia/Kolkata timeout 1500 "$VPY" -B -W ignore "$KDIR/walk_s1784.py" "$SCR/$1" "$SCR/store" "$SCR/w.db" "$SCR/w_$1" "$2" 2>&1); }
fails() { echo "$1" | awk '/^FAILS /{print $2}' | tail -1; }
CASES="${CASES:-ABCDEFGHI}"; N="$(w new "$CASES")"; [ "$(fails "$N")" = 0 ] || { echo "$N" | grep -E "^FAIL|Error" | head -6 | cut -c1-230; stop "[3/6] the walk is red"; }
O="$(w old ABGHI)"; OF="$(fails "$O")"; [ "${OF:-0}" -ge 4 ] || stop "[3/6] the control: the old files fail ${OF:-?} cases, 4 expected"
DA="$(echo "$N" | awk '/^DIGEST_A/{print $2}')"; DB_="$(echo "$O" | awk '/^DIGEST_A/{print $2}')"; [ -n "$DA" ] && [ "$DA" = "$DB_" ] || stop "[3/6] with nothing wrong the old and the new build differ"
red=0; MR=""; for mc in ${MUTS:-m1:F m2:B m3:D m4:H m5:G}; do m="${mc%%:*}"; rm -rf "$SCR/$m"; \cp -rp "$SCR/new" "$SCR/$m"; "$VPY" "$KDIR/mutate_s1784.py" "$SCR/$m" "$m" >/dev/null || stop "[3/6] mutant $m could not be made"
  F="$(fails "$(w "$m" "${mc##*:}")")"; MR="$MR $m:$F"; [ "${F:-0}" -ge 1 ] && red=$((red+1)) || stop "[3/6] the control: mutant $m is not red"; rm -rf "$SCR/$m"; done
rm -rf "$SCR/store" "$SCR/w.db"
say "[3/6] the walk ${#CASES}/${#CASES} green; the old files $OF red (the control); mutants$MR red; nothing wrong = the same stock, old and new (${DA:0:8})"
[ "${DRY:-0}" = 1 ] && { say "-- DRY RUN: nothing written"; exit 0; }
PLACING=1
for x in $FILES; do f="${x%%:*}"; p="${x##*:}"; d="$(dirname "$ROOT/$f")"; b="$(basename $f)"; \cp -p "$ROOT/$f" "$ROOT/$f.bak_S1784_$p" && [ "$(m5 "$ROOT/$f.bak_S1784_$p" | cut -c1-8)" = "$p" ] || back "the backup of $b"
  cat "$KDIR/to/$b" > "$d/.$b.s1784" && chmod --reference="$ROOT/$f" "$d/.$b.s1784"; chown --reference="$ROOT/$f" "$d/.$b.s1784" 2>/dev/null; [ "$(m5 "$d/.$b.s1784")" = "$(to $f)" ] || back "staging $b"; done
cat "$KDIR/to/stock_ask.py" > "$FIN/.stock_ask.py.s1784" && chmod --reference="$FIN/doctor_core.py" "$FIN/.stock_ask.py.s1784"; chown --reference="$FIN/doctor_core.py" "$FIN/.stock_ask.py.s1784" 2>/dev/null
mv -f "$FIN/.stock_ask.py.s1784" "$FIN/stock_ask.py" && mv -f "$SP/.spine_build.py.s1784" "$SP/spine_build.py" && mv -f "$FIN/.doctor_core.py.s1784" "$FIN/doctor_core.py" || back "placing"
for f in finance/spine/spine_build.py finance/doctor_core.py finance/stock_ask.py; do [ "$(m5 "$ROOT/$f")" = "$(to $f)" ] || back "the read back of $f"; done
[ "${RED:-}" = 4 ] && back "rehearsal at 4"
say "[4/6] three files placed and read back"
T1=$(date +%s); (cd "$SP" && flock -w 900 "$SPLOCK" "$VPY" -B spine_build.py --readings readings --out spine.db --finance-db "$LIVE_DB" >> "$SP/spine.log" 2>&1); RC=$?
ST="$("$VPY" -c "import json,os,sys; s=json.load(open(sys.argv[1])); print('OK' if s.get('passed') and os.path.getmtime(sys.argv[1])>=int(sys.argv[2]) and 'aside' in s else 'NO', s.get('gate'), 'set aside %d' % len(s.get('aside') or []))" "$SP/spine_state.json" "$T1" 2>/dev/null)"
[ "$RC" = 0 ] && [ "${ST%% *}" = OK ] || back "the stock built live: exit $RC, $ST"
say "[5/6] the stock built live: gate ${ST#OK }"
DO="$(cd "$FIN" && ${DOCENV:-env} TZ=Asia/Kolkata flock -w 300 "$DOCLOCK" "$VPY" -B doctor_core.py --run 2>&1 | tail -6)"
echo "$DO" | grep -q "stock_ask: " && echo "$DO" | grep -q "spine-compare [0-9]" && ! echo "$DO" | grep -q "S1784 stock_ask failed" || { echo "$DO" | tail -3 | cut -c1-200; back "the doctor's own run"; }
[ "${RED:-}" = 6 ] && back "rehearsal at 6"
PLACING=0; say "      the doctor ran; $(echo "$DO" | grep -o 'stock_ask: .*' | tail -1)"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1784.sh"
