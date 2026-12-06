#!/bin/bash
# =============================================================================
#  install_S1104_NAMES_LEARNER.sh · kit S1104 (06-Dec-2026, Sanjeevni session 618) · S617_BUILD_SEQUENCE SJ-1 · F-1992
#   NEW /root/finance/names_learn.py  : runs purchase_app.sarvam_compare (compare every linked scan + the names learner) on a schedule
#   + two crontab lines (# S1104_NAMES_LEARNER) : 00:05 (after the 23:59 rematch, before the 00:12 book) and 18:05, IST
#  purchase_app.py / item_check.py NOT touched (read only). No service restarted. finance.db: the first pass at [5/6] writes what
#  opening his Sarvam page writes (purchase_sarvam_check rows, learnt names) + the heartbeat setting names.learn_last.
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1104kit && \cp -rp /root/deploy/repo/deploy_kits/S1104_NAMES_LEARNER /tmp/s1104kit && bash /tmp/s1104kit/install_S1104_NAMES_LEARNER.sh
#  (DRY=1 before bash: every gate, the walk and the control on copies; NOTHING written.)
# =============================================================================
set -u
KIT="S1104_NAMES_LEARNER"; TAG="# S1104_NAMES_LEARNER"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; CRONTAB="${CRONTAB:-crontab}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"; LIVE_ASSETS="${LIVE_ASSETS:-$ROOT/assetapp/assets.db}"
NEWF="finance/names_learn.py"
READS=("finance/purchase_app.py 2e61d214" "finance/item_check.py d3527b1f")
CL1='5 0 * * * [ -e /root/finance/_off/ALL_OFF ] || (cd /root/finance && TZ=Asia/Kolkata flock -n /tmp/s1104_learn.lock /root/wa/venv/bin/python3 -B names_learn.py >> /root/finance/spine/names_learn.log 2>&1) # S1104_NAMES_LEARNER after the 23:59 rematch, before the 00:12 book (IST)'
CL2='5 18 * * * [ -e /root/finance/_off/ALL_OFF ] || (cd /root/finance && TZ=Asia/Kolkata flock -n /tmp/s1104_learn.lock /root/wa/venv/bin/python3 -B names_learn.py >> /root/finance/spine/names_learn.log 2>&1) # S1104_NAMES_LEARNER evening pass (IST)'
WALK_MIN="${WALK_MIN:-7}"; CONTROL_MIN="${CONTROL_MIN:-5}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1104_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; CRON_CHANGED=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
cron_n() { "$CRONTAB" -l 2>/dev/null | grep -c -F -- "$TAG"; }
cron_ok() { local l; l="$("$CRONTAB" -l 2>/dev/null)"; grep -q -x -F -- "$CL1" <<< "$l" && grep -q -x -F -- "$CL2" <<< "$l"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1104"; }
on_exit() { rm -f "$(stg "$NEWF")"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
py() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 1200 "$VPY" -u -W ignore -B "$@" 2>&1); }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  [ -f "$ROOT/$NEWF" ] && mv -f "$ROOT/$NEWF" "$ROOT/$NEWF.undone_S1104"
  [ "$CRON_CHANGED" = 1 ] && "$CRONTAB" - < "$SCR/crontab.before" && say "   the crontab is back as it was"
  say "   names_learn.py $( [ -f "$ROOT/$NEWF" ] && echo 'STILL THERE' || echo 'set aside'); crontab $TAG lines: $(cron_n). Send a photo of this screen to Claude."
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
[ "$(m5 "$KDIR/names_learn.py")" = "$(to_of "$NEWF")" ] || { say "!! [1/6] the kit's names_learn.py is not at its TO pin - nothing installed"; exit 1; }
if [ "$(m5 "$ROOT/$NEWF")" = "$(to_of "$NEWF")" ] && [ "$(cron_n)" = 2 ] && cron_ok; then say "$KIT: ALREADY INSTALLED - the file and the two crontab lines are there."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
[ -e "$ROOT/$NEWF" ] && stop "!! [2/6] $ROOT/$NEWF is already there (not this kit's) - STOP, nothing installed. Tell Claude."
for r in "${READS[@]}"; do n="${r%% *}"; p="${r#* }"; [ -s "$ROOT/$n" ] || stop "!! [2/6] $ROOT/$n is not there - STOP, nothing installed."
  [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] || stop "!! [2/6] $ROOT/$n is $(m5 "$ROOT/$n" | cut -c1-8), not $p - changed after this kit was built. STOP, nothing installed. Tell Claude."; done
