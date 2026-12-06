#!/bin/bash
# =============================================================================
#  install_S1102_ORDER_DAY_WATCH.sh · kit S1102 (06-Dec-2026, Sanjeevni session 618) · S617_BUILD_SEQUENCE SJ-0 · F-1991
#  His word 00:40 06-Dec: "start building from next session" (the sequence FINAL; SJ-0 first).
#   NEW /root/finance/order_day_watch.py        : one reader -- "an order day (K-C due lines, not Sunday / holiday) with nothing recorded
#                                                  (no Marg sheet, no order)"; the 17:00 push to manoj + darpan; the read-only box
#   /root/finance/darpan_kal.py   (S1033 TO)    : one appended block -- the order tab's answer carries kc_hold (K-C's due list, read only)
#   /root/finance/darpan_kal.html (S1083 TO)    : one appended script -- the folded, read-only box at the top of Darpan's order tab
#   + one crontab line (# S1102_ORDER_DAY_WATCH) : 17:00 / 17:30 / ... 19:30 Mon-Sat; the first tick decides, once a day
#  finance.db: nothing written by the install (the tick makes its own table + four settings on its first run). Restarted: clinic-finance.
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1102kit && \cp -rp /root/deploy/repo/deploy_kits/S1102_ORDER_DAY_WATCH /tmp/s1102kit && bash /tmp/s1102kit/install_S1102_ORDER_DAY_WATCH.sh
#  (DRY=1 before bash: every gate, the walk and the control on a copy; NOTHING written.)
# =============================================================================
set -u
KIT="S1102_ORDER_DAY_WATCH"; TAG="# S1102_ORDER_DAY_WATCH"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; CRONTAB="${CRONTAB:-crontab}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVCS=(clinic-finance)
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
NEWF="finance/order_day_watch.py"
FILES=("finance/darpan_kal.py bc6224d6488e45b8dc380724bcefdf9b"
       "finance/darpan_kal.html ec2e458b51d7f8858270455edac587dd")
READS=("finance/order_kc.py 0d6bf216")
CL1='0,30 17-19 * * 1-6 [ -e /root/finance/_off/ALL_OFF ] || (cd /root/finance && TZ=Asia/Kolkata flock -n /tmp/s1102_watch.lock /root/wa/venv/bin/python3 -B order_day_watch.py tick >> /root/finance/spine/order_day_watch.log 2>&1) # S1102_ORDER_DAY_WATCH no order recorded on an order day -> 17:00 push (IST)'
WALK_MIN="${WALK_MIN:-15}"; CONTROL_MIN="${CONTROL_MIN:-10}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1102_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; CRON_CHANGED=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
kf() { echo "$KDIR/$(basename "$1")"; }
say() { echo "$@"; }
cron_n() { "$CRONTAB" -l 2>/dev/null | grep -c -F -- "$TAG"; }
cron_ok() { "$CRONTAB" -l 2>/dev/null | grep -q -x -F -- "$CL1"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else for s in "${SVCS[@]}"; do journalctl -u "$s" --since "@$T0" --no-pager 2>/dev/null; done; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1102"; }
on_exit() { for e in "${FILES[@]}"; do rm -f "$(stg "${e%% *}")"; done; rm -f "$(stg "$NEWF")"; release_lock; rm -rf "${SCR:?}"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
py() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 600 "$VPY" -u -W ignore -B "$@" 2>&1); }
restart() { for s in "${SVCS[@]}"; do "$SYSTEMCTL" restart "$s" || return 1; done; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; f="$ROOT/$n"; b="$f.bak_S1102_${fr:0:8}"; [ -f "$b" ] && \cp -p "$b" "$f"; done
  [ -f "$ROOT/$NEWF" ] && mv -f "$ROOT/$NEWF" "$ROOT/$NEWF.undone_S1102"
  [ "$CRON_CHANGED" = 1 ] && "$CRONTAB" - < "$SCR/crontab.before" && say "   the crontab is back as it was"
  restart || true
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; say "   $n $(m5 "$ROOT/$n" | cut -c1-8) (expected ${fr:0:8})"; done
  say "   order_day_watch.py $( [ -f "$ROOT/$NEWF" ] && echo 'STILL THERE' || echo 'set aside'); crontab $TAG lines: $(cron_n)"
  say "   restarted: finance $(wait200 8106 /finance/healthz). Send a photo of this screen to Claude."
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
for n in "$NEWF" "${FILES[@]%% *}"; do to="$(to_of "$n")"
  [ -n "$to" ] && [ "$(m5 "$(kf "$n")")" = "$to" ] || { say "!! [1/6] the kit's $(basename "$n") is not at its TO pin - nothing installed"; exit 1; }; done
ALL=1; for n in "$NEWF" "${FILES[@]%% *}"; do [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || ALL=0; done
if [ "$ALL" = 1 ] && [ "$(cron_n)" = 1 ] && cron_ok; then say "$KIT: ALREADY INSTALLED - the three files and the crontab line are there."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"
  [ "$(m5 "$ROOT/$n")" = "$fr" ] || stop "!! [2/6] $ROOT/$n is $(m5 "$ROOT/$n" | cut -c1-8), expected ${fr:0:8} - changed after this kit was built. STOP, nothing installed. Tell Claude."; done
[ -e "$ROOT/$NEWF" ] && stop "!! [2/6] $ROOT/$NEWF is already there (not this kit's) - STOP, nothing installed. Tell Claude."
for r in "${READS[@]}"; do n="${r%% *}"; p="${r#* }"; [ -s "$ROOT/$n" ] || stop "!! [2/6] $ROOT/$n is not there - STOP, nothing installed."
  [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] || stop "!! [2/6] $ROOT/$n is $(m5 "$ROOT/$n" | cut -c1-8), not $p - STOP, nothing installed. Tell Claude."; done
"$CRONTAB" -l > "$SCR/crontab.before" 2>/dev/null && [ -s "$SCR/crontab.before" ] || stop "!! [2/6] root's crontab could not be read - it is never edited from a bad read. Nothing installed."
[ "$(cron_n)" = 0 ] || stop "!! [2/6] the crontab already carries $TAG - nothing installed. Tell Claude."
for p in "$APY" "$VPY"; do for f in order_day_watch.py darpan_kal.py walk_s1102.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$p" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $p - nothing installed"; done; done
[ -s "$LIVE_DB" ] || stop "!! [2/6] the database ($LIVE_DB) is not there - nothing installed. Tell Claude."
say "[2/6] darpan_kal.py / .html at their FROM pins; order_day_watch.py not there yet; order_kc.py read; the crontab read; the kit compiles on both pythons"
layout "$SCR/new"; layout "$SCR/old"
for n in "$NEWF" "${FILES[@]%% *}"; do \cp -p "$(kf "$n")" "$SCR/new/$n" || stop "!! [3/6] could not lay out the walk - nothing installed"; done
copydb "$LIVE_DB" "$SCR/copyW.db" || stop "!! [3/6] could not take a copy of the database - nothing installed"
W1=$(py "$KDIR/walk_s1102.py" "$SCR/new/finance" "$SCR/copyW.db"); R1=$(echo "$W1" | tail -1)
case "$R1" in "S1102 walk "*) a=${R1#S1102 walk }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ] || { echo "$W1" | grep -E "^RED" | head -6 | cut -c1-220; stop "!! [3/6] the walk: $R1 - nothing installed"; };;
  *) echo "$W1" | tail -4 | cut -c1-220; stop "!! [3/6] the walk did not finish: $R1 - nothing installed";; esac
W0=$(py "$KDIR/walk_s1102.py" "$SCR/old/finance" "$SCR/copyW.db" --control | tail -1)
case "$W0" in "CONTROL: "*" went red as they must") a=${W0#CONTROL: }; [ "${a%%/*}" -ge "$CONTROL_MIN" ] || stop "!! [3/6] the control: $W0 - nothing installed";;
  *) stop "!! [3/6] the control on the live files: $W0 - nothing installed";; esac
