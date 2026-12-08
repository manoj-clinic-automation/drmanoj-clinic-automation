#!/bin/bash
# =============================================================================
#  install_S1188_STRENGTH_CHECK.sh · kit S1188 (08-Dec-2026, Sanjeevni session 655) · S653_PACK_STRENGTH_PLAN kit E4, his 'Go' 09:19
#   NEW finance/strength_check.py -- no existing file changed. A medicine of two strengths or sizes: the bill scan vs the order (reception,
#   Darpan, him; 'Put in the return box' on a tap only) and Amir's Marg entry vs the scan (Amir's Marg step + him) on the S1185 alert road.
#   Settings strength.on / strength.since; 'strength_check' added to alert.kinds. + one crontab line (# S1188_STRENGTH_CHECK, every 30 minutes).
#  [3/6] = the walk on a copy of the live data (made-up cases A and B walked through, the return box on a tap), the control.
#  [5/6] = the first scan on the live database, then the reading of his places on a copy.
#  One line (keeps running if the window closes; its output also in /root/deploy/S1188_install.log):
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1188kit && \cp -rp /root/deploy/repo/deploy_kits/S1188_STRENGTH_CHECK /tmp/s1188kit && : > /root/deploy/S1188_install.log && (setsid nohup bash /tmp/s1188kit/install_S1188_STRENGTH_CHECK.sh > /root/deploy/S1188_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1188_install.log)
#  (DRY=1 before bash: every gate, the walk and the control on copies; NOTHING written.)
# =============================================================================
set -u
KIT="S1188_STRENGTH_CHECK"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; CRONTAB="${CRONTAB:-crontab}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"; KEEP="${KEEP:-/root/deploy/S1188_alert_kinds_before.txt}"
NEWF=("finance/strength_check.py")
READS=("finance/pharm_alert.py fc18b7fe" "finance/owner_notice.py 117b04fc" "finance/purchase_return.py d92393c5" "finance/provisional_s781.py bf3f051b")
WALK_MIN="${WALK_MIN:-24}"; CONTROL_MIN="${CONTROL_MIN:-3}"
TAG="# S1188_STRENGTH_CHECK"
CL1="*/30 * * * * [ -e $ROOT/finance/_off/ALL_OFF ] || TZ=Asia/Kolkata $VPY -B $ROOT/finance/strength_check.py --scan >> $ROOT/finance/logs/strength_check.log 2>&1 $TAG"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1188_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; CRON_IN=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
cron_n() { "$CRONTAB" -l 2>/dev/null | grep -c -F -- "$TAG"; }
cron_out() { "$CRONTAB" -l > "$SCR/cron.raw" 2>/dev/null && [ -s "$SCR/cron.raw" ] || { say "   !! the crontab could not be read - the line $TAG NOT taken out. Tell Claude."; return 1; }
  grep -v -F -- "$TAG" "$SCR/cron.raw" > "$SCR/cron.back"; [ -s "$SCR/cron.back" ] || { say "   !! the crontab would be left empty - NOT written. Tell Claude."; return 1; }
  "$CRONTAB" - < "$SCR/cron.back" && [ "$(cron_n)" = 0 ]; }