"$CRONTAB" -l > "$SCR/crontab.before" 2>/dev/null && [ -s "$SCR/crontab.before" ] || stop "!! [2/6] root's crontab could not be read - it is never edited from a bad read. Nothing installed."
[ "$(cron_n)" = 0 ] || stop "!! [2/6] the crontab already carries $TAG - nothing installed. Tell Claude."
for p in "$APY" "$VPY"; do for f in names_learn.py walk_s1104.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$p" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $p - nothing installed"; done; done
[ -s "$LIVE_DB" ] && [ -s "$LIVE_ASSETS" ] || stop "!! [2/6] the database or the asset app's database is not there - nothing installed. Tell Claude."
say "[2/6] names_learn.py not there yet; purchase_app.py / item_check.py at the pins read; the crontab read; the kit compiles on both pythons"
layout "$SCR/new"; layout "$SCR/old"
\cp -p "$KDIR/names_learn.py" "$SCR/new/$NEWF" || stop "!! [3/6] could not lay out the walk - nothing installed"
copydb "$LIVE_DB" "$SCR/copyW.db" && copydb "$LIVE_ASSETS" "$SCR/assetsW.db" || stop "!! [3/6] could not take copies of the databases - nothing installed"
W1=$(cd /tmp && TMPDIR="$SCR" WALK_PY="$VPY" TZ=Asia/Kolkata timeout 1800 "$VPY" -u -W ignore -B "$KDIR/walk_s1104.py" "$SCR/new/finance" "$SCR/copyW.db" "$SCR/assetsW.db" 2>&1); R1=$(echo "$W1" | tail -1)
case "$R1" in "S1104 walk "*) a=${R1#S1104 walk }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ] || { echo "$W1" | grep -E "^RED" | head -6 | cut -c1-220; stop "!! [3/6] the walk: $R1 - nothing installed"; };;
  *) echo "$W1" | tail -4 | cut -c1-220; stop "!! [3/6] the walk did not finish: $R1 - nothing installed";; esac
echo "$W1" | grep -E "^ok   N0[15]" | cut -c1-200
W0=$(cd /tmp && TMPDIR="$SCR" WALK_PY="$VPY" TZ=Asia/Kolkata timeout 1800 "$VPY" -u -W ignore -B "$KDIR/walk_s1104.py" "$SCR/old/finance" "$SCR/copyW.db" "$SCR/assetsW.db" --control 2>&1 | tail -1)
case "$W0" in "CONTROL: "*" went red as they must") a=${W0#CONTROL: }; [ "${a%%/*}" -ge "$CONTROL_MIN" ] || stop "!! [3/6] the control: $W0 - nothing installed";;
  *) stop "!! [3/6] the control on the live files: $W0 - nothing installed";; esac
rm -f "$SCR"/copyW.db "$SCR"/assetsW.db
say "[3/6] the walk on copies of the live data: $R1; the control on the live files: $W0"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
S="$(stg "$NEWF")"; REF="$ROOT/finance/purchase_app.py"
{ cat "$KDIR/names_learn.py" > "$S" && chmod --reference="$REF" "$S" 2>/dev/null; chown --reference="$REF" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$NEWF")" ]; } || stop "!! [4/6] could not stage names_learn.py - nothing placed"
PLACING=1
mv -f "$S" "$ROOT/$NEWF" || restore "the rename of names_learn.py"
[ "$(m5 "$ROOT/$NEWF")" = "$(to_of "$NEWF")" ] || restore "the read back of names_learn.py"
{ cat "$SCR/crontab.before"; echo "$CL1"; echo "$CL2"; } > "$SCR/crontab.want"
CRON_CHANGED=1; "$CRONTAB" - < "$SCR/crontab.want" || restore "the crontab could not be written"
[ "$(cron_n)" = 2 ] && cron_ok || restore "the crontab lines did not read back"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
say "[4/6] names_learn.py placed and read back; two crontab lines $TAG in (00:05, 18:05 IST); no service restarted"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
B=$(cd "$ROOT/finance" && FINANCE_DB="$LIVE_DB" ASSETS_DB="$LIVE_ASSETS" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 900 "$VPY" -W ignore -B names_learn.py 2>&1 | tail -1)
case "$B" in "S1104 learn "*": compared "*) ;; *) restore "the first live pass: $(echo "$B" | cut -c1-160)";; esac
say "[5/6] the first live pass: $B"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1104.sh"
