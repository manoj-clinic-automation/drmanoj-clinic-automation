#!/bin/bash
# install_S1593_OT_STORE_LINK.sh -- S1593 (the parent, S765, 24-Dec-2026; his 07:10 relayed by the Scan App, board messages/
#   scanapp_S763_to_parent_master_gaps: many OT store lines have no master-list entry to pick, and the two projects do not coordinate by themselves).
#   /root/finance/ot_library.py f00f3313 (S1583's) -> TO: the table otl_store_link (ots_key 'ots:<id>' PRIMARY KEY, item_id, at, by_whom) in
#   /root/finance/finance.db, made empty at the first opening (the Scan App reads it read-only and links by itself); a merge re-points it; his
#   library page gets 'From the OT store' (the store lines not yet in his list, read from the Scan App's counts door, implants and K-wires left
#   out) with one tap 'Add as new item' or 'Match'; the read door /finance/ot/api/library adds store_links (every old key kept).
#   [1/5] kit sums  [2/5] the ground  [3/5] walk_s1593 green on the TO (made-up data and a copy of today's finance.db), RED on the live file
#   (the control)  [4/5] backup, place, read back, compile  [5/5] clinic-finance restarted, the table made once, health, the doors, the log.
#   Any red after [4/5] began: the file put back. DRY=1: [1]-[3] only.
#   --undo: bash /root/deploy/repo/deploy_kits/S1593_OT_STORE_LINK/install_S1593_OT_STORE_LINK.sh --undo   (the file back; the table otl_store_link
#   stays with any link he made -- the Scan App goes on reading it)
set -u
KIT="S1593_OT_STORE_LINK"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"
SPY="${SPY:-$ROOT/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
FPORT="${FPORT:-8106}"; FSVC="${FSVC:-clinic-finance}"
F="$FD/ot_library.py"; FROM=f00f3313; DB="${DB:-$FD/finance.db}"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1593_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
TO="$(awk '$2=="ot_library.py"{print $1}' "$KDIR/TO_PINS.md5")"
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$FD/.ot_library.py.s1593"; \cp "$1" "$t" && chmod --reference="$2" "$t" && chown --reference="$2" "$t" && mv -f "$t" "$F"; }
put_back() { [ "$(m8 "$F")" = "$FROM" ] && { CHANGED=0; return 0; }
  if [ "$(m8 "$F.bak_S1593_$FROM")" = "$FROM" ] && swap_in "$F.bak_S1593_$FROM" "$F.bak_S1593_$FROM" && [ "$(m8 "$F")" = "$FROM" ]; then say "   ot_library.py back: $FROM"; CHANGED=0; return 0; fi
  say "   !! ot_library.py NOT back: $(m8 "$F")"; return 1; }
