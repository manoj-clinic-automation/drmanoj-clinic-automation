#!/bin/bash
# =============================================================================
#  install_S986_EXPORT_PUSHES.sh · kit S986 (29-Nov-2026, Sanjeevni session 550) · D1114: THE MONTHLY-EXPORT PUSHES (kit C of S543_BATCH_SWAP_DESIGN)
#  The owner's three monthly Marg exports (Batch Stock, category-wise and salt-wise item lists) each tell his phone what became of
#  them the minute the door files them -- received / whole shop / FILTERED / REFUSED -- and once when the month's set is in; the
#  Expiry watch page carries the box "This month's exports".
#   NEW /root/finance/monthly_exports.py           : the watcher (reads mi_file, the archived Batch Stock, the spine's closing;
#                                                    writes only monthly_export_seen / monthly_export_month and the audit line)
#   /root/finance/expiry_watch.py      38805560   : the box on the page (fail-soft)
#   the crontab: one line # S986_EXPORT_PUSHES (every minute 07:00-22:59 IST)
#  The first run marks every export already filed as seen -- NO push for history.
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s986kit && \cp -rp /root/deploy/repo/deploy_kits/S986_EXPORT_PUSHES /tmp/s986kit && bash /tmp/s986kit/install_S986_EXPORT_PUSHES.sh
#  (DRY=1 before bash: every gate, the walks and the proof on copies; NOTHING written.)
# =============================================================================
set -u
KIT="S986_EXPORT_PUSHES"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; REPO_KITS="${REPO_KITS:-/root/deploy/repo/deploy_kits}"
FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; CRONTAB="${CRONTAB:-crontab}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"; ARCH="${ARCH:-$ROOT/marg_ingest/archive}"; SPINE="${SPINE:-$ROOT/finance/spine/spine.db}"
FILES=("finance/expiry_watch.py 38805560113708bf7cf9928bfa0b02cf")
NEWF="finance/monthly_exports.py"
READS=("finance/order_rules.py 21e7cbee" "finance/batch_swap.py c2ae0531" "finance/export_watch.py 33d6d71e")
CRON_LINE='* 7-22 * * * [ -e /root/finance/_off/ALL_OFF ] || (cd /root/finance && flock -n /tmp/s986_exports.lock /root/wa/venv/bin/python3 -B monthly_exports.py tick >> /root/finance/spine/monthly_exports.log 2>&1) # S986_EXPORT_PUSHES the monthly-export pushes (IST)'
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s986_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; CRON_DONE=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
kf() { echo "$KDIR/$(basename "$1")"; }
say() { echo "$@"; }
fhz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD /finance/healthz; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$FIN_PORT/finance/healthz"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$FIN_PORT$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(fhz); [ "$h" = 200 ] && break; done; echo "$h"; }
cron_has() { "$CRONTAB" -l 2>/dev/null | grep -q '# S986_EXPORT_PUSHES'; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { for e in "${FILES[@]}" "$NEWF x"; do n="${e%% *}"; rm -f "$ROOT/$(dirname "$n")/.$(basename "$n").s986"; done; release_lock; rm -rf "${SCR:?}"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
py() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" ORDER_PUSH_STUB="$SCR/push_stub.jsonl" timeout 600 "$VPY" -u -W ignore -B "$@" 2>&1); }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  [ "$CRON_DONE" = 1 ] && { "$CRONTAB" -l 2>/dev/null | grep -v '# S986_EXPORT_PUSHES' | "$CRONTAB" -; }
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; f="$ROOT/$n"; b="$f.bak_S986_${fr:0:8}"; [ -f "$b" ] && \cp -p "$b" "$f"; done
  [ -f "$ROOT/$NEWF" ] && mv -f "$ROOT/$NEWF" "$ROOT/$NEWF.removed_S986_$STAMP"
  [ "${SEEDED:-0}" = 1 ] && "$VPY" -B -c "
import sqlite3,sys; c=sqlite3.connect(sys.argv[1], timeout=60)
for t in ('monthly_export_seen','monthly_export_month','monthly_export_meta'):
    if c.execute(\"SELECT 1 FROM sqlite_master WHERE type='table' AND name=?\", (t,)).fetchone(): c.execute('ALTER TABLE %s RENAME TO %s_removed_S986_%s' % (t, t, sys.argv[2]))
c.commit()" "$LIVE_DB" "$STAMP" && say "   its tables set aside (a later install makes its first run again)"
  "$SYSTEMCTL" restart "$FSVC" || true
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; say "   $n $(m5 "$ROOT/$n" | cut -c1-8) (expected ${fr:0:8})"; done
  say "   monthly_exports.py moved aside; the crontab line $(cron_has && echo STILL THERE || echo out); its tables $([ "${SEEDED:-0}" = 1 ] && echo "set aside (see the line above)" || echo "stay (nothing reads them)")"
  say "   $FSVC restarted, finance healthz $(wait200). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { py -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null; [ -s "$2" ]; }
walkok() { local r; r=$(echo "$1" | tail -1); case "$r" in "WALK "*) a=${r#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge 35 ];; *) false;; esac; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
ALL=1
for e in "${FILES[@]}" "$NEWF x"; do n="${e%% *}"; to="$(to_of "$n")"
  [ -n "$to" ] && [ "$(m5 "$(kf "$n")")" = "$to" ] || { say "!! [1/6] the kit's $(basename "$n") is not at its TO pin - nothing installed"; exit 1; }
  [ "$(m5 "$ROOT/$n")" = "$to" ] || ALL=0; done
cron_has || ALL=0
if [ "$ALL" = 1 ]; then say "$KIT: ALREADY INSTALLED - both files are at the new version and the crontab line is in."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"
  [ "$(m5 "$ROOT/$n")" = "$fr" ] || stop "!! [2/6] $ROOT/$n is $(m5 "$ROOT/$n" | cut -c1-8), expected ${fr:0:8} - changed after this kit was built. STOP, nothing installed. Tell Claude."; done
[ ! -e "$ROOT/$NEWF" ] || stop "!! [2/6] $ROOT/$NEWF already exists - STOP, nothing installed. Tell Claude."
for r in "${READS[@]}"; do n="${r% *}"; p="${r#* }"; [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] || stop "!! [2/6] $ROOT/$n is not at $p - STOP, nothing installed. Tell Claude."; done
cron_has && stop "!! [2/6] a # S986_EXPORT_PUSHES line is already in the crontab - STOP, nothing installed. Tell Claude."
"$CRONTAB" -l >/dev/null 2>&1 || stop "!! [2/6] the crontab cannot be read - nothing installed"
for p in "$APY" "$VPY"; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$p" -W ignore -m py_compile "$KDIR"/*.py || stop "!! [2/6] a file does not compile on $p - nothing installed"; done
[ -d "$ARCH/BATCH_STOCK" ] && [ -s "$SPINE" ] || stop "!! [2/6] the archive ($ARCH/BATCH_STOCK) or the spine ($SPINE) is not there - nothing installed. Tell Claude."
say "[2/6] expiry_watch.py at its FROM pin, monthly_exports.py new; order_rules / batch_swap / export_watch (S240's, untouched) at their pins; the crontab readable; the kit compiles on both pythons"
# [3/6] the walk on a COPY of the live database and spine (twice), the control red on the live files, S979's walk the same, the page the same
for side in new old; do mkdir -p "$SCR/$side/spine"
  \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.html "$ROOT"/finance/*.json "$ROOT"/finance/*.sql "$SCR/$side/" 2>/dev/null; \cp -p "$ROOT"/shared/*.py "$SCR/$side/" 2>/dev/null
  \cp -p "$ROOT"/finance/spine/*.py "$ROOT"/finance/spine/*.json "$SCR/$side/spine/" 2>/dev/null; done
for e in "${FILES[@]}" "$NEWF x"; do \cp -p "$(kf "${e%% *}")" "$SCR/new/" || stop "!! [3/6] could not lay out the walk - nothing installed"; done
copydb "$LIVE_DB" "$SCR/copyW.db" && copydb "$SPINE" "$SCR/spine.db" || stop "!! [3/6] could not take a copy of the database or the spine - nothing installed"
W1=$(py "$KDIR/walk_s986.py" "$SCR/new" "$SCR/copyW.db" "$ARCH" "$SCR/spine.db"); R1=$(echo "$W1" | tail -1)
walkok "$W1" || { echo "$W1" | grep -E "^FAIL|Error" | head -5 | cut -c1-200; stop "!! [3/6] the walk: $R1 - nothing installed"; }
W2=$(py "$KDIR/walk_s986.py" "$SCR/new" "$SCR/copyW.db" "$ARCH" "$SCR/spine.db"); [ "$(echo "$W2" | tail -1)" = "$R1" ] || stop "!! [3/6] the walk a second time: $(echo "$W2" | tail -1) - nothing installed"
W0=$(py "$KDIR/walk_s986.py" "$SCR/old" "$SCR/copyW.db" "$ARCH" "$SCR/spine.db")
echo "$W0" | grep -q "^FAIL  A1 " || stop "!! [3/6] the control on the live files did not go red ($(echo "$W0" | tail -1)) - nothing installed"
wp="$REPO_KITS/S979_BATCH_SWAP/walk_s979.py"; [ -f "$wp" ] || stop "!! [3/6] the earlier walk $wp is missing - nothing installed"
o1=$(py "$wp" "$SCR/old" | tail -1); o2=$(py "$wp" "$SCR/new" | tail -1)
[ "$o1" = "$o2" ] || stop "!! [3/6] S979's walk answers differently on the new files ($o1 / $o2) - nothing installed"
RA=$(py "$KDIR/live_s986.py" run "$SCR/old" "$SCR/copyW.db" "$ARCH" "$SCR/spine.db" "$SCR/pa.html" | tail -1)
RB=$(py "$KDIR/live_s986.py" run "$SCR/new" "$SCR/copyW.db" "$ARCH" "$SCR/spine.db" "$SCR/pb.html" | tail -1)
LS=$(py "$KDIR/live_s986.py" compare "$SCR/pa.html" "$SCR/pb.html" | tail -1)
case "$RA $RB" in "RUN ok=1 "*"RUN ok=1 "*) ;; *) stop "!! [3/6] the page on a copy did not draw ($RA / $RB) - nothing installed";; esac
case "$LS" in "LIVE-SHAPE same=True box=1 "*) ;; *) stop "!! [3/6] the page differs beyond the box ($LS) - nothing installed";; esac
[ -s "$SCR/push_stub.jsonl" ] && grep -qv '"user": "manoj"' "$SCR/push_stub.jsonl" && stop "!! [3/6] a run on a copy pushed to someone other than the owner - nothing installed"
rm -f "$SCR"/copy?.db
say "[3/6] the walk on a copy of the live database: $R1, twice; the control red on the live files; S979's walk the same ($o2); the page as before but the box ($LS)"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walks and the copies green; NOTHING written"; exit 0; fi
f0=$(fhz); [ "$f0" = 200 ] || stop "!! [4/6] finance healthz $f0 before the install - nothing installed"
"$CRONTAB" -l > "$ROOT/deploy/crontab.bak_S986_$STAMP" 2>/dev/null && [ -s "$ROOT/deploy/crontab.bak_S986_$STAMP" ] || stop "!! [4/6] could not back up the crontab - nothing placed"
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; b="$ROOT/$n.bak_S986_${fr:0:8}"
  { \cp -p "$ROOT/$n" "$b" && [ "$(m5 "$b")" = "$fr" ]; } || stop "!! [4/6] could not write the backup of $n - nothing placed"; done
for e in "${FILES[@]}" "$NEWF x"; do n="${e%% *}"; S="$ROOT/$(dirname "$n")/.$(basename "$n").s986"; f="$ROOT/$n"; ref="$f"; [ -e "$f" ] || ref="$ROOT/finance/expiry_watch.py"
  { cat "$(kf "$n")" > "$S" && chmod --reference="$ref" "$S" 2>/dev/null; chown --reference="$ref" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
PLACING=1
for e in "$NEWF x" "${FILES[@]}"; do n="${e%% *}"; mv -f "$ROOT/$(dirname "$n")/.$(basename "$n").s986" "$ROOT/$n" || restore "the rename of $n"
  [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
T0=$(date +%s); "$SYSTEMCTL" restart "$FSVC" || restore "restart $FSVC"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
for u in /finance/sanjeevni/expiry /finance/stockmatch/api/healthz; do d=$(door "$u"); case "$d" in 404|000|5*) restore "$u answers $d";; esac; done
TK=$(cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$VPY" -W ignore -B -c "
import monthly_exports as X, expiry_watch as E; print('S986 modules ok', X.KIT, E.KIT_S986)" 2>&1 | tail -1)
[ "$TK" = "S986 modules ok S986_EXPORT_PUSHES S986_EXPORT_PUSHES" ] || restore "the modules do not load ($TK)"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "expiry_watch\.py|monthly_exports|not mounted" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/6] both files placed and read back; $FSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), finance healthz $c1, the page answers, the modules load, the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
SEEDED=0
# [5/6] the first run on the live database (it only marks what is already filed -- no push), then the crontab line
FR=$(cd "$ROOT/finance" && FINANCE_DB="$LIVE_DB" MARG_INGEST="$(dirname "$ARCH")" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 300 "$VPY" -W ignore -B monthly_exports.py tick 2>&1 | tail -1)
case "$FR" in *"seeded:"*) SEEDED=1;; *) restore "the first run did not seed ($FR)";; esac
MS=$(cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 60 "$VPY" -W ignore -B -c "
import sqlite3, monthly_exports as X
c=sqlite3.connect('file:$LIVE_DB?mode=ro', uri=True); c.row_factory=sqlite3.Row
ym=X.now_ist().strftime('%Y-%m'); st, done = X.month_state(c, ym)
print('%s: %d of 3 in (%s)%s' % (X.month_name(ym), sum(1 for t,_ in X.TYPES if st[t]['good']), ', '.join('%s %s' % (n.split()[0], (st[t]['newest']['judged'] if st[t]['newest'] else 'none')) for t,n in X.TYPES), ' -- the month told as already complete, no push' if done else ''))" 2>&1 | tail -1)
{ "$CRONTAB" -l 2>/dev/null | sed -e '$a\'; echo "$CRON_LINE"; } | "$CRONTAB" - && CRON_DONE=1 && cron_has || restore "the crontab line"   # F-1744: a last line with no newline
[ "${REHEARSE_RED_AT:-}" = 6 ] && restore "rehearsal: a forced red after the first run"
say "[5/6] $(echo "$FR" | cut -c1-160); $MS; the crontab line in (# S986_EXPORT_PUSHES, every minute 07:00-22:59)"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Backups: *.bak_S986_* · $ROOT/deploy/crontab.bak_S986_$STAMP. Undo: bash $KDIR/undo_s986.sh"
