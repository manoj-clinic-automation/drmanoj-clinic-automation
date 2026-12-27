#!/bin/bash
# =============================================================================
#  install_S1689_OT_STORE_PAGE_V2.sh · kit S1689 (27-Dec-2026, Scan App session 805) · his FINAL 09:35 on the OT store page mock-up v2:
#   /root/assetapp/ot_store.py 05bb4802 -> TO (his page /ot/store/admin rebuilt; one read-only door /ot/store/admin/item/<id>/history;
#     the OT almirah's 3 x 3 shelves; his edit form keeps the suture box) and /root/assetapp/ot_count.py dfe1c309 -> TO (one change row
#     per settled value, F-2501). DATA STEP: the 13 expired lines he took off the shelves -> 0 (one move each), 'Rubber sheet' and
#     'Surgical sheet' added; the database backed up first; an undo file kept.   (DRY=1: NOTHING written.)
# =============================================================================
set -u
KIT="S1689_OT_STORE_PAGE_V2"
FROM_S="05bb48020474dcde11266736deb4c963"; FROM_C="dfe1c30931148aaf20e452849ee4d2c3"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
AD="$ROOT/assetapp"; DB="${ASSETS_DB_FILE:-$AD/assets.db}"; UNDO="$AD/.s1689_data_undo.json"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1689_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
say() { echo "$@"; }
m5() { md5sum "$1" 2>/dev/null | cut -d' ' -f1; }
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/SUMS.md5"; }
BAK_S="$AD/ot_store.py.bak_S1689_05bb4802"; BAK_C="$AD/ot_count.py.bak_S1689_dfe1c309"; BAK_DB="$AD/assets.db.bak_S1689_$STAMP"
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
alog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$ASVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$AD"/.*.py.s1689; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
apy() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 900 "$APY" -u -W ignore -B "$@" 2>&1); }
inapp() { (cd "$AD" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 300 "$APY" -W ignore -B "$@" 2>&1); }
fails() { awk '/^FAILS /{n=$2} END{print (n==""?"x":n)}'; }
marked() { "$APY" -B -c "import sqlite3,sys; c=sqlite3.connect('file:'+sys.argv[1]+'?mode=ro',uri=True); r=c.execute(\"SELECT value FROM settings WHERE key='s1689.data'\").fetchone(); print(r[0] if r else '')" "$DB" 2>/dev/null; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  [ -f "$BAK_S" ] && \cp -p "$BAK_S" "$AD/ot_store.py"; [ -f "$BAK_C" ] && \cp -p "$BAK_C" "$AD/ot_count.py"
  find "$AD" -maxdepth 2 \( -name "ot_store*.pyc" -o -name "ot_count*.pyc" \) -delete 2>/dev/null
  [ -f "$UNDO" ] && [ -n "$(marked)" ] && apy "$KDIR/data_s1689.py" --db "$DB" --undo-file "$UNDO" --undo | tail -1 | sed 's/^/   /'
  "$SYSTEMCTL" restart "$ASVC" || true
  say "   back: ot_store.py $(m5 "$AD/ot_store.py" | cut -c1-8) (expected 05bb4802), ot_count.py $(m5 "$AD/ot_count.py" | cut -c1-8) (expected dfe1c309); the data step $( [ -n "$(marked)" ] && echo 'STILL MARKED - tell Claude' || echo 'not in effect'); scan app $(wait200 "$A_PORT" /healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
place() { local src="$1" dst="$2" p="$3" ref="$4" stg; stg="$AD/.$(basename "$dst").s1689"
  { cat "$src" > "$stg" && chmod --reference="$ref" "$stg" 2>/dev/null; chown --reference="$ref" "$stg" 2>/dev/null; [ "$(m5 "$stg")" = "$p" ]; } || restore "staging $(basename "$dst")"
  mv -f "$stg" "$dst" && [ "$(m5 "$dst")" = "$p" ] || restore "the read back of $(basename "$dst")"; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/7] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/7] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for f in ot_store.py ot_count.py control_ot_store.py control_ot_count.py data_s1689.py walk_s1689.py; do [ -n "$(pin $f)" ] || { say "!! [1/7] SUMS.md5 has no pin for $f - nothing installed"; exit 1; }; done
