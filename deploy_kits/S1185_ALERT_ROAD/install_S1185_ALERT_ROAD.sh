#!/bin/bash
# =============================================================================
#  install_S1185_ALERT_ROAD.sh · kit S1185 (08-Dec-2026, Sanjeevni session 654) · S653_PACK_STRENGTH_PLAN kit E1 -- the alert road
#   NEW finance/pharm_alert.py : one alert, every place -- his red box on Purchase orders, the Hub's Needs you, his console's Needs you,
#       each staff member's own line + page + tap, Amir's Marg step closed only by its kind's checker, the pushes. No alert kind yet.
#   finance/porders.py 0dd465c5 -> TO : one block -- the road mounted after S1134's section.
#   finance/sanjeevni_approvals.py 4629f569 -> TO : one block -- the Hub's Needs-you line per open alert.
#   THE PARENT'S (PLANNED on board/_numbers planned_S654_S1185): finance/aaj_duties.json e25e91ef -> TO (+4 'extra' rows, nothing else)
#       and finance/aaj_seed.py 3fe6b45a -> TO (one block: one line first on Darpan's, Amir's and reception's lists).
#   + one crontab line (# S1185_PHARM_ALERT, every 5 minutes: the Marg checks and the staff pushes, 08-21 IST).
#  [3/6] = the walk on copies of the live data (side by side with the live files; a made-up alert walked through), the control.
#  [5/6] = the live reading on a copy: his console line, the three staff lines, one tick.
#  One line (keeps running if the window closes; its output also in /root/deploy/S1185_install.log):
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1185kit && \cp -rp /root/deploy/repo/deploy_kits/S1185_ALERT_ROAD /tmp/s1185kit && : > /root/deploy/S1185_install.log && (setsid nohup bash /tmp/s1185kit/install_S1185_ALERT_ROAD.sh > /root/deploy/S1185_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1185_install.log)
#  (DRY=1 before bash: every gate, the walk and the control on copies; NOTHING written.)
# =============================================================================
set -u
KIT="S1185_ALERT_ROAD"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; CRONTAB="${CRONTAB:-crontab}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVCS=(clinic-finance)
FILES=("finance/porders.py 0dd465c5" "finance/sanjeevni_approvals.py 4629f569" "finance/aaj_duties.json e25e91ef" "finance/aaj_seed.py 3fe6b45a")
NEWF=("finance/pharm_alert.py")
READS=("finance/owner_book.py 7671f75b" "finance/aaj_kaam.py 9b89de66" "finance/owner_notice.py 117b04fc" "finance/evening_check.py 5dab92be")
WALK_MIN="${WALK_MIN:-27}"; CONTROL_MIN="${CONTROL_MIN:-3}"
TAG="# S1185_PHARM_ALERT"
CL1="*/5 * * * * [ -e $ROOT/finance/_off/ALL_OFF ] || TZ=Asia/Kolkata $VPY -B $ROOT/finance/pharm_alert.py --tick >> $ROOT/finance/logs/pharm_alert.log 2>&1 $TAG"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1185_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; CRON_IN=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else for s in "${SVCS[@]}"; do journalctl -u "$s" --since "@$T0" --no-pager 2>/dev/null; done; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
restart() { for s in "${SVCS[@]}"; do "$SYSTEMCTL" restart "$s" || return 1; done; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1185"; }
cron_n() { "$CRONTAB" -l 2>/dev/null | grep -c -F -- "$TAG"; }
cron_out() { "$CRONTAB" -l > "$SCR/cron.raw" 2>/dev/null && [ -s "$SCR/cron.raw" ] || { say "   !! the crontab could not be read - the line $TAG NOT taken out (never from a bad read). Tell Claude."; return 1; }
  grep -v -F -- "$TAG" "$SCR/cron.raw" > "$SCR/cron.back"; [ -s "$SCR/cron.back" ] || { say "   !! the crontab would be left empty - NOT written. Tell Claude."; return 1; }
  "$CRONTAB" - < "$SCR/cron.back" && [ "$(cron_n)" = 0 ]; }
on_exit() { for r in "${FILES[@]}"; do rm -f "$(stg "${r%% *}")"; done; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"; b="$ROOT/$n.bak_S1185_$p"; [ -f "$b" ] && \cp -p "$b" "$ROOT/$n"; done
  for n in "${NEWF[@]}"; do [ -f "$ROOT/$n" ] && mv -f "$ROOT/$n" "$ROOT/$n.removed_S1185_$STAMP"; done
  if [ "$CRON_IN" = 1 ] || [ "$(cron_n)" != 0 ]; then cron_out && say "   the crontab line is out"; fi
  restart || true
  for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"; say "   $n $( [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] && echo "back at $p" || echo 'NOT BACK')"; done
  say "   its three tables stay, empty of anything live. restarted: finance $(wait200 8106 /finance/healthz). Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { (cd /tmp && "$VPY" -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null 2>&1); [ -s "$2" ]; }
layout() { local d="$1"; mkdir -p "$d/finance/finance_ui" "$d/finance/spine"
  \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.html "$ROOT"/finance/*.json "$ROOT"/finance/*.sql "$d/finance/" 2>/dev/null
  \cp -p "$ROOT"/finance/finance_ui/*.html "$d/finance/finance_ui/" 2>/dev/null; \cp -p "$ROOT"/shared/*.py "$d/finance/" 2>/dev/null
  \cp -p "$ROOT"/finance/spine/*.py "$ROOT"/finance/spine/*.json "$d/finance/spine/" 2>/dev/null; }
alltop() { for r in "${FILES[@]}" "${NEWF[@]}"; do n="${r%% *}"; [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || return 1; done; [ "$(cron_n)" = 1 ]; }
walk() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" PYTHONHASHSEED=0 TZ=Asia/Kolkata timeout 1500 "$VPY" -u -W ignore -B "$KDIR/walk_s1185.py" "$1" "$2" "$SCR/copyW.db" ${3:-} 2>&1); }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for r in "${FILES[@]}" "${NEWF[@]}"; do n="${r%% *}"; [ "$(m5 "$KDIR/to/$(basename "$n")")" = "$(to_of "$n")" ] || { say "!! [1/6] the kit's $(basename "$n") is not at its TO pin - nothing installed"; exit 1; }; done
if alltop; then say "$KIT: ALREADY INSTALLED - the five files at their TO pins and the crontab line in."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for r in "${FILES[@]}" "${READS[@]}"; do n="${r%% *}"; p="${r#* }"; [ -s "$ROOT/$n" ] || stop "!! [2/6] $ROOT/$n is not there - STOP, nothing installed."
  [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] || stop "!! [2/6] $ROOT/$n is $(m5 "$ROOT/$n" | cut -c1-8), not $p - changed after this kit was built. STOP, nothing installed. Tell Claude."; done
for p in "$APY" "$VPY"; do for f in to/pharm_alert.py to/porders.py to/sanjeevni_approvals.py to/aaj_seed.py walk_s1185.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$p" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $p - nothing installed"; done; done
"$VPY" -c "import json,sys; json.load(open(sys.argv[1], encoding='utf-8'))" "$KDIR/to/aaj_duties.json" || stop "!! [2/6] to/aaj_duties.json does not read - nothing installed"
[ -s "$LIVE_DB" ] || stop "!! [2/6] the database is not there - nothing installed. Tell Claude."
for n in "${NEWF[@]}"; do [ -e "$ROOT/$n" ] && [ "$(m5 "$ROOT/$n")" != "$(to_of "$n")" ] && stop "!! [2/6] $ROOT/$n is there already and is not this kit's - STOP, nothing installed. Tell Claude."; done
"$CRONTAB" -l > "$SCR/cron.before" 2>/dev/null && [ -s "$SCR/cron.before" ] || stop "!! [2/6] root's crontab could not be read - nothing installed (never from a bad read). Tell Claude."
[ "$(cron_n)" = 0 ] || stop "!! [2/6] a line $TAG is in the crontab already - STOP, nothing installed. Tell Claude."
mkdir -p "$ROOT/finance/logs" 2>/dev/null
say "[2/6] the four files at their FROM pins; pharm_alert.py new; the files read at their pins; the kit compiles on both pythons; the crontab read"
layout "$SCR/new"; layout "$SCR/old"
for r in "${FILES[@]}" "${NEWF[@]}"; do \cp -p "$KDIR/to/$(basename "${r%% *}")" "$SCR/new/finance/"; done || stop "!! [3/6] could not lay out the walk - nothing installed"
copydb "$LIVE_DB" "$SCR/copyW.db" || stop "!! [3/6] could not copy the database - nothing installed"
W0=$(walk "$SCR/new/finance" "$SCR/old/finance" --control); R0=$(echo "$W0" | tail -1)
case "$R0" in "CONTROL: "*" went red as they must"*) a=${R0#CONTROL: }; [ "${a%%/*}" -ge "$CONTROL_MIN" ] || { echo "$W0" | tail -6 | cut -c1-220; stop "!! [3/6] the control: $R0 - nothing installed"; };;
  *) echo "$W0" | tail -4 | cut -c1-220; stop "!! [3/6] the control on the live files: $R0 - nothing installed";; esac
W1=$(walk "$SCR/new/finance" "$SCR/old/finance"); R1=$(echo "$W1" | tail -1)
case "$R1" in "S1185 walk "*) a=${R1#S1185 walk }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ] || { echo "$W1" | grep -E "^FAIL" | head -8 | cut -c1-260; stop "!! [3/6] the walk: $R1 - nothing installed"; };;
  *) echo "$W1" | tail -4 | cut -c1-220; stop "!! [3/6] the walk did not finish: $R1 - nothing installed";; esac
say "[3/6] the walk on copies of the live data: $R1; the control on the live files: $R0"
echo "$W1" | grep -E "^ok   (A2|A3|B6|B16)" | sed -E 's/[0-9]{10}/##########/g' | cut -c1-200
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
f0=$(hz 8106 /finance/healthz); [ "$f0" = 200 ] || stop "!! [4/6] before the install finance $f0 - nothing installed"
for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"; \cp -p "$ROOT/$n" "$ROOT/$n.bak_S1185_$p" && [ "$(m5 "$ROOT/$n.bak_S1185_$p" | cut -c1-8)" = "$p" ] || stop "!! [4/6] could not back up $n - nothing placed"; done
for r in "${FILES[@]}"; do n="${r%% *}"; S="$(stg "$n")"; ref="$ROOT/$n"
  { cat "$KDIR/to/$(basename "$n")" > "$S" && chmod --reference="$ref" "$S" 2>/dev/null; chown --reference="$ref" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
PLACING=1
for n in "${NEWF[@]}"; do S="$ROOT/$(dirname "$n")/.$(basename "$n").s1185"; ref="$ROOT/finance/porders.py"
  { cat "$KDIR/to/$(basename "$n")" > "$S" && chmod --reference="$ref" "$S" 2>/dev/null; chown --reference="$ref" "$S" 2>/dev/null; mv -f "$S" "$ROOT/$n"; } || restore "the new $n"
  [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
EN=$(cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" "$VPY" -W ignore -B pharm_alert.py --db "$LIVE_DB" --ensure 2>&1 | tail -1)
case "$EN" in "$KIT: tables and settings there; alert.on=1") ;; *) restore "the tables ($EN)";; esac
for r in "${FILES[@]}"; do n="${r%% *}"; mv -f "$(stg "$n")" "$ROOT/$n" || restore "the rename of $n"; [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
{ cat "$SCR/cron.before"; echo "$CL1"; } > "$SCR/cron.new" && "$CRONTAB" - < "$SCR/cron.new" && CRON_IN=1 && [ "$(cron_n)" = 1 ] || restore "the crontab line"
T0=$(date +%s); restart || restore "a restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200 8106 /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
for u in "8106 /finance/porders/flow" "8106 /finance/sanjeevni/alerts/api/line" "8106 /finance/sanjeevni/alerts" "8106 /finance/aaj"; do
  d=$(door ${u}); case "$d" in 404|000|5*) restore "${u#* } answers $d";; esac; done
TK=$(cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$VPY" -W ignore -B -c "
import pharm_alert as P, porders as O, sanjeevni_approvals as A, aaj_seed as S
ids = {p['key']: [l['id'] for l in p['lines']] for p in S.PEOPLE}
print('S1185 modules ok', P.KIT, hasattr(O, '_init_before_s1185'), hasattr(A, '_needs_you_before_s1185'),
      ids['darpan'][0] == 'darpan.pharm_alerts' and ids['amir'][0] == 'amir.pharm_alerts' and ids['reception'][0] == 'reception.pharm_alerts')" 2>&1 | tail -1)
[ "$TK" = "S1185 modules ok S1185_ALERT_ROAD True True True" ] || restore "the modules do not load ($TK)"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback|S1185: the pharmacy alert road NOT mounted" | head -3)
[ -z "$bad" ] || restore "a service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/6] the four files placed (backups .bak_S1185_*), pharm_alert.py new, each read back; its tables made; the crontab line in; clinic-finance restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the doors answer; the modules load; the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
copydb "$LIVE_DB" "$SCR/p5.db" || restore "no copy for the live reading"
LR=$(cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 300 "$VPY" -W ignore -B -c "
import sqlite3, sys
import aaj_kaam as K, pharm_alert as P
b = K.build_all(sys.argv[1])
it = {i['id']: i for i in b['items']}
m = it.get('manoj.pharm_alerts') or {}
f = [k for k in ('darpan.pharm_alerts', 'amir.pharm_alerts', 'reception.pharm_alerts') if (it.get(k) or {}).get('kind') == 'fetch']
c = sqlite3.connect(sys.argv[1], timeout=30)
P.PUSHER = lambda *a: False
t = P.tick(c)
print('live reading: his console line n=%s err=%s . staff lines %d of 3 . alerts open %d . tick %s' % (m.get('n'), m.get('err'), len(f), len(P.owner_open(c)), t))" "$SCR/p5.db" 2>&1 | tail -1)
rm -f "$SCR/p5.db"
case "$LR" in "live reading: his console line n=0 err=None . staff lines 3 of 3 "*) ;; *) restore "the live reading: $LR";; esac
[ "${REHEARSE_RED_AT:-}" = 6 ] && restore "rehearsal: a forced red after the reading"
say "[5/6] $LR"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). No alert kind yet -- nothing shows anywhere until E3. Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1185.sh"
