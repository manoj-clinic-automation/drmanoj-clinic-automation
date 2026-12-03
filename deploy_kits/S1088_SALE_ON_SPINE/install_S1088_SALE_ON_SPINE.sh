#!/bin/bash
# =============================================================================
#  install_S1088_SALE_ON_SPINE.sh · kit S1088 (03-Dec-2026, Sanjeevni session 609) · plan v2 STEP 2f -- the sale money per item read
#  from the ONE item list (S607_CONSOLIDATION_PLAN_v2, his OK 09:24 IST 03-Dec; his "START" 20:44).
#   /root/finance/sale_attribution.py : v2.0 -- a sale line's item from the evidence spine (sp_sale_line.k20, else item_name.key_of);
#                                       his 93 rulings found under the spine key of each ruled item's spellings; the S229 twins of the
#                                       sizes renamed on 10-Oct count as the ruled item; sale_line_discount gains k20; no spine -> refuses.
#  No cron line, no service, no page changed (nothing reads its tables but the freshness pulse). One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1088kit && \cp -rp /root/deploy/repo/deploy_kits/S1088_SALE_ON_SPINE /tmp/s1088kit && bash /tmp/s1088kit/install_S1088_SALE_ON_SPINE.sh
#  (DRY=1 before bash: every gate and the walk on a copy; NOTHING written.)
# =============================================================================
set -u
KIT="S1088_SALE_ON_SPINE"; KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"; LIVE_SP="${LIVE_SP:-$ROOT/finance/spine/spine.db}"
F="finance/sale_attribution.py"; K="sale_attribution.py"
WALK_MIN="${WALK_MIN:-11}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1088_inst_$STAMP"; TOOK_LOCK=0; PLACED=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
pin() { awk -v f="$2" '$2==f{print $1}' "$KDIR/$1"; }
say() { echo "$@"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$ROOT/$F.s1088"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
py() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 900 "$APY" -u -W ignore -B "$@" 2>&1); }
inlive() { (cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 600 "$APY" -W ignore -B "$@" 2>&1); }
fresh_tables() { inlive -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1], timeout=60); c.execute('PRAGMA busy_timeout=60000'); c.execute('DROP TABLE IF EXISTS sale_line_discount'); c.execute('DROP TABLE IF EXISTS sale_bill_attrib'); c.commit()" "$LIVE_DB" >/dev/null; }
restore() { trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  if [ "$PLACED" = 1 ] && [ -f "$SCR/bak/$K" ]; then \cp -p "$SCR/bak/$K" "$ROOT/$F"
    fresh_tables; R=$(inlive "$K" --db "$LIVE_DB" --build | grep "lines with a ruling" | head -1)
    say "   the derived tables rebuilt by the old file: ${R:-not rebuilt -- the 23:55 run rebuilds them}"; fi
  say "   $F: $(m5 "$ROOT/$F" | cut -c1-8)"; say "   Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { [ "$PLACED" = 1 ] && restore "the session was interrupted"; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { py -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null; [ -s "$2" ]; }
layout() { local d="$1"; mkdir -p "$d/spine"
  \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.json "$d/" 2>/dev/null; \cp -p "$ROOT"/shared/*.py "$d/" 2>/dev/null
  \cp -p "$ROOT"/finance/spine/*.py "$ROOT"/finance/spine/*.json "$d/spine/" 2>/dev/null; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
TO="$(pin TO_PINS.md5 "$F")"; FROM="$(pin FROM_PINS.md5 "$F")"
[ "$(m5 "$KDIR/$K")" = "$TO" ] || { say "!! [1/6] the kit's $K is not at its TO pin - nothing installed"; exit 1; }
if [ "$(m5 "$ROOT/$F")" = "$TO" ]; then say "$KIT: ALREADY INSTALLED - sale_attribution.py v2.0 is there."; exit 0; fi
mkdir -p "$SCR/bak" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
[ "$(m5 "$ROOT/$F")" = "$FROM" ] || stop "!! [2/6] $ROOT/$F is $(m5 "$ROOT/$F" | cut -c1-8), not ${FROM:0:8} - STOP, nothing installed. Tell Claude."
\cp -p "$ROOT/$F" "$SCR/bak/$K" || stop "!! [2/6] could not keep a copy of $F - nothing installed"
[ -f "$ROOT/finance/item_name.py" ] || stop "!! [2/6] item_name.py (S1087) is not there - step 2 part A first. Nothing installed. Tell Claude."
for k in sale_attribution.py walk_s1088.py; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$KDIR/$k" || stop "!! [2/6] $k does not compile on $APY - nothing installed"; done
[ -s "$LIVE_DB" ] || stop "!! [2/6] the database ($LIVE_DB) is not there - nothing installed. Tell Claude."
[ -s "$LIVE_SP" ] || stop "!! [2/6] the evidence spine ($LIVE_SP) is not there - nothing installed. Tell Claude."
say "[2/6] sale_attribution.py at its FROM pin (copy kept); item_name.py there; compiles; the database and the spine there"
layout "$SCR/old"; layout "$SCR/new"
\cp -p "$KDIR/$K" "$SCR/new/" || stop "!! [3/6] could not lay out the walk - nothing installed"
copydb "$LIVE_DB" "$SCR/copyW.db" || stop "!! [3/6] could not take a copy of the database - nothing installed"
copydb "$LIVE_SP" "$SCR/copyS.db" || stop "!! [3/6] could not take a copy of the spine - nothing installed"
W1=$(py "$KDIR/walk_s1088.py" "$SCR/new" "$SCR/old" "$SCR/copyW.db" "$SCR/copyS.db" "$SCR/walk"); R1=$(echo "$W1" | tail -1)
case "$R1" in "S1088 walk "*) a=${R1#S1088 walk }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ] || { echo "$W1" | grep "^RED" | head -6 | cut -c1-220; stop "!! [3/6] the walk: $R1 - nothing installed"; };;
  *) echo "$W1" | tail -4 | cut -c1-220; stop "!! [3/6] the walk did not finish: $R1 - nothing installed";; esac
echo "$W1" | grep "     new: \|     old: \|W06\|W07" | cut -c1-200
C1=$(py "$KDIR/walk_s1088.py" "$SCR/new" "$SCR/old" "$SCR/copyW.db" "$SCR/copyS.db" "$SCR/walkc" --control | tail -1)
case "$C1" in "CONTROL: red "*) n=${C1#CONTROL: red }; [ "${n%% *}" -ge 1 ] || stop "!! [3/6] the control did not go red ($C1) - nothing installed";; *) stop "!! [3/6] the control did not finish ($C1) - nothing installed";; esac
rm -rf "$SCR/copyW.db" "$SCR/copyS.db" "$SCR/walk" "$SCR/walkc"
say "[3/6] the walk on a copy of tonight's data: $R1 . the control on the live file: $C1"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walk green; NOTHING written"; exit 0; fi
PLACED=1; S="$ROOT/$F.s1088"
\cp -p "$ROOT/$F" "$ROOT/$F.bak_S1088_${FROM:0:8}"
{ cat "$KDIR/$K" > "$S" && chmod 644 "$S" && [ "$(m5 "$S")" = "$TO" ]; } || restore "staging $K"
mv -f "$S" "$ROOT/$F" || restore "the rename of $K"; [ "$(m5 "$ROOT/$F")" = "$TO" ] || restore "the read back of $K"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
say "[4/6] sale_attribution.py v2.0 placed and read back (bak .bak_S1088_${FROM:0:8})"
B=$(inlive "$K" --db "$LIVE_DB" --build)
echo "$B" | grep -q "^RUNG 2" && echo "$B" | grep -q "lines with a ruling" || { echo "$B" | tail -3 | cut -c1-200; restore "the first build on the live data"; }
NOTE=$(inlive -c "import sqlite3,sys; c=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); print(c.execute('SELECT notes FROM sale_attrib_run WHERE finished_at IS NOT NULL ORDER BY id DESC LIMIT 1').fetchone()[0] or ''); print(c.execute(\"SELECT COUNT(*) FROM sale_line_discount WHERE k20 IS NULL\").fetchone()[0])" "$LIVE_DB")
echo "$NOTE" | head -1 | grep -q "v2.0 S1088" || restore "the run did not record v2.0 ($NOTE)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
say "[5/6] the first build on the live data: $(echo "$B" | grep 'lines with a ruling' | head -1 | sed 's/^ *//') . lines with no spine key $(echo "$NOTE" | sed -n 2p)"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). The half-hourly run (# S240_RUNG2) reads the spine from now. Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1088.sh"
