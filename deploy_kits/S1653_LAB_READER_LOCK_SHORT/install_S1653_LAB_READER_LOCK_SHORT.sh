#!/bin/bash
# install_S1653_LAB_READER_LOCK_SHORT.sh -- S1653 (the parent, S787, 26-Dec-2026; D9_NK_REVIEW kit 1, F-2432; PLANNED planned_S787_lab_reader,
#   NK agreed: messages/nk_S783_to_parent_d9_answer). NK's /root/labdata/lab_reader.py 02f0d369 -> TO_PINS: a full Labmate copy is parsed
#   BEFORE 'BEGIN IMMEDIATE', so lab.db's write lock is held only for the upserts (it was 43 s on average, 95 s at worst -- S1650's
#   measurement). Nothing else changes; no service restarts (the reader is a cron line every 2 minutes: its next run uses the new file).
#   [1/5] kit sums  [2/5] the ground  [3/5] walk_s1653 green, the live file red; then ONE REAL PASS of the new reader on a COPY of the
#   live lab.db, re-reading the newest full copy: the parse time and the lock time are printed (the copy is removed after)
#   [4/5] backup, place, read back, compile  [5/5] the reader's own log after its next run.   DRY=1: [1]-[3].
#   --undo: bash /root/deploy/repo/deploy_kits/S1653_LAB_READER_LOCK_SHORT/install_S1653_LAB_READER_LOCK_SHORT.sh --undo
set -u
KIT="S1653_LAB_READER_LOCK_SHORT"; KDIR="$(cd "$(dirname "$0")" && pwd)"
LAB="${LAB:-/root/labdata}"; RPY="${RPY:-$LAB/rvenv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
F="$LAB/lab_reader.py"; FROM=02f0d369
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1653_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0
TO="$(awk '$2=="lab_reader.py"{print $1}' "$KDIR/TO_PINS.md5")"
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$3")/.$(basename "$3").s1653"; \cp "$1" "$t" && chmod --reference="$2" "$t" && chown --reference="$2" "$t" && mv -f "$t" "$3"; }
put_back() { [ "$(m8 "$F")" = "$FROM" ] && { CHANGED=0; return 0; }
  if [ "$(m8 "$F.bak_S1653_$FROM")" = "$FROM" ] && swap_in "$F.bak_S1653_$FROM" "$F.bak_S1653_$FROM" "$F" && [ "$(m8 "$F")" = "$FROM" ]; then
    say "   lab_reader.py back: $FROM"; CHANGED=0; return 0; fi
  say "   !! lab_reader.py NOT back: $(m8 "$F")"; return 1; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; say "   Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; fi
  release; rm -rf "${SCR:?}"; rm -f "$LAB/.lab_reader.py.s1653"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
trap 'say "!! interrupted"; exit 1' INT TERM HUP
allgreen() { local r; r="$(echo "$1" | grep -E '^RESULT ' | tail -1)"; [ -n "$r" ] || return 1      # no RESULT line is never green (F-2459)
  echo "$r" | awk '{split($3,a,"/"); exit !(a[1]==a[2] && a[2]>0)}'; }
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-900}" nice -n 10 "$RPY" -W ignore -B "$@" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  [ "$(m8 "$F")" = "$FROM" ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  [ "$(m8 "$F.bak_S1653_$FROM")" = "$FROM" ] || stop "!! --undo: the backup of lab_reader.py is not $FROM - not undoing. Tell Claude."
  take_lock "--undo:" undo; CHANGED=1
  put_back || { release; say "!! --undo incomplete - tell Claude"; exit 1; }
  FINISHED=1; release; say "$KIT: UNDONE (lab_reader.py $FROM back; its next run in 2 minutes uses it)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] KIT_ID.txt names another kit - nothing installed"
