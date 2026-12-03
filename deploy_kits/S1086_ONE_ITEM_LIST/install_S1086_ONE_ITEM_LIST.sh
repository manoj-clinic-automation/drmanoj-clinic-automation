#!/bin/bash
# =============================================================================
#  install_S1086_ONE_ITEM_LIST.sh · kit S1086 (03-Dec-2026, Sanjeevni session 604) · the owner's "go" 02-Dec 19:46 IST on the consolidation
#  plan (D1232) -- STEP 2, ONE ITEM LIST:
#   NEW /root/finance/rename_auto.py   : a rename done in Marg, read from Marg's own closings (an old name gone, a new name with the same words,
#                                        one to one, the old one counted) is joined by itself in the rename memory -- audited, undoable
#   /root/finance/spine/spine_build.py : a size family is counted after the rules' families (KNEE IMMOBILISER UNISON M splits with L / XL)
#   /root/finance/stock_record.py      : a gone name at nothing (counted 0, Marg 0, no partner) is no longer a Stock check row
#   /root/finance/item_ledger.py       : a gone name reads "not in Marg since dd-mm -- renamed into ..." with links, no figure; a split size
#                                        one line about its family's history; the search figure from the stock of record
#   /root/finance/data_doctor.py       : G5 asks the ledger's own list
#   + one crontab line (# S1086_RENAME_AUTO) every 10 minutes 08-23 IST at :05, before the spine's build
#  clinic-finance restarted (the ledger page). [5/6] joins the live renames, rebuilds the spine and the stock record once, and runs the nightly
#  check: ghost rows, double rows, ledger ghosts and unrowed names must all read 0, else everything is put back.
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1086kit && \cp -rp /root/deploy/repo/deploy_kits/S1086_ONE_ITEM_LIST /tmp/s1086kit && bash /tmp/s1086kit/install_S1086_ONE_ITEM_LIST.sh
#  (DRY=1 before bash: every gate and the walk on a copy; NOTHING written.)
# =============================================================================
set -u
KIT="S1086_ONE_ITEM_LIST"; TAG="# S1086_RENAME_AUTO"
KDIR="$(cd "$(dirname "$0")" && pwd)"
VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; CRONTAB="${CRONTAB:-crontab}"
FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"; LIVE_SPINE="${LIVE_SPINE:-$ROOT/finance/spine/spine.db}"; READINGS="${READINGS:-$ROOT/finance/spine/readings}"
FILES=("finance/rename_auto.py NEW" "finance/spine/spine_build.py e981723d" "finance/stock_record.py eecd6dbb" "finance/item_ledger.py 4a485ccd" "finance/data_doctor.py 7a1caae8")
CLINE="5-55/10 8-23 * * * [ -e $ROOT/finance/_off/ALL_OFF ] || (cd $ROOT/finance && flock -n /tmp/s1086_rename.lock $VPY -B rename_auto.py run >> $ROOT/finance/spine/rename_auto.log 2>&1) $TAG"
WALK_MIN="${WALK_MIN:-17}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1086_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; CRON_CHANGED=0; LIVE_DONE=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
p8() { m5 "$1" | cut -c1-8; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
kf() { echo "$KDIR/$(basename "$1")"; }
say() { echo "$@"; }
cron_n() { "$CRONTAB" -l 2>/dev/null | grep -c -F -- "$TAG"; }
cron_has() { "$CRONTAB" -l 2>/dev/null | grep -q -x -F -- "$CLINE"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$FIN_PORT$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1086"; }
on_exit() { for e in "${FILES[@]}"; do rm -f "$(stg "${e%% *}")"; done; release_lock; rm -rf "${SCR:?}"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
py() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 1500 "$VPY" -u -W ignore -B "$@" 2>&1); }
live_rebuild() {   # the spine and the stock record rebuilt from the files in place (the cron's own commands, under their locks)
  if [ -n "${LIVE_CMD:-}" ]; then $LIVE_CMD rebuild; return $?; fi
  (cd "$ROOT/finance/spine" && TZ=Asia/Kolkata flock -w 900 /tmp/spine.lock "$VPY" -B spine_build.py --readings readings --out spine.db --finance-db "$LIVE_DB" >> "$ROOT/finance/spine/spine.log" 2>&1); local rc=$?
  (cd "$ROOT/finance" && FINANCE_DB="$LIVE_DB" SHARED_LIB_DIR="$ROOT/shared" TZ=Asia/Kolkata flock -w 600 /tmp/stock_record.lock "$VPY" -B stock_record.py --build --force >> "$ROOT/finance/stock_record.log" 2>&1)
  return $rc; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  if [ "$LIVE_DONE" = 1 ]; then (cd "$ROOT/finance" && TZ=Asia/Kolkata "$VPY" -B rename_auto.py undo all 2>&1 | tail -1); fi
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; f="$ROOT/$n"
    if [ "$fr" = NEW ]; then rm -f "$f"; else b="$f.bak_S1086_${fr:0:8}"; [ -f "$b" ] && \cp -p "$b" "$f"; fi; done
  [ "$CRON_CHANGED" = 1 ] && "$CRONTAB" - < "$SCR/crontab.before" && say "   the crontab is back as it was"
  "$SYSTEMCTL" restart "$FSVC" || true
  if [ "$LIVE_DONE" = 1 ]; then live_rebuild; say "   the spine and the stock record rebuilt from the old files (rc $?)"; fi
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; say "   $n $( [ -f "$ROOT/$n" ] && p8 "$ROOT/$n" || echo absent) (expected ${fr:0:8})"; done
  say "   restarted: finance $(wait200 "$FIN_PORT" /finance/healthz); crontab $TAG lines: $(cron_n). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { py -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null; [ -s "$2" ]; }
walkok() { local r; r=$(echo "$1" | tail -1); case "$r" in "S1086 walk "*) a=${r#S1086 walk }; a=${a%% *}; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ];; *) false;; esac; }
layout() { local d="$1"; mkdir -p "$d/finance/finance_ui" "$d/finance/spine"
  \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.html "$ROOT"/finance/*.json "$ROOT"/finance/*.sql "$d/finance/" 2>/dev/null
  \cp -p "$ROOT"/finance/finance_ui/*.html "$d/finance/finance_ui/" 2>/dev/null; \cp -p "$ROOT"/shared/*.py "$d/finance/" 2>/dev/null
  \cp -p "$ROOT"/finance/spine/*.py "$ROOT"/finance/spine/*.json "$d/finance/spine/" 2>/dev/null; }
walk() { if [ -n "${WALK_CMD:-}" ]; then $WALK_CMD "$@"; else (cd "$1" && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 1500 "$VPY" -u -W ignore -B "$KDIR/walk_s1086.py" "$@" 2>&1); fi; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
[ -f "$KDIR/SHELVED.txt" ] && { say "!! $KIT is SHELVED (S604, D1238) - never to be installed. Nothing done."; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
ALL=1
for e in "${FILES[@]}"; do n="${e%% *}"; to="$(to_of "$n")"
  [ -n "$to" ] && [ "$(m5 "$(kf "$n")")" = "$to" ] || { say "!! [1/6] the kit's $(basename "$n") is not at its TO pin - nothing installed"; exit 1; }
  [ "$(m5 "$ROOT/$n")" = "$to" ] || ALL=0; done
if [ "$ALL" = 1 ] && [ "$(cron_n)" = 1 ] && cron_has; then say "$KIT: ALREADY INSTALLED - every file is at the new version and the crontab line is there."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"
  if [ "$fr" = NEW ]; then [ ! -e "$ROOT/$n" ] || stop "!! [2/6] $ROOT/$n already exists ($(p8 "$ROOT/$n")) - STOP, nothing installed. Tell Claude."
  else [ "$(p8 "$ROOT/$n")" = "${fr:0:8}" ] || stop "!! [2/6] $ROOT/$n is $(p8 "$ROOT/$n"), expected ${fr:0:8} - changed after this kit was built. STOP, nothing installed. Tell Claude."; fi; done
for f in rename_auto.py spine_build.py stock_record.py item_ledger.py data_doctor.py walk_s1086.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$VPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $VPY - nothing installed"; done
[ -s "$LIVE_DB" ] || stop "!! [2/6] the database ($LIVE_DB) is not there - nothing installed. Tell Claude."
[ -s "$LIVE_SPINE" ] && [ -d "$READINGS" ] || stop "!! [2/6] the spine ($LIVE_SPINE) or its readings ($READINGS) are not there - nothing installed. Tell Claude."
"$CRONTAB" -l > "$SCR/crontab.before" 2>/dev/null && [ -s "$SCR/crontab.before" ] || stop "!! [2/6] root's crontab could not be read - it is never edited from a bad read. Nothing installed."
[ "$(cron_n)" = 0 ] || stop "!! [2/6] the crontab already carries $TAG - nothing installed. Tell Claude."
say "[2/6] four files at their FROM pins, rename_auto.py new; the kit compiles; the spine, its readings and the crontab read"
# [3/6] the walk on a COPY of the live database: joins, the spine rebuilt from the live readings, the stock record, the nightly check; the control
layout "$SCR/new"; layout "$SCR/old"
for e in "${FILES[@]}"; do n="${e%% *}"; \cp -p "$(kf "$n")" "$SCR/new/$n" || stop "!! [3/6] could not lay out the walk - nothing installed"; done
copydb "$LIVE_DB" "$SCR/copyW.db" && copydb "$LIVE_DB" "$SCR/copyC.db" || stop "!! [3/6] could not take a copy of the database - nothing installed"
mkdir -p "$SCR/w" "$SCR/c"
W1=$(walk "$SCR/new/finance" "$SCR/copyW.db" "$READINGS" "$LIVE_SPINE" "$SCR/w" "$SCR/old/finance"); R1=$(echo "$W1" | tail -1)
walkok "$W1" || { echo "$W1" | grep -E "^RED|Error" | head -8 | cut -c1-220; stop "!! [3/6] the walk: $R1 - nothing installed"; }
W0=$(walk "$SCR/old/finance" "$SCR/copyC.db" "$READINGS" "$LIVE_SPINE" "$SCR/c" --control | tail -1)
case "$W0" in "CONTROL: "*" went red as they must") ;; *) stop "!! [3/6] the control on the live files: $W0 - nothing installed";; esac
echo "$W1" | grep -E "^(CHANGE|NOTE)" | cut -c1-200
rm -rf "$SCR"/copy?.db "$SCR/w" "$SCR/c"
say "[3/6] the walk on a copy of the live database: $R1; the control: $W0"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
f0=$(hz "$FIN_PORT" /finance/healthz); [ "$f0" = 200 ] || stop "!! [4/6] before the install finance healthz $f0 - nothing installed"
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; [ "$fr" = NEW ] && continue; b="$ROOT/$n.bak_S1086_${fr:0:8}"
  { \cp -p "$ROOT/$n" "$b" && [ "$(p8 "$b")" = "${fr:0:8}" ]; } || stop "!! [4/6] could not write the backup of $n - nothing placed"; done
REF="$ROOT/finance/stock_record.py"
for e in "${FILES[@]}"; do n="${e%% *}"; S="$(stg "$n")"; f="$ROOT/$n"; [ -f "$f" ] || f="$REF"
  { cat "$(kf "$n")" > "$S" && chmod --reference="$f" "$S" 2>/dev/null; chown --reference="$f" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
PLACING=1
for e in "${FILES[@]}"; do n="${e%% *}"; mv -f "$(stg "$n")" "$ROOT/$n" || restore "the rename of $n"
  [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
{ cat "$SCR/crontab.before"; echo "$CLINE"; } > "$SCR/crontab.want"
CRON_CHANGED=1; "$CRONTAB" - < "$SCR/crontab.want" || restore "the crontab could not be written"
[ "$(cron_n)" = 1 ] && cron_has || restore "the crontab line did not read back"
T0=$(date +%s); "$SYSTEMCTL" restart "$FSVC" || restore "the restart of $FSVC"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200 "$FIN_PORT" /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
for u in /finance/sanjeevni/ledger /finance/stockcheck/ /finance/approvals; do d=$(door "$u"); case "$d" in 404|000|5*) restore "$u answered $d";; esac; done
TK=$(cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$VPY" -W ignore -B -c "
import rename_auto as R, item_ledger as L, stock_record as S, data_doctor as D
print('S1086 modules ok', R.KIT, L.KIT_S1086, S.KIT_S1086, D.KIT_S1086, callable(L.gone))" 2>&1 | tail -1)
[ "$TK" = "S1086 modules ok S1086_ONE_ITEM_LIST S1086_ONE_ITEM_LIST S1086_ONE_ITEM_LIST S1086_ONE_ITEM_LIST True" ] || restore "the modules do not load ($TK)"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "S1086|Traceback" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/6] five files placed and read back; the crontab line $TAG in (every 10 minutes 08-23 IST at :05); $FSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c1, the doors answer, the modules load, the log clean"
# [5/6] the live joins, the spine and the stock record rebuilt once, the nightly check must read 0
LIVE_DONE=1
if [ -n "${LIVE_CMD:-}" ]; then J=$($LIVE_CMD join); else J=$(cd "$ROOT/finance" && TZ=Asia/Kolkata timeout 300 "$VPY" -B rename_auto.py run 2>&1); fi
echo "$J" | grep -E "^  " | cut -c1-160
J1=$(echo "$J" | tail -1); case "$J1" in *"rename_auto "*": run "*) ;; *) restore "the live join ($J1)";; esac
live_rebuild || restore "the spine's build on the live readings (its gate) -- the last good spine stays in place"
if [ -n "${LIVE_CMD:-}" ]; then D=$($LIVE_CMD doctor); else D=$(cd "$ROOT/finance" && TZ=Asia/Kolkata timeout 600 "$VPY" -W ignore -B data_doctor.py run 2>&1 | tail -1); fi
case "$D" in *"S1085 doctor: run "*) ;; *) restore "the nightly check did not run ($D)";; esac
for c in GHOST_ROW DOUBLE_ROW LEDGER_GHOST UNROWED CHECK_FAILED; do echo "$D" | grep -q "\"$c\"" && restore "the nightly check still finds $c: ${D#* S1085 doctor: }"; done
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
say "[5/6] live: ${J1#* rename_auto }; the spine and the stock record rebuilt; the nightly check: ${D#* S1085 doctor: }"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Backups: *.bak_S1086_*. Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1086.sh"
