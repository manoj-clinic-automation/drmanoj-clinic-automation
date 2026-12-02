#!/bin/bash
# =============================================================================
#  install_S1085_DATA_DOCTOR.sh · kit S1085 (02-Dec-2026, Sanjeevni session 603) · the owner 19:21-19:46 IST: "why the data is still so bad
#  ... any other errors" -> "go": the first consolidation step, THE NIGHTLY CHECK (read only).
#   NEW /root/finance/data_doctor.py  : the checks G1-G5 (Stock check vs Marg's newest closing, double rows, 20-letter clips, the item ledger's
#                                       gone names) and O1 (carried-forward lines the purchase flow does not read as short) -- its own two
#                                       tables doctor_run / doctor_finding and logs/data_doctor_latest.txt; nothing else written
#   + one crontab line (# S1085_DATA_DOCTOR) : 00:20 IST daily, after the spine and the stock of record are built
#  No service restarted (no page imports it). One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1085kit && \cp -rp /root/deploy/repo/deploy_kits/S1085_DATA_DOCTOR /tmp/s1085kit && bash /tmp/s1085kit/install_S1085_DATA_DOCTOR.sh
#  (DRY=1 before bash: every gate and the walk on a copy; NOTHING written.)
# =============================================================================
set -u
KIT="S1085_DATA_DOCTOR"; TAG="# S1085_DATA_DOCTOR"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; CRONTAB="${CRONTAB:-crontab}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
NEWF="finance/data_doctor.py"
READS=("finance/stock_record.py" "finance/stock_watch.py" "finance/stock_figure.py" "finance/order_flow.py 7cc9cdca" "finance/order_sheet.py")
CLINE="20 0 * * * cd $ROOT/finance && mkdir -p logs && $VPY -B data_doctor.py run >> $ROOT/finance/logs/data_doctor.log 2>&1 $TAG"
WALK_MIN="${WALK_MIN:-12}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1085_inst_$STAMP"; TOOK_LOCK=0; PLACED=0; CRON_CHANGED=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
cron_n() { "$CRONTAB" -l 2>/dev/null | grep -c -F -- "$TAG"; }
cron_has() { "$CRONTAB" -l 2>/dev/null | grep -q -x -F -- "$CLINE"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$ROOT/finance/.data_doctor.py.s1085"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
py() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 600 "$VPY" -u -W ignore -B "$@" 2>&1); }
restore() { trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  [ "$PLACED" = 1 ] && rm -f "$ROOT/$NEWF"
  [ "$CRON_CHANGED" = 1 ] && "$CRONTAB" - < "$SCR/crontab.before" && say "   the crontab is back as it was"
  say "   $NEWF $( [ -f "$ROOT/$NEWF" ] && echo 'STILL THERE' || echo 'removed'); crontab $TAG lines: $(cron_n). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACED" = 1 ] || [ "$CRON_CHANGED" = 1 ]; then restore "the session was interrupted"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { py -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null; [ -s "$2" ]; }
