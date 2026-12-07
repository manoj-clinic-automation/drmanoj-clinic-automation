#!/bin/bash
# =============================================================================
#  install_S1182_NIGHT_CHECKS_AGREE.sh · kit S1182 (08-Dec-2026, Sanjeevni session 653) · night 1 toward SJ-7 kit 6 (the 00:20 run of 08-Dec)
#   finance/data_doctor.py 9d8b4383 -> TO : the nightly check's I-8 names an order only when the record's waiting units + the units on the
#       way pass the units ordered (a part delivery -- the scanned part waiting for Marg, the rest due -- is no longer a red).
#   finance/order_track.py d7ee352e -> TO : carry_pass closes an open carry whose line the order book reads came / dropped (dropped_by
#       book_<state>, audited, one way) when book.pages names 'carry'.
#  [3/6] = the walk on copies of the live data (oracles from the tables; made-up cases: a real double count, carries of open lines), the control.
#  [5/6] = book.pages + 'carry'; the close run once now through the placed file's own function (what the 5-minute tick would do); the
#          nightly check's order-book part read on a copy of the live data: I-8 N -> M, FALSE_CARRY N -> M.
#  One line (keeps running if the window closes; its output also in /root/deploy/S1182_install.log):
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1182kit && \cp -rp /root/deploy/repo/deploy_kits/S1182_NIGHT_CHECKS_AGREE /tmp/s1182kit && : > /root/deploy/S1182_install.log && (setsid nohup bash /tmp/s1182kit/install_S1182_NIGHT_CHECKS_AGREE.sh > /root/deploy/S1182_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1182_install.log)
#  (DRY=1 before bash: every gate, the walk and the control on copies; NOTHING written.)
# =============================================================================
set -u
KIT="S1182_NIGHT_CHECKS_AGREE"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"; SPINE="${SPINE:-$ROOT/finance/spine/spine.db}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVCS=(clinic-finance)
FILES=("finance/data_doctor.py 9d8b4383" "finance/order_track.py d7ee352e")
READS=("finance/order_book.py e2e25a97" "finance/order_due_book.py cac1aeeb" "finance/order_rules.py 1371589b" "finance/order_sheet.py b3c00c87" "finance/order_track_book.py 415b8c80" "finance/purchase_app.py 2e61d214")
WALK_MIN="${WALK_MIN:-10}"; CONTROL_MIN="${CONTROL_MIN:-5}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1182_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else for s in "${SVCS[@]}"; do journalctl -u "$s" --since "@$T0" --no-pager 2>/dev/null; done; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
restart() { for s in "${SVCS[@]}"; do "$SYSTEMCTL" restart "$s" || return 1; done; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1182"; }
on_exit() { for r in "${FILES[@]}"; do rm -f "$(stg "${r%% *}")"; done; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
PAGES() { (cd /tmp && "$VPY" -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1]); r=c.execute(\"SELECT value FROM setting WHERE key='book.pages'\").fetchone(); print(r[0] if r else '-')" "$LIVE_DB" 2>/dev/null); }
SETPAGES() { (cd /tmp && "$VPY" -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1], timeout=30); c.execute(\"UPDATE setting SET value=? WHERE key='book.pages'\", (sys.argv[2],)); c.commit()" "$LIVE_DB" "$1"); }
REOPEN() { (cd /tmp && "$VPY" -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1], timeout=30); n=c.execute(\"UPDATE order_carry SET dropped_at=NULL, dropped_by=NULL WHERE dropped_by IN ('book_came','book_dropped') AND done_at IS NULL\").rowcount; c.commit(); print(n)" "$LIVE_DB" 2>/dev/null); }
PG0=""
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  [ -n "$PG0" ] && [ "$PG0" != "-" ] && SETPAGES "$PG0" && say "   book.pages back at '$PG0'"
  say "   carries closed by this kit opened again: $(REOPEN)"
  for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"; b="$ROOT/$n.bak_S1182_$p"; [ -f "$b" ] && \cp -p "$b" "$ROOT/$n"; done
  restart || true
  for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"; say "   $n $( [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] && echo "back at $p" || echo 'NOT BACK')"; done
  say "   restarted: finance $(wait200 8106 /finance/healthz). Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { (cd /tmp && "$VPY" -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null 2>&1); [ -s "$2" ]; }
