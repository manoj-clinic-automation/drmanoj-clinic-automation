#!/bin/bash
# =============================================================================
#  install_S1693_OT_OPENING_STOCK.sh · kit S1693 (27-Dec-2026, Scan App session 805) · his word 12:37-12:41: today's count is the
#   opening stock; the lines not counted yet blank and still 'not counted', reached first by the team.
#   /root/assetapp/ot_store.py 7d0b57c0 -> TO (his page: a line's first count reads 'opening stock', the rows before it folded) and
#   /root/assetapp/ot_count.py 334becf9 -> TO (the count page lists each section's lines still to count first, 'N baaki' on its
#   heading). DATA STEP: every line not counted in the one-time count (implants left out) -> blank stock, no expiry, one move each,
#   still 'not counted'; the database backed up first; an undo file kept.   (DRY=1: NOTHING written.)
# =============================================================================
set -u
KIT="S1693_OT_OPENING_STOCK"
FROM_S="7d0b57c0cbc69843cb512e5ae2aee6b4"; FROM_C="334becf9078eeb5168fb529b533627f6"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
AD="$ROOT/assetapp"; DB="${ASSETS_DB_FILE:-$AD/assets.db}"; UNDO="$AD/.s1693_data_undo.json"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1693_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
say() { echo "$@"; }
m5() { md5sum "$1" 2>/dev/null | cut -d' ' -f1; }
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/SUMS.md5"; }
BAK_S="$AD/ot_store.py.bak_S1693_7d0b57c0"; BAK_C="$AD/ot_count.py.bak_S1693_334becf9"; BAK_DB="$AD/assets.db.bak_S1693_$STAMP"
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
alog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$ASVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$AD"/.*.py.s1693; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
apy() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 900 "$APY" -u -W ignore -B "$@" 2>&1); }
inapp() { (cd "$AD" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 300 "$APY" -W ignore -B "$@" 2>&1); }
fails() { awk '/^FAILS /{n=$2} END{print (n==""?"x":n)}'; }
marked() { "$APY" -B -c "import sqlite3,sys; c=sqlite3.connect('file:'+sys.argv[1]+'?mode=ro',uri=True); r=c.execute(\"SELECT value FROM settings WHERE key='s1693.data'\").fetchone(); print(r[0] if r else '')" "$DB" 2>/dev/null; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  if [ "${DATA_RAN:-0}" = 1 ]; then apy "$KDIR/data_s1693.py" --db "$DB" --undo-file "$UNDO" --undo | sed 's/^/      /'; fi
  [ -f "$BAK_S" ] && \cp -p "$BAK_S" "$AD/ot_store.py"; [ -f "$BAK_C" ] && \cp -p "$BAK_C" "$AD/ot_count.py"
  find "$AD" -maxdepth 2 \( -name "ot_store*.pyc" -o -name "ot_count*.pyc" \) -delete 2>/dev/null
  "$SYSTEMCTL" restart "$ASVC" || true
  say "   back: ot_store.py $(m5 "$AD/ot_store.py" | cut -c1-8) (expected 7d0b57c0), ot_count.py $(m5 "$AD/ot_count.py" | cut -c1-8) (expected 334becf9); the data step $( [ -n "$(marked)" ] && echo 'RAN and NOT undone - see above' || { [ "${DATA_RAN:-0}" = 1 ] && echo 'ran and undone' || echo 'not run'; }); scan app $(wait200 "$A_PORT" /healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
place() { local src="$1" dst="$2" p="$3" ref="$4" stg; stg="$AD/.$(basename "$dst").s1693"
  { cat "$src" > "$stg" && chmod --reference="$ref" "$stg" 2>/dev/null; chown --reference="$ref" "$stg" 2>/dev/null; [ "$(m5 "$stg")" = "$p" ]; } || restore "staging $(basename "$dst")"
  mv -f "$stg" "$dst" && [ "$(m5 "$dst")" = "$p" ] || restore "the read back of $(basename "$dst")"; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/7] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/7] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for f in ot_store.py ot_count.py control_ot_store.py control_ot_count.py data_s1693.py walk_s1693.py; do [ -n "$(pin $f)" ] || { say "!! [1/7] SUMS.md5 has no pin for $f - nothing installed"; exit 1; }; done
