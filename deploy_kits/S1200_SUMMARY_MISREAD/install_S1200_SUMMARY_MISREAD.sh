#!/bin/bash
# =============================================================================
#  install_S1200_SUMMARY_MISREAD.sh · kit S1200 (08-Dec-2026, Sanjeevni session 656) · his 20:54 on the November purchase check
#   A dealer summary whose read bill lines do not add up to the paper's own printed total, while that printed total = Marg and every
#   difference is a line amount: misread lines -- the dealer agrees, nothing holds the month, the dealer is not asked again (Mannat Nov:
#   three Rs 3,528 lines read Rs 3,520; the paper's total Rs 25,704 = Marg). The "Differs -- yours" box opens the summary paper in place.
#   finance/scan_register.py: ONE block appended at the end (nothing above it changed). Setting summary.misread_rule = 1. clinic-finance restarted.
#  [3/6] = the walk on copies of the live data (old vs new, off vs on; five made-up summaries; the snapshot), the control (4 mutants).
#  [5/6] = the live reading: the dealers now agreeing by the paper's own total, the papers in place.
#  One line (keeps running if the window closes; its output also in /root/deploy/S1200_install.log):
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1200kit && \cp -rp /root/deploy/repo/deploy_kits/S1200_SUMMARY_MISREAD /tmp/s1200kit && : > /root/deploy/S1200_install.log && (setsid nohup bash /tmp/s1200kit/install_S1200_SUMMARY_MISREAD.sh > /root/deploy/S1200_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1200_install.log)
#  (DRY=1 before bash: every gate, the walk and the control on copies; NOTHING written.)
# =============================================================================
set -u
KIT="S1200_SUMMARY_MISREAD"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"; ASSETS="${ASSETS:-$ROOT/assetapp/assets.db}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVCS=(clinic-finance)
FILES=("finance/scan_register.py 2cc89def")
READS=("finance/purchase_app.py df991880")
WALK_MIN="${WALK_MIN:-13}"; CONTROL_MIN="${CONTROL_MIN:-4}"; MAX_MOVES="${MAX_MOVES:-5}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1200_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else for s in "${SVCS[@]}"; do journalctl -u "$s" --since "@$T0" --no-pager 2>/dev/null; done; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
restart() { for s in "${SVCS[@]}"; do "$SYSTEMCTL" restart "$s" || return 1; done; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1200"; }
on_exit() { for r in "${FILES[@]}"; do rm -f "$(stg "${r%% *}")"; done; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
py() { (cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 300 "$VPY" -W ignore -B "$@" 2>&1); }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  ROOT="$ROOT" VPY="$VPY" LIVE_DB="$LIVE_DB" SYSTEMCTL="$SYSTEMCTL" NORESTART=1 bash "$KDIR/undo_s1200.sh" 2>&1 | sed 's/^/   /'
  restart || true
  for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"; say "   $n $( [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] && echo "back at $p" || echo 'NOT BACK')"; done
  say "   restarted: finance $(wait200 8106 /finance/healthz). Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { (cd /tmp && "$VPY" -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null 2>&1); [ -s "$2" ]; }
layout() { local d="$1"; mkdir -p "$d"
  \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.html "$ROOT"/finance/*.json "$ROOT"/finance/*.sql "$d/" 2>/dev/null
  \cp -p "$ROOT"/shared/*.py "$d/" 2>/dev/null; }
walk() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" PYTHONHASHSEED=0 TZ=Asia/Kolkata timeout 900 "$VPY" -u -W ignore -B "$KDIR/walk_s1200.py" "$SCR/w.db" "$SCR/wa.db" "$KDIR/to" "$SCR/fin" ${1:-} 2>&1); }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
[ "$(m5 "$KDIR/to/scan_register.py")" = "$(to_of finance/scan_register.py)" ] || { say "!! [1/6] the kit's scan_register.py is not at its TO pin - nothing installed"; exit 1; }
if [ "$(m5 "$ROOT/finance/scan_register.py")" = "$(to_of finance/scan_register.py)" ]; then say "$KIT: ALREADY INSTALLED - scan_register.py at its TO pin."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for r in "${FILES[@]}" "${READS[@]}"; do n="${r%% *}"; p="${r#* }"; [ -s "$ROOT/$n" ] || stop "!! [2/6] $ROOT/$n is not there - STOP, nothing installed."
  [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] || stop "!! [2/6] $ROOT/$n is $(m5 "$ROOT/$n" | cut -c1-8), not $p - changed after this kit was built. STOP, nothing installed. Tell Claude."; done
for p in "$APY" "$VPY"; do for f in to/scan_register.py walk_s1200.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$p" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $p - nothing installed"; done; done
[ -s "$LIVE_DB" ] && [ -s "$ASSETS" ] || stop "!! [2/6] a database is not there - nothing installed. Tell Claude."
say "[2/6] the files read at their pins; the kit compiles on both pythons"
layout "$SCR/fin"; copydb "$LIVE_DB" "$SCR/w.db" && copydb "$ASSETS" "$SCR/wa.db" || stop "!! [3/6] no copy of the live data - nothing installed"
MUTS="${MUTS:-noissue nototal always nopanel}"
W0=""; nred=0; for m in $MUTS; do R=$(walk $m | tail -1); W0="$W0 $m:${R#WALK }"; case "$R" in "WALK "*) a=${R#WALK }; [ "${a%%/*}" != "${a#*/}" ] && nred=$((nred+1)) || true;; esac; done
[ "${nred:-0}" -ge "$CONTROL_MIN" ] || stop "!! [3/6] the control: only $nred of the mutants ($MUTS) went red ($W0) - nothing installed"
W1=$(walk); R1=$(echo "$W1" | tail -1)
case "$R1" in "WALK "*) a=${R1#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ] || { echo "$W1" | grep -E "^RED|side by side|run failed" | head -10 | cut -c1-260; stop "!! [3/6] the walk: $R1 - nothing installed"; };;
  *) echo "$W1" | tail -6 | cut -c1-220; stop "!! [3/6] the walk did not finish: $R1 - nothing installed";; esac
rm -f "$SCR/w.db" "$SCR/wa.db"
NM=$(echo "$W1" | grep -E "^   side by side: " | head -1 | awk '{print $4}')
[ -n "$NM" ] && [ "$NM" -le "$MAX_MOVES" ] || { echo "$W1" | grep -E "side by side" | cut -c1-260; stop "!! [3/6] more dealers would change than expected ($NM; at most $MAX_MOVES) - nothing installed. Send a photo of this screen to Claude."; }
say "[3/6] the walk on copies of the live data: $R1; the control: $nred of the mutants red ($W0)"
echo "$W1" | grep -E "side by side" | cut -c1-260
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
f0=$(hz 8106 /finance/healthz); [ "$f0" = 200 ] || stop "!! [4/6] before the install finance $f0 - nothing installed"
for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"; \cp -p "$ROOT/$n" "$ROOT/$n.bak_S1200_$p" && [ "$(m5 "$ROOT/$n.bak_S1200_$p" | cut -c1-8)" = "$p" ] || stop "!! [4/6] could not back up $n - nothing placed"; done
for r in "${FILES[@]}"; do n="${r%% *}"; S="$(stg "$n")"; ref="$ROOT/$n"
  { cat "$KDIR/to/$(basename "$n")" > "$S" && chmod --reference="$ref" "$S" 2>/dev/null; chown --reference="$ref" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
PLACING=1
for r in "${FILES[@]}"; do n="${r%% *}"; mv -f "$(stg "$n")" "$ROOT/$n" || restore "the rename of $n"; [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
ST=$(py -c "
import sqlite3, sys
c = sqlite3.connect(sys.argv[1], timeout=30)
c.execute(\"INSERT OR REPLACE INTO setting (key, value, note) VALUES ('summary.misread_rule', '1', 'S1200: a summary whose lines do not add up to its own printed total = Marg is misread')\")
c.commit(); print('summary.misread_rule=%s' % c.execute(\"SELECT value FROM setting WHERE key='summary.misread_rule'\").fetchone()[0])" "$LIVE_DB" | tail -1)
[ "$ST" = "summary.misread_rule=1" ] || restore "the setting ($ST)"
T0=$(date +%s); restart || restore "a restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200 8106 /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
for u in "8106 /finance/purchase/page/check?month=2026-11" "8106 /finance/purchase/page/scans"; do
  d=$(door ${u}); case "$d" in 404|000|5*) restore "${u#* } answers $d";; esac; done
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback|scan_register S1200" | head -3)
[ -z "$bad" ] || restore "a service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/6] scan_register.py placed (backup .bak_S1200_2cc89def), read back; $ST; clinic-finance restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the pages answer; the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
copydb "$LIVE_DB" "$SCR/p5.db" || restore "no copy for the live reading"
LR=$(py -c "
import sqlite3, sys
import purchase_app as pa
pa._assets_db = sys.argv[2]
import scan_register as SR
c = sqlite3.connect(sys.argv[1], timeout=30); c.row_factory = sqlite3.Row
for m in ('2026-10', '2026-11', '2026-12'):
    ds = SR.s750_dealers(c, m)
    mv = ['%s (%s)' % (d['name'], d['why'][0][:110]) for d in ds if d.get('s1200')]
    df = [d['name'] for d in ds if d.get('state') == 'differs']
    h = SR.s756_snapshot(c, m, '/finance/purchase') or ''
    print('%s: by the paper\'s own total %d %s | still differs %d %s | papers in place %d' % (m, len(mv), '; '.join(mv), len(df), ', '.join(df), h.count('Show the summary paper')))
" "$SCR/p5.db" "$ASSETS" 2>&1 | tail -3)
rm -f "$SCR/p5.db"
echo "$LR" | grep -q "^2026-11: " || restore "the live reading: $(echo "$LR" | tail -1 | cut -c1-160)"
echo "$LR" | sed 's/^/[5\/6] /' | cut -c1-400
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1200.sh"
