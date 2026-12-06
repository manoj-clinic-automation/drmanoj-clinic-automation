#!/bin/bash
# =============================================================================
#  install_S1107_BILL_NAME_MAP.sh · kit S1107 (06-Dec-2026, Sanjeevni session 618) · S617_BUILD_SEQUENCE SJ-2 · S613 Part B v2 B1-B2, B8
#   finance/item_check.py  d3527b1f -> TO : the learner pairs a paper with its Marg bill without the equal-count rule from 10-Oct
#                                           (still one-to-one on quantity + rate, names akin); every kept pair noted in s454_item_name_seen
#   finance/item_name.py   8cf1987d -> TO : of_bill_line() -- THE reader of a paper's line; MAP_CONFLICT / BILL_NAME_UNSURE in its checks
#   finance/names_learn.py a66bac35 -> TO : after the learn, the map's six new columns filled (bill_name.fill)
#   NEW finance/bill_name.py              : the reader's rule, the fill, the two checks
#  No crontab change (S1104's 00:05 / 18:05 job carries it). No service restarted (nothing in the service reads the new reader yet; its
#  next restart loads the new files). finance.db: s454_item_name gains six columns IN PLACE, a new table s454_item_name_seen; the first
#  live pass at [5/6] is the backfill (every linked paper since 10-Oct).
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1107kit && \cp -rp /root/deploy/repo/deploy_kits/S1107_BILL_NAME_MAP /tmp/s1107kit && bash /tmp/s1107kit/install_S1107_BILL_NAME_MAP.sh
#  (DRY=1 before bash: every gate, the walk and the control on copies; NOTHING written.)
# =============================================================================
set -u
KIT="S1107_BILL_NAME_MAP"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; LEARN_LOCK="${LEARN_LOCK:-/tmp/s1104_learn.lock}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"; LIVE_ASSETS="${LIVE_ASSETS:-$ROOT/assetapp/assets.db}"; LIVE_SPINE="${LIVE_SPINE:-$ROOT/finance/spine/spine.db}"
FILES=("finance/item_check.py d3527b1f" "finance/item_name.py 8cf1987d" "finance/names_learn.py a66bac35")
NEWF="finance/bill_name.py"
READS=("finance/purchase_app.py 2e61d214" "finance/data_doctor.py 9d8b4383")
WALK_MIN="${WALK_MIN:-12}"; CONTROL_MIN="${CONTROL_MIN:-6}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1107_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1107"; }
on_exit() { for r in "${FILES[@]}"; do rm -f "$(stg "${r%% *}")"; done; rm -f "$(stg "$NEWF")"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
py() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 1200 "$VPY" -u -W ignore -B "$@" 2>&1); }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"; b="$ROOT/$n.bak_S1107_$p"; [ -f "$b" ] && \cp -p "$b" "$ROOT/$n"; done
  [ -f "$ROOT/$NEWF" ] && mv -f "$ROOT/$NEWF" "$ROOT/$NEWF.undone_S1107"
  for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"; say "   $n $( [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] && echo "back at $p" || echo 'NOT BACK')"; done
  say "   bill_name.py $( [ -f "$ROOT/$NEWF" ] && echo 'STILL THERE' || echo 'set aside'). The map's new columns stay (the old code reads round them). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { py -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null; [ -s "$2" ]; }
