#!/bin/bash
# =============================================================================
#  install_S1187_PACK_NEW_NAME.sh · kit S1187 (08-Dec-2026, Sanjeevni session 655) · S653_PACK_STRENGTH_PLAN kit E2, his 'Go' 08:57
#   NEW finance/pack_newname.py : a new Marg name of the same medicine at a new pack (LINVIZ 600 -> LINVIZ 600 6T) linked once; one
#       information alert to him with 'Undo link'.
#   finance/order_sheet.py b3c00c87 -> TO : one appended block -- the cards carry the new name, the quantity in the new packs.
#   Settings packname.on; 'pack_newname' added to alert.kinds. + one crontab line (# S1187_PACK_NEW_NAME, every 30 minutes: the scan).
#  [3/6] = the walk on copies of the live data (the cards today side by side: live file = kit file, link or no link), the control.
#  [5/6] = the first scan on the live database, then the reading of his places and today's cards on a copy.
#  One line (keeps running if the window closes; its output also in /root/deploy/S1187_install.log):
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1187kit && \cp -rp /root/deploy/repo/deploy_kits/S1187_PACK_NEW_NAME /tmp/s1187kit && : > /root/deploy/S1187_install.log && (setsid nohup bash /tmp/s1187kit/install_S1187_PACK_NEW_NAME.sh > /root/deploy/S1187_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1187_install.log)
#  (DRY=1 before bash: every gate, the walk and the control on copies; NOTHING written.)
# =============================================================================
set -u
KIT="S1187_PACK_NEW_NAME"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; CRONTAB="${CRONTAB:-crontab}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVCS=(clinic-finance)
FILES=("finance/order_sheet.py b3c00c87")
NEWF=("finance/pack_newname.py")
READS=("finance/pharm_alert.py fc18b7fe" "finance/owner_notice.py 117b04fc")
WALK_MIN="${WALK_MIN:-18}"; CONTROL_MIN="${CONTROL_MIN:-4}"
TAG="# S1187_PACK_NEW_NAME"
CL1="*/30 * * * * [ -e $ROOT/finance/_off/ALL_OFF ] || TZ=Asia/Kolkata $VPY -B $ROOT/finance/pack_newname.py --scan >> $ROOT/finance/logs/pack_newname.log 2>&1 $TAG"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1187_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else for s in "${SVCS[@]}"; do journalctl -u "$s" --since "@$T0" --no-pager 2>/dev/null; done; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
restart() { for s in "${SVCS[@]}"; do "$SYSTEMCTL" restart "$s" || return 1; done; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1187"; }
cron_n() { "$CRONTAB" -l 2>/dev/null | grep -c -F -- "$TAG"; }
on_exit() { for r in "${FILES[@]}"; do rm -f "$(stg "${r%% *}")"; done; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
py() { (cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 300 "$VPY" -W ignore -B "$@" 2>&1); }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  ROOT="$ROOT" VPY="$VPY" CRONTAB="$CRONTAB" LIVE_DB="$LIVE_DB" SYSTEMCTL="$SYSTEMCTL" NORESTART=1 bash "$KDIR/undo_s1187.sh" 2>&1 | sed 's/^/   /'
  restart || true
  for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"; say "   $n $( [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] && echo "back at $p" || echo 'NOT BACK')"; done
  say "   restarted: finance $(wait200 8106 /finance/healthz). Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { (cd /tmp && "$VPY" -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null 2>&1); [ -s "$2" ]; }
layout() { local d="$1"; mkdir -p "$d/finance_ui" "$d/spine"
  \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.html "$ROOT"/finance/*.json "$ROOT"/finance/*.sql "$d/" 2>/dev/null
  \cp -p "$ROOT"/finance/finance_ui/*.html "$d/finance_ui/" 2>/dev/null; \cp -p "$ROOT"/shared/*.py "$d/" 2>/dev/null
  \cp -p "$ROOT"/finance/spine/*.py "$ROOT"/finance/spine/*.json "$d/spine/" 2>/dev/null; }
walk() { copydb "$LIVE_DB" "$SCR/w.db" || { echo "no copy"; return; }
  (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" PYTHONHASHSEED=0 TZ=Asia/Kolkata timeout 900 "$VPY" -u -W ignore -B "$KDIR/walk_s1187.py" "$SCR/w.db" "$SCR/kit" "$SCR/fin" ${1:-} 2>&1); rm -f "$SCR/w.db"; }
alltop() { for r in "${FILES[@]}" "${NEWF[@]}"; do n="${r%% *}"; [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || return 1; done; [ "$(cron_n)" = 1 ]; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for r in "${FILES[@]}" "${NEWF[@]}"; do n="${r%% *}"; [ "$(m5 "$KDIR/to/$(basename "$n")")" = "$(to_of "$n")" ] || { say "!! [1/6] the kit's $(basename "$n") is not at its TO pin - nothing installed"; exit 1; }; done
if alltop; then say "$KIT: ALREADY INSTALLED - the two files at their TO pins and the crontab line in."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for r in "${FILES[@]}" "${READS[@]}"; do n="${r%% *}"; p="${r#* }"; [ -s "$ROOT/$n" ] || stop "!! [2/6] $ROOT/$n is not there - STOP, nothing installed."
  [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] || stop "!! [2/6] $ROOT/$n is $(m5 "$ROOT/$n" | cut -c1-8), not $p - changed after this kit was built. STOP, nothing installed. Tell Claude."; done
for p in "$APY" "$VPY"; do for f in to/pack_newname.py to/order_sheet.py walk_s1187.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$p" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $p - nothing installed"; done; done
[ -s "$LIVE_DB" ] || stop "!! [2/6] the database is not there - nothing installed. Tell Claude."
[ -e "$ROOT/finance/pack_newname.py" ] && stop "!! [2/6] $ROOT/finance/pack_newname.py is there already and is not this kit's - STOP, nothing installed. Tell Claude."
"$CRONTAB" -l > "$SCR/cron.before" 2>/dev/null && [ -s "$SCR/cron.before" ] || stop "!! [2/6] root's crontab could not be read - nothing installed. Tell Claude."
[ "$(cron_n)" = 0 ] || stop "!! [2/6] a line $TAG is in the crontab already - STOP, nothing installed. Tell Claude."
AON=$(py -c "import sqlite3,sys; c=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); r=c.execute(\"SELECT value FROM setting WHERE key='alert.on'\").fetchone(); print(r[0] if r else 'none')" "$LIVE_DB" | tail -1)
[ "$AON" = 1 ] || stop "!! [2/6] the alert road is not on (alert.on=$AON) - STOP, nothing installed. Tell Claude."
mkdir -p "$ROOT/finance/logs" 2>/dev/null
say "[2/6] order_sheet.py at its FROM pin; the files read at their pins; pack_newname.py new; the kit compiles on both pythons; the crontab read; the alert road on"
layout "$SCR/fin"; mkdir -p "$SCR/kit" && \cp -p "$KDIR"/to/*.py "$SCR/kit/" || stop "!! [3/6] could not lay out the walk - nothing installed"
W0=""; nred=0; for m in floor draft noedit noundo; do R=$(walk $m | tail -1); W0="$W0 $m:${R#WALK }"; case "$R" in "WALK "*) a=${R#WALK }; a=${a%% *}; [ "${a%%/*}" != "${a#*/}" ] && nred=$((nred+1)) || true;; esac; done
[ "${nred:-0}" -ge "$CONTROL_MIN" ] || stop "!! [3/6] the control: only $nred of 4 mutants went red ($W0) - nothing installed"
W1=$(walk); R1=$(echo "$W1" | tail -1)
case "$R1" in "WALK "*) a=${R1#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ] || { echo "$W1" | grep -E "^RED" | head -8 | cut -c1-260; stop "!! [3/6] the walk: $R1 - nothing installed"; };;
  *) echo "$W1" | tail -4 | cut -c1-220; stop "!! [3/6] the walk did not finish: $R1 - nothing installed";; esac
say "[3/6] the walk on copies of the live data: $R1; the control: $nred of 4 mutants red ($W0)"
echo "$W1" | grep -E "^ok   (N1|N4 |N4b|N5 )" | cut -c1-200
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
f0=$(hz 8106 /finance/healthz); [ "$f0" = 200 ] || stop "!! [4/6] before the install finance $f0 - nothing installed"
for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"; \cp -p "$ROOT/$n" "$ROOT/$n.bak_S1187_$p" && [ "$(m5 "$ROOT/$n.bak_S1187_$p" | cut -c1-8)" = "$p" ] || stop "!! [4/6] could not back up $n - nothing placed"; done
for r in "${FILES[@]}"; do n="${r%% *}"; S="$(stg "$n")"; ref="$ROOT/$n"
  { cat "$KDIR/to/$(basename "$n")" > "$S" && chmod --reference="$ref" "$S" 2>/dev/null; chown --reference="$ref" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
PLACING=1
S="$ROOT/finance/.pack_newname.py.s1187"; ref="$ROOT/finance/pharm_alert.py"
{ cat "$KDIR/to/pack_newname.py" > "$S" && chmod --reference="$ref" "$S" 2>/dev/null; chown --reference="$ref" "$S" 2>/dev/null; mv -f "$S" "$ROOT/finance/pack_newname.py"; } || restore "the new pack_newname.py"
[ "$(m5 "$ROOT/finance/pack_newname.py")" = "$(to_of finance/pack_newname.py)" ] || restore "the read back of pack_newname.py"
EN=$(py pack_newname.py --db "$LIVE_DB" --ensure >/dev/null; py -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1]); c.execute(\"UPDATE setting SET value='1' WHERE key='packname.on'\"); c.commit()" "$LIVE_DB" >/dev/null; py pack_newname.py --db "$LIVE_DB" --ensure | tail -1)
case "$EN" in "$KIT: table and settings there; packname.on=1") ;; *) restore "the table ($EN)";; esac
KB=$(py -c "
import sqlite3, sys
c = sqlite3.connect(sys.argv[1], timeout=30)
r = c.execute(\"SELECT value FROM setting WHERE key='alert.kinds'\").fetchone()
old = r[0] if r and r[0] else ''
v = ','.join([x for x in old.split(',') if x.strip() and x.strip() != 'pack_newname'] + ['pack_newname'])
c.execute(\"INSERT OR REPLACE INTO setting (key, value, note) VALUES ('alert.kinds', ?, 'S1185: the alert kinds loaded by the road')\", (v,)); c.commit()
print('alert.kinds %s -> %s' % (old or '(none)', v))" "$LIVE_DB" | tail -1)
case "$KB" in "alert.kinds "*" -> "*pack_newname) ;; *) restore "alert.kinds ($KB)";; esac
for r in "${FILES[@]}"; do n="${r%% *}"; mv -f "$(stg "$n")" "$ROOT/$n" || restore "the rename of $n"; [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
{ cat "$SCR/cron.before"; echo "$CL1"; } > "$SCR/cron.new" && "$CRONTAB" - < "$SCR/cron.new" && [ "$(cron_n)" = 1 ] || restore "the crontab line"
T0=$(date +%s); restart || restore "a restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200 8106 /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
for u in "8106 /finance/porders/flow" "8106 /finance/porders/s454/order" "8106 /finance/sanjeevni/alerts/api/line"; do
  d=$(door ${u}); case "$d" in 404|000|5*) restore "${u#* } answers $d";; esac; done
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback|S1187 cards not converted" | head -3)
[ -z "$bad" ] || restore "a service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/6] order_sheet.py placed (backup .bak_S1187_b3c00c87), pack_newname.py new, each read back; its table and setting made; $KB; the crontab line in; clinic-finance restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the doors answer; the log clean"
SC=$(py pack_newname.py --db "$LIVE_DB" --scan | tail -1)
case "$SC" in *"$KIT scan: "*) ;; *) restore "the first scan: $SC";; esac
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
copydb "$LIVE_DB" "$SCR/p5.db" || restore "no copy for the live reading"
LR=$(py -c "
import sqlite3, sys
import pharm_alert as P, pack_newname as N, order_sheet as O
c = sqlite3.connect(sys.argv[1], timeout=30); c.row_factory = sqlite3.Row
o = [a['head_en'][:40] for a in P.owner_open(c) if a['kind'] == 'pack_new_name']
e = O.entries(c)
print('live reading: his red box %s . links %s . today %d cards, %d lines, old names on them %d' % (o, sorted(N.links(c)), len(e), sum(len(x['lines']) for x in e),
      sum(1 for x in e for l in x['lines'] if l['item'] in N.links(c))))" "$SCR/p5.db" | tail -1)
rm -f "$SCR/p5.db"
case "$LR" in "live reading: his red box ['LINVIZ 600 → LINVIZ 600 6T"*"old names on them 0") ;; *) restore "the live reading: $LR";; esac
say "[5/6] ${SC#*scan: }" | cut -c1-300
say "[5/6] $LR"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1187.sh"