[ "$(pin control_ot_store.py)" = "$FROM_S" ] && [ "$(pin control_ot_count.py)" = "$FROM_C" ] || { say "!! [1/7] the control copies are not the live bytes - kit wrong, nothing installed"; exit 1; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
[ -f "$DB" ] || stop "!! [1/7] $DB is not there - STOP, nothing installed. Tell Claude."
if [ "$(m5 "$AD/ot_store.py")" = "$(pin ot_store.py)" ] && [ "$(m5 "$AD/ot_count.py")" = "$(pin ot_count.py)" ] && [ -n "$(marked)" ]; then
  say "$KIT: ALREADY INSTALLED (ot_store.py $(pin ot_store.py | cut -c1-8), ot_count.py $(pin ot_count.py | cut -c1-8), the data step ran $(marked))"; exit 0; fi
[ "$(m5 "$AD/ot_store.py")" = "$FROM_S" ] || stop "!! [1/7] ot_store.py $(m5 "$AD/ot_store.py" | cut -c1-8), expected 05bb4802 - changed since. STOP, nothing installed. Tell Claude."
[ "$(m5 "$AD/ot_count.py")" = "$FROM_C" ] || stop "!! [1/7] ot_count.py $(m5 "$AD/ot_count.py" | cut -c1-8), expected dfe1c309 - changed since. STOP, nothing installed. Tell Claude."
[ -z "$(marked)" ] || stop "!! [1/7] the data step is already marked done ($(marked)) but the files are old - STOP, nothing installed. Tell Claude."
if [ "${DRY:-0}" = 1 ]; then say "[1/7] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/7] kit gates green; the build lock taken by $KIT"
else say "!! [1/7] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
mkdir -p "$SCR/to" "$SCR/ctl"
\cp -p "$KDIR/ot_store.py" "$KDIR/ot_count.py" "$SCR/to/"; \cp -p "$KDIR/control_ot_store.py" "$SCR/ctl/ot_store.py"; \cp -p "$KDIR/control_ot_count.py" "$SCR/ctl/ot_count.py"
for f in "$SCR/to/ot_store.py" "$SCR/to/ot_count.py" "$KDIR/walk_s1689.py" "$KDIR/data_s1689.py"; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$f" || stop "!! [2/7] $(basename "$f") does not compile - nothing installed"; done
say "[2/7] everything compiles"
WK=$(apy "$KDIR/walk_s1689.py" --live "$AD" --files "$SCR/to" --data "$KDIR/data_s1689.py"); FK=$(echo "$WK" | fails)
[ "$FK" = 0 ] || { echo "$WK" | grep -E "^FAIL|Traceback|Error" | head -8 | cut -c1-220; stop "!! [3/7] the walk with the new files: $FK red - nothing installed. Send a photo of this screen to Claude."; }
NW=$(echo "$WK" | awk '/^FAILS /{print $4}')
FO=$(apy "$KDIR/walk_s1689.py" --live "$AD" --files "$SCR/ctl" | fails)
[ "$FO" != x ] && [ "$FO" -ge 1 ] || stop "!! [3/7] the control (the live files) fails ${FO} (at least 1 expected) - nothing installed"
say "[3/7] the walk ${NW}/${NW}: every OT door but his page as before for every login; his page as the FINAL; the history door; one count row per settled value; the data step on a copy; the control ${FO} red"
DR=$(apy "$KDIR/data_s1689.py" --db "$DB" --undo-file "$UNDO" --dry)
echo "$DR" | sed 's/^/      /'
echo "$DR" | grep -q "^DRY: " || stop "!! [3/7] the data step's dry run did not answer - nothing installed"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walk green; NOTHING written"; exit 0; fi
a0=$(hz "$A_PORT" /healthz); [ "$a0" = 200 ] || stop "!! [4/7] before the install scan app healthz $a0 - nothing installed"
{ \cp -p "$AD/ot_store.py" "$BAK_S" && [ "$(m5 "$BAK_S")" = "$FROM_S" ] && \cp -p "$AD/ot_count.py" "$BAK_C" && [ "$(m5 "$BAK_C")" = "$FROM_C" ]; } || stop "!! [4/7] could not write the backups - nothing placed"
"$APY" -B -c "import sqlite3,sys; a=sqlite3.connect(sys.argv[1], timeout=60); b=sqlite3.connect(sys.argv[2]); a.backup(b); b.close(); a.close()" "$DB" "$BAK_DB" \
  && [ -s "$BAK_DB" ] || stop "!! [4/7] could not back up the database - nothing placed"
PLACING=1
place "$KDIR/ot_store.py" "$AD/ot_store.py" "$(pin ot_store.py)" "$BAK_S"
place "$KDIR/ot_count.py" "$AD/ot_count.py" "$(pin ot_count.py)" "$BAK_C"
EN=$(inapp -c "import ot_store as s, ot_count as c; print('loads:', s.VERSION, c.VERSION)" | tail -1)
[ "$EN" = "loads: S1689 S1689" ] || restore "the new files do not load: $EN"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red after placing"
say "[4/7] ot_store.py $(pin ot_store.py | cut -c1-8) and ot_count.py $(pin ot_count.py | cut -c1-8) placed (backups $(basename "$BAK_S"), $(basename "$BAK_C"); the database $(basename "$BAK_DB")); they load"
T0=$(date +%s); "$SYSTEMCTL" restart "$ASVC" || restore "the restart of $ASVC"
c2=$(wait200 "$A_PORT" /healthz); [ "$c2" = 200 ] || restore "scan app healthz $c2 after the restart"
o2=$(hz "$A_PORT" /ot/store/admin); case "$o2" in 302|401|403) ;; *) restore "/ot/store/admin answered $o2 after the restart";; esac
o3=$(hz "$A_PORT" /ot/store/admin/item/1/history); case "$o3" in 302|401|403) ;; *) restore "the history door answered $o3 after the restart";; esac
sleep "${NAP:-3}"; bad=$(alog | awk '/Starting gunicorn/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}' | grep -iE "NOT mounted|Traceback|S1584 |S1689 " | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/7]"
say "[5/7] $ASVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c2, /ot/store/admin $o2, the history door $o3, the log clean"
DA=$(apy "$KDIR/data_s1689.py" --db "$DB" --undo-file "$UNDO" --apply)
echo "$DA" | sed 's/^/      /'
echo "$DA" | grep -qE "^(DATA DONE|ALREADY DONE)" || restore "the data step did not finish (the database is as it was: one transaction)"
[ "${REHEARSE_RED_AT:-}" = 6 ] && restore "rehearsal: a forced red at [6/7]"
PLACING=0
say "[6/7] the data step done; undo file $UNDO"
RP=$(inapp -c "
import sqlite3; c=sqlite3.connect('file:$DB?mode=ro', uri=True)
n=c.execute('SELECT COUNT(*) FROM ots_item WHERE active=1').fetchone()[0]
z=c.execute(\"SELECT COUNT(*) FROM ots_move WHERE ref='expired stock removed — his word 27-Dec'\").fetchone()[0]
s=c.execute(\"SELECT COUNT(*) FROM ots_item WHERE active=1 AND name IN ('Rubber sheet','Surgical sheet')\").fetchone()[0]
print('%d store lines; %d expired lines at 0; the two sheets: %d of 2' % (n, z, s))" | tail -1)
say "[7/7] his page now: $RP. https://followup.dr-manoj.in/scanapp/ot/store/admin"
say "$KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash $KDIR/undo_s1689.sh"