layout() { local d="$1"; mkdir -p "$d/finance/finance_ui" "$d/finance/spine"
  \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.html "$ROOT"/finance/*.json "$ROOT"/finance/*.sql "$d/finance/" 2>/dev/null
  \cp -p "$ROOT"/finance/finance_ui/*.html "$d/finance/finance_ui/" 2>/dev/null; \cp -p "$ROOT"/shared/*.py "$d/finance/" 2>/dev/null
  \cp -p "$ROOT"/finance/spine/*.py "$ROOT"/finance/spine/*.json "$d/finance/spine/" 2>/dev/null; }
alltop() { for r in "${FILES[@]}"; do n="${r%% *}"; [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || return 1; done; [ "$(m5 "$ROOT/$NEWF")" = "$(to_of "$NEWF")" ]; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for r in "${FILES[@]}" "$NEWF x"; do n="${r%% *}"; [ "$(m5 "$KDIR/to/$(basename "$n")")" = "$(to_of "$n")" ] || { say "!! [1/6] the kit's $(basename "$n") is not at its TO pin - nothing installed"; exit 1; }; done
if alltop; then say "$KIT: ALREADY INSTALLED - the four files are at their TO pins."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for r in "${FILES[@]}" "${READS[@]}"; do n="${r%% *}"; p="${r#* }"; [ -s "$ROOT/$n" ] || stop "!! [2/6] $ROOT/$n is not there - STOP, nothing installed."
  [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] || stop "!! [2/6] $ROOT/$n is $(m5 "$ROOT/$n" | cut -c1-8), not $p - changed after this kit was built. STOP, nothing installed. Tell Claude."; done
[ -e "$ROOT/$NEWF" ] && stop "!! [2/6] $ROOT/$NEWF is already there (not this kit's) - STOP, nothing installed. Tell Claude."
for p in "$APY" "$VPY"; do for f in to/item_check.py to/item_name.py to/names_learn.py to/bill_name.py walk_s1107.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$p" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $p - nothing installed"; done; done
[ -s "$LIVE_DB" ] && [ -s "$LIVE_ASSETS" ] && [ -s "$LIVE_SPINE" ] || stop "!! [2/6] the database, the asset app's database or the spine is not there - nothing installed. Tell Claude."
say "[2/6] the three files at their FROM pins; bill_name.py not there yet; purchase_app.py / data_doctor.py at the pins read; the kit compiles on both pythons"
layout "$SCR/new"; layout "$SCR/old"
for f in item_check.py item_name.py names_learn.py bill_name.py; do \cp -p "$KDIR/to/$f" "$SCR/new/finance/$f" || stop "!! [3/6] could not lay out the walk - nothing installed"; done
copydb "$LIVE_DB" "$SCR/copyW.db" && copydb "$LIVE_ASSETS" "$SCR/assetsW.db" && copydb "$LIVE_SPINE" "$SCR/spineW.db" || stop "!! [3/6] could not take copies of the databases - nothing installed"
W1=$(cd /tmp && TMPDIR="$SCR" WALK_PY="$VPY" TZ=Asia/Kolkata timeout 2400 "$VPY" -u -W ignore -B "$KDIR/walk_s1107.py" "$SCR/new/finance" "$SCR/copyW.db" "$SCR/assetsW.db" "$SCR/spineW.db" 2>&1); R1=$(echo "$W1" | tail -1)
case "$R1" in "S1107 walk "*) a=${R1#S1107 walk }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ] || { echo "$W1" | grep -E "^RED|      " | head -12 | cut -c1-220; stop "!! [3/6] the walk: $R1 - nothing installed"; };;
  *) echo "$W1" | tail -4 | cut -c1-220; stop "!! [3/6] the walk did not finish: $R1 - nothing installed";; esac
echo "$W1" | grep -E "^ok   N0[1238]|real MAP_CONFLICT" | cut -c1-200
W0=$(cd /tmp && TMPDIR="$SCR" WALK_PY="$VPY" TZ=Asia/Kolkata timeout 2400 "$VPY" -u -W ignore -B "$KDIR/walk_s1107.py" "$SCR/old/finance" "$SCR/copyW.db" "$SCR/assetsW.db" "$SCR/spineW.db" --control 2>&1 | tail -1)
case "$W0" in "CONTROL: "*" went red as they must") a=${W0#CONTROL: }; [ "${a%%/*}" -ge "$CONTROL_MIN" ] || stop "!! [3/6] the control: $W0 - nothing installed";;
  *) stop "!! [3/6] the control on the live files: $W0 - nothing installed";; esac
rm -f "$SCR"/copyW.db "$SCR"/assetsW.db "$SCR"/spineW.db
say "[3/6] the walk on copies of the live data: $R1; the control on the live files: $W0"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
REF="$ROOT/finance/purchase_app.py"
for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"; \cp -p "$ROOT/$n" "$ROOT/$n.bak_S1107_$p" && [ "$(m5 "$ROOT/$n.bak_S1107_$p" | cut -c1-8)" = "$p" ] || stop "!! [4/6] could not back up $n - nothing placed"; done
for r in "${FILES[@]}" "$NEWF x"; do n="${r%% *}"; S="$(stg "$n")"
  { cat "$KDIR/to/$(basename "$n")" > "$S" && chmod --reference="$REF" "$S" 2>/dev/null; chown --reference="$REF" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
exec 9>"$LEARN_LOCK"; flock -w 600 9 || stop "!! [4/6] the names learner is running and did not finish in 10 minutes - nothing placed. Run it again later."
PLACING=1
for r in "${FILES[@]}" "$NEWF x"; do n="${r%% *}"; mv -f "$(stg "$n")" "$ROOT/$n" || restore "the rename of $n"; [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
say "[4/6] item_check / item_name / names_learn placed (backups .bak_S1107_*) and bill_name.py new, each read back; no crontab change; no service restarted"
B=$(cd "$ROOT/finance" && FINANCE_DB="$LIVE_DB" ASSETS_DB="$LIVE_ASSETS" SPINE_DB="$LIVE_SPINE" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 1500 "$VPY" -W ignore -B names_learn.py 2>&1 | tail -2)
echo "$B" | grep -q "^S1104 learn .*: compared " && echo "$B" | grep -q "^S1107 map: rows " || restore "the first live pass: $(echo "$B" | tr '\n' ' ' | cut -c1-200)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
flock -u 9
C=$(cd "$ROOT/finance" && FINANCE_DB="$LIVE_DB" ASSETS_DB="$LIVE_ASSETS" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 600 "$VPY" -W ignore -B bill_name.py check --db "$LIVE_DB" --spine "$LIVE_SPINE" 2>&1)
say "[5/6] the first live pass (the backfill): $(echo "$B" | tr '\n' ' ')"
say "      the nightly's two new checks, live: MAP_CONFLICT $(echo "$C" | grep -c '^MAP_CONFLICT') . BILL_NAME_UNSURE $(echo "$C" | grep -c '^BILL_NAME_UNSURE') . CHECK_FAILED $(echo "$C" | grep -c '^CHECK_FAILED')"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1107.sh"
