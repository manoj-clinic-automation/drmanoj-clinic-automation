#!/bin/bash
# =============================================================================
#  install_S1726_DARPAN_EOD_SHEET.sh . Sanjeevni, session 819, 29-Dec-2026 -- Darpan's end-of-day sheet (D1751; his FINAL
#  20:40 on mock-up v1.3): /finance/darpan/eod (Darpan's evening screen: the report's total - home - procedure - the POS UPI
#  he types = cash to hand over), the A4 sheet /finance/darpan/eod/sheet/<id>, one line on the Hub's day, two columns on the
#  cash month.  /root/finance: NEW darpan_eod.py; darpan_kal.py 33d3c0fe -> TO (one guarded mount block in init).
#  finance.db: NEW tables darpan_eod_sheet, darpan_eod_upi, darpan_eod_gap (made on first use).  Restarts clinic-finance.
#  Off without a code change: touch /root/finance/_off/S1726_DARPAN_EOD_SHEET and restart (every page as before).
#  Proof: walk_s1726 on a copy of the live finance.db (control: the live files, red).
# =============================================================================
set -u
KIT="S1726_DARPAN_EOD_SHEET"
KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FIN="${FIN:-$ROOT/finance}"; FPY="${FPY:-/usr/bin/python3}"; LIVE_DB="${LIVE_DB:-$FIN/finance.db}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
NEWF="darpan_eod.py"; KALF="darpan_kal.py"; FROM_KAL=33d3c0fe
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1726_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:8106/finance/healthz"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 20 -w '%{http_code}' "http://127.0.0.1:8106$1"; fi; }
body() { if [ -n "${BODY_CMD:-}" ]; then $BODY_CMD "$1"; else curl -s -m 20 "http://127.0.0.1:8106$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$SVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$FIN/.$NEWF.s1726" "$FIN/.$KALF.s1726"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  ROOT="$ROOT" FIN="$FIN" SYSTEMCTL="$SYSTEMCTL" SVC="$SVC" NAP="${NAP:-3}" HEALTH_CMD="${HEALTH_CMD:-}" bash "$KDIR/undo_s1726.sh" 2>&1 | sed 's/^/   /'
  say "   finance $(wait200). Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { (cd /tmp && "$FPY" -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null 2>&1); [ -s "$2" ]; }
layout() { mkdir -p "$1/finance_ui" "$1/spine"; \cp -p "$FIN"/*.py "$FIN"/*.json "$FIN"/*.sql "$FIN"/*.html "$1/" 2>/dev/null
           \cp -p "$FIN"/finance_ui/*.html "$1/finance_ui/" 2>/dev/null; \cp -p "$FIN"/spine/*.py "$FIN"/spine/*.json "$1/spine/" 2>/dev/null
           rm -rf "$1/_off" "$1/_cache"; rm -f "$1/$NEWF"; }
pyw() { (cd /tmp && PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout "${WT:-600}" "$FPY" -W ignore -B "$@" 2>&1); }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/5] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for x in $NEWF $KALF; do [ -n "$(to_of $x)" ] && [ "$(m5 "$KDIR/to/$x")" = "$(to_of $x)" ] || { say "!! [1/5] the kit's $x is not at its TO pin - nothing installed"; exit 1; }; done
[ "$(m5 "$FIN/$NEWF")" = "$(to_of $NEWF)" ] && [ "$(m5 "$FIN/$KALF")" = "$(to_of $KALF)" ] && { say "$KIT: ALREADY INSTALLED."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/5] DRY RUN: kit gates green; no lock"
else for _t in $(seq 1 40); do mkdir "$LOCK" 2>/dev/null && { TOOK_LOCK=1; break; }; sleep "${LOCKNAP:-15}"; done
  [ "$TOOK_LOCK" = 1 ] || { say "!! [1/5] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; }
  echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/5] kit gates green; the build lock taken by $KIT"; fi
[ "$(m5 "$FIN/$KALF" | cut -c1-8)" = "$FROM_KAL" ] || stop "!! [2/5] $FIN/$KALF is $(m5 "$FIN/$KALF" | cut -c1-8), not $FROM_KAL - STOP, nothing installed. Tell Claude."
[ "$(m5 "$KDIR/was/$KALF")" = "$(m5 "$FIN/$KALF")" ] || stop "!! [2/5] the kit's was/$KALF is not the live file - nothing installed"
[ ! -e "$FIN/$NEWF" ] || stop "!! [2/5] $FIN/$NEWF is there already and is not this kit's - nothing installed. Tell Claude."
[ -s "$LIVE_DB" ] || stop "!! [2/5] finance.db is not there - nothing installed. Tell Claude."
(cd /tmp && "$FPY" -B -c "import flask") 2>/dev/null || stop "!! [2/5] $FPY has no flask - nothing installed. Tell Claude."
f0=$(hz); [ "$f0" = 200 ] || stop "!! [2/5] finance answers $f0 before the install - nothing installed"
for f in to/$NEWF to/$KALF walk_s1726.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$FPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/5] $f does not compile - nothing installed"; done
say "[2/5] darpan_kal.py at its pin; flask here; finance $f0; the kit compiles"
layout "$SCR/live" && layout "$SCR/new" && \cp -p "$KDIR/to/$NEWF" "$KDIR/to/$KALF" "$SCR/new/" || stop "!! [3/5] could not lay out the walk folders - nothing installed"
copydb "$LIVE_DB" "$SCR/w.db" || stop "!! [3/5] no copy of finance.db - nothing installed"
W1=$(pyw "$KDIR/walk_s1726.py" --fin "$SCR/new" --db "$SCR/w.db")
R1=$(echo "$W1" | grep "^RESULT" | tail -1)
[ -n "$R1" ] && [ "$(echo "$R1" | awk '{split($2,a,"/"); print (a[1]==a[2] && a[2]>=40) ? "ok" : "red"}')" = ok ] || {
  echo "$W1" | grep -E "^FAIL" | head -8 | cut -c1-260; stop "!! [3/5] the walk: ${R1:-no result} - nothing installed"; }
W2=$(pyw "$KDIR/walk_s1726.py" --fin "$SCR/live" --db "$SCR/w.db")
R2=$(echo "$W2" | grep "^RESULT" | tail -1)
[ -n "$R2" ] && [ "$(echo "$R2" | awk '{split($2,a,"/"); print (a[1]<a[2]) ? "red" : "green"}')" = red ] || stop "!! [3/5] the walk's control (the live files) did not go red: ${R2:-no result} - it proves nothing, nothing installed"
say "[3/5] the sheet on a copy of today's finance.db: $R1; its control (the live files, no sheet) red: $R2"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walk green; NOTHING written"; exit 0; fi
PLACING=1
b1="$FIN/$KALF.bak_S1726_$FROM_KAL"; cp -p "$FIN/$KALF" "$b1" && chmod 600 "$b1" || restore "the backup of $KALF"
for x in $NEWF $KALF; do tmp="$FIN/.$x.s1726"
  { cat "$KDIR/to/$x" > "$tmp" && chmod --reference="$b1" "$tmp" && chown --reference="$b1" "$tmp" 2>/dev/null; chmod 644 "$tmp" && mv -f "$tmp" "$FIN/$x"; } || restore "placing $x"
  [ "$(m5 "$FIN/$x")" = "$(to_of $x)" ] || restore "the read back of $x"; done
T0=$(date +%s); "$SYSTEMCTL" restart "$SVC" || restore "the restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/5]"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
DD=""
for d in /finance/darpan/eod /finance/darpan/eod/api/day /finance/darpan/kal /finance/darpan/kal/month /finance/approvals; do
  x=$(door "$d"); DD="$DD$x "; case "$x" in 302|401|403) ;; *) restore "$d answers $x to an unsigned caller (closed wanted)";; esac; done
HC=$(door /finance/darpan/eod/api/healthz); HZ=$(body /finance/darpan/eod/api/healthz)   # F: behind the login gate a visitor gets 302 (S1705's lesson)
case "$HC" in 200) echo "$HZ" | grep -q "\"kit\": *\"$KIT\"" || restore "the sheet's healthz answered 200 without $KIT";; 302|401|403) ;; *) restore "the sheet's healthz answers $HC";; esac
sleep "${NAP:-6}"
bad=$(flog | grep -iE "darpan_eod not mounted|is not mounted|NOT mounted|Traceback|$KIT: .*not bound" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/5]"
PLACING=0
say "[4/5] darpan_eod.py and darpan_kal.py placed (backup $b1), read back; $SVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the pages closed to an unsigned caller ($DD); the sheet's healthz $HC (signed-in read follows from Claude); the log clean"
say "[5/5] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash $KDIR/undo_s1726.sh"