restarts() { "$SYSTEMCTL" restart "$FSVC" || true; }
healths() { echo "finance $(wait200 "$FPORT" /finance/healthz)"; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restarts; say "   restarted: $(healths). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restarts; fi
  release; rm -rf "${SCR:?}"; rm -f "$FD/.ot_library.py.s1593"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
on_sig() { say "!! interrupted"; exit 1; }
trap on_sig INT TERM HUP
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-900}" "$SPY" -W ignore -B "$@" 2>&1); }
allgreen() { echo "$1" | grep -E '^RESULT ' | tail -1 | awk '{split($3,a,"/"); exit !(a[1]==a[2] && a[2]>0)}'; }
layf() { mkdir -p "$1"; \cp -p "$FD"/*.py "$1/" 2>/dev/null; \cp -p "$FD"/*.html "$FD"/*.json "$1/" 2>/dev/null
  find "$1" -maxdepth 1 \( -iname '*config*' -o -iname '*secret*' -o -iname '*keys*' -o -name '*.db*' \) -type f -delete; }

if [ "${1:-}" = "--undo" ]; then
  h="$(m5 "$F")"; [ "${h:0:8}" = "$FROM" ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  [ "$h" = "$TO" ] || stop "!! --undo: ot_library.py is ${h:0:8}, neither S1593's nor the one before it - not undoing. Tell Claude."
  [ "$(m8 "$F.bak_S1593_$FROM")" = "$FROM" ] || stop "!! --undo: the backup is not $FROM - not undoing. Tell Claude."
  take_lock "--undo:" undo; CHANGED=1; T0="$(date +%s)"; put_back || { restarts; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  restarts; H="$(healths)"; FINISHED=1; release
  echo "$H" | grep -qE "finance [^2]" && { say "!! --undo: the file back but $H - tell Claude"; exit 1; }
  say "$KIT: UNDONE (ot_library.py back: $FROM; $H)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] KIT_ID.txt names another kit - nothing installed"
[ -n "$TO" ] && [ "$(m5 "$KDIR/to/ot_library.py")" = "$TO" ] || stop "!! [1/5] the kit's ot_library.py is not as built - nothing installed"
say "   [1/5] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/5] $SPY is not there - STOP. Tell Claude."
"$SPY" -c 'import flask' >/dev/null 2>&1 || stop "!! [2/5] $SPY does not answer with flask - nothing changed. Tell Claude."
[ "$(m5 "$F")" = "$TO" ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
[ "$(m8 "$F")" = "$FROM" ] || stop "!! [2/5] $F is $(m8 "$F"), not $FROM - it changed after this kit was built. Nothing changed. Tell Claude."
say "   [2/5] the ground: ot_library.py $FROM"
py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$KDIR/to/ot_library.py" "$SCR/c.pyc" >/dev/null || stop "!! [3/5] ot_library.py does not compile here - nothing installed"
[ -s "$DB" ] || stop "!! [3/5] $DB is not there - STOP. Tell Claude."
layf "$SCR/fnew"; layf "$SCR/fref"; \cp "$KDIR/to/ot_library.py" "$SCR/fnew/"
"$SPY" -B -c 'import sqlite3,sys; a=sqlite3.connect("file:%s?mode=ro"%sys.argv[1],uri=True); b=sqlite3.connect(sys.argv[2]); a.backup(b)' "$DB" "$SCR/copy.db" || stop "!! [3/5] the database copy - nothing installed"
if [ -n "${WALK_CMD:-}" ]; then W="$($WALK_CMD f new)"; WC="$($WALK_CMD f old)"; else
  W="$(py "$KDIR/walk_s1593.py" "$SCR/fnew" "$SCR/fref" "$SCR/copy.db")"; rm -f "$SCR"/copy.db*; WC="$(py "$KDIR/walk_s1593.py" "$SCR/fref" "$SCR/fref")"; fi
allgreen "$W" || { echo "$W" | grep -E "FAIL" | head -6 | cut -c1-200; stop "!! [3/5] walk_s1593 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/5] the control (walk_s1593 on the live file) did not go red - nothing installed"
say "   [3/5] $(echo "$W" | grep '^RESULT' | tail -1) on the new file (made-up data and a copy of today's finance.db); control red"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/5]" install
\cp -p "$F" "$F.bak_S1593_$FROM" && chmod 600 "$F.bak_S1593_$FROM" && [ "$(m8 "$F.bak_S1593_$FROM")" = "$FROM" ] || stop "!! [4/5] the backup did not read back - nothing placed"
CHANGED=1
swap_in "$KDIR/to/ot_library.py" "$F" && [ "$(m5 "$F")" = "$TO" ] || restore "[4/5] ot_library.py did not read back"
py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$F" "$SCR/c.pyc" >/dev/null || restore "[4/5] ot_library.py does not compile in place"
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/5] forced red (rehearsal)"
say "   [4/5] placed and read back: ot_library.py $(m8 "$F") (backup .bak_S1593_$FROM)"
T0="$(date +%s)"; restarts; H="$(healths)"
echo "$H" | grep -qE "finance [^2]" && restore "[5/5] after the restart: $H"
MK="$(py -c 'import sqlite3,sys; sys.path.insert(0,sys.argv[1]); import ot_library as L; c=sqlite3.connect(sys.argv[2],timeout=60); L.ensure(c); c.commit(); n=c.execute("SELECT count(*) FROM sqlite_master WHERE type=\x27table\x27 AND name=\x27otl_store_link\x27").fetchone()[0]; print("TABLE %d links %d" % (n, c.execute("SELECT count(*) FROM otl_store_link").fetchone()[0] if n else -1))' "$FD" "$DB")"
echo "$MK" | grep -q '^TABLE 1 ' || restore "[5/5] the table otl_store_link was not made: $(echo "$MK" | tail -1 | cut -c1-140)"
sleep "${NAP:-3}"
slog | grep -q "ot_library mounted S1575" || restore "[5/5] the log does not say that ot_library.py is mounted"
bad=$(slog | grep -iE "Traceback|NOT mounted|NOT loaded" | head -3)
[ -z "$bad" ] || restore "[5/5] the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
for d in /finance/ot /finance/ot/api/library /finance/ot/api/state /finance/aaj /finance/cover; do
  c="$(hz "$FPORT" "$d")"; case "$c" in 404|5??|000) restore "[5/5] the door $d answers $c";; esac; done
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/5] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
say "   [5/5] restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): $H . $(echo "$MK" | grep '^TABLE') . the log clean . the doors answer"
say "   ON: https://followup.dr-manoj.in/finance/ot (his login) -- the menu: From the OT store"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
