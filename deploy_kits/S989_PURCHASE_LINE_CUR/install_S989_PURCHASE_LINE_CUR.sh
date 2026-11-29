#!/bin/bash
# =============================================================================
#  install_S989_PURCHASE_LINE_CUR.sh · kit S989 (29-Nov-2026, Sanjeevni session 552) · F-1710: ONE COPY OF RECORD PER PURCHASE LINE
#  purchase_line keeps every copy Marg ever sent (5,715 rows for 1,467 bill lines on 29-Nov). August read Rs 6.12 lakh / 256 lines
#  for 151 lines to every reader of pa.EFF_LINE -- its item-wise and bill-item-wise exports both live. Now a column purchase_line.cur
#  marks the copy of record per bill (its item-wise copy first, else its newest bill-item-wise copy), set after every push and at start;
#  pa.EFF_LINE reads it (a row not yet marked reads exactly as before). Item-wise readers see exactly the rows they saw. Nothing deleted.
#   /root/finance/purchase_app.py  c124adf3 : the S989 block at the end (the column, the view purchase_line_now, the mark, EFF_LINE)
#   /root/finance/item_check.py    6f3faf89 : one line -- the items check keeps its own fold (EFF_LINE_BEFORE_S989), unchanged
#  The database: ONE new column + ONE view + the marks (a copy of the database taken first). The undo (and a red after placing) puts the
#  files back and clears the marks (cur NULL); the column and the view stay, unread by the old files.
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s989kit && \cp -rp /root/deploy/repo/deploy_kits/S989_PURCHASE_LINE_CUR /tmp/s989kit && bash /tmp/s989kit/install_S989_PURCHASE_LINE_CUR.sh
#  (DRY=1 before bash: every gate, the walk and the proof on copies; NOTHING written.)
# =============================================================================
set -u
KIT="S989_PURCHASE_LINE_CUR"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
FIN_PORT="${FIN_PORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
FILES=("finance/purchase_app.py c124adf3878321c9c8c54f9c819a5698" "finance/item_check.py 6f3faf899df5120af6ee51167604d457")
READS=("finance/purchase_schema.sql" "finance/purchase_unspill.py")
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s989_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
kf() { echo "$KDIR/$(basename "$1")"; }
say() { echo "$@"; }
fhz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD /finance/healthz; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$FIN_PORT/finance/healthz"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$FIN_PORT$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(fhz); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { for e in "${FILES[@]}"; do n="${e%% *}"; rm -f "$ROOT/$(dirname "$n")/.$(basename "$n").s989"; done; release_lock; rm -rf "${SCR:?}"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
py() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" ASSETS_DB=/nonexistent/s989_assets.db timeout 600 "$VPY" -u -W ignore -B "$@" 2>&1); }
unmark() { (cd /tmp && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$VPY" -W ignore -B -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1], timeout=60)
cols=[r[1] for r in c.execute('PRAGMA table_info(purchase_line)')]
if 'cur' in cols: c.execute('UPDATE purchase_line SET cur=NULL'); c.commit()
print('marks cleared' if 'cur' in cols else 'no column')" "$LIVE_DB" 2>&1 | tail -1); }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; f="$ROOT/$n"; b="$f.bak_S989_${fr:0:8}"; [ -f "$b" ] && \cp -p "$b" "$f"; done
  "$SYSTEMCTL" restart "$FSVC" || true
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; say "   $n $(m5 "$ROOT/$n" | cut -c1-8) (expected ${fr:0:8})"; done
  say "   the marks: $(unmark) (the column purchase_line.cur stays - the old files never read it). $FSVC restarted, finance healthz $(wait200). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { py -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$LIVE_DB" "$1" >/dev/null; [ -s "$1" ]; }
walkok() { local r; r=$(echo "$1" | tail -1); case "$r" in "WALK "*) a=${r#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge 24 ];; *) false;; esac; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
ALL=1
for e in "${FILES[@]}"; do n="${e%% *}"; to="$(to_of "$n")"
  [ -n "$to" ] && [ "$(m5 "$(kf "$n")")" = "$to" ] || { say "!! [1/6] the kit's $(basename "$n") is not at its TO pin - nothing installed"; exit 1; }
  [ "$(m5 "$ROOT/$n")" = "$to" ] || ALL=0; done
if [ "$ALL" = 1 ]; then say "$KIT: ALREADY INSTALLED - both files are at the new version."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"
  [ "$(m5 "$ROOT/$n")" = "$fr" ] || stop "!! [2/6] $ROOT/$n is $(m5 "$ROOT/$n" | cut -c1-8), expected ${fr:0:8} - changed after this kit was built. STOP, nothing installed. Tell Claude."; done
for r in "${READS[@]}"; do [ -f "$ROOT/$r" ] || stop "!! [2/6] $ROOT/$r is missing - STOP, nothing installed. Tell Claude."; done
for p in "$APY" "$VPY"; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$p" -W ignore -m py_compile "$KDIR"/*.py || stop "!! [2/6] a file does not compile on $p - nothing installed"; done
say "[2/6] purchase_app.py + item_check.py at their FROM pins; the kit compiles on both pythons"
# [3/6] the walk on COPIES of the live database (a fresh copy each run: the walk pushes made-up exports into it), the control red on the live file
for side in new old; do mkdir -p "$SCR/$side/spine"
  \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.html "$ROOT"/finance/*.json "$ROOT"/finance/*.sql "$SCR/$side/" 2>/dev/null; \cp -p "$ROOT"/shared/*.py "$SCR/$side/" 2>/dev/null
  \cp -p "$ROOT"/finance/spine/*.py "$ROOT"/finance/spine/*.json "$SCR/$side/spine/" 2>/dev/null; done
for e in "${FILES[@]}"; do \cp -p "$(kf "${e%% *}")" "$SCR/new/" || stop "!! [3/6] could not lay out the walk - nothing installed"; done
copydb "$SCR/copyW1.db" && copydb "$SCR/copyW2.db" && copydb "$SCR/copyW0.db" || stop "!! [3/6] could not take a copy of the database - nothing installed"
W1=$(py "$KDIR/walk_s989.py" "$SCR/new" "$SCR/copyW1.db"); R1=$(echo "$W1" | tail -1)
walkok "$W1" || { echo "$W1" | grep -E "^FAIL|Error" | head -5 | cut -c1-200; stop "!! [3/6] the walk: $R1 - nothing installed"; }
W2=$(py "$KDIR/walk_s989.py" "$SCR/new" "$SCR/copyW2.db"); [ "$(echo "$W2" | tail -1)" = "$R1" ] || stop "!! [3/6] the walk a second time: $(echo "$W2" | tail -1) - nothing installed"
W0=$(py "$KDIR/walk_s989.py" "$SCR/old" "$SCR/copyW0.db")
echo "$W0" | grep -q "^FAIL  C1 " || stop "!! [3/6] the control on the live file did not go red ($(echo "$W0" | tail -1)) - nothing installed"
AUG=$(echo "$W1" | grep "^PASS  C6 " | cut -c10-200)
say "[3/6] the walk on copies of the live database: $R1, twice; the control red on the live file; $AUG"
rm -f "$SCR"/copyW?.db
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the copies green; NOTHING written"; exit 0; fi
f0=$(fhz); [ "$f0" = 200 ] || stop "!! [4/6] finance healthz $f0 before the install - nothing installed"
DBB="$LIVE_DB.bak_S989_$STAMP"
copydb "$DBB" || stop "!! [4/6] could not take the copy of the database $DBB - nothing placed"
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; b="$ROOT/$n.bak_S989_${fr:0:8}"
  { \cp -p "$ROOT/$n" "$b" && [ "$(m5 "$b")" = "$fr" ]; } || stop "!! [4/6] could not write the backup of $n - nothing placed"; done
# the column, the view and the marks BEFORE the swap (by the new file, from the walk's layout): a reader of the new EFF_LINE never meets a
# database without the column. The old file never reads it.
MK0=$(cd /tmp && PYTHONPYCACHEPREFIX="$SCR/pyc" ASSETS_DB=/nonexistent/s989_assets.db timeout 300 "$VPY" -W ignore -B "$KDIR/live_s989.py" mark "$SCR/new" "$LIVE_DB" 2>&1 | tail -1)
case "$MK0" in "MARK ok=1 "*) ;; *) say "   the marks: $(unmark)"; stop "!! [4/6] the mark on the database did not hold before the swap ($MK0) - nothing placed (the column stays; the old files never read it)";; esac
for e in "${FILES[@]}"; do n="${e%% *}"; S="$ROOT/$(dirname "$n")/.$(basename "$n").s989"; f="$ROOT/$n"
  { cat "$(kf "$n")" > "$S" && chmod --reference="$f" "$S" 2>/dev/null; chown --reference="$f" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
PLACING=1
for e in "${FILES[@]}"; do n="${e%% *}"; mv -f "$ROOT/$(dirname "$n")/.$(basename "$n").s989" "$ROOT/$n" || restore "the rename of $n"
  [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
T0=$(date +%s); "$SYSTEMCTL" restart "$FSVC" || restore "restart $FSVC"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
for u in /finance/purchase/api/healthz /finance/purchase; do d=$(door "$u"); case "$d" in 404|000|5*) restore "$u answers $d";; esac; done
MK=$(cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" ASSETS_DB="${ASSETS_DB:-/root/assetapp/assets.db}" timeout 300 "$VPY" -W ignore -B "$KDIR/live_s989.py" mark "$ROOT/finance" "$LIVE_DB" 2>&1 | tail -1)
case "$MK" in "MARK ok=1 "*) ;; *) restore "the mark on the database did not hold ($MK)";; esac
sleep "${NAP:-3}"; bad=$(flog | grep -iE "purchase_app\.py|S989 mark skipped|not mounted" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/6] the column + the marks written before the swap; both files placed and read back (database copy $DBB); $FSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), finance healthz $c1, the doors answer, the log clean"
say "      $(echo "$MK" | cut -c1-400)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
# [5/6] the walk on the INSTALLED file, a fresh copy
copydb "$SCR/copyL.db" || restore "a fresh copy of the database"
WL=$(py "$KDIR/walk_s989.py" "$ROOT/finance" "$SCR/copyL.db"); walkok "$WL" || restore "the walk on the installed file: $(echo "$WL" | tail -1)"
rm -f "$SCR"/copy?.db
say "[5/6] the walk on the installed file over a fresh copy: $(echo "$WL" | tail -1)"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Backups: purchase_app.py.bak_S989_c124adf3, item_check.py.bak_S989_6f3faf89, $(basename "$DBB"). Undo: bash $KDIR/undo_s989.sh"