layout() { local d="$1"; mkdir -p "$d/finance/finance_ui" "$d/finance/spine"
  \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.html "$ROOT"/finance/*.json "$ROOT"/finance/*.sql "$d/finance/" 2>/dev/null
  \cp -p "$ROOT"/finance/finance_ui/*.html "$d/finance/finance_ui/" 2>/dev/null; \cp -p "$ROOT"/shared/*.py "$d/finance/" 2>/dev/null
  \cp -p "$ROOT"/finance/spine/*.py "$ROOT"/finance/spine/*.json "$d/finance/spine/" 2>/dev/null; }
alltop() { for r in "${FILES[@]}"; do n="${r%% *}"; [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || return 1; done; }
walk() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" PYTHONHASHSEED=0 TZ=Asia/Kolkata SPINE_DB="$SPINE" timeout 1500 "$VPY" -u -W ignore -B "$KDIR/walk_s1182.py" "$1" "$2" "$SCR/copyW.db" ${3:-} 2>&1); }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for r in "${FILES[@]}"; do n="${r%% *}"; [ "$(m5 "$KDIR/to/$(basename "$n")")" = "$(to_of "$n")" ] || { say "!! [1/6] the kit's $(basename "$n") is not at its TO pin - nothing installed"; exit 1; }; done
if alltop; then say "$KIT: ALREADY INSTALLED - data_doctor.py and order_track.py are at their TO pins."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for r in "${FILES[@]}" "${READS[@]}"; do n="${r%% *}"; p="${r#* }"; [ -s "$ROOT/$n" ] || stop "!! [2/6] $ROOT/$n is not there - STOP, nothing installed."
  [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] || stop "!! [2/6] $ROOT/$n is $(m5 "$ROOT/$n" | cut -c1-8), not $p - changed after this kit was built. STOP, nothing installed. Tell Claude."; done
for p in "$APY" "$VPY"; do for f in to/data_doctor.py to/order_track.py walk_s1182.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$p" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $p - nothing installed"; done; done
[ -s "$LIVE_DB" ] || stop "!! [2/6] the database is not there - nothing installed. Tell Claude."
say "[2/6] data_doctor.py and order_track.py at their FROM pins; the files read at their pins; the kit compiles on both pythons"
layout "$SCR/new"; layout "$SCR/old"
for r in "${FILES[@]}"; do \cp -p "$KDIR/to/$(basename "${r%% *}")" "$SCR/new/finance/"; done || stop "!! [3/6] could not lay out the walk - nothing installed"
copydb "$LIVE_DB" "$SCR/copyW.db" || stop "!! [3/6] could not copy the database - nothing installed"
W0=$(walk "$SCR/new/finance" "$SCR/old/finance" --control); R0=$(echo "$W0" | tail -1)
case "$R0" in "CONTROL: "*" went red as they must"*) a=${R0#CONTROL: }; [ "${a%%/*}" -ge "$CONTROL_MIN" ] || { echo "$W0" | tail -6 | cut -c1-220; stop "!! [3/6] the control: $R0 - nothing installed"; };;
  *) echo "$W0" | tail -4 | cut -c1-220; stop "!! [3/6] the control on the live file: $R0 - nothing installed";; esac
W1=$(walk "$SCR/new/finance" "$SCR/old/finance"); R1=$(echo "$W1" | tail -1)
case "$R1" in "S1182 walk "*) a=${R1#S1182 walk }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ] || { echo "$W1" | grep -E "^FAIL" | head -8 | cut -c1-260; stop "!! [3/6] the walk: $R1 - nothing installed"; };;
  *) echo "$W1" | tail -4 | cut -c1-220; stop "!! [3/6] the walk did not finish: $R1 - nothing installed";; esac
say "[3/6] the walk on copies of the live data: $R1; the control on the live files: $R0"
echo "$W1" | grep -E "^ok   (W1|W3|W4|W10) " | sed -E 's/[0-9]{10}/##########/g' | cut -c1-260
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
f0=$(hz 8106 /finance/healthz); [ "$f0" = 200 ] || stop "!! [4/6] before the install finance $f0 - nothing installed"
for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"; \cp -p "$ROOT/$n" "$ROOT/$n.bak_S1182_$p" && [ "$(m5 "$ROOT/$n.bak_S1182_$p" | cut -c1-8)" = "$p" ] || stop "!! [4/6] could not back up $n - nothing placed"; done
for r in "${FILES[@]}"; do n="${r%% *}"; S="$(stg "$n")"; ref="$ROOT/$n"
  { cat "$KDIR/to/$(basename "$n")" > "$S" && chmod --reference="$ref" "$S" 2>/dev/null; chown --reference="$ref" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
PLACING=1
for r in "${FILES[@]}"; do n="${r%% *}"; mv -f "$(stg "$n")" "$ROOT/$n" || restore "the rename of $n"; [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
T0=$(date +%s); restart || restore "a restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200 8106 /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
for u in "8106 /finance/porders/s454/track" "8106 /finance/porders/flow"; do
  d=$(door ${u}); case "$d" in 404|000|5*) restore "${u#* } answers $d";; esac; done
TK=$(cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$VPY" -W ignore -B -c "
import order_track as T, data_doctor as D
print('S1182 module ok', T.KIT_S1182, hasattr(T, '_carry_pass_before_s1182'), D.KIT_S1182, hasattr(D, '_b_book_before_s1182'))" 2>&1 | tail -1)
[ "$TK" = "S1182 module ok S1182_NIGHT_CHECKS_AGREE True S1182_NIGHT_CHECKS_AGREE True" ] || restore "the modules do not load ($TK)"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback" | head -3)
[ -z "$bad" ] || restore "a service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/6] data_doctor.py and order_track.py placed (backups .bak_S1182_9d8b4383, .bak_S1182_d7ee352e) and read back; clinic-finance restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the doors answer; the modules load; the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
PG0=$(PAGES); case ",$PG0," in *",carry,"*) PG1="$PG0";; *) PG1="$PG0,carry";; esac
[ "$PG0" != "-" ] && SETPAGES "$PG1" || restore "book.pages could not be set"
[ "$(PAGES)" = "$PG1" ] || restore "book.pages did not read back"
CL=$(cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 300 "$VPY" -W ignore -B -c "
import sqlite3, sys, datetime as dt
import order_track as T
c = sqlite3.connect(sys.argv[1], timeout=60)
now = dt.datetime.now().replace(microsecond=0)
try:
    rows = T.s1182_settled(c, now)
except Exception as e:
    print('close: the book is not fresh (%r) -- the 5-minute tick closes them' % (e,)); sys.exit(0)
n = T.s1182_close(c, now, 'install')
print('close: %d carries the book has settled closed%s' % (n, (' -- ' + ' . '.join('%s (%s)' % (r[1], r[3]) for r in rows)) if rows else ''))" "$LIVE_DB" 2>&1 | grep -E "^close: " | head -1)
case "$CL" in "close: "*) ;; *) restore "the close could not run: $CL";; esac
NOWP=$(copydb "$LIVE_DB" "$SCR/p5.db" && cd "$SCR/old/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 300 "$VPY" -W ignore -B -c "
import sqlite3, sys, importlib
sys.path.insert(0, '.')
import data_doctor as D0
c = sqlite3.connect(sys.argv[1], timeout=30); c.row_factory = sqlite3.Row
a = D0.b_book(c); o = D0.o_false_carry(c)
sys.path.insert(0, sys.argv[2]); del sys.modules['data_doctor']
import data_doctor as D1
b = D1.b_book(c)
i8 = lambda fs: len([f for f in fs if f[0] == 'ORDER_AGREE' and str(f[3]).startswith('I-8: order ')])
print('night check now: I-8 %d -> %d . FALSE_CARRY %d' % (i8(a), i8(b), len(o)))" "$SCR/p5.db" "$ROOT/finance" 2>&1 | grep -E "^night check" | head -1); rm -f "$SCR/p5.db"
case "$NOWP" in "night check now: "*) ;; *) restore "the night check could not be read after placing: $NOWP";; esac
[ "${REHEARSE_RED_AT:-}" = 6 ] && restore "rehearsal: a forced red after placing"
say "[5/6] book.pages +carry; $CL; $NOWP"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1182.sh"
