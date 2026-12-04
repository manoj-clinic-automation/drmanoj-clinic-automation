#!/bin/bash
# =============================================================================
#  install_S1090_ORDER_BOOK_SHADOW.sh · kit S1090 (04-Dec-2026, Sanjeevni session 612) · plan v2 STEP 4, K4a -- THE ORDER BOOK IN SHADOW
#  (S611_STEP4_PLAN_v2, his OK 09:41 IST 04-Dec; D1245, D1246, A-D216). Nothing any page reads changes: no service restarted.
#   NEW /root/finance/order_book.py           : events in, state out -- every order line since track_since in one of five states with its
#                                               reason; its own tables order_book_line / order_book_event / order_book_run; nothing else
#                                               written (settings book.on 1, book.window_fixed YUVIKA SURGICALS:7, book.pages '' laid once)
#   /root/finance/data_doctor.py  cff4423d    : v1.3 -- ORDER_AGREE (the flow, the order list's on-the-way, the stock record's waiting --
#                                               I-8 -- against the book) . NO_REASON . BOOK_STALE . FALSE_CARRY read through the book
#   + two crontab lines (# S1090_ORDER_BOOK)  : the book every 10 minutes 08:00-22:50 and at 00:12 (before the 00:20 nightly check)
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1090kit && \cp -rp /root/deploy/repo/deploy_kits/S1090_ORDER_BOOK_SHADOW /tmp/s1090kit && bash /tmp/s1090kit/install_S1090_ORDER_BOOK_SHADOW.sh
#  (DRY=1 before bash: every gate, the walk and the control on copies; NOTHING written.)
# =============================================================================
set -u
KIT="S1090_ORDER_BOOK_SHADOW"; TAG="# S1090_ORDER_BOOK"
KDIR="$(cd "$(dirname "$0")" && pwd)"
VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; CRONTAB="${CRONTAB:-crontab}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"; LIVE_SPINE="${LIVE_SPINE:-$ROOT/finance/spine/spine.db}"
NEWF="finance/order_book.py"; DOCF="finance/data_doctor.py"
READS=("finance/item_name.py" "finance/med_names.py" "finance/provisional_s781.py" "finance/order_track.py" "finance/order_judge.py"
       "finance/order_flow.py" "finance/order_rules.py" "finance/order_sheetcheck.py" "finance/purchase_app.py" "finance/stock_record.py")
