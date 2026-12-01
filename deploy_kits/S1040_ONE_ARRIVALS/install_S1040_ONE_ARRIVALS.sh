#!/bin/bash
# =============================================================================
#  install_S1040_ONE_ARRIVALS.sh · kit S1040 (01-Dec-2026, Sanjeevni session 585) · the owner's word 11:42-11:43 IST ("Yes, please build carefully")
#  THE ORDER LIST'S STOCK = THE RECORD'S: Marg + every scanned bill not yet in Marg (the item ledger's list), then the orders still on the way;
#  a re-made list holds a dealer row it no longer carries by itself.
#   /root/finance/stock_figure.py  428effea : one block before main -- the one arrivals rule reads the untied scans waiting for Marg (kind 'bill')
#   /root/finance/stock_record.py  14caf248 : one block before main -- the record names such a bill; a tap its bill counts is not waiting twice
#   /root/finance/order_rules.py   a2162a9b : one block before main -- on the way less what a bill answered; the re-make holds rows / re-makes on a bill
#   /root/finance/record_judges.py 85c0d3e3 : one block before main -- the count judge: a tap its bill now counts is not a second delivery
#   finance.db : the stock record rebuilt once (stock_record.py --force, as its cron does); no setting written (arrival.untied_bills reads '1' when absent)
#  One line (AFTER S1033's):
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1040kit && \cp -rp /root/deploy/repo/deploy_kits/S1040_ONE_ARRIVALS /tmp/s1040kit && bash /tmp/s1040kit/install_S1040_ONE_ARRIVALS.sh
#  (DRY=1 before bash: every gate, the walk, the control and the same-check on copies; NOTHING written.)
# =============================================================================
set -u
KIT="S1040_ONE_ARRIVALS"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"; SPINE="${SPINE:-$ROOT/finance/spine/spine.db}"
FILES=("finance/stock_figure.py 428effea85a92efad43479414b2829ba"
       "finance/stock_record.py 14caf2480dad320a966f50a97be9d209"
       "finance/order_rules.py a2162a9b0d2ade750f434e563aa853de"
       "finance/record_judges.py 85c0d3e30180072cf8bb30b97866ac84")
READS=("finance/stock_watch.py 02894900" "finance/provisional_s781.py 96fe4810" "finance/scan_register.py 8fe7b85c" "finance/order_track.py c8b1659a"
       "finance/shelf_figure.py ae61397a" "finance/purchase_app.py 93d87921")
