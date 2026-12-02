#!/bin/bash
# =============================================================================
#  install_S1080_DUTY_FROM_FLOW.sh · kit S1080 (02-Dec-2026, Sanjeevni session 602) · his "YES" 12:57 IST · F-1931
#  THE TWO ORDER LINES ON AAJ KA KAAM COUNT WHAT HIS PURCHASE ORDERS PAGE SHOWS (order_flow.groups(), the one reading):
#   reception "Order ka maal nahi aaya -- supplier ko call kijiye" = the LATE orders only; Shavez "Purchase orders ka haal" = late + the
#   orders with a medicine short past their due day. No wording, no screen changes -- only the counts.
#   NEW /root/finance/order_flow_due.py   : writes the two counts into the table order_flow_due (finance.db; its own table only)
#   /root/finance/aaj_seed.py (S1044 TO)  : one block at the end -- the two duties' old floor pieces dropped (the parent's, PLANNED)
#   + one crontab line (# S1080_DUTY_FROM_FLOW) : order_flow_due.py write every 5 minutes 07-22 IST, behind ALL_OFF, under flock
#   the duty map v29 (claude_code_briefs/DUTY_MAP.json) arrives by the git pull of the line below -- read here, never written.
#  Services restarted: clinic-finance (aaj_seed is read by the web server).
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1080kit && \cp -rp /root/deploy/repo/deploy_kits/S1080_DUTY_FROM_FLOW /tmp/s1080kit && bash /tmp/s1080kit/install_S1080_DUTY_FROM_FLOW.sh
#  (DRY=1 before bash: every gate, the walks and the control on copies; NOTHING written.)
# =============================================================================
set -u
KIT="S1080_DUTY_FROM_FLOW"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; CRONTAB="${CRONTAB:-crontab}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVCS=(clinic-finance)
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"; DMAP="${DMAP:-$ROOT/deploy/repo/claude_code_briefs/DUTY_MAP.json}"
SPINE="${SPINE:-$ROOT/finance/spine/spine.db}"
FILES=("finance/aaj_seed.py 0b29d6bd1ad73b39296f50f772462baf")
NEWN="finance/order_flow_due.py"; NEWF="$ROOT/$NEWN"
READS=("finance/order_flow.py 7cc9cdca" "finance/aaj_kaam.py cd232b1c")
MAP_V29="24fe1a0b554b4cb503194b3efb59dbc8"
WALK_MIN="${WALK_MIN:-12}"; CONTROL_MIN="${CONTROL_MIN:-8}"
TAG="# S1080_DUTY_FROM_FLOW"
CLINE="*/5 7-22 * * * [ -e /root/finance/_off/ALL_OFF ] || (cd /root/finance && TZ=Asia/Kolkata flock -n /tmp/s1080_due.lock /root/wa/venv/bin/python3 -B order_flow_due.py write >> /root/finance/logs/order_flow_due.log 2>&1) $TAG"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1080_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; CRON_CHANGED=0; RESTARTED=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
kf() { echo "$KDIR/$(basename "$1")"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else for s in "${SVCS[@]}"; do journalctl -u "$s" --since "@$T0" --no-pager 2>/dev/null; done; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
cron_n() { "$CRONTAB" -l 2>/dev/null | grep -c -F -- "$TAG"; }
cron_has() { "$CRONTAB" -l 2>/dev/null | grep -q -x -F -- "$CLINE"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1080"; }
on_exit() { for e in "${FILES[@]}" "$NEWN x"; do rm -f "$(stg "${e%% *}")"; done; release_lock; rm -rf "${SCR:?}"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
py() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" SPINE_DB="$SPINE" TZ=Asia/Kolkata timeout 900 "$VPY" -u -W ignore -B "$@" 2>&1); }
restart() { for s in "${SVCS[@]}"; do "$SYSTEMCTL" restart "$s" || return 1; done; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  if [ "$CRON_CHANGED" = 1 ]; then "$CRONTAB" - < "$SCR/crontab.before" && say "   the crontab is back as it was"; fi
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; f="$ROOT/$n"; b="$f.bak_S1080_${fr:0:8}"; [ -f "$b" ] && \cp -p "$b" "$f"; done
  [ -f "$NEWF" ] && mv -f "$NEWF" "$NEWF.red_S1080_$STAMP" && say "   order_flow_due.py moved aside as order_flow_due.py.red_S1080_$STAMP"
  restart || true
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; say "   $n $(m5 "$ROOT/$n" | cut -c1-8) (expected ${fr:0:8})"; done
  say "   restarted: finance $(wait200 8106 /finance/healthz). The table order_flow_due stays (nothing else writes it)."
  say "   The two order lines on Aaj ka kaam read 'unread' until this is settled. Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { py -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null; [ -s "$2" ]; }
walkok() { local r; r=$(echo "$1" | tail -1); case "$r" in "S1080 walk "*) a=${r#S1080 walk }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ];; *) false;; esac; }
layout() { local d="$1"; mkdir -p "$d/finance/finance_ui" "$d/finance/spine" "$d/finance/logs"
  \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.html "$ROOT"/finance/*.json "$ROOT"/finance/*.sql "$d/finance/" 2>/dev/null
  \cp -p "$ROOT"/finance/finance_ui/*.html "$d/finance/finance_ui/" 2>/dev/null; \cp -p "$ROOT"/shared/*.py "$d/finance/" 2>/dev/null
  \cp -p "$ROOT"/finance/spine/*.py "$ROOT"/finance/spine/*.json "$d/finance/spine/" 2>/dev/null; rm -f "$d/finance/order_flow_due.py"; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
ALL=1
for n in "${FILES[@]%% *}" "$NEWN"; do to="$(to_of "$n")"
  [ -n "$to" ] && [ "$(m5 "$(kf "$n")")" = "$to" ] || { say "!! [1/6] the kit's $(basename "$n") is not at its TO pin - nothing installed"; exit 1; }
  [ "$(m5 "$ROOT/$n")" = "$to" ] || ALL=0; done
if [ "$ALL" = 1 ] && [ "$(cron_n)" = 1 ] && cron_has; then say "$KIT: ALREADY INSTALLED - both files at the new version and the crontab line is there."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"
  [ "$(m5 "$ROOT/$n")" = "$fr" ] || stop "!! [2/6] $ROOT/$n is $(m5 "$ROOT/$n" | cut -c1-8), expected ${fr:0:8} - changed after this kit was built. STOP, nothing installed. Tell Claude."; done
for r in "${READS[@]}"; do n="${r% *}"; p="${r#* }"; [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] || stop "!! [2/6] $ROOT/$n is $(m5 "$ROOT/$n" | cut -c1-8), not $p - STOP, nothing installed. Tell Claude."; done
[ -e "$NEWF" ] && stop "!! [2/6] $NEWF is already there and is not this kit's ($(m5 "$NEWF" | cut -c1-8)) - nothing installed. Tell Claude."
[ "$(m5 "$DMAP")" = "$MAP_V29" ] || stop "!! [2/6] the duty map $DMAP is $(m5 "$DMAP" | cut -c1-8), not v29 (${MAP_V29:0:8}) - the git pull did not bring it. Nothing installed. Tell Claude."
for p in "$APY" "$VPY"; do for f in aaj_seed.py order_flow_due.py walk_s1080.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$p" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $p - nothing installed"; done; done
[ -s "$LIVE_DB" ] || stop "!! [2/6] the database ($LIVE_DB) is not there - nothing installed. Tell Claude."
"$CRONTAB" -l > "$SCR/crontab.before" 2>/dev/null && [ -s "$SCR/crontab.before" ] || stop "!! [2/6] root's crontab could not be read - it is never edited from a bad read. Nothing installed."
case "$(cron_n)" in 0) ;; *) stop "!! [2/6] the crontab already carries $TAG - nothing installed. Tell Claude.";; esac
say "[2/6] aaj_seed.py at its FROM pin; order_flow.py and aaj_kaam.py read at their pins; the map is v29; the kit compiles on both pythons; the crontab read"
layout "$SCR/new"; layout "$SCR/old"
for n in "${FILES[@]%% *}" "$NEWN"; do \cp -p "$(kf "$n")" "$SCR/new/$n" || stop "!! [3/6] could not lay out the walk - nothing installed"; done
copydb "$LIVE_DB" "$SCR/copyW.db" || stop "!! [3/6] could not take a copy of the database - nothing installed"
W1=$(py "$KDIR/walk_s1080.py" "$SCR/new/finance" "$SCR/copyW.db" "$DMAP" "$KDIR/DUTY_MAP_v28.json" "$ROOT/finance/aaj_seed.py"); R1=$(echo "$W1" | tail -1)
walkok "$W1" || { echo "$W1" | grep -E "^RED|Error" | head -6 | cut -c1-200; stop "!! [3/6] the walk: $R1 - nothing installed"; }
W2=$(py "$KDIR/walk_s1080.py" "$SCR/new/finance" "$SCR/copyW.db" "$DMAP" "$KDIR/DUTY_MAP_v28.json" "$ROOT/finance/aaj_seed.py" | tail -1)
[ "$W2" = "$R1" ] || stop "!! [3/6] the walk a second time: $W2 - nothing installed"
W0=$(py "$KDIR/walk_s1080.py" "$SCR/old/finance" "$SCR/copyW.db" "$DMAP" "$KDIR/DUTY_MAP_v28.json" "$ROOT/finance/aaj_seed.py" --control | tail -1)
case "$W0" in "CONTROL: "*" went red as they must") a=${W0#CONTROL: }; [ "${a%%/*}" -ge "$CONTROL_MIN" ] || stop "!! [3/6] the control: $W0 - nothing installed";;
  *) stop "!! [3/6] the control on the live folder: $W0 - nothing installed";; esac
echo "$W1" | grep -E "^ok  W0[237] " | cut -c1-170
rm -f "$SCR/copyW.db"
say "[3/6] the walk on a copy of the live database: $R1, twice; the control on the live files: $W0"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walks and the control green; NOTHING written"; exit 0; fi
f0=$(hz 8106 /finance/healthz)
[ "$f0" = 200 ] || stop "!! [4/6] before the install finance $f0 - nothing installed"
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; b="$ROOT/$n.bak_S1080_${fr:0:8}"
  { \cp -p "$ROOT/$n" "$b" && [ "$(m5 "$b")" = "$fr" ]; } || stop "!! [4/6] could not write the backup of $n - nothing placed"; done
for n in "${FILES[@]%% *}" "$NEWN"; do S="$(stg "$n")"
  { cat "$(kf "$n")" > "$S" && chmod --reference="$ROOT/finance/aaj_seed.py" "$S" 2>/dev/null; chown --reference="$ROOT/finance/aaj_seed.py" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
PLACING=1
mv -f "$(stg "$NEWN")" "$NEWF" || restore "the rename of order_flow_due.py"
[ "$(m5 "$NEWF")" = "$(to_of "$NEWN")" ] || restore "the read back of order_flow_due.py"
FW=$(cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" FINANCE_DB="$LIVE_DB" SPINE_DB="$SPINE" TZ=Asia/Kolkata timeout 300 "$VPY" -W ignore -B order_flow_due.py write 2>&1 | tail -1)
case "$FW" in "{\"at\": "*"reception.order_arrival"*"shavez.order_followup"*) ;; *) restore "the first count ($FW)";; esac
for e in "${FILES[@]}"; do n="${e%% *}"; mv -f "$(stg "$n")" "$ROOT/$n" || restore "the rename of $n"
  [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
T0=$(date +%s); RESTARTED=1; restart || restore "a restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200 8106 /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
for u in "8106 /finance/aaj/api/list" "8106 /finance/aaj" "8106 /finance/console/api/state" "8106 /finance/porders" "8106 /finance/porders/flow"; do
  d=$(door ${u}); case "$d" in 404|000|5*) restore "${u#* } answers $d";; esac; done
for p in "$APY" "$VPY"; do TK=$(cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$p" -W ignore -B -c "
import aaj_seed as S
print('S1080 seed ok', 'reception.order_arrival' in S.REWRITE, 'shavez.order_followup' in S.REWRITE, 'reception.bill_scan' in S.REWRITE)" 2>&1 | tail -1)
  [ "$TK" = "S1080 seed ok False False True" ] || restore "aaj_seed does not load as built on $p ($TK)"; done
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback|aaj_seed" | head -3)
[ -z "$bad" ] || restore "a service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
{ grep -v -F -- "$TAG" "$SCR/crontab.before"; echo "$CLINE"; } > "$SCR/crontab.want"
[ "$(wc -l < "$SCR/crontab.before")" = "$(( $(wc -l < "$SCR/crontab.want") - 1 ))" ] || restore "the new crontab would lose a line"
CRON_CHANGED=1; "$CRONTAB" - < "$SCR/crontab.want" || restore "the crontab could not be written"
[ "$(cron_n)" = 1 ] && cron_has || restore "the crontab line did not read back"
say "[4/6] order_flow_due.py placed, first count $FW; aaj_seed.py placed and read back; finance restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the doors answer; the crontab line $TAG in (every 5 min 07-22 IST)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
copydb "$LIVE_DB" "$SCR/copyS.db" || restore "a copy for the live shape"
SH=$(cd "$ROOT/finance" && DUTY_MAP_JSON="$DMAP" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 300 "$VPY" -W ignore -B -c "
import datetime as dt, sqlite3, aaj_kaam as A
rd = A.build_all('$SCR/copyS.db', dt.datetime.now())
it = {o['id']: o for o in rd['items'] if o.get('id') in ('reception.order_arrival', 'shavez.order_followup')}
c = sqlite3.connect('$SCR/copyS.db'); T = {d: n for d, n in c.execute('SELECT duty, n FROM order_flow_due')}
okk = all(i in it and it[i].get('err') is None and it[i].get('n') == T.get(i) for i in T) and len(T) == 2
print('S1080 shape: %s reception %s . Shavez %s' % ('ok' if okk else 'BAD', it.get('reception.order_arrival', {}).get('n'), it.get('shavez.order_followup', {}).get('n')))" 2>&1 | tail -1)
case "$SH" in "S1080 shape: ok "*) ;; *) restore "the live shape ($SH)";; esac
rm -f "$SCR/copyS.db"
say "[5/6] $SH  (Aaj ka kaam built on a copy; the counts are the table's)"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Backup: aaj_seed.py.bak_S1080_0b29d6bd. Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1080.sh"
