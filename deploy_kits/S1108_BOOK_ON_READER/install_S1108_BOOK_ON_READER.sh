#!/bin/bash
# =============================================================================
#  install_S1108_BOOK_ON_READER.sh · kit S1108 (06-Dec-2026, Sanjeevni session 621) · S617_BUILD_SEQUENCE SJ-3, first half · F-2005
#   finance/order_book.py  f6b68487 -> TO : a scanned bill line reaches its item ONLY through item_name.of_bill_line (A-D218); near() and
#                                           the book's call of order_track.match_lines retired; 'likely' never closes or drops a line (B4);
#                                           junk lines at paper level (B6); paid + free summed (B7); the flag's no-sale by the item's key
#   finance/bill_name.py   d8472c8f -> TO : an item he answered MERGED reads as the item it went into (THIO Q AP TAB -> THIO Q AP); a pair
#                                           he struck is never a MAP_CONFLICT (F-2005)
#  Nothing on a page reads the book yet (the nightly check only). No crontab change. No service restarted. finance.db: no schema change.
#  [5/6] builds the book once (as its own 10-minute job does) and reads the two nightly name checks once (counts).
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1108kit && \cp -rp /root/deploy/repo/deploy_kits/S1108_BOOK_ON_READER /tmp/s1108kit && bash /tmp/s1108kit/install_S1108_BOOK_ON_READER.sh
#  (DRY=1 before bash: every gate, the walk and the control on copies; NOTHING written.)
# =============================================================================
set -u
KIT="S1108_BOOK_ON_READER"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; BOOK_LOCK="${BOOK_LOCK:-/tmp/order_book.lock}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"; LIVE_ASSETS="${LIVE_ASSETS:-$ROOT/assetapp/assets.db}"; LIVE_SPINE="${LIVE_SPINE:-$ROOT/finance/spine/spine.db}"
FILES=("finance/order_book.py f6b68487" "finance/bill_name.py d8472c8f")
READS=("finance/item_name.py b4a486cf" "finance/item_check.py 2d1b98e3" "finance/data_doctor.py 9d8b4383" "finance/provisional_s781.py 96fe4810")
WALK_MIN="${WALK_MIN:-10}"; CONTROL_MIN="${CONTROL_MIN:-6}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1108_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1108"; }
on_exit() { for r in "${FILES[@]}"; do rm -f "$(stg "${r%% *}")"; done; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"; b="$ROOT/$n.bak_S1108_$p"; [ -f "$b" ] && \cp -p "$b" "$ROOT/$n"; done
  for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"; say "   $n $( [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] && echo "back at $p" || echo 'NOT BACK')"; done
  say "   Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { (cd /tmp && TMPDIR="$SCR" "$VPY" -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null 2>&1); [ -s "$2" ]; }
layout() { local d="$1"; mkdir -p "$d/finance/finance_ui" "$d/finance/spine"
  \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.html "$ROOT"/finance/*.json "$ROOT"/finance/*.sql "$d/finance/" 2>/dev/null
  \cp -p "$ROOT"/finance/finance_ui/*.html "$d/finance/finance_ui/" 2>/dev/null; \cp -p "$ROOT"/shared/*.py "$d/finance/" 2>/dev/null
  \cp -p "$ROOT"/finance/spine/*.py "$ROOT"/finance/spine/*.json "$d/finance/spine/" 2>/dev/null; }
alltop() { for r in "${FILES[@]}"; do n="${r%% *}"; [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || return 1; done; }
walk() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" ASSETS_DB="$SCR/assetsW.db" W1108_REF="$SCR/ref.json" W1108_REAL="$SCR/real_$2.json" \
          TZ=Asia/Kolkata timeout 2400 "$VPY" -u -W ignore -B "$KDIR/walk_s1108.py" "$1" "$SCR/copyW.db" "$SCR/spineW.db" ${3:-} 2>&1); }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for r in "${FILES[@]}"; do n="${r%% *}"; [ "$(m5 "$KDIR/to/$(basename "$n")")" = "$(to_of "$n")" ] || { say "!! [1/6] the kit's $(basename "$n") is not at its TO pin - nothing installed"; exit 1; }; done
if alltop; then say "$KIT: ALREADY INSTALLED - both files are at their TO pins."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for r in "${FILES[@]}" "${READS[@]}"; do n="${r%% *}"; p="${r#* }"; [ -s "$ROOT/$n" ] || stop "!! [2/6] $ROOT/$n is not there - STOP, nothing installed."
  [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] || stop "!! [2/6] $ROOT/$n is $(m5 "$ROOT/$n" | cut -c1-8), not $p - changed after this kit was built. STOP, nothing installed. Tell Claude."; done
for p in "$APY" "$VPY"; do for f in to/order_book.py to/bill_name.py walk_s1108.py diff_real.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$p" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $p - nothing installed"; done; done
[ -s "$LIVE_DB" ] && [ -s "$LIVE_ASSETS" ] && [ -s "$LIVE_SPINE" ] || stop "!! [2/6] the database, the asset app's database or the spine is not there - nothing installed. Tell Claude."
say "[2/6] both files at their FROM pins; item_name / item_check / data_doctor / provisional_s781 at the pins read; the kit compiles on both pythons"
layout "$SCR/new"; layout "$SCR/old"
for f in order_book.py bill_name.py; do \cp -p "$KDIR/to/$f" "$SCR/new/finance/$f" || stop "!! [3/6] could not lay out the walk - nothing installed"; done
copydb "$LIVE_DB" "$SCR/copyW.db" && copydb "$LIVE_ASSETS" "$SCR/assetsW.db" && copydb "$LIVE_SPINE" "$SCR/spineW.db" || stop "!! [3/6] could not take copies of the databases - nothing installed"
W0=$(walk "$SCR/old/finance" old --control | tail -1)
case "$W0" in "CONTROL: "*" went red as they must") a=${W0#CONTROL: }; [ "${a%%/*}" -ge "$CONTROL_MIN" ] || stop "!! [3/6] the control: $W0 - nothing installed";;
  *) stop "!! [3/6] the control on the live files: $W0 - nothing installed";; esac
W1=$(walk "$SCR/new/finance" new); R1=$(echo "$W1" | tail -1)
case "$R1" in "S1108 walk "*) a=${R1#S1108 walk }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ] || { echo "$W1" | grep -E "^RED" | head -12 | cut -c1-220; stop "!! [3/6] the walk: $R1 - nothing installed"; };;
  *) echo "$W1" | tail -4 | cut -c1-220; stop "!! [3/6] the walk did not finish: $R1 - nothing installed";; esac
echo "$W1" | grep -E "^ok   W(0[1-48]|10)" | cut -c1-200
say "[3/6] the walk on copies of the live data: $R1; the control on the live files: $W0"
[ -s "$SCR/real_old.json" ] && [ -s "$SCR/real_new.json" ] && (cd /tmp && "$VPY" -B "$KDIR/diff_real.py" "$SCR/real_old.json" "$SCR/real_new.json")
rm -f "$SCR"/copyW.db "$SCR"/assetsW.db "$SCR"/spineW.db
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
REF="$ROOT/finance/order_book.py"
for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"; \cp -p "$ROOT/$n" "$ROOT/$n.bak_S1108_$p" && [ "$(m5 "$ROOT/$n.bak_S1108_$p" | cut -c1-8)" = "$p" ] || stop "!! [4/6] could not back up $n - nothing placed"; done
for r in "${FILES[@]}"; do n="${r%% *}"; S="$(stg "$n")"
  { cat "$KDIR/to/$(basename "$n")" > "$S" && chmod --reference="$REF" "$S" 2>/dev/null; chown --reference="$REF" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
exec 9>"$BOOK_LOCK"; flock -w 300 9 || stop "!! [4/6] the order book's own build is running and did not finish in 5 minutes - nothing placed. Run it again later."
PLACING=1
for r in "${FILES[@]}"; do n="${r%% *}"; mv -f "$(stg "$n")" "$ROOT/$n" || restore "the rename of $n"; [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
say "[4/6] order_book.py and bill_name.py placed (backups .bak_S1108_*), each read back; no crontab change; no service restarted"
B=$(cd "$ROOT/finance" && FINANCE_DB="$LIVE_DB" ASSETS_DB="$LIVE_ASSETS" SPINE_DB="$LIVE_SPINE" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 900 "$VPY" -W ignore -B order_book.py build 2>&1 | tail -1)
echo "$B" | grep -q " book: [0-9]* lines " || restore "the first live build: $(echo "$B" | cut -c1-200)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
flock -u 9
C=$(cd "$ROOT/finance" && FINANCE_DB="$LIVE_DB" ASSETS_DB="$LIVE_ASSETS" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 600 "$VPY" -W ignore -B bill_name.py check --db "$LIVE_DB" --spine "$LIVE_SPINE" 2>&1)
say "[5/6] the first live build: $(echo "$B" | cut -c1-220)"
say "      the nightly's name checks, live: MAP_CONFLICT $(echo "$C" | grep -c '^MAP_CONFLICT') . BILL_NAME_UNSURE $(echo "$C" | grep -c '^BILL_NAME_UNSURE') . CHECK_FAILED $(echo "$C" | grep -c '^CHECK_FAILED')"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1108.sh"
