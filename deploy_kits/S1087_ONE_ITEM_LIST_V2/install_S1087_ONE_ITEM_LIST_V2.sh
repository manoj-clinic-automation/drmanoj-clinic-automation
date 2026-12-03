#!/bin/bash
# =============================================================================
#  install_S1087_ONE_ITEM_LIST_V2.sh · kit S1087 (03-Dec-2026, Sanjeevni session 608) · plan v2 STEP 2 -- ONE item list, ONE name reader
#  (S607_CONSOLIDATION_PLAN_v2, his OK 09:24 IST 03-Dec; his "start the consolidation build here" 19:04; his answers 19:5x on the 3 names).
#   NEW /root/finance/item_name.py      : current_name() / name_of() -- Marg's current name for any key or spelling; the self-join of a rename
#                                         Marg's closings show (one-to-one, same words, a later closing, never together, counted, the memory
#                                         wins); his answers on THIO Q AP TAB / I-FER 500 TAB / PREDNOSIS 8; the morning flag (a new 20/27-letter
#                                         clash -> one one-tap Marg job on Amir's card); the nightly step-2 counts
#   /root/finance/spine/spine_build.py  : S1087.1 -- one derived table sp_item_current (each key's name as Marg printed it last); no figure
#   /root/finance/data_doctor.py        : v1.1 -- the step-2 counts (UNSURE_RENAME . FLAG_OPEN . SALE_NO_ITEM) through item_name
#   crontab # S331_SPINE (the 10-minute line) : evidence -> item_name join -> build -> item_name flags
#  No service restarted (no page imports these files). One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1087kit && \cp -rp /root/deploy/repo/deploy_kits/S1087_ONE_ITEM_LIST_V2 /tmp/s1087kit && bash /tmp/s1087kit/install_S1087_ONE_ITEM_LIST_V2.sh
#  (DRY=1 before bash: every gate and the walk on a copy; NOTHING written.)
# =============================================================================
set -u
KIT="S1087_ONE_ITEM_LIST_V2"; KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; CRONTAB="${CRONTAB:-crontab}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"; READINGS="${READINGS:-$ROOT/finance/spine/readings}"
FILES=("finance/item_name.py:item_name.py" "finance/spine/spine_build.py:spine_build.py" "finance/data_doctor.py:data_doctor.py")
WALK_MIN="${WALK_MIN:-23}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1087_inst_$STAMP"; TOOK_LOCK=0; PLACED=0; CRON_CHANGED=0
CRON_OLD="$(cat "$KDIR/cron_old.txt" 2>/dev/null)"; CRON_NEW="$(cat "$KDIR/cron_new.txt" 2>/dev/null)"
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
pin() { awk -v f="$2" '$2==f{print $1}' "$KDIR/$1"; }
say() { echo "$@"; }
cron_has() { "$CRONTAB" -l 2>/dev/null | grep -c -x -F -- "$1"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { for e in "${FILES[@]}"; do rm -f "$ROOT/${e%%:*}.s1087"; done; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
py() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 900 "$VPY" -u -W ignore -B "$@" 2>&1); }
restore() { trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  if [ "$PLACED" = 1 ]; then
    for e in "${FILES[@]}"; do f="${e%%:*}"; b="$SCR/bak/$(basename "$f")"
      if [ -f "$b" ]; then \cp -p "$b" "$ROOT/$f"; else rm -f "$ROOT/$f"; fi; done; fi
  [ "$CRON_CHANGED" = 1 ] && "$CRONTAB" - < "$SCR/crontab.before" && say "   the crontab is back as it was"
  for e in "${FILES[@]}"; do f="${e%%:*}"; say "   $f: $(m5 "$ROOT/$f" | cut -c1-8)"; done
  say "   Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACED" = 1 ] || [ "$CRON_CHANGED" = 1 ]; then restore "the session was interrupted"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { py -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null; [ -s "$2" ]; }
