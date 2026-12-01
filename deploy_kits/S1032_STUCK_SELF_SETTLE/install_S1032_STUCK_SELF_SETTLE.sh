#!/bin/bash
# =============================================================================
#  install_S1032_STUCK_SELF_SETTLE.sh · kit S1032 (01-Dec-2026, the parent's session 584) · D1196 -- A STUCK X-RAY FILING SETTLES ITSELF
#  (his words 08:33-08:37: "a flow like clinic-doctor ... it finds, settles, and if some intervention is needed then that flow is triggered").
#   /root/finance/xray_settle.py        NEW      : every 30 minutes looks in Drive (read only) for each stuck filing: the copy found = filed
#                                                  through xray_done (name + md5); still in X-ray upload = the owner; parked = the owner;
#                                                  gone = only then Shavez's red item (step 4: make it again from the X-ray PC)
#   /root/finance/records.py            8acfc3fe : one appended block -- the outcome on the item; Shavez sees only 'nowhere'; the plan call
#                                                  writes xray_mailbox.stamp; drive_folders / drive_meta
#   /root/finance/records_drive.py      83a7171f : two read-only commands, folders and meta (scope drive.readonly unchanged)
#   /root/finance/freshness_legs.json   3f58fdaa : + two health legs: "x-ray filing run (mailbox)" (no plan call for 90 minutes) and
#                                                  "x-ray stuck-filing check" (no good settle run for 9 hours, or the newest failed)
#   + one crontab line (# S1032_XRAY_SETTLE): xray_settle.py --run every 30 minutes 07:00-22:30 IST, behind ALL_OFF, under flock
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1032kit && \cp -rp /root/deploy/repo/deploy_kits/S1032_STUCK_SELF_SETTLE /tmp/s1032kit && bash /tmp/s1032kit/install_S1032_STUCK_SELF_SETTLE.sh
#  (DRY=1 before bash: every gate, the walk and the control on copies; NOTHING written.)
# =============================================================================
set -u
KIT="S1032_STUCK_SELF_SETTLE"
KDIR="$(cd "$(dirname "$0")" && pwd)"
VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; CRONTAB="${CRONTAB:-crontab}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
FILES=("finance/records.py 8acfc3fe94de96089a6e08fb533f9bf8"
       "finance/records_drive.py 83a7171fb2e2bd8022613383641e4821"
       "finance/freshness_legs.json 3f58fdaa55aa31fb2dfdf485d4313ba7")