WALK_MIN="${WALK_MIN:-30}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1040_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; REBUILT=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
kf() { echo "$KDIR/$(basename "$1")"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$FIN_PORT$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1040"; }
on_exit() { for e in "${FILES[@]}"; do rm -f "$(stg "${e%% *}")"; done; release_lock; rm -rf "${SCR:?}"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
py() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 900 "$VPY" -u -W ignore -B "$@" 2>&1); }
restart() { "$SYSTEMCTL" restart "$FSVC"; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; f="$ROOT/$n"; b="$f.bak_S1040_${fr:0:8}"; [ -f "$b" ] && \cp -p "$b" "$f"; done
  restart || true
  [ "$REBUILT" = 1 ] && rebuild >/dev/null 2>&1 && say "   the stock record rebuilt again with the files put back"
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; say "   $n $(m5 "$ROOT/$n" | cut -c1-8) (expected ${fr:0:8})"; done
  say "   restarted: finance $(wait200 "$FIN_PORT" /finance/healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
rebuild() { (cd "$ROOT/finance" && FINANCE_DB="$LIVE_DB" SPINE_DB="$SPINE" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 600 flock -w 300 /tmp/stock_record.lock "$VPY" -W ignore -B "$ROOT/finance/stock_record.py" --build --force 2>/dev/null | tail -1); }
copydb() { py -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null; [ -s "$2" ]; }
walkok() { local r; r=$(echo "$1" | tail -1); case "$r" in "WALK "*) a=${r#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ];; *) false;; esac; }
layout() { local d="$1"; mkdir -p "$d/finance/finance_ui" "$d/finance/spine"
  \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.html "$ROOT"/finance/*.json "$ROOT"/finance/*.sql "$d/finance/" 2>/dev/null
  \cp -p "$ROOT"/finance/finance_ui/*.html "$d/finance/finance_ui/" 2>/dev/null; \cp -p "$ROOT"/shared/*.py "$d/finance/" 2>/dev/null
  \cp -p "$ROOT"/finance/spine/*.py "$ROOT"/finance/spine/*.json "$d/finance/spine/" 2>/dev/null; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
ALL=1
for e in "${FILES[@]}"; do n="${e%% *}"; to="$(to_of "$n")"
  [ -n "$to" ] && [ "$(m5 "$(kf "$n")")" = "$to" ] || { say "!! [1/6] the kit's $(basename "$n") is not at its TO pin - nothing installed"; exit 1; }
  [ "$(m5 "$ROOT/$n")" = "$to" ] || ALL=0; done
if [ "$ALL" = 1 ]; then say "$KIT: ALREADY INSTALLED - every file is at the new version."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"
  [ "$(m5 "$ROOT/$n")" = "$fr" ] || stop "!! [2/6] $ROOT/$n is $(m5 "$ROOT/$n" | cut -c1-8), expected ${fr:0:8} - changed after this kit was built. STOP, nothing installed. Tell Claude."; done
for r in "${READS[@]}"; do n="${r% *}"; p="${r#* }"; [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] || stop "!! [2/6] $ROOT/$n is not at $p - STOP, nothing installed. Tell Claude."; done
for p in "$APY" "$VPY"; do for f in stock_figure.py stock_record.py order_rules.py record_judges.py walk_s1040.py same_s1040.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$p" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $p - nothing installed"; done; done
[ -s "$SPINE" ] && [ -s "$LIVE_DB" ] || stop "!! [2/6] the database ($LIVE_DB) or the spine ($SPINE) is not there - nothing installed. Tell Claude."
say "[2/6] four files at their FROM pins; the six files read at their pins; the kit compiles on both pythons"
# [3/6] the walk on COPIES (twice), the control (the live files) red, and with no scan waiting the S1040 figures EQUAL the live files' for every item
layout "$SCR/new"; layout "$SCR/old"
for e in "${FILES[@]}"; do n="${e%% *}"; \cp -p "$(kf "$n")" "$SCR/new/$n" || stop "!! [3/6] could not lay out the walk - nothing installed"; done
copydb "$LIVE_DB" "$SCR/copyW.db" && copydb "$SPINE" "$SCR/spine.db" || stop "!! [3/6] could not take a copy of the database or the spine - nothing installed"
W1=$(py "$KDIR/walk_s1040.py" "$SCR/new/finance" "$SCR/copyW.db" "$SCR/spine.db"); R1=$(echo "$W1" | tail -1)
walkok "$W1" || { echo "$W1" | grep -E "^FAIL|Error" | head -6 | cut -c1-200; stop "!! [3/6] the walk: $R1 - nothing installed"; }
W2=$(py "$KDIR/walk_s1040.py" "$SCR/new/finance" "$SCR/copyW.db" "$SCR/spine.db")
[ "$(echo "$W2" | tail -1)" = "$R1" ] || stop "!! [3/6] the walk a second time: $(echo "$W2" | tail -1) - nothing installed"
W0=$(py "$KDIR/walk_s1040.py" "$SCR/old/finance" "$SCR/copyW.db" "$SCR/spine.db")
echo "$W0" | grep -q "^FAIL W02 " || stop "!! [3/6] the control on the live files did not go red ($(echo "$W0" | tail -1)) - nothing installed"
S0=$(SPINE_DB="$SCR/spine.db" py "$KDIR/same_s1040.py" "$SCR/old/finance" "$SCR/copyW.db" "$SCR/spine.db" "$SCR/same_old.json" --none | tail -1)
S1=$(SPINE_DB="$SCR/spine.db" py "$KDIR/same_s1040.py" "$SCR/new/finance" "$SCR/copyW.db" "$SCR/spine.db" "$SCR/same_new.json" --none | tail -1)
cmp -s "$SCR/same_old.json" "$SCR/same_new.json" || stop "!! [3/6] with no scan waiting the figures differ from the live files' ($S0 / $S1) - nothing installed"
say "[3/6] the walk on copies: $R1, twice; the control red on the live files ($(echo "$W0" | tail -1)); no scan waiting: every item's figures and the on-the-way EQUAL ($(echo "$S1" | cut -c11-60))"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk, the control and the same-check green; NOTHING written"; exit 0; fi
f0=$(hz "$FIN_PORT" /finance/healthz)
[ "$f0" = 200 ] || stop "!! [4/6] before the install finance healthz $f0 - nothing installed"
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; b="$ROOT/$n.bak_S1040_${fr:0:8}"
  { \cp -p "$ROOT/$n" "$b" && [ "$(m5 "$b")" = "$fr" ]; } || stop "!! [4/6] could not write the backup of $n - nothing placed"; done
REF="$ROOT/finance/order_rules.py"
for e in "${FILES[@]}"; do n="${e%% *}"; S="$(stg "$n")"
  { cat "$(kf "$n")" > "$S" && chmod --reference="$REF" "$S" 2>/dev/null; chown --reference="$REF" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
PLACING=1
for e in "${FILES[@]}"; do n="${e%% *}"; mv -f "$(stg "$n")" "$ROOT/$n" || restore "the rename of $n"
  [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
T0=$(date +%s); restart || restore "the restart of $FSVC"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200 "$FIN_PORT" /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
for u in /finance/porders/api/today/healthz /finance/porders/flow /finance/stockcheck/ /finance/darpan/kal/api/healthz; do d=$(door "$u"); case "$d" in 404|000|5*) restore "$u answers $d";; esac; done
for p in "$APY" "$VPY"; do TK=$(cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$p" -W ignore -B -c "
import stock_figure as SF, stock_record as R, order_rules as O, record_judges as J
print('S1040 modules ok', SF.KIT_S1040, hasattr(SF, '_scan_lines_before_s1040'), hasattr(R, '_waiting_lines_before_s1040'), hasattr(O, '_s997_relist_before_s1040'), hasattr(J, '_deliveries_before_s1040'))" 2>&1 | tail -1)
  [ "$TK" = "S1040 modules ok S1040_ONE_ARRIVALS True True True True" ] || restore "the modules do not load on $p ($TK)"; done
sleep "${NAP:-3}"; bad=$(flog | grep -iE "S1040 .*fell back|Traceback" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/6] four files placed and read back; $FSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), finance $c1, the doors answer, the modules load on both pythons, the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
copydb "$LIVE_DB" "$SCR/copyS.db" || restore "a copy for the live shape"
S2=$(py "$KDIR/same_s1040.py" "$SCR/old/finance" "$SCR/copyS.db" "$SPINE" "$SCR/real_old.json" | tail -1)
S3=$(py "$KDIR/same_s1040.py" "$ROOT/finance" "$SCR/copyS.db" "$SPINE" "$SCR/real_new.json" | tail -1)
case "$S3" in "SAME-DUMP "*) ;; *) restore "the live shape ($S3)";; esac
DIFF=$(py -c "
import json,sys
a=json.load(open(sys.argv[1]));b=json.load(open(sys.argv[2]))
d=[(k,round(b['items'][k][0]-a['items'][k][0],1)) for k in sorted(b['items']) if isinstance(a['items'].get(k,[0])[0],(int,float)) and isinstance(b['items'][k][0],(int,float)) and abs(b['items'][k][0]-a['items'][k][0])>0.01]
w=[k for k in a['on_order'] if b['on_order'].get(k)!=a['on_order'][k]]
print('%d medicines now count a scanned bill not yet in Marg (%s); on the way: %d lines answered by a bill' % (len(d), ', '.join('%s +%g' % x for x in d[:6]) or 'none waiting', len(w)))" "$SCR/real_old.json" "$SCR/real_new.json" | tail -1)
rm -f "$SCR/copyS.db"
REBUILT=1; RB=$(rebuild)
case "$RB" in *'"ok": true'*) ;; *) restore "the stock record's rebuild ($(echo "$RB" | cut -c1-120))";; esac
say "[5/6] on a copy: $DIFF; the stock record rebuilt"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Backups: *.bak_S1040_*. Undo: bash /root/deploy/repo/deploy_kits/S1040_ONE_ARRIVALS/undo_s1040.sh"