[ -n "$TO" ] && [ "$(m5 "$KDIR/to/lab_reader.py")" = "$TO" ] || stop "!! [1/5] to/lab_reader.py is not as built - nothing installed"
say "   [1/5] kit sums ok"
[ -x "$RPY" ] || stop "!! [2/5] $RPY is not there - STOP. Tell Claude."
[ "$(m5 "$F")" = "$TO" ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
[ "$(m8 "$F")" = "$FROM" ] || stop "!! [2/5] $F is $(m8 "$F"), not $FROM - it changed after this kit was built. Nothing changed. Tell Claude."
say "   [2/5] the ground: lab_reader.py $FROM"
py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$KDIR/to/lab_reader.py" "$SCR/c.pyc" >/dev/null || stop "!! [3/5] to/lab_reader.py does not compile here - nothing installed"
mkdir -p "$SCR/new" "$SCR/old"; \cp "$KDIR/to/lab_reader.py" "$SCR/new/"; \cp -p "$F" "$SCR/old/"
W="$(py "$KDIR/walk_s1653.py" "$SCR/new")"; WC="$(py "$KDIR/walk_s1653.py" "$SCR/old")"
allgreen "$W" || { echo "$W" | grep -E "FAIL" | head -6 | cut -c1-200; stop "!! [3/5] walk_s1653 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/5] the control (walk_s1653 on the live file) did not go red - nothing installed"
say "   [3/5] $(echo "$W" | grep '^RESULT' | tail -1) on the new file; control $(echo "$WC" | grep '^RESULT' | tail -1 | awk '{print $3}') (red)"
if [ -z "${SKIP_REAL:-}" ]; then                              # one real pass on a copy (read only on the live lab.db and incoming/)
  mkdir -p "$SCR/home"; chmod 700 "$SCR/home"; ln -s "$LAB/incoming" "$SCR/home/incoming"
  "$RPY" -c 'import sqlite3,sys; s=sqlite3.connect("file:%s?mode=ro" % sys.argv[1], uri=True, timeout=30); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close()' "$LAB/lab.db" "$SCR/home/lab.db" \
    || stop "!! [3/5] could not copy lab.db for the real pass - nothing installed"
  chmod 600 "$SCR/home/lab.db"
  REAL="$(PYTHONPATH="$SCR/new" LAB_HOME="$SCR/home" LAB_DB="$SCR/home/lab.db" LAB_WORK="$SCR/home/_work" py - <<'EOF'
import sqlite3, sys, time
import lab_reader as R
c = sqlite3.connect(R.DB, isolation_level=None)
row = c.execute("SELECT name, seconds FROM copies WHERE kind='live' AND status='read' ORDER BY name DESC LIMIT 1").fetchone()
if not row:
    print("REAL no full copy has been read yet"); sys.exit(0)
c.execute("DELETE FROM copies WHERE name=?", (row[0],)); c.execute("DELETE FROM files_read WHERE copy=?", (row[0],)); c.close()
R.run(now_flag=True, live_only=True)
c = sqlite3.connect(R.DB)
r = c.execute("SELECT status, seconds, note FROM copies WHERE name=?", (row[0],)).fetchone()
print("REAL the newest full copy (%s) re-read on a copy of lab.db: %s; lab.db held %s s (the live reader held it %s s); %s"
      % (row[0][-13:-4], r[0] if r else "not read", r[1] if r else "-", row[1], (r[2] or "") if r else ""))
EOF
)"
  rm -f "$SCR/home/lab.db" "$SCR/home/lab.db-wal" "$SCR/home/lab.db-shm"
  echo "$REAL" | grep -q "^REAL " || stop "!! [3/5] the real pass did not finish: $(echo "$REAL" | tail -2 | cut -c1-200) - nothing installed"
  echo "$REAL" | grep -qE "^REAL .*: read; lab.db held " || echo "$REAL" | grep -q "no full copy" || stop "!! [3/5] the real pass did not read the copy: $(echo "$REAL" | grep '^REAL' | cut -c1-220) - nothing installed"
  say "   [3/5] $(echo "$REAL" | grep '^REAL' | tail -1 | cut -c6-300)"
fi
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/5]" install
\cp -p "$F" "$F.bak_S1653_$FROM" && chmod 600 "$F.bak_S1653_$FROM" && [ "$(m8 "$F.bak_S1653_$FROM")" = "$FROM" ] || stop "!! [4/5] the backup of lab_reader.py did not read back - nothing placed"
CHANGED=1
swap_in "$KDIR/to/lab_reader.py" "$F" "$F" && [ "$(m5 "$F")" = "$TO" ] || restore "[4/5] lab_reader.py did not read back"
py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$F" "$SCR/c.pyc" >/dev/null || restore "[4/5] lab_reader.py does not compile in place"
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/5] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
say "   [4/5] placed and read back: lab_reader.py $(m8 "$F") (backup .bak_S1653_$FROM)"
say "   [5/5] the reader runs every 2 minutes; the next full Labmate copy shows 'parsed N s outside the lock' and its lock seconds on the Doctor card (lab-lock)"
say "   ON: https://followup.dr-manoj.in/finance/console#s-doctor"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