on_exit() { release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
py() { (cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 300 "$VPY" -W ignore -B "$@" 2>&1); }
kinds_unused() { py -c "
import sqlite3, sys
c = sqlite3.connect(sys.argv[1], timeout=30)
r = c.execute(\"SELECT value FROM setting WHERE key='alert.kinds'\").fetchone()
v = ','.join(x for x in (r[0] if r and r[0] else '').split(',') if x.strip() and x.strip() != 'strength_check')
c.execute(\"INSERT OR REPLACE INTO setting (key, value, note) VALUES ('alert.kinds', ?, 'S1185: the alert kinds loaded by the road')\", (v,)); c.commit(); print('alert.kinds=%s' % v)" "$LIVE_DB"; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  ROOT="$ROOT" VPY="$VPY" CRONTAB="$CRONTAB" LIVE_DB="$LIVE_DB" bash "$KDIR/undo_s1188.sh" 2>&1 | sed 's/^/   /'
  say "   its table stays; the alerts stay as the record. Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { (cd /tmp && "$VPY" -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null 2>&1); [ -s "$2" ]; }
walk() { copydb "$LIVE_DB" "$SCR/w.db" || { echo "no copy"; return; }
  (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" PYTHONHASHSEED=0 TZ=Asia/Kolkata timeout 600 "$VPY" -u -W ignore -B "$KDIR/walk_s1188.py" "$SCR/w.db" "$KDIR/to" "$ROOT/finance" ${1:-} 2>&1); rm -f "$SCR/w.db"; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
[ "$(m5 "$KDIR/to/strength_check.py")" = "$(to_of finance/strength_check.py)" ] || { say "!! [1/6] the kit's strength_check.py is not at its TO pin - nothing installed"; exit 1; }
if [ "$(m5 "$ROOT/finance/strength_check.py")" = "$(to_of finance/strength_check.py)" ] && [ "$(cron_n)" = 1 ]; then say "$KIT: ALREADY INSTALLED - strength_check.py at its TO pin and the crontab line in."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for r in "${READS[@]}"; do n="${r%% *}"; p="${r#* }"; [ -s "$ROOT/$n" ] || stop "!! [2/6] $ROOT/$n is not there - STOP, nothing installed."
  [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] || stop "!! [2/6] $ROOT/$n is $(m5 "$ROOT/$n" | cut -c1-8), not $p - changed after this kit was built. STOP, nothing installed. Tell Claude."; done
for p in "$APY" "$VPY"; do for f in to/strength_check.py walk_s1188.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$p" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $p - nothing installed"; done; done
[ -s "$LIVE_DB" ] || stop "!! [2/6] the database is not there - nothing installed. Tell Claude."
[ -e "$ROOT/finance/strength_check.py" ] && stop "!! [2/6] $ROOT/finance/strength_check.py is there already and is not this kit's - STOP, nothing installed. Tell Claude."
"$CRONTAB" -l > "$SCR/cron.before" 2>/dev/null && [ -s "$SCR/cron.before" ] || stop "!! [2/6] root's crontab could not be read - nothing installed. Tell Claude."
[ "$(cron_n)" = 0 ] || stop "!! [2/6] a line $TAG is in the crontab already - STOP, nothing installed. Tell Claude."
grep -q -F "# S1185_PHARM_ALERT" "$SCR/cron.before" || stop "!! [2/6] the alert road's crontab line (S1185) is not there - STOP, nothing installed. Tell Claude."
AON=$(py -c "import sqlite3,sys; c=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); r=c.execute(\"SELECT value FROM setting WHERE key='alert.on'\").fetchone(); print(r[0] if r else 'none')" "$LIVE_DB" | tail -1)
[ "$AON" = 1 ] || stop "!! [2/6] the alert road is not on (alert.on=$AON) - STOP, nothing installed. Tell Claude."
mkdir -p "$ROOT/finance/logs" 2>/dev/null
say "[2/6] the files read at their pins; strength_check.py new; the kit compiles on both pythons; the crontab read; the alert road on"
W0=""; nred=0; for m in packword autobox checkloose; do R=$(walk $m | tail -1); W0="$W0 $m:${R#WALK }"; case "$R" in "WALK "*) a=${R#WALK }; [ "${a%%/*}" != "${a#*/}" ] && nred=$((nred+1)) || true;; esac; done
[ "${nred:-0}" -ge "$CONTROL_MIN" ] || stop "!! [3/6] the control: only $nred of 3 mutants went red ($W0) - nothing installed"
W1=$(walk); R1=$(echo "$W1" | tail -1)
case "$R1" in "WALK "*) a=${R1#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ] || { echo "$W1" | grep -E "^RED|cases:" | head -8 | cut -c1-260; stop "!! [3/6] the walk: $R1 - nothing installed"; };;
  *) echo "$W1" | tail -4 | cut -c1-220; stop "!! [3/6] the walk did not finish: $R1 - nothing installed";; esac
say "[3/6] the walk on a copy of the live data: $R1; the control: $nred of 3 mutants red ($W0)"
echo "$W1" | grep -E "live copy.s cases|^ok   (A1 |B1 )" | cut -c1-200
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
PLACING=1
S="$ROOT/finance/.strength_check.py.s1188"; ref="$ROOT/finance/pharm_alert.py"
{ cat "$KDIR/to/strength_check.py" > "$S" && chmod --reference="$ref" "$S" 2>/dev/null; chown --reference="$ref" "$S" 2>/dev/null; mv -f "$S" "$ROOT/finance/strength_check.py"; } || restore "the new strength_check.py"
[ "$(m5 "$ROOT/finance/strength_check.py")" = "$(to_of finance/strength_check.py)" ] || restore "the read back of strength_check.py"
EN=$(py strength_check.py --db "$LIVE_DB" --ensure >/dev/null; py -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1]); c.execute(\"UPDATE setting SET value='1' WHERE key='strength.on'\"); c.commit()" "$LIVE_DB" >/dev/null; py strength_check.py --db "$LIVE_DB" --ensure | tail -1)
case "$EN" in "$KIT: table and settings there; strength.on=1 since=2026-12-01") ;; *) restore "the table ($EN)";; esac
KB=$(py -c "
import sqlite3, sys
c = sqlite3.connect(sys.argv[1], timeout=30)
r = c.execute(\"SELECT value FROM setting WHERE key='alert.kinds'\").fetchone()
old = r[0] if r and r[0] else ''
open(sys.argv[2], 'w').write(old + '\n')
v = ','.join([x for x in old.split(',') if x.strip()] + ['strength_check'])
c.execute(\"INSERT OR REPLACE INTO setting (key, value, note) VALUES ('alert.kinds', ?, 'S1185: the alert kinds loaded by the road')\", (v,)); c.commit()
print('alert.kinds %s -> %s' % (old or '(none)', v))" "$LIVE_DB" "$KEEP" | tail -1)
case "$KB" in "alert.kinds "*" -> "*strength_check) ;; *) restore "alert.kinds ($KB)";; esac
{ cat "$SCR/cron.before"; echo "$CL1"; } > "$SCR/cron.new" && "$CRONTAB" - < "$SCR/cron.new" && CRON_IN=1 && [ "$(cron_n)" = 1 ] || restore "the crontab line"
LK=$(py -c "import pharm_alert as P, sqlite3, sys; c=sqlite3.connect(sys.argv[1]); print('loaded', P.load_kinds(c), 'strength' in P.HANDLERS and 'strength_marg' in P.HANDLERS)" "$LIVE_DB" | tail -1)
[ "${LK#loaded }" != "$LK" ] && [ "${LK% True}" != "$LK" ] && echo "$LK" | grep -q "'strength_check'" || restore "the road does not load the kind ($LK)"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
say "[4/6] strength_check.py placed and read back; its table and settings made; $KB; the crontab line in; the road loads the kind (no restart needed)"
SC=$(py strength_check.py --db "$LIVE_DB" --scan --say | tail -1)
case "$SC" in *"S1188_STRENGTH_CHECK scan: "*) ;; *) restore "the first scan: $SC";; esac
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
copydb "$LIVE_DB" "$SCR/p5.db" || restore "no copy for the live reading"
LR=$(py -c "
import sqlite3, sys
import pharm_alert as P, strength_check as S
c = sqlite3.connect(sys.argv[1], timeout=30)
o = [a['head_en'][:60] for a in P.owner_open(c) if a['kind'] in ('strength', 'strength_marg')]
print('live reading: families %d . his red box strength alerts %s . Hub lines %d . console %d' % (len(S.families(c)), o, len(P.needs_lines(c)), c.execute(P.CONSOLE_SQL).fetchone()[0]))" "$SCR/p5.db" | tail -1)
rm -f "$SCR/p5.db"
case "$LR" in "live reading: families "*) ;; *) restore "the live reading: $LR";; esac
say "[5/6] ${SC#*scan: }" | cut -c1-400
say "[5/6] $LR"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1188.sh"
