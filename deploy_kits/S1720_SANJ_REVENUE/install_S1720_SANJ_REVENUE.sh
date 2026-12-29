#!/bin/bash
# =============================================================================
#  install_S1720_SANJ_REVENUE.sh . Sanjeevni, session 817, 29-Dec-2026 -- the Sanjeevni revenue page (D1747; his FINAL 18:50 on mock-up v1.4):
#  /finance/sanjeevni/revenue for his login only -- My revenue . The year . The month's work . Expenses . Settings; /api/month for the parent.
#  /root/finance: NEW sanjeevni_revenue.py; sanjeevni_day.py f3d7fae5 -> TO (one guarded mount block in init);
#  finance_ui/finance_approvals.html 74424710 -> TO (one link 'Revenue' in the Hub's Go to > Returns & sale). crontab +1 line # S1720_SANJ_REVENUE.
#  finance.db: NEW tables sanj_rev_month, sanj_rev_line (the figures), sanj_expense, sanj_expense_head, sanj_rev_setting (his entries).
#  After the restart: April..November frozen once, December figured, the months read back. Restarts clinic-finance.
#  Off without a restart: touch /root/finance/_off/S1720_SANJ_REVENUE (the nightly stops; the page stays, read-only figures).
#  Proof: walk_s1720 on a copy of the live finance.db (control: the live files, red).
# =============================================================================
set -u
KIT="S1720_SANJ_REVENUE"
KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FIN="${FIN:-$ROOT/finance}"; FPY="${FPY:-/usr/bin/python3}"; LIVE_DB="${LIVE_DB:-$FIN/finance.db}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
NEWF="sanjeevni_revenue.py"; DAYF="sanjeevni_day.py"; HUBF="finance_ui/finance_approvals.html"; FROM_DAY=f3d7fae5; FROM_HUB=74424710; MARK="# $KIT"
CRONLINE="50 2 * * * [ -e $FIN/_off/$KIT ] || (cd /tmp && TZ=Asia/Kolkata flock -n /tmp/s1720_rev.lock nice -n 10 $FPY -B $FIN/$NEWF figure --db $LIVE_DB >> $FIN/sanjeevni_revenue.log 2>&1) ; $FIN/pulse_mark.sh sanjeevni_revenue.py \$? $MARK"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1720_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:8106/finance/healthz"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 20 -w '%{http_code}' "http://127.0.0.1:8106$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$SVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
cr_read() { if [ -n "${CRONTAB_FILE:-}" ]; then cat "$CRONTAB_FILE" 2>/dev/null; else crontab -l 2>/dev/null; fi; }
cr_write() { if [ -n "${CRONTAB_FILE:-}" ]; then cat > "$CRONTAB_FILE"; else crontab -; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$FIN/.$NEWF.s1720" "$FIN/.$DAYF.s1720" "$FIN/finance_ui/.finance_approvals.html.s1720"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  ROOT="$ROOT" FIN="$FIN" FPY="$FPY" LIVE_DB="$LIVE_DB" SYSTEMCTL="$SYSTEMCTL" SVC="$SVC" CRONTAB_FILE="${CRONTAB_FILE:-}" bash "$KDIR/undo_s1720.sh" 2>&1 | sed 's/^/   /'
  say "   finance $(wait200). Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { (cd /tmp && "$FPY" -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null 2>&1); [ -s "$2" ]; }
layout() { mkdir -p "$1/finance_ui" "$1/spine"; \cp -p "$FIN"/*.py "$FIN"/*.json "$1/" 2>/dev/null; \cp -p "$FIN/$HUBF" "$1/finance_ui/" 2>/dev/null
           \cp -p "$FIN"/spine/*.py "$FIN"/spine/*.json "$1/spine/" 2>/dev/null; rm -rf "$1/_off" "$1/_cache"; }
pyw() { (cd /tmp && PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout "${WT:-600}" "$FPY" -W ignore -B "$@" 2>&1); }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/5] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for x in $NEWF $DAYF $HUBF; do [ -n "$(to_of $x)" ] && [ "$(m5 "$KDIR/to/$x")" = "$(to_of $x)" ] || { say "!! [1/5] the kit's $x is not at its TO pin - nothing installed"; exit 1; }; done
[ "$(m5 "$FIN/$NEWF")" = "$(to_of $NEWF)" ] && [ "$(m5 "$FIN/$DAYF")" = "$(to_of $DAYF)" ] && [ "$(m5 "$FIN/$HUBF")" = "$(to_of $HUBF)" ] && cr_read | grep -qF "$MARK" && { say "$KIT: ALREADY INSTALLED."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/5] DRY RUN: kit gates green; no lock"
else for _t in $(seq 1 40); do mkdir "$LOCK" 2>/dev/null && { TOOK_LOCK=1; break; }; sleep "${LOCKNAP:-15}"; done
  [ "$TOOK_LOCK" = 1 ] || { say "!! [1/5] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; }
  echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/5] kit gates green; the build lock taken by $KIT"; fi
[ "$(m5 "$FIN/$DAYF" | cut -c1-8)" = "$FROM_DAY" ] || stop "!! [2/5] $FIN/$DAYF is $(m5 "$FIN/$DAYF" | cut -c1-8), not $FROM_DAY - STOP, nothing installed. Tell Claude."
[ "$(m5 "$FIN/$HUBF" | cut -c1-8)" = "$FROM_HUB" ] || stop "!! [2/5] $FIN/$HUBF is $(m5 "$FIN/$HUBF" | cut -c1-8), not $FROM_HUB - STOP, nothing installed. Tell Claude."
[ "$(m5 "$KDIR/was/$DAYF")" = "$(m5 "$FIN/$DAYF")" ] && [ "$(m5 "$KDIR/was/$HUBF")" = "$(m5 "$FIN/$HUBF")" ] || stop "!! [2/5] the kit's was/ files are not the live files - nothing installed"
[ ! -e "$FIN/$NEWF" ] || [ "$(m5 "$FIN/$NEWF")" = "$(to_of $NEWF)" ] || stop "!! [2/5] $FIN/$NEWF is there already and is not this kit's - nothing installed. Tell Claude."
[ -x "$FIN/pulse_mark.sh" ] || stop "!! [2/5] $FIN/pulse_mark.sh is not there - nothing installed"
[ -s "$LIVE_DB" ] || stop "!! [2/5] finance.db is not there - nothing installed. Tell Claude."
(cd /tmp && "$FPY" -B -c "import flask, openpyxl") 2>/dev/null || stop "!! [2/5] $FPY has no flask or no openpyxl - nothing installed. Tell Claude."
cr_read | grep -qF "$MARK" && stop "!! [2/5] the crontab already has a $MARK line but the files are not this kit's - nothing installed. Tell Claude."
f0=$(hz); [ "$f0" = 200 ] || stop "!! [2/5] finance answers $f0 before the install - nothing installed"
for f in to/$NEWF to/$DAYF walk_s1720.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$FPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/5] $f does not compile - nothing installed"; done
say "[2/5] sanjeevni_day.py and the Hub page at their pins; flask and openpyxl here; finance $f0; the kit compiles"
layout "$SCR/live" && layout "$SCR/new" && \cp -p "$KDIR/to/$NEWF" "$KDIR/to/$DAYF" "$SCR/new/" && \cp -p "$KDIR/to/$HUBF" "$SCR/new/finance_ui/" || stop "!! [3/5] could not lay out the walk folders - nothing installed"
copydb "$LIVE_DB" "$SCR/w.db" || stop "!! [3/5] no copy of finance.db - nothing installed"
W1=$(pyw "$KDIR/walk_s1720.py" "$SCR/new" "$SCR/live" "$SCR/w.db")
R1=$(echo "$W1" | grep "^WALK" | tail -1); C1=$(echo "$W1" | grep "^CONTROL" | tail -1 | cut -d' ' -f1-2)
[ "$R1" = "WALK 20/20" ] || { echo "$W1" | grep -E "^RED" | head -8 | cut -c1-260; stop "!! [3/5] the walk: $R1 - nothing installed"; }
[ "$C1" = "CONTROL red" ] || stop "!! [3/5] the walk's control did not go red: $C1 - it proves nothing, nothing installed"
say "[3/5] the page on a copy of today's finance.db: $R1; its control (the live files, no page) red"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walk green; NOTHING written"; exit 0; fi
PLACING=1
b1="$FIN/$DAYF.bak_S1720_$FROM_DAY"; cp -p "$FIN/$DAYF" "$b1" && chmod 600 "$b1" || restore "the backup of $DAYF"
b2="$FIN/$HUBF.bak_S1720_$FROM_HUB"; cp -p "$FIN/$HUBF" "$b2" && chmod 600 "$b2" || restore "the backup of the Hub page"
for x in $NEWF $DAYF $HUBF; do tmp="$(dirname "$FIN/$x")/.$(basename "$x").s1720"; ref="$FIN/$DAYF"; [ "$x" = "$HUBF" ] && ref="$b2"
  { cat "$KDIR/to/$x" > "$tmp" && chmod --reference="$ref" "$tmp" && chown --reference="$ref" "$tmp" && mv -f "$tmp" "$FIN/$x"; } || restore "placing $x"
  [ "$(m5 "$FIN/$x")" = "$(to_of $x)" ] || restore "the read back of $x"; done
cr_read > "$SCR/cron.old"; \cp -p "$SCR/cron.old" "$FIN/crontab.bak_S1720_$STAMP" && chmod 600 "$FIN/crontab.bak_S1720_$STAMP" || restore "the crontab's backup"
{ cat "$SCR/cron.old"; echo "$CRONLINE"; } | cr_write || restore "writing the crontab"
[ "$(cr_read | grep -cF "$MARK")" = 1 ] || restore "the crontab's read back"
T0=$(date +%s); "$SYSTEMCTL" restart "$SVC" || restore "the restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/5]"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
DD=""
for d in /finance/sanjeevni/revenue /finance/sanjeevni/revenue/year /finance/sanjeevni/revenue/work /finance/sanjeevni/revenue/expenses /finance/sanjeevni/revenue/settings \
         /finance/sanjeevni/revenue/api/month /finance/approvals; do
  x=$(door "$d"); DD="$DD$x "; case "$x" in 302|401|403) ;; *) restore "$d answers $x to an unsigned caller (closed wanted)";; esac; done
sleep "${NAP:-6}"
bad=$(flog | grep -iE "sanjeevni_revenue not mounted|is not mounted|NOT mounted|Traceback" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
say "[4/5] sanjeevni_revenue.py, sanjeevni_day.py and the Hub page placed (backups .bak_S1720_*), read back; the crontab line in (02:50 IST, backup $FIN/crontab.bak_S1720_$STAMP); $SVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the pages closed to an unsigned caller ($DD); the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/5]"
FZ=$(cd /tmp && TZ=Asia/Kolkata timeout "${WT:-600}" "$FPY" -W ignore -B "$FIN/$NEWF" figure --db "$LIVE_DB" 2>&1 | tail -1)
echo "$FZ" | grep -q "^20.*$KIT: " || restore "the first figuring of the months: $(echo "$FZ" | cut -c1-200)"
echo "$FZ" >> "$FIN/sanjeevni_revenue.log"
CK=$(cd /tmp && TZ=Asia/Kolkata timeout "${WT:-600}" "$FPY" -W ignore -B "$FIN/$NEWF" check --db "$LIVE_DB" 2>&1)
echo "$CK" | grep -q "^2026-12 \|^20..-.. live" || restore "the months read back: $(echo "$CK" | tail -1 | cut -c1-200)"
say "[5/5] the months figured (April..last month frozen, this month live):"
echo "$CK" | grep "^20..-.. " | sed 's/^/      /'
PLACING=0
say "[5/5] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash $KDIR/undo_s1720.sh"
