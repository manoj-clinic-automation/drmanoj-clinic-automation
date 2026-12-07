#!/bin/bash
# =============================================================================
#  install_S1179_SHORT_REORDER.sh · kit S1179 (07-Dec-2026, Sanjeevni session 652) · S651_SHORT_SUPPLY_PLAN kit B
#   NEW finance/order_short.py : a medicine that came short on a Marg bill, its window over and not "not needed now", ordered again by the
#       system (order_s778_again, kind 'short', by 'system:short', once per line); short twice -> the dealer who last billed it otherwise.
#   finance/order_flow_due.py 3f065657 -> TO : its 5-minute pass runs order_short after its rows.
#   finance/owner_book.py 64b8c6bc -> TO : his Purchase orders page -- the short-supply lines under For your information.
#   finance/order_sheet_pdf.py 924b1e59 -> TO : Darpan's print -- a system re-order as a PURANA row with its Order box.
#  [3/6] = the walk on copies of the live data (today off = the live files; tomorrow: an oracle from the book's tables + a made-up dealer),
#          the control.   [5/6] = what the first pass would write now (on a copy); then book.pages gets 'short' and short.since = today - 2.
#  One line (keeps running if the window closes; its output also in /root/deploy/S1179_install.log):
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1179kit && \cp -rp /root/deploy/repo/deploy_kits/S1179_SHORT_REORDER /tmp/s1179kit && : > /root/deploy/S1179_install.log && (setsid nohup bash /tmp/s1179kit/install_S1179_SHORT_REORDER.sh > /root/deploy/S1179_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1179_install.log)
#  (DRY=1 before bash: every gate, the walk and the control on copies; NOTHING written.)
# =============================================================================
set -u
KIT="S1179_SHORT_REORDER"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"; SPINE="${SPINE:-$ROOT/finance/spine/spine.db}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVCS=(clinic-finance)
FILES=("finance/order_flow_due.py 3f065657" "finance/owner_book.py 64b8c6bc" "finance/order_sheet_pdf.py 924b1e59")
NEWF=("finance/order_short.py")
READS=("finance/order_book.py e2e25a97" "finance/order_s778.py 9a8238b6" "finance/porders_s454.py 552f43d7" "finance/order_due_book.py cac1aeeb")
WALK_MIN="${WALK_MIN:-10}"; CONTROL_MIN="${CONTROL_MIN:-3}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1179_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else for s in "${SVCS[@]}"; do journalctl -u "$s" --since "@$T0" --no-pager 2>/dev/null; done; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
restart() { for s in "${SVCS[@]}"; do "$SYSTEMCTL" restart "$s" || return 1; done; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1179"; }
on_exit() { for r in "${FILES[@]}"; do rm -f "$(stg "${r%% *}")"; done; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
PAGES() { (cd /tmp && "$VPY" -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1]); r=c.execute(\"SELECT value FROM setting WHERE key='book.pages'\").fetchone(); print(r[0] if r else '-')" "$LIVE_DB" 2>/dev/null); }
SETPAGES() { (cd /tmp && "$VPY" -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1], timeout=30); c.execute(\"UPDATE setting SET value=? WHERE key='book.pages'\", (sys.argv[2],)); c.commit()" "$LIVE_DB" "$1"); }
PG0=""; SINCE0=""
SINCE() { (cd /tmp && "$VPY" -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1]); r=c.execute(\"SELECT value FROM setting WHERE key='short.since'\").fetchone(); print(r[0] if r else '-')" "$LIVE_DB" 2>/dev/null); }
SETSINCE() { (cd /tmp && "$VPY" -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1], timeout=30)
if sys.argv[2] == '-':
    c.execute(\"DELETE FROM setting WHERE key='short.since'\")
else:
    c.execute(\"INSERT INTO setting (key, value, note) VALUES ('short.since', ?, 'S1179: a short line whose window ended on/after this day is ordered again by the system') ON CONFLICT(key) DO UPDATE SET value=excluded.value\", (sys.argv[2],))
c.commit()" "$LIVE_DB" "$1"); }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  [ -n "$PG0" ] && [ "$PG0" != "-" ] && SETPAGES "$PG0" && say "   book.pages back at '$PG0'"
  for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"; b="$ROOT/$n.bak_S1179_$p"; [ -f "$b" ] && \cp -p "$b" "$ROOT/$n"; done
  for n in "${NEWF[@]}"; do [ -f "$ROOT/$n" ] && mv -f "$ROOT/$n" "$ROOT/$n.removed_S1179_$STAMP"; done
  [ -n "$SINCE0" ] && SETSINCE "$SINCE0"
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
alltop() { for r in "${FILES[@]}" "${NEWF[@]}"; do n="${r%% *}"; [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || return 1; done; }
walk() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" PYTHONHASHSEED=0 TZ=Asia/Kolkata SPINE_DB="$SPINE" timeout 1500 "$VPY" -u -W ignore -B "$KDIR/walk_s1179.py" "$1" "$2" "$SCR/copyW.db" ${3:-} 2>&1); }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for r in "${FILES[@]}" "${NEWF[@]}"; do n="${r%% *}"; [ "$(m5 "$KDIR/to/$(basename "$n")")" = "$(to_of "$n")" ] || { say "!! [1/6] the kit's $(basename "$n") is not at its TO pin - nothing installed"; exit 1; }; done
if alltop; then say "$KIT: ALREADY INSTALLED - the four files are at their TO pins."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for r in "${FILES[@]}" "${READS[@]}"; do n="${r%% *}"; p="${r#* }"; [ -s "$ROOT/$n" ] || stop "!! [2/6] $ROOT/$n is not there - STOP, nothing installed."
  [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] || stop "!! [2/6] $ROOT/$n is $(m5 "$ROOT/$n" | cut -c1-8), not $p - changed after this kit was built. STOP, nothing installed. Tell Claude."; done
for p in "$APY" "$VPY"; do for f in to/order_short.py to/order_flow_due.py to/owner_book.py to/order_sheet_pdf.py walk_s1179.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$p" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $p - nothing installed"; done; done
[ -s "$LIVE_DB" ] || stop "!! [2/6] the database is not there - nothing installed. Tell Claude."
for n in "${NEWF[@]}"; do [ -e "$ROOT/$n" ] && [ "$(m5 "$ROOT/$n")" != "$(to_of "$n")" ] && stop "!! [2/6] $ROOT/$n is there already and is not this kit's - STOP, nothing installed. Tell Claude."; done
say "[2/6] order_flow_due.py, owner_book.py and order_sheet_pdf.py at their FROM pins; order_short.py new; the files read at their pins; the kit compiles on both pythons"
layout "$SCR/new"; layout "$SCR/old"
for r in "${FILES[@]}" "${NEWF[@]}"; do \cp -p "$KDIR/to/$(basename "${r%% *}")" "$SCR/new/finance/"; done || stop "!! [3/6] could not lay out the walk - nothing installed"
copydb "$LIVE_DB" "$SCR/copyW.db" || stop "!! [3/6] could not copy the database - nothing installed"
W0=$(walk "$SCR/new/finance" "$SCR/old/finance" --control); R0=$(echo "$W0" | tail -1)
case "$R0" in "CONTROL: "*" went red as they must"*) a=${R0#CONTROL: }; [ "${a%%/*}" -ge "$CONTROL_MIN" ] || { echo "$W0" | tail -6 | cut -c1-220; stop "!! [3/6] the control: $R0 - nothing installed"; };;
  *) echo "$W0" | tail -4 | cut -c1-220; stop "!! [3/6] the control on the live file: $R0 - nothing installed";; esac
W1=$(walk "$SCR/new/finance" "$SCR/old/finance"); R1=$(echo "$W1" | tail -1)
case "$R1" in "S1179 walk "*) a=${R1#S1179 walk }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ] || { echo "$W1" | grep -E "^FAIL" | head -8 | cut -c1-260; stop "!! [3/6] the walk: $R1 - nothing installed"; };;
  *) echo "$W1" | tail -4 | cut -c1-220; stop "!! [3/6] the walk did not finish: $R1 - nothing installed";; esac
say "[3/6] the walk on copies of the live data: $R1; the control on the live file: $R0"
echo "$W1" | grep -E "^ok   (Z1|Z2|Z9)|^     tomorrow" | sed -E 's/[0-9]{10}/##########/g' | cut -c1-260
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
f0=$(hz 8106 /finance/healthz); [ "$f0" = 200 ] || stop "!! [4/6] before the install finance $f0 - nothing installed"
for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"; \cp -p "$ROOT/$n" "$ROOT/$n.bak_S1179_$p" && [ "$(m5 "$ROOT/$n.bak_S1179_$p" | cut -c1-8)" = "$p" ] || stop "!! [4/6] could not back up $n - nothing placed"; done
for r in "${FILES[@]}"; do n="${r%% *}"; S="$(stg "$n")"; ref="$ROOT/$n"
  { cat "$KDIR/to/$(basename "$n")" > "$S" && chmod --reference="$ref" "$S" 2>/dev/null; chown --reference="$ref" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
PLACING=1
for n in "${NEWF[@]}"; do S="$ROOT/$(dirname "$n")/.$(basename "$n").s1179"; ref="$ROOT/finance/order_flow_due.py"
  { cat "$KDIR/to/$(basename "$n")" > "$S" && chmod --reference="$ref" "$S" 2>/dev/null; chown --reference="$ref" "$S" 2>/dev/null; mv -f "$S" "$ROOT/$n"; } || restore "the new $n"
  [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
for r in "${FILES[@]}"; do n="${r%% *}"; mv -f "$(stg "$n")" "$ROOT/$n" || restore "the rename of $n"; [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
T0=$(date +%s); restart || restore "a restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200 8106 /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
for u in "8106 /finance/porders/flow" "8106 /finance/porders/s454/sheet.pdf" "8106 /finance/porders/s454/track"; do
  d=$(door ${u}); case "$d" in 404|000|5*) restore "${u#* } answers $d";; esac; done
TK=$(cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$VPY" -W ignore -B -c "
import order_short as S, order_flow_due as F, owner_book as O, order_sheet_pdf as P
print('S1179 modules ok', S.WORD, hasattr(F, '_write_before_s1179'), hasattr(O, '_model_before_s1179'), hasattr(P, '_s1163_card_rows_before_s1179'))" 2>&1 | tail -1)
[ "$TK" = "S1179 modules ok short True True True" ] || restore "the modules do not load ($TK)"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback" | head -3)
[ -z "$bad" ] || restore "a service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/6] the three files placed (backups .bak_S1179_*), order_short.py new, each read back; clinic-finance restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the doors answer; the module loads; the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
WOULD() { copydb "$LIVE_DB" "$SCR/p5.db" || { echo "no copy"; return; }
  (cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 300 "$VPY" -W ignore -B -c "
import sqlite3, sys
import order_short as S
c = sqlite3.connect(sys.argv[1], timeout=30)
c.execute(\"UPDATE setting SET value=? WHERE key='book.pages'\", (sys.argv[2],))
c.execute(\"INSERT INTO setting (key, value, note) VALUES ('short.since', ?, 'p5') ON CONFLICT(key) DO UPDATE SET value=excluded.value\", (sys.argv[3],)); c.commit()
try:
    P = S.plan(c)
except Exception as e:
    print('first pass: the order book is not fresh now -- the 5-minute pass decides once it is (%s)' % str(e)[:80]); P = None
if P is None:
    sys.exit(0)
w = [d for d in P if d['action'] == 'order']
print('first pass: %d to re-order . %d not needed (the engine does not list them) . %d already on a card' % (len(w), sum(1 for d in P if d['action'] == 'not_needed'), sum(1 for d in P if d['action'] == 'done')))
for d in P:
    print('  %s %s %s: %g of %g came, %d short%s' % (d['action'], d['sn'][:22], d['item'][:26], d['came'], d['packs'], d['short'], ('; the engine: %d' % d['qty']) if d['action'] == 'order' else ''))" "$SCR/p5.db" "$1" "$2" 2>&1 | grep -E "^first pass|^  " | head -20); rm -f "$SCR/p5.db"; }
PG0=$(PAGES); [ "$PG0" = "-" ] && restore "the setting book.pages is not there"
SINCE0=$(SINCE); SN1=$(TZ=Asia/Kolkata date -d '2 days ago' +%Y-%m-%d)
if echo ",$PG0," | tr -d ' ' | grep -qi ",short,"; then PG1="$PG0"; else PG1="${PG0:+$PG0,}short"; fi
AF=$(WOULD "$PG1" "$SN1")
case "$AF" in "first pass: "*) ;; *) restore "the short re-orders with 'short' on: $AF";; esac
SETSINCE "$SN1" && [ "$(SINCE)" = "$SN1" ] || restore "short.since could not be set"
SETPAGES "$PG1" && [ "$(PAGES)" = "$PG1" ] || { SETPAGES "$PG0"; restore "book.pages could not be set"; }
[ "${REHEARSE_RED_AT:-}" = 6 ] && restore "rehearsal: a forced red after the word"
say "[5/6] book.pages '$PG0' -> '$PG1'; short.since $SN1 (the 5-minute pass, 07:00-22:00, writes from now)."
echo "$AF" | sed 's/^/      /'
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1179.sh"