RUNB="cd $ROOT/finance && mkdir -p logs && flock -n /tmp/order_book.lock $VPY -B order_book.py build >> $ROOT/finance/logs/order_book.log 2>&1 $TAG"
CL1="*/10 8-22 * * * $RUNB"; CL2="12 0 * * * $RUNB"
WALK_MIN="${WALK_MIN:-12}"; CTRL_MIN="${CTRL_MIN:-9}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1090_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; CRON_CHANGED=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
p8() { m5 "$1" | cut -c1-8; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
from_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/FROM_PINS.md5"; }
say() { echo "$@"; }
cron_n() { "$CRONTAB" -l 2>/dev/null | grep -c -F -- "$TAG"; }
cron_ok() { local l; l="$("$CRONTAB" -l 2>/dev/null)"; grep -q -x -F -- "$CL1" <<< "$l" && grep -q -x -F -- "$CL2" <<< "$l"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1090"; }
on_exit() { rm -f "$(stg "$NEWF")" "$(stg "$DOCF")"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
py() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 900 "$VPY" -u -W ignore -B "$@" 2>&1); }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  fr="$(from_of "$DOCF")"; b="$ROOT/$DOCF.bak_S1090_${fr:0:8}"; [ -f "$b" ] && \cp -p "$b" "$ROOT/$DOCF"
  [ -f "$ROOT/$NEWF" ] && mv -f "$ROOT/$NEWF" "$ROOT/$NEWF.undone_S1090"
  [ "$CRON_CHANGED" = 1 ] && "$CRONTAB" - < "$SCR/crontab.before" && say "   the crontab is back as it was"
  say "   data_doctor.py $(p8 "$ROOT/$DOCF") (expected ${fr:0:8}); order_book.py $( [ -f "$ROOT/$NEWF" ] && echo 'STILL THERE' || echo 'set aside'); crontab $TAG lines: $(cron_n)"
  say "   (the book's own three tables stay; nothing reads them). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { py -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null; [ -s "$2" ]; }
layout() { local d="$1"; mkdir -p "$d/finance/finance_ui" "$d/finance/spine"
  \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.html "$ROOT"/finance/*.json "$ROOT"/finance/*.sql "$d/finance/" 2>/dev/null
  \cp -p "$ROOT"/finance/finance_ui/*.html "$d/finance/finance_ui/" 2>/dev/null; \cp -p "$ROOT"/shared/*.py "$d/finance/" 2>/dev/null
  \cp -p "$ROOT"/finance/spine/*.py "$ROOT"/finance/spine/*.json "$d/finance/spine/" 2>/dev/null; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for n in "$NEWF" "$DOCF"; do [ "$(m5 "$KDIR/$(basename "$n")")" = "$(to_of "$n")" ] || { say "!! [1/6] the kit's $(basename "$n") is not at its TO pin - nothing installed"; exit 1; }; done
if [ "$(m5 "$ROOT/$NEWF")" = "$(to_of "$NEWF")" ] && [ "$(m5 "$ROOT/$DOCF")" = "$(to_of "$DOCF")" ] && [ "$(cron_n)" = 2 ] && cron_ok; then
  say "$KIT: ALREADY INSTALLED - both files and the two crontab lines are there."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
fr="$(from_of "$DOCF")"
[ "$(m5 "$ROOT/$DOCF")" = "$fr" ] || stop "!! [2/6] $ROOT/$DOCF is $(p8 "$ROOT/$DOCF"), expected ${fr:0:8} - changed after this kit was built. STOP, nothing installed. Tell Claude."
[ ! -e "$ROOT/$NEWF" ] || stop "!! [2/6] $ROOT/$NEWF is already there ($(p8 "$ROOT/$NEWF")) - not this kit's. STOP, nothing installed. Tell Claude."
for n in "${READS[@]}"; do [ -f "$ROOT/$n" ] || stop "!! [2/6] $ROOT/$n is not there - nothing installed. Tell Claude."; done
[ -s "$LIVE_DB" ] && [ -s "$LIVE_SPINE" ] || stop "!! [2/6] the database or the spine is not there - nothing installed. Tell Claude."
"$CRONTAB" -l > "$SCR/crontab.before" 2>/dev/null && [ -s "$SCR/crontab.before" ] || stop "!! [2/6] root's crontab could not be read - it is never edited from a bad read. Nothing installed."
[ "$(cron_n)" = 0 ] || stop "!! [2/6] the crontab already carries $TAG - nothing installed. Tell Claude."
for f in order_book.py data_doctor.py walk_s1090.py; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$VPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $VPY - nothing installed"; done
command -v flock >/dev/null || stop "!! [2/6] flock is not on this server - nothing installed. Tell Claude."
say "[2/6] data_doctor.py at its FROM pin; order_book.py not there yet; the ten files it reads there; the crontab read; the kit compiles"
layout "$SCR/new"; layout "$SCR/old"
\cp -p "$KDIR/order_book.py" "$SCR/new/$NEWF" && \cp -p "$KDIR/data_doctor.py" "$SCR/new/$DOCF" || stop "!! [3/6] could not lay out the walk - nothing installed"
copydb "$LIVE_DB" "$SCR/copyW.db" || stop "!! [3/6] could not take a copy of the database - nothing installed"
copydb "$LIVE_SPINE" "$SCR/copyS.db" || stop "!! [3/6] could not take a copy of the spine - nothing installed"
W1=$(py "$KDIR/walk_s1090.py" "$SCR/new/finance" "$SCR/old/finance" "$SCR/copyW.db" "$SCR/copyS.db" "$SCR/walk"); R1=$(echo "$W1" | tail -1)
case "$R1" in "S1090 walk "*) a=${R1#S1090 walk }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ] || { echo "$W1" | grep -E "^RED|detail" | head -6 | cut -c1-240; stop "!! [3/6] the walk: $R1 - nothing installed"; };;
  *) echo "$W1" | tail -4 | cut -c1-240; stop "!! [3/6] the walk did not finish: $R1 - nothing installed";; esac
echo "$W1" | grep -E "^ok  W0[1456]|^ok  W1[02]" | cut -c1-230
C1=$(py "$KDIR/walk_s1090.py" "$SCR/old/finance" "$SCR/old/finance" "$SCR/copyW.db" "$SCR/copyS.db" "$SCR/walkc" --control | tail -1)
case "$C1" in "CONTROL: red "*) n=${C1#CONTROL: red }; [ "${n%% *}" -ge "$CTRL_MIN" ] || stop "!! [3/6] the control did not go red enough ($C1) - nothing installed";; *) stop "!! [3/6] the control did not finish ($C1) - nothing installed";; esac
rm -rf "$SCR/copyW.db" "$SCR/copyS.db" "$SCR/walk" "$SCR/walkc"
say "[3/6] the walk on a copy of the live data: $R1 . the control on the live files: $C1"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
b="$ROOT/$DOCF.bak_S1090_${fr:0:8}"; { \cp -p "$ROOT/$DOCF" "$b" && [ "$(m5 "$b")" = "$fr" ]; } || stop "!! [4/6] could not write the backup of $DOCF - nothing placed"
for n in "$NEWF" "$DOCF"; do S="$(stg "$n")"
  { cat "$KDIR/$(basename "$n")" > "$S" && chmod --reference="$ROOT/$DOCF" "$S" 2>/dev/null; chown --reference="$ROOT/$DOCF" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
PLACING=1
for n in "$NEWF" "$DOCF"; do mv -f "$(stg "$n")" "$ROOT/$n" || restore "the rename of $n"; [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
{ cat "$SCR/crontab.before"; echo "$CL1"; echo "$CL2"; } > "$SCR/crontab.want"
CRON_CHANGED=1; "$CRONTAB" - < "$SCR/crontab.want" || restore "the crontab could not be written"
[ "$(cron_n)" = 2 ] && cron_ok || restore "the crontab lines did not read back"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
say "[4/6] order_book.py and data_doctor.py placed and read back; two crontab lines $TAG in (every 10 min 08-22, 00:12); no service restarted"
B=$(cd "$ROOT/finance" && FINANCE_DB="$LIVE_DB" SPINE_DB="$LIVE_SPINE" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 600 "$VPY" -W ignore -B order_book.py build 2>&1 | tail -1)
case "$B" in *"S1090 book:"*) ;; *) restore "the first live build: $(echo "$B" | cut -c1-160)";; esac
D=$(cd "$ROOT/finance" && FINANCE_DB="$LIVE_DB" SPINE_DB="$LIVE_SPINE" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 900 "$VPY" -W ignore -B data_doctor.py run 2>&1 | tail -1)
case "$D" in *"S1085 doctor: run"*) ;; *) restore "the nightly check v1.3 did not run: $(echo "$D" | cut -c1-160)";; esac
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
say "[5/6] the first live book: $(echo "$B" | cut -c18-260)"
say "      the nightly check v1.3 now: $(echo "$D" | cut -c18-260)"
(cd "$ROOT/finance" && "$VPY" -W ignore -B -c "
import sqlite3, sys
c = sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True)
for lid in (363, 364, 368, 341, 334, 360):
    r = c.execute('SELECT order_id, item, state, reason FROM order_book_line WHERE line_id=?', (lid,)).fetchone()
    print('      line %s o%s %s: %s -- %s' % ((lid,) + tuple(r)) if r else '      line %s: -' % lid)
r = c.execute(\"SELECT MAX(id) FROM doctor_run\").fetchone()[0]
i8 = c.execute(\"SELECT COUNT(*) FROM doctor_finding WHERE run_id=? AND code='ORDER_AGREE' AND detail LIKE 'I-8:%'\", (r,)).fetchone()[0]
print('      I-8 on the server (one order line both waited on by the record and on the way on the order list): %d' % i8)
" "$LIVE_DB" 2>&1 | cut -c1-230)
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Backup: $DOCF.bak_S1090_${fr:0:8}. Nothing any page reads has changed. Undo: bash $KDIR/undo_s1090.sh"