layout() { local d="$1"; mkdir -p "$d/finance_ui" "$d/spine"
  \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.html "$ROOT"/finance/*.json "$ROOT"/finance/*.sql "$d/" 2>/dev/null
  \cp -p "$ROOT"/finance/finance_ui/*.html "$d/finance_ui/" 2>/dev/null; \cp -p "$ROOT"/shared/*.py "$d/" 2>/dev/null
  \cp -p "$ROOT"/finance/spine/*.py "$ROOT"/finance/spine/*.json "$d/spine/" 2>/dev/null; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
[ -n "$CRON_OLD" ] && [ -n "$CRON_NEW" ] || { say "!! [1/6] the kit's crontab lines are missing - nothing installed"; exit 1; }
ALL_TO=1
for e in "${FILES[@]}"; do f="${e%%:*}"; k="${e#*:}"; TO="$(pin TO_PINS.md5 "$f")"
  [ "$(m5 "$KDIR/$k")" = "$TO" ] || { say "!! [1/6] the kit's $k is not at its TO pin - nothing installed"; exit 1; }
  [ "$(m5 "$ROOT/$f")" = "$TO" ] || ALL_TO=0; done
if [ "$ALL_TO" = 1 ] && [ "$(cron_has "$CRON_NEW")" = 1 ] && [ "$(cron_has "$CRON_OLD")" = 0 ]; then say "$KIT: ALREADY INSTALLED - the three files and the crontab line are there."; exit 0; fi
mkdir -p "$SCR/bak" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for e in "${FILES[@]}"; do f="${e%%:*}"; FROM="$(pin FROM_PINS.md5 "$f")"
  if [ "$FROM" = "absent" ]; then [ -e "$ROOT/$f" ] && stop "!! [2/6] $ROOT/$f is already there (not this kit's) - STOP, nothing installed. Tell Claude."
  else [ "$(m5 "$ROOT/$f")" = "$FROM" ] || stop "!! [2/6] $ROOT/$f is $(m5 "$ROOT/$f" | cut -c1-8), not ${FROM:0:8} - STOP, nothing installed. Tell Claude."
    \cp -p "$ROOT/$f" "$SCR/bak/$(basename "$f")" || stop "!! [2/6] could not keep a copy of $f - nothing installed"; fi; done
for p in "$APY" "$VPY"; do for k in item_name.py spine_build.py data_doctor.py walk_s1087.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$p" -W ignore -m py_compile "$KDIR/$k" || stop "!! [2/6] $k does not compile on $p - nothing installed"; done; done
[ -s "$LIVE_DB" ] || stop "!! [2/6] the database ($LIVE_DB) is not there - nothing installed. Tell Claude."
[ -d "$READINGS" ] || stop "!! [2/6] the spine's readings ($READINGS) are not there - nothing installed. Tell Claude."
"$CRONTAB" -l > "$SCR/crontab.before" 2>/dev/null && [ -s "$SCR/crontab.before" ] || stop "!! [2/6] root's crontab could not be read - it is never edited from a bad read. Nothing installed."
[ "$(cron_has "$CRON_OLD")" = 1 ] || stop "!! [2/6] the # S331_SPINE 10-minute line is not exactly as expected - nothing installed. Tell Claude."
say "[2/6] spine_build.py / data_doctor.py at their FROM pins (copies kept); item_name.py not there yet; compiles on both pythons; the crontab read"
layout "$SCR/old"; layout "$SCR/new"
\cp -p "$KDIR/item_name.py" "$KDIR/data_doctor.py" "$SCR/new/" && \cp -p "$KDIR/spine_build.py" "$SCR/new/spine/" || stop "!! [3/6] could not lay out the walk - nothing installed"
copydb "$LIVE_DB" "$SCR/copyW.db" || stop "!! [3/6] could not take a copy of the database - nothing installed"
W1=$(py "$KDIR/walk_s1087.py" "$SCR/new" "$SCR/old" "$SCR/copyW.db" "$READINGS" "$SCR/walk"); R1=$(echo "$W1" | tail -1)
case "$R1" in "S1087 walk "*) a=${R1#S1087 walk }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ] || { echo "$W1" | grep "^RED" | head -6 | cut -c1-220; stop "!! [3/6] the walk: $R1 - nothing installed"; };;
  *) echo "$W1" | tail -4 | cut -c1-220; stop "!! [3/6] the walk did not finish: $R1 - nothing installed";; esac
echo "$W1" | grep "     join " | head -6
C1=$(py "$KDIR/walk_s1087.py" "$SCR/new" "$SCR/old" "$SCR/copyW.db" "$READINGS" "$SCR/walkc" --control | tail -1)
case "$C1" in "CONTROL: red "*) n=${C1#CONTROL: red }; [ "${n%% *}" -ge 1 ] || stop "!! [3/6] the control did not go red ($C1) - nothing installed";; *) stop "!! [3/6] the control did not finish ($C1) - nothing installed";; esac
rm -rf "$SCR/copyW.db" "$SCR/walk" "$SCR/walkc"
say "[3/6] the walk on a copy of tonight's data: $R1 . the control on the live files: $C1"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walk green; NOTHING written"; exit 0; fi
PLACED=1
for e in "${FILES[@]}"; do f="${e%%:*}"; k="${e#*:}"; TO="$(pin TO_PINS.md5 "$f")"; S="$ROOT/$f.s1087"
  FROM="$(pin FROM_PINS.md5 "$f")"; [ "$FROM" != "absent" ] && \cp -p "$ROOT/$f" "$ROOT/$f.bak_S1087_${FROM:0:8}"
  { cat "$KDIR/$k" > "$S" && chmod 644 "$S" && [ "$(m5 "$S")" = "$TO" ]; } || restore "staging $k"
  mv -f "$S" "$ROOT/$f" || restore "the rename of $k"; [ "$(m5 "$ROOT/$f")" = "$TO" ] || restore "the read back of $k"; done
awk -v o="$CRON_OLD" -v n="$CRON_NEW" '$0==o{print n; next}{print}' "$SCR/crontab.before" > "$SCR/crontab.want"
CRON_CHANGED=1; "$CRONTAB" - < "$SCR/crontab.want" || restore "the crontab could not be written"
[ "$(cron_has "$CRON_NEW")" = 1 ] && [ "$(cron_has "$CRON_OLD")" = 0 ] || restore "the crontab line did not read back"
[ "$("$CRONTAB" -l | wc -l)" = "$(wc -l < "$SCR/crontab.before")" ] || restore "the crontab line count changed"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
say "[4/6] item_name.py . spine_build.py . data_doctor.py placed and read back (baks .bak_S1087_*); the # S331_SPINE line now joins before each build"
SH=$(cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 300 "$VPY" -W ignore -B item_name.py show 2>&1 | head -1)
case "$SH" in "S1087 item_name: keys "*) ;; *) restore "the first read on the live spine ($SH)";; esac
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
say "[5/6] his three answers kept; the live spine read: ${SH#S1087 item_name: }"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). The next 10-minute spine run joins and builds. Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1087.sh"