layout() { local d="$1"; mkdir -p "$d/finance/finance_ui" "$d/finance/spine"
  \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.html "$ROOT"/finance/*.json "$ROOT"/finance/*.sql "$d/finance/" 2>/dev/null
  \cp -p "$ROOT"/finance/finance_ui/*.html "$d/finance/finance_ui/" 2>/dev/null; \cp -p "$ROOT"/shared/*.py "$d/finance/" 2>/dev/null
  \cp -p "$ROOT"/finance/spine/*.py "$ROOT"/finance/spine/*.json "$d/finance/spine/" 2>/dev/null; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
TO="$(to_of "$NEWF")"; [ "$(m5 "$KDIR/data_doctor.py")" = "$TO" ] || { say "!! [1/6] the kit's data_doctor.py is not at its TO pin - nothing installed"; exit 1; }
if [ "$(m5 "$ROOT/$NEWF")" = "$TO" ] && [ "$(cron_n)" = 1 ] && cron_has; then say "$KIT: ALREADY INSTALLED - the file and the crontab line are there."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
[ -e "$ROOT/$NEWF" ] && stop "!! [2/6] $ROOT/$NEWF is already there (not this kit's) - STOP, nothing installed. Tell Claude."
for r in "${READS[@]}"; do n="${r%% *}"; p="${r#* }"; [ -s "$ROOT/$n" ] || stop "!! [2/6] $ROOT/$n is not there - STOP, nothing installed."
  [ "$p" = "$n" ] || [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] || stop "!! [2/6] $ROOT/$n is $(m5 "$ROOT/$n" | cut -c1-8), not $p - STOP, nothing installed. Tell Claude."; done
for p in "$APY" "$VPY"; do for f in data_doctor.py walk_s1085.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$p" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $p - nothing installed"; done; done
[ -s "$LIVE_DB" ] || stop "!! [2/6] the database ($LIVE_DB) is not there - nothing installed. Tell Claude."
"$CRONTAB" -l > "$SCR/crontab.before" 2>/dev/null && [ -s "$SCR/crontab.before" ] || stop "!! [2/6] root's crontab could not be read - it is never edited from a bad read. Nothing installed."
[ "$(cron_n)" = 0 ] || stop "!! [2/6] the crontab already carries $TAG - nothing installed. Tell Claude."
say "[2/6] data_doctor.py not there yet; stock_record / stock_watch / stock_figure / order_flow / order_sheet read; the kit compiles on both pythons; the crontab read"
layout "$SCR/new"; \cp -p "$KDIR/data_doctor.py" "$SCR/new/$NEWF" || stop "!! [3/6] could not lay out the walk - nothing installed"
copydb "$LIVE_DB" "$SCR/copyW.db" || stop "!! [3/6] could not take a copy of the database - nothing installed"
W1=$(py "$KDIR/walk_s1085.py" "$SCR/new/finance" "$SCR/copyW.db"); R1=$(echo "$W1" | tail -1)
case "$R1" in "S1085 walk "*) a=${R1#S1085 walk }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ] || { echo "$W1" | grep FAIL | head -6 | cut -c1-220; stop "!! [3/6] the walk: $R1 - nothing installed"; };;
  *) echo "$W1" | tail -4 | cut -c1-220; stop "!! [3/6] the walk did not finish: $R1 - nothing installed";; esac
rm -f "$SCR/copyW.db"
say "[3/6] the walk on a copy and a made-up spine: $R1"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walk green; NOTHING written"; exit 0; fi
S="$ROOT/finance/.data_doctor.py.s1085"
{ cat "$KDIR/data_doctor.py" > "$S" && chmod 644 "$S" && [ "$(m5 "$S")" = "$TO" ]; } || stop "!! [4/6] could not stage data_doctor.py - nothing placed"
PLACED=1; mv -f "$S" "$ROOT/$NEWF" || restore "the rename"; [ "$(m5 "$ROOT/$NEWF")" = "$TO" ] || restore "the read back"
{ cat "$SCR/crontab.before"; echo "$CLINE"; } > "$SCR/crontab.want"
CRON_CHANGED=1; "$CRONTAB" - < "$SCR/crontab.want" || restore "the crontab could not be written"
[ "$(cron_n)" = 1 ] && cron_has || restore "the crontab line did not read back"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
say "[4/6] data_doctor.py placed and read back; the crontab line $TAG in (00:20 IST daily)"
copydb "$LIVE_DB" "$SCR/copyS.db" || restore "a copy for the live shape"
SH=$(cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 300 "$VPY" -W ignore -B data_doctor.py run --db "$SCR/copyS.db" 2>&1 | tail -1)
case "$SH" in *"S1085 doctor: run "*) ;; *) restore "the first run on a copy ($SH)";; esac
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
rm -f "$SCR/copyS.db"
say "[5/6] the first run on a copy of tonight's data (the live spine read only): ${SH#* S1085 doctor: }"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). First real run 00:20 IST. Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1085.sh"