rm -f "$SCR"/copy?.db
say "[3/6] the walk on a copy of the live data: $R1; the control on the live files: $W0"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
f0=$(hz 8106 /finance/healthz)
[ "$f0" = 200 ] || stop "!! [4/6] before the install finance $f0 - nothing installed"
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; b="$ROOT/$n.bak_S1102_${fr:0:8}"
  { \cp -p "$ROOT/$n" "$b" && [ "$(m5 "$b")" = "$fr" ]; } || stop "!! [4/6] could not write the backup of $n - nothing placed"; done
REF="$ROOT/finance/darpan_kal.py"
for n in "$NEWF" "${FILES[@]%% *}"; do S="$(stg "$n")"
  { cat "$(kf "$n")" > "$S" && chmod --reference="$REF" "$S" 2>/dev/null; chown --reference="$REF" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
PLACING=1
for n in "$NEWF" "${FILES[@]%% *}"; do mv -f "$(stg "$n")" "$ROOT/$n" || restore "the rename of $n"
  [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
{ cat "$SCR/crontab.before"; echo "$CL1"; } > "$SCR/crontab.want"
CRON_CHANGED=1; "$CRONTAB" - < "$SCR/crontab.want" || restore "the crontab could not be written"
[ "$(cron_n)" = 1 ] && cron_ok || restore "the crontab line did not read back"
T0=$(date +%s); restart || restore "a restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200 8106 /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
for u in "8106 /finance/darpan/kal" "8106 /finance/darpan/kal/api/order" "8106 /finance/porders/api/today"; do
  d=$(door ${u}); case "$d" in 404|000|5*) restore "${u#* } answers $d";; esac; done
for p in "$APY" "$VPY"; do TK=$(cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$p" -W ignore -B -c "
import order_day_watch as W
print('S1102 module ok', W.KIT_S1102, W.state.__name__, W.box.__name__)" 2>&1 | tail -1)
  [ "$TK" = "S1102 module ok S1102_ORDER_DAY_WATCH state box" ] || restore "order_day_watch does not load on $p ($TK)"; done
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback|S1102" | head -3)
[ -z "$bad" ] || restore "a service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/6] three files placed and read back; one crontab line $TAG in (17:00-19:30 Mon-Sat); finance restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the doors answer; the module loads on both pythons; the logs clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
copydb "$LIVE_DB" "$SCR/copyS.db" || restore "a copy for the live shape"
SH=$(cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 120 "$VPY" -W ignore -B -c "
import sqlite3, order_day_watch as W
c = sqlite3.connect('$SCR/copyS.db'); s = W.state(c); b = W.box(c)
print('S1102 shape: today %s -- %s (K-C due %d, %d dealers; sheets %d, orders %d); the box on Darpan\'s tab: %s' % (s['day'], s['why'], s['kc_due'], s['n_dealers'], s['sheets'], s['orders'], 'shown' if b else 'not shown'))" 2>&1 | tail -1)
case "$SH" in "S1102 shape: "*) ;; *) restore "the live shape ($SH)";; esac
rm -f "$SCR/copyS.db"
say "[5/6] $SH  (on a copy)"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Backups: *.bak_S1102_*. Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1102.sh"
