#!/bin/bash
# =============================================================================
#  install_S1161_SCAN_DUTY_ON_BOOK.sh · kit S1161 (07-Dec-2026, Sanjeevni session 644) · S617_BUILD_SEQUENCE row 9 (SJ-6, K4b-2)
#   finance/order_due_book.py  12f9ac36 -> TO : + scan_due / tap_only (an order asks for its paper only when its goods came on her tap alone)
#   finance/order_flow_due.py  715e6df8 -> TO : + the row 'reception.bill_scan_orders' (deleted while 'flow' is off or the book is stale)
#   finance/porders_s454.py    387299a0 -> TO : "Bill scan karna hai" lists the same orders (scan_lines filtered, one block)
#   claude_code_briefs/DUTY_MAP.json v30 arrives by the git pull of the line below (the parent's, PLANNED on board/_numbers) -- read here,
#   never written: reception.bill_scan's order half = COALESCE(the row, the old order half). Safe before this install (no row = the old count).
#  [3/6] = the walk on copies of the real data (an oracle: the v29 map's own order half x the book's table), the control on the live files.
#  [5/6] = one pass of order_flow_due.py write (what the 5-minute cron does), then the duty's count read before and after on a copy.
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1161kit && \cp -rp /root/deploy/repo/deploy_kits/S1161_SCAN_DUTY_ON_BOOK /tmp/s1161kit && bash /tmp/s1161kit/install_S1161_SCAN_DUTY_ON_BOOK.sh
#  (DRY=1 before bash: every gate, the walk and the control on copies; NOTHING written.)
# =============================================================================
set -u
KIT="S1161_SCAN_DUTY_ON_BOOK"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"; SPINE="${SPINE:-$ROOT/finance/spine/spine.db}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVCS=(clinic-finance)
FILES=("finance/order_due_book.py 12f9ac36" "finance/order_flow_due.py 715e6df8" "finance/porders_s454.py 387299a0")
NEWF=()
READS=("finance/order_flow.py 78934f05" "finance/order_book.py 35988fbc" "finance/aaj_seed.py 3fe6b45a")
DMAP="${DMAP:-$ROOT/deploy/repo/claude_code_briefs/DUTY_MAP.json}"
WALK_MIN="${WALK_MIN:-10}"; CONTROL_MIN="${CONTROL_MIN:-3}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1161_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else for s in "${SVCS[@]}"; do journalctl -u "$s" --since "@$T0" --no-pager 2>/dev/null; done; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
restart() { for s in "${SVCS[@]}"; do "$SYSTEMCTL" restart "$s" || return 1; done; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1161"; }
on_exit() { for r in "${FILES[@]}" "${NEWF[@]}"; do rm -f "$(stg "${r%% *}")"; done; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"; b="$ROOT/$n.bak_S1161_$p"; [ -f "$b" ] && \cp -p "$b" "$ROOT/$n"; done
  for n in "${NEWF[@]}"; do rm -f "$ROOT/$n"; done
  restart || true
  for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"; say "   $n $( [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] && echo "back at $p" || echo 'NOT BACK')"; done
  for n in "${NEWF[@]}"; do say "   $n $( [ -e "$ROOT/$n" ] && echo 'STILL THERE' || echo 'taken out')"; done
  say "   restarted: finance $(wait200 8106 /finance/healthz). Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { (cd /tmp && "$VPY" -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null 2>&1); [ -s "$2" ]; }
layout() { local d="$1"; mkdir -p "$d/finance/finance_ui" "$d/finance/spine"
  \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.html "$ROOT"/finance/*.json "$ROOT"/finance/*.sql "$d/finance/" 2>/dev/null
  \cp -p "$ROOT"/finance/finance_ui/*.html "$d/finance/finance_ui/" 2>/dev/null; \cp -p "$ROOT"/shared/*.py "$d/finance/" 2>/dev/null
  \cp -p "$ROOT"/finance/spine/*.py "$ROOT"/finance/spine/*.json "$d/finance/spine/" 2>/dev/null; }
alltop() { for r in "${FILES[@]}" "${NEWF[@]}"; do n="${r%% *}"; [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || return 1; done; }
walk() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" PYTHONHASHSEED=0 TZ=Asia/Kolkata SPINE_DB="$SPINE" FINANCE_DB="$SCR/copyW.db" timeout 900 "$VPY" -u -W ignore -B "$KDIR/walk_s1161.py" "$1" "$2" "$SCR/copyW.db" "$DMAP" "$KDIR/DUTY_MAP_v29.json" "$ROOT/finance/aaj_seed.py" ${3:-} 2>&1); }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for r in "${FILES[@]}" "${NEWF[@]}"; do n="${r%% *}"; [ "$(m5 "$KDIR/to/$(basename "$n")")" = "$(to_of "$n")" ] || { say "!! [1/6] the kit's $(basename "$n") is not at its TO pin - nothing installed"; exit 1; }; done
if alltop; then say "$KIT: ALREADY INSTALLED - order_due_book.py, order_flow_due.py and porders_s454.py are at their TO pins."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for r in "${FILES[@]}" "${READS[@]}"; do n="${r%% *}"; p="${r#* }"; [ -s "$ROOT/$n" ] || stop "!! [2/6] $ROOT/$n is not there - STOP, nothing installed."
  [ "$(m5 "$ROOT/$n" | cut -c1-8)" = "$p" ] || stop "!! [2/6] $ROOT/$n is $(m5 "$ROOT/$n" | cut -c1-8), not $p - changed after this kit was built. STOP, nothing installed. Tell Claude."; done
for n in "${NEWF[@]}"; do [ -e "$ROOT/$n" ] && stop "!! [2/6] $ROOT/$n is already there (not this kit's) - STOP, nothing installed. Tell Claude."; done
for p in "$APY" "$VPY"; do for f in to/order_due_book.py to/order_flow_due.py to/porders_s454.py walk_s1161.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$p" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $p - nothing installed"; done; done
[ -s "$LIVE_DB" ] || stop "!! [2/6] the database is not there - nothing installed. Tell Claude."
[ "$(m5 "$DMAP")" = "$(awk '$2=="claude_code_briefs/DUTY_MAP.json"{print $1}' "$KDIR/TO_PINS.md5")" ] || stop "!! [2/6] the duty map is not v30 (the git pull did not bring it) - nothing installed. Tell Claude."
say "[2/6] order_due_book, order_flow_due, porders_s454 at their FROM pins; order_flow, order_book, aaj_seed at the pins read; the duty map is v30; the kit compiles on both pythons"
layout "$SCR/new"; layout "$SCR/old"
for f in order_due_book.py order_flow_due.py porders_s454.py; do \cp -p "$KDIR/to/$f" "$SCR/new/finance/$f" || stop "!! [3/6] could not lay out the walk - nothing installed"; done
copydb "$LIVE_DB" "$SCR/copyW.db" || stop "!! [3/6] could not take a copy of the database - nothing installed"
W0=$(walk "$SCR/old/finance" "$SCR/old/finance" --control); R0=$(echo "$W0" | tail -1)
case "$R0" in "CONTROL: "*" went red as they must") a=${R0#CONTROL: }; [ "${a%%/*}" -ge "$CONTROL_MIN" ] || { echo "$W0" | tail -6 | cut -c1-220; stop "!! [3/6] the control: $R0 - nothing installed"; };;
  *) echo "$W0" | tail -4 | cut -c1-220; stop "!! [3/6] the control on the live files: $R0 - nothing installed";; esac
W1=$(walk "$SCR/new/finance" "$SCR/old/finance"); R1=$(echo "$W1" | tail -1)
case "$R1" in "S1161 walk "*) a=${R1#S1161 walk }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ] || { echo "$W1" | grep -E "^FAIL" | head -8 | cut -c1-220; stop "!! [3/6] the walk: $R1 - nothing installed"; };;
  *) echo "$W1" | tail -4 | cut -c1-220; stop "!! [3/6] the walk did not finish: $R1 - nothing installed";; esac
say "[3/6] the walk on copies of the live data: $R1; the control on the live files: $R0"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
f0=$(hz 8106 /finance/healthz); [ "$f0" = 200 ] || stop "!! [4/6] before the install finance $f0 - nothing installed"
for r in "${FILES[@]}"; do n="${r%% *}"; p="${r#* }"; \cp -p "$ROOT/$n" "$ROOT/$n.bak_S1161_$p" && [ "$(m5 "$ROOT/$n.bak_S1161_$p" | cut -c1-8)" = "$p" ] || stop "!! [4/6] could not back up $n - nothing placed"; done
for r in "${FILES[@]}" "${NEWF[@]}"; do n="${r%% *}"; S="$(stg "$n")"; ref="$ROOT/finance/order_flow_due.py"
  { cat "$KDIR/to/$(basename "$n")" > "$S" && chmod --reference="$ref" "$S" 2>/dev/null; chown --reference="$ref" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
PLACING=1
for r in "${NEWF[@]}" "${FILES[@]}"; do n="${r%% *}"; mv -f "$(stg "$n")" "$ROOT/$n" || restore "the rename of $n"; [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
T0=$(date +%s); restart || restore "a restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200 8106 /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
for u in "8106 /finance/porders" "8106 /finance/porders/s454/scan" "8106 /finance/porders/flow" "8106 /finance/approvals"; do
  d=$(door ${u}); case "$d" in 404|000|5*) restore "${u#* } answers $d";; esac; done
TK=$(cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$VPY" -W ignore -B -c "
import order_due_book as D, order_flow_due as Q, porders_s454 as S
print('S1161 modules ok', D.S1161_KIT, callable(S._scan_lines_before_s1161) and callable(Q.s1161_row))" 2>&1 | tail -1)
[ "$TK" = "S1161 modules ok S1161_SCAN_DUTY_ON_BOOK True" ] || restore "the modules do not load ($TK)"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback" | head -3)
[ -z "$bad" ] || restore "a service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/6] order_due_book, order_flow_due, porders_s454 placed (backups .bak_S1161_*) and read back; clinic-finance restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the doors answer; the modules load; the log clean"
DUE() { copydb "$LIVE_DB" "$SCR/p5.db" || { echo "no copy"; return; }; (cd /tmp && "$VPY" -c "
import sqlite3, json, sys
c = sqlite3.connect(sys.argv[1]); d = json.load(open(sys.argv[2], encoding='utf-8'))
q = [x for x in d['duties'] if x['id'] == 'reception.bill_scan'][0]['due_sql']
r = c.execute(\"SELECT n, ids FROM order_flow_due WHERE duty='reception.bill_scan_orders'\").fetchone() if c.execute(\"SELECT 1 FROM sqlite_master WHERE name='order_flow_due'\").fetchone() else None
print('Bill scan karna hai %s (orders from the book: %s)' % (c.execute(q).fetchone()[0], ('[' + (r[1] or '') + ']') if r else 'none -- the old count'))" "$SCR/p5.db" "$DMAP" 2>&1 | tail -1); rm -f "$SCR/p5.db"; }
B4=$(DUE)
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
WR=$(cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" FINANCE_DB="$LIVE_DB" TZ=Asia/Kolkata timeout 300 "$VPY" -W ignore -B order_flow_due.py write 2>&1 | tail -1)
case "$WR" in *'"reception.bill_scan_orders"'*) ;; *) restore "the duty pass did not write its rows: $(echo "$WR" | cut -c1-160)";; esac
AF=$(DUE)
say "[5/6] the duty pass ran once (the cron runs it every 5 minutes). $B4 -- now $AF"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1161.sh"
