#!/bin/bash
# =============================================================================
#  install_S1261_RECEPTION_PHONE_LOCAL_DOOR.sh · kit S1261 (13-Dec-2026, Sanjeevni session 685) · his word 12:48 IST ("k4 first")
#   The Scan App's renewals run (a server job, no login) may queue a WhatsApp on the reception phone: kind 'renewal' to Namit
#   (Variety Stationers), 08:00-21:00 IST, never twice the same day. NEW file /root/finance/reception_phone_queue.py (stdlib only,
#   imported by path); two setting rows (supplier_msg.local_kinds = renewal, supplier_msg.local_callers = renewals_one).
#   supplier_msg.py and every other finance file NOT changed; no service restarted (nothing in the finance app imports it).
#  [3/6] = the walk (13 cases over a copy of the live finance.db) on the new file; the control (no file) red; seven mutants, each red.
#  One line (keeps running if the window closes; its output also in /root/deploy/S1261_install.log):
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1261kit && \cp -rp /root/deploy/repo/deploy_kits/S1261_RECEPTION_PHONE_LOCAL_DOOR /tmp/s1261kit && : > /root/deploy/S1261_install.log && (setsid nohup bash /tmp/s1261kit/install_S1261_RECEPTION_PHONE_LOCAL_DOOR.sh > /root/deploy/S1261_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1261_install.log)
#  (DRY=1 before bash: every gate, the walk, the control and the mutants on copies; NOTHING written.)
# =============================================================================
set -u
KIT="S1261_RECEPTION_PHONE_LOCAL_DOOR"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
F="reception_phone_queue.py"; DEST="$ROOT/finance/$F"; REF="$ROOT/finance/supplier_msg.py"
CONTROL_RED_MIN="${CONTROL_RED_MIN:-13}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1261_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
TO="$(awk -v f="finance/$F" '$2==f{print $1}' "$KDIR/TO_PINS.md5")"
say() { echo "$@"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$ROOT/finance/.$F.s1261"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  ROOT="$ROOT" LIVE_DB="$LIVE_DB" VPY="$VPY" bash "$KDIR/undo_s1261.sh" 2>&1 | sed 's/^/   /'
  say "   $F $( [ -e "$DEST" ] && echo 'STILL THERE' || echo 'gone (as before)'). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { (cd /tmp && "$VPY" -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null 2>&1); [ -s "$2" ]; }
pyr() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" PYTHONHASHSEED=0 TZ=Asia/Kolkata timeout 300 "$VPY" -u -W ignore -B "$@" 2>&1); }
walk() { \cp -p "$SCR/w.db" "$SCR/w_$(basename "$1").db" && pyr "$KDIR/walk_s1261.py" "$1" "$SCR/w_$(basename "$1").db"; rm -f "$SCR/w_$(basename "$1").db"; }
setrows() { (cd /tmp && PYTHONPYCACHEPREFIX="$SCR/pyc" "$VPY" -W ignore -B -c "
import sqlite3, sys
c = sqlite3.connect(sys.argv[1], timeout=30)
for k, v in (('supplier_msg.local_kinds', 'renewal'), ('supplier_msg.local_callers', 'renewals_one')):
    c.execute(\"INSERT INTO setting (key, value, note) VALUES (?, ?, 'S1261: the server-only reception-phone door (reception_phone_queue.py)') ON CONFLICT(key) DO NOTHING\", (k, v))
c.commit(); c.close(); print('ROWS OK')" "$LIVE_DB" 2>&1); }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
[ -n "$TO" ] && [ "$(m5 "$KDIR/to/$F")" = "$TO" ] || { say "!! [1/6] the kit's $F is not at its TO pin - nothing installed"; exit 1; }
if [ "$(m5 "$DEST")" = "$TO" ]; then say "$KIT: ALREADY INSTALLED - $F at its TO pin."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
[ -e "$DEST" ] && stop "!! [2/6] $DEST is already there ($(m5 "$DEST" | cut -c1-8)), not this kit's - STOP, nothing installed. Tell Claude."
[ -s "$REF" ] || stop "!! [2/6] $REF is not there - nothing installed. Tell Claude."
[ -s "$LIVE_DB" ] || stop "!! [2/6] finance.db is not there - nothing installed. Tell Claude."
for p in "$APY" "$VPY"; do for f in "to/$F" walk_s1261.py mutate_s1261.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$p" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $p - nothing installed"; done; done
say "[2/6] $F is not on the box yet; the kit compiles on both pythons"
mkdir -p "$SCR/old" "$SCR/new"; \cp -p "$KDIR/to/$F" "$SCR/new/"
copydb "$LIVE_DB" "$SCR/w.db" || stop "!! [3/6] no copy of finance.db - nothing installed"
WN=$(walk "$SCR/new"); WO=$(walk "$SCR/old")
FN=$(echo "$WN" | awk '/^FAILS /{print $2}' | tail -1); FO=$(echo "$WO" | awk '/^FAILS /{print $2}' | tail -1)
[ "${FN:-x}" = 0 ] || { echo "$WN" | grep -E "^FAIL|Traceback|Error" | head -6 | cut -c1-220; stop "!! [3/6] the walk on the new file: ${FN:-?} case(s) red - nothing installed. Send a photo of this screen to Claude."; }
[ "${FO:-0}" -ge "$CONTROL_RED_MIN" ] || stop "!! [3/6] the control: without the file ${FO:-?} cases red ($CONTROL_RED_MIN expected) - nothing installed"
MUTS="${MUTANTS:-m1 m2 m3 m4 m5 m6 m7}"; NMUT=$(echo $MUTS | wc -w)
MR=""; nred=0; for m in $MUTS; do rm -rf "${SCR:?}/${m:?}"; \cp -rp "$SCR/new" "$SCR/$m"; pyr "$KDIR/mutate_s1261.py" "$SCR/$m" $m >/dev/null || stop "!! [3/6] mutant $m could not be made - nothing installed"
  R=$(walk "$SCR/$m" | awk '/^FAILS /{print $2}' | tail -1); MR="$MR $m:$R"; [ "${R:-0}" -ge 1 ] && nred=$((nred+1)); rm -rf "${SCR:?}/${m:?}"; done
[ "$nred" = "$NMUT" ] && [ "$NMUT" -ge 1 ] || stop "!! [3/6] the control: only $nred of $NMUT mutants went red ($MR) - nothing installed"
rm -f "$SCR/w.db"
say "[3/6] the walk: new $(echo "$WN" | awk '/^WALK /{print $2}') green, without the file $FO red (the control); mutants$MR all red"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk, the control and the mutants green; NOTHING written"; exit 0; fi
STG="$ROOT/finance/.$F.s1261"
{ cat "$KDIR/to/$F" > "$STG" && chmod --reference="$REF" "$STG" 2>/dev/null; chown --reference="$REF" "$STG" 2>/dev/null; [ "$(m5 "$STG")" = "$TO" ]; } || stop "!! [4/6] could not stage $F - nothing placed"
PLACING=1
mv -f "$STG" "$DEST" || restore "the rename of $F"; [ "$(m5 "$DEST")" = "$TO" ] || restore "the read back of $F"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
say "[4/6] $F placed, read back at its TO pin $(echo "$TO" | cut -c1-8); no service restarted (nothing imports it)"
SR=$(setrows); echo "$SR" | grep -q "^ROWS OK" || restore "the two setting rows: $(echo "$SR" | tail -1 | cut -c1-120)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
SC=$( (cd /tmp && PYTHONPYCACHEPREFIX="$SCR/pyc" "$VPY" -W ignore -B "$DEST" --selfcheck "$LIVE_DB" 2>&1) )
echo "$SC" | grep -q '"version": "S1261", "table": true, "on": "1", "kinds": \["renewal"\], "callers": \["renewals_one"\]' || restore "the selfcheck on the live file: $(echo "$SC" | tail -1 | cut -c1-160)"
say "[5/6] two setting rows in place; the selfcheck on the live finance.db (read only): door on, kind renewal, caller renewals_one"
PLACING=0
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1261.sh"