NEWF="finance/xray_settle.py"
TAG="# S1032_XRAY_SETTLE"
XSTATE="$ROOT/finance/xray_settle.state.json"
CLINE="*/30 7-22 * * * [ -e $ROOT/finance/_off/ALL_OFF ] || TZ=Asia/Kolkata FINANCE_DB=$LIVE_DB XS_STATE=$XSTATE /usr/bin/flock -n $ROOT/finance/.xray_settle.lock $VPY -B $ROOT/finance/xray_settle.py --run >> $ROOT/finance/logs/xray_settle.log 2>&1 $TAG"
WALK_MIN="${WALK_MIN:-24}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1032_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; CRON_CHANGED=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
p8() { m5 "$1" | cut -c1-8; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
kf() { echo "$KDIR/to/$(basename "$1")"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$FIN_PORT$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1032"; }
cron_n() { "$CRONTAB" -l 2>/dev/null | grep -c -F -- "$TAG"; }
cron_has() { "$CRONTAB" -l 2>/dev/null | grep -q -x -F -- "$CLINE"; }
on_exit() { for e in "${FILES[@]}" "$NEWF x"; do rm -f "$(stg "${e%% *}")"; done; release_lock; rm -rf "${SCR:?}"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
py() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 600 "$VPY" -u -W ignore -B "$@" 2>&1); }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; f="$ROOT/$n"; b="$f.bak_S1032_${fr:0:8}"; [ -f "$b" ] && \cp -p "$b" "$f"; done
  [ -f "$ROOT/$NEWF" ] && mv -f "$ROOT/$NEWF" "$ROOT/$NEWF.undone_S1032_$STAMP"
  if [ "$CRON_CHANGED" = 1 ]; then "$CRONTAB" - < "$SCR/crontab.before" && say "   the crontab is back as it was"; fi
  "$SYSTEMCTL" restart "$FSVC" || true
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; say "   $n $(p8 "$ROOT/$n") (expected ${fr:0:8})"; done
  say "   $NEWF taken out; restarted: finance $(wait200 "$FIN_PORT" /finance/healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { py -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null; [ -s "$2" ]; }
walkok() { local r; r=$(echo "$1" | tail -1); case "$r" in "RESULT "*" GREEN") a=${r#RESULT }; a=${a% GREEN}; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ];; *) false;; esac; }
layout() { local d="$1"; mkdir -p "$d"; \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/freshness_legs.json "$d/" 2>/dev/null; \cp -p "$ROOT"/shared/*.py "$d/" 2>/dev/null; }
legs() { (cd /tmp && PYTHONDONTWRITEBYTECODE=1 timeout 60 "$VPY" -B -c 'import sys
sys.path.insert(0, sys.argv[1])
import freshness as F
L = F.load_legs(sys.argv[2], {})
bad = [l["name"] for l in L if l.get("bad")]
print(("LEGS BAD %s" % bad) if bad else ("LEGS OK %d" % len(L)))' "$ROOT/finance" "$1" 2>&1 | tail -1); }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
ALL=1
for e in "${FILES[@]}" "$NEWF x"; do n="${e%% *}"; to="$(to_of "$n")"
  [ -n "$to" ] && [ "$(m5 "$(kf "$n")")" = "$to" ] || { say "!! [1/6] the kit's $(basename "$n") is not at its TO pin - nothing installed"; exit 1; }
  [ "$(m5 "$ROOT/$n")" = "$to" ] || ALL=0; done
if [ "$ALL" = 1 ] && [ "$(cron_n)" = 1 ] && cron_has; then say "$KIT: ALREADY INSTALLED - every file is at the new version and the crontab line is there."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"
  [ "$(m5 "$ROOT/$n")" = "$fr" ] || stop "!! [2/6] $ROOT/$n is $(p8 "$ROOT/$n"), expected ${fr:0:8} - changed after this kit was built. STOP, nothing installed. Tell Claude."; done
[ -e "$ROOT/$NEWF" ] && [ "$(m5 "$ROOT/$NEWF")" != "$(to_of "$NEWF")" ] && stop "!! [2/6] $ROOT/$NEWF is already there and is not this kit's - STOP, nothing installed. Tell Claude."
for f in to/records.py to/records_drive.py to/xray_settle.py walk_s1032.py make_s1032.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$VPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $VPY - nothing installed"; done
LF=$(legs "$ROOT/finance/freshness_legs.json"); LT=$(legs "$KDIR/to/freshness_legs.json")
[ "$LT" = "LEGS OK $(( ${LF#LEGS OK } + 2 ))" ] || stop "!! [2/6] the live freshness.py does not read the new legs file as two more legs ($LF -> $LT) - nothing installed"
[ -s "$LIVE_DB" ] || stop "!! [2/6] the database ($LIVE_DB) is not there - nothing installed. Tell Claude."
"$CRONTAB" -l > "$SCR/crontab.before" 2>/dev/null && [ -s "$SCR/crontab.before" ] || stop "!! [2/6] root's crontab could not be read - it is never edited from a bad read. Nothing installed."
case "$(cron_n)" in 0|1) ;; *) stop "!! [2/6] the crontab carries $TAG more than once - nothing installed. Tell Claude.";; esac
say "[2/6] the three files at their FROM pins, xray_settle.py new; the kit compiles; the legs file reads ($LT); the crontab read"
# [3/6] remade from the live bytes = the kit; the walk on a COPY of the live database (twice, Drive from stub files); the control (red)
mkdir -p "$SCR/from" && for e in "${FILES[@]}"; do \cp -p "$ROOT/${e%% *}" "$SCR/from/"; done
MK=$(py "$KDIR/make_s1032.py" "$SCR/from" "$KDIR/blocks" "$SCR/remade") || { echo "$MK" | tail -2; stop "!! [3/6] make_s1032.py refused the live files - nothing installed"; }
for e in "${FILES[@]}"; do n="${e%% *}"; [ "$(m5 "$SCR/remade/$(basename "$n")")" = "$(to_of "$n")" ] || stop "!! [3/6] $(basename "$n") remade from the live bytes is not the kit's file - nothing installed"; done
layout "$SCR/new"; layout "$SCR/old"
for e in "${FILES[@]}" "$NEWF x"; do n="${e%% *}"; \cp -p "$(kf "$n")" "$SCR/new/$(basename "$n")" || stop "!! [3/6] could not lay out the walk - nothing installed"; done
copydb "$LIVE_DB" "$SCR/copyW.db" || stop "!! [3/6] could not take a copy of the database - nothing installed"; chmod 600 "$SCR/copyW.db"
\cp -p "$SCR/copyW.db" "$SCR/copyW2.db"; \cp -p "$SCR/copyW.db" "$SCR/copyW0.db"
W1=$(py "$KDIR/walk_s1032.py" "$SCR/new" "$SCR/copyW.db" "$SCR/stub1"); R1=$(echo "$W1" | tail -1)
walkok "$W1" || { echo "$W1" | grep -E "^FAIL|Error" | head -6 | cut -c1-200; stop "!! [3/6] the walk: $R1 - nothing installed"; }
W2=$(py "$KDIR/walk_s1032.py" "$SCR/new" "$SCR/copyW2.db" "$SCR/stub2"); [ "$(echo "$W2" | tail -1)" = "$R1" ] || stop "!! [3/6] the walk a second time: $(echo "$W2" | tail -1) - nothing installed"
W0=$(py "$KDIR/walk_s1032.py" "$SCR/old" "$SCR/copyW0.db" "$SCR/stub0"); { walkok "$W0" || ! echo "$W0" | grep -q "^FAIL W01"; } && stop "!! [3/6] the control on the live files did not go red at W01 - nothing installed"
rm -f "$SCR"/copyW*.db
say "[3/6] remade from the live bytes = the kit; the walk on a copy of the live database: $R1, twice (Drive from stub files, made-up pictures); the control red at W01"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
f0=$(hz "$FIN_PORT" /finance/healthz)
[ "$f0" = 200 ] || stop "!! [4/6] before the install finance healthz $f0 - nothing installed"
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; b="$ROOT/$n.bak_S1032_${fr:0:8}"
  { \cp -p "$ROOT/$n" "$b" && [ "$(m5 "$b")" = "$fr" ]; } || stop "!! [4/6] could not write the backup of $n - nothing placed"; done
for e in "${FILES[@]}" "$NEWF x"; do n="${e%% *}"; S="$(stg "$n")"; f="$ROOT/$n"; ref="$f"; [ -e "$ref" ] || ref="$ROOT/finance/records.py"
  { cat "$(kf "$n")" > "$S" && chmod --reference="$ref" "$S" 2>/dev/null; chown --reference="$ref" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
PLACING=1
for e in "${FILES[@]}" "$NEWF x"; do n="${e%% *}"; mv -f "$(stg "$n")" "$ROOT/$n" || restore "the rename of $n"
  [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
T0=$(date +%s); "$SYSTEMCTL" restart "$FSVC" || restore "the restart of $FSVC"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200 "$FIN_PORT" /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
# the finance gate answers 302 to every path not signed in (F-1688): a door is judged only by 404 / 000 / 5xx (F-1841)
for u in /finance/checks /finance/checks/api/mine /finance/checks/api/bar /finance/records/xray-check /finance/records/api/xray-plan; do
  d=$(door "$u"); case "$d" in 404|000|5*) restore "$u answered $d";; esac; done
TK=$(cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$VPY" -W ignore -B -c "
import records as R, xray_settle as X
print('S1032 modules ok', X.VERSION, callable(R.drive_meta), callable(R.drive_folders), R.S1032_OWNER_ONLY[1])" 2>&1 | tail -1)
[ "$TK" = "S1032 modules ok S1032 1 True True inbox" ] || restore "the modules do not load ($TK)"
[ "$(legs "$ROOT/finance/freshness_legs.json")" = "$LT" ] || restore "the placed legs file does not read ($LT expected)"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "S1032|records NOT mounted|Traceback" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
say "[4/6] three files placed and xray_settle.py added, all read back; $FSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c1, the doors answer, the modules load, the log clean"
# [5/6] the settle looks once on the live database and Drive WITHOUT writing (--dry, counts only); then the crontab line
mkdir -p "$ROOT/finance/logs"
DS=$(cd /tmp && FINANCE_DB="$LIVE_DB" XS_STATE="$SCR/xs.json" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 300 "$VPY" -W ignore -B "$ROOT/$NEWF" --dry 2>&1 | tail -1)
case "$DS" in *"S1032 xray_settle (dry): "*) ;; *) restore "the settle's dry look: $(echo "$DS" | cut -c1-120)";; esac
{ grep -v -F -- "$TAG" "$SCR/crontab.before"; echo "$CLINE"; } > "$SCR/crontab.want"
[ "$(grep -v -F -- "$TAG" "$SCR/crontab.before" | wc -l)" = "$(grep -v -F -- "$TAG" "$SCR/crontab.want" | wc -l)" ] || restore "the new crontab would lose a line"
CRON_CHANGED=1; "$CRONTAB" - < "$SCR/crontab.want" || restore "the crontab could not be written"
[ "$(cron_n)" = 1 ] && cron_has || restore "the crontab line did not read back"
[ "${REHEARSE_RED_AT:-}" = 6 ] && restore "rehearsal: a forced red at [6/6]"
say "[5/6] the settle's first look (dry, nothing written): ${DS#*: }; the crontab line $TAG in (every 30 min 07:00-22:30)"
PLACING=0
# the first real run now, as the cron line runs it (so the health leg has its state at once); a fault here is said, never restored:
# the files and the line are proven; the next half-hour run is the same run
if [ -e "$ROOT/finance/_off/ALL_OFF" ]; then FR="not run: ALL_OFF is on (the cron line waits for it too)"
else FR=$(cd /tmp && TZ=Asia/Kolkata FINANCE_DB="$LIVE_DB" XS_STATE="$XSTATE" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 300 /usr/bin/flock -n "$ROOT/finance/.xray_settle.lock" "$VPY" -W ignore -B "$ROOT/$NEWF" --run 2>&1 | tail -1); fi
say "      the first run: $(echo "${FR:-not run now: the lock is busy (a run is on)}" | cut -c1-160)"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Backups: *.bak_S1032_*; the crontab before: kept in this run only. Undo: bash $KDIR/undo_s1032.sh"