[ "$(pin control_ot_store.py)" = "$FROM_S" ] && [ "$(pin control_ot_count.py)" = "$FROM_C" ] || { say "!! [1/7] the control copies are not the live bytes - kit wrong, nothing installed"; exit 1; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
[ -f "$DB" ] || stop "!! [1/7] $DB is not there - STOP, nothing installed. Tell Claude."
if [ "$(m5 "$AD/ot_store.py")" = "$(pin ot_store.py)" ] && [ "$(m5 "$AD/ot_count.py")" = "$(pin ot_count.py)" ] && [ -n "$(marked)" ]; then
  say "$KIT: ALREADY INSTALLED (ot_store.py $(pin ot_store.py | cut -c1-8), ot_count.py $(pin ot_count.py | cut -c1-8), the data step ran $(marked))"; exit 0; fi
[ "$(m5 "$AD/ot_store.py")" = "$FROM_S" ] || stop "!! [1/7] ot_store.py $(m5 "$AD/ot_store.py" | cut -c1-8), expected 7d0b57c0 - changed since. STOP, nothing installed. Tell Claude."
[ "$(m5 "$AD/ot_count.py")" = "$FROM_C" ] || stop "!! [1/7] ot_count.py $(m5 "$AD/ot_count.py" | cut -c1-8), expected 334becf9 - changed since. STOP, nothing installed. Tell Claude."
[ -z "$(marked)" ] || stop "!! [1/7] the data step is already marked done ($(marked)) but the files are old - STOP, nothing installed. Tell Claude."
if [ "${DRY:-0}" = 1 ]; then say "[1/7] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/7] kit gates green; the build lock taken by $KIT"
else say "!! [1/7] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
mkdir -p "$SCR/to" "$SCR/ctl"
\cp -p "$KDIR/ot_store.py" "$KDIR/ot_count.py" "$SCR/to/"; \cp -p "$KDIR/control_ot_store.py" "$SCR/ctl/ot_store.py"; \cp -p "$KDIR/control_ot_count.py" "$SCR/ctl/ot_count.py"
for f in "$SCR/to/ot_store.py" "$SCR/to/ot_count.py" "$KDIR/walk_s1693.py" "$KDIR/data_s1693.py"; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$f" || stop "!! [2/7] $(basename "$f") does not compile - nothing installed"; done
say "[2/7] everything compiles"
WK=$(apy "$KDIR/walk_s1693.py" --live "$AD" --files "$SCR/to" --data "$KDIR/data_s1693.py"); FK=$(echo "$WK" | fails)
[ "$FK" = 0 ] || { echo "$WK" | grep -E "^FAIL|Traceback|Error" | head -8 | cut -c1-220; stop "!! [3/7] the walk with the new files: $FK red - nothing installed. Send a photo of this screen to Claude."; }
NW=$(echo "$WK" | awk '/^FAILS /{print $4}')
FO=$(apy "$KDIR/walk_s1693.py" --live "$AD" --files "$SCR/ctl" | fails)
[ "$FO" != x ] && [ "$FO" -ge 1 ] || stop "!! [3/7] the control (the live files) fails ${FO} (at least 1 expected) - nothing installed"
say "[3/7] the walk ${NW}/${NW}: every OT door but his page and the count page as before for every login; the opening stock on his page; the count page's order; the data step on a copy and on a made-up app; the control ${FO} red"
DR=$(apy "$KDIR/data_s1693.py" --db "$DB" --undo-file "$UNDO" --dry)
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
[ "$EN" = "loads: S1693 S1693" ] || restore "the new files do not load: $EN"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red after placing"
say "[4/7] ot_store.py $(pin ot_store.py | cut -c1-8) and ot_count.py $(pin ot_count.py | cut -c1-8) placed (backups $(basename "$BAK_S"), $(basename "$BAK_C"); the database $(basename "$BAK_DB")); they load"
T0=$(date +%s); "$SYSTEMCTL" restart "$ASVC" || restore "the restart of $ASVC"
c2=$(wait200 "$A_PORT" /healthz); [ "$c2" = 200 ] || restore "scan app healthz $c2 after the restart"
o2=$(hz "$A_PORT" /ot/store/admin); case "$o2" in 302|401|403) ;; *) restore "/ot/store/admin answered $o2 after the restart";; esac
o3=$(hz "$A_PORT" /ot/store/admin/item/1/history); case "$o3" in 302|401|403) ;; *) restore "the history door answered $o3 after the restart";; esac
sleep "${NAP:-3}"; bad=$(alog | awk '/Starting gunicorn/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}' | grep -iE "NOT mounted|Traceback|S1584 |S1689 |S1693 " | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/7]"
say "[5/7] $ASVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c2, /ot/store/admin $o2, the history door $o3, the log clean"
DA=$(apy "$KDIR/data_s1693.py" --db "$DB" --undo-file "$UNDO" --apply)
echo "$DA" | sed 's/^/      /'
echo "$DA" | grep -qE "^DATA DONE" && DATA_RAN=1
echo "$DA" | grep -qE "^(DATA DONE|ALREADY DONE)" || restore "the data step did not finish (the database is as it was: one transaction)"
[ "${REHEARSE_RED_AT:-}" = 6 ] && restore "rehearsal: a forced red at [6/7]"
PLACING=0
say "[6/7] the data step done; undo file $UNDO"
RP=$(inapp -c "
import sqlite3; c=sqlite3.connect('file:$DB?mode=ro', uri=True)
since=c.execute(\"SELECT value FROM settings WHERE key='ots.count1_since'\").fetchone()[0]
nc=c.execute(\"SELECT COUNT(*) FROM ots_item WHERE active=1 AND COALESCE(cat,'')<>'इम्प्लांट और K-wire' AND (counted_at IS NULL OR counted_at<?)\", (since,)).fetchone()[0]
ok=c.execute(\"SELECT COUNT(*) FROM ots_item WHERE active=1 AND COALESCE(cat,'')<>'इम्प्लांट और K-wire' AND counted_at>=?\", (since,)).fetchone()[0]
print('%d lines counted (their counts are the opening stock); %d still to count, blank, first on the count page' % (ok, nc))" | tail -1)
say "[7/7] the store now: $RP. https://followup.dr-manoj.in/scanapp/ot/store/admin"
say "$KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash $KDIR/undo_s1693.sh"
