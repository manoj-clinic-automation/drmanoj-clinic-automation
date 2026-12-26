#!/bin/bash
# install_S1673_LAB_K2_PARSE_FIRST.sh -- S1673 (the parent, S792, 26-Dec-2026; D9_NK_REVIEW fix 5, under D1659; planned_S792_lab_k2).
#   NK PATHOLOGY'S /root/labdata/lab_k2.py 6c0037df -> TO_PINS: load_statements() parses every statement workbook BEFORE taking
#   lab.db's write lock (parse_statements); the transaction holds only the inserts (S1653's shape for lab_reader). Same rows, same
#   answer. No restart (cron runs it every 15 minutes).
#   [1/5] kit sums  [2/5] the ground  [3/5] walk_s1673 green, the live file red  [4/5] backup, place, read back, compile
#   [5/5] the report runs on the live lab.db.   Any red after [4/5]: the file put back.   DRY=1: [1]-[3].
#   --undo: bash /root/deploy/repo/deploy_kits/S1673_LAB_K2_PARSE_FIRST/install_S1673_LAB_K2_PARSE_FIRST.sh --undo
set -u
KIT="S1673_LAB_K2_PARSE_FIRST"; KDIR="$(cd "$(dirname "$0")" && pwd)"
LD="${LD:-/root/labdata}"; RPY="${RPY:-/root/labdata/rvenv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
F="$LD/lab_k2.py"; FROM=6c0037df
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1673_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0
pin() { awk '$2=="lab_k2.py"{print $1}' "$KDIR/TO_PINS.md5"; }
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$3")/.$(basename "$3").s1673"; \cp "$1" "$t" && chmod --reference="$2" "$t" && chown --reference="$2" "$t" && mv -f "$t" "$3"; }
py() { (cd "$SCR" && env -u LAB_HOME -u LAB_DB TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout 600 "$RPY" -W ignore -B "$@" 2>&1); }
put_back() { [ "$(m8 "$F")" = "$FROM" ] && { CHANGED=0; return 0; }
  if [ "$(m8 "$F.bak_S1673_$FROM")" = "$FROM" ] && swap_in "$F.bak_S1673_$FROM" "$F.bak_S1673_$FROM" "$F" && [ "$(m8 "$F")" = "$FROM" ]; then say "   lab_k2.py back: $FROM"; CHANGED=0; return 0; fi
  say "   !! lab_k2.py NOT back: $(m8 "$F")"; return 1; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; say "   Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; fi
  release; rm -rf "${SCR:?}"; rm -f "$LD/.lab_k2.py.s1673"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
trap 'say "!! interrupted"; exit 1' INT TERM HUP
allgreen() { local r; r="$(echo "$1" | grep -E '^RESULT ' | tail -1)"; [ -n "$r" ] || return 1
  echo "$r" | awk '{split($3,a,"/"); exit !(a[1]==a[2] && a[2]>0)}'; }

if [ "${1:-}" = "--undo" ]; then
  [ "$(m8 "$F")" = "$FROM" ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  [ "$(m8 "$F.bak_S1673_$FROM")" = "$FROM" ] || stop "!! --undo: the backup is not $FROM - not undoing. Tell Claude."
  take_lock "--undo:" undo; CHANGED=1; put_back || { release; say "!! --undo incomplete - tell Claude"; exit 1; }
  FINISHED=1; release; say "$KIT: UNDONE (lab_k2.py $FROM back)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] KIT_ID.txt names another kit - nothing installed"
[ "$(m5 to/lab_k2.py)" = "$(pin)" ] || stop "!! [1/5] to/lab_k2.py is not as built - nothing installed"
say "   [1/5] kit sums ok"
[ -x "$RPY" ] || stop "!! [2/5] $RPY is not there - STOP. Tell Claude."
[ "$(m5 "$F")" = "$(pin)" ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
[ "$(m8 "$F")" = "$FROM" ] || stop "!! [2/5] $F is $(m8 "$F"), not $FROM - it changed after this kit was built. Nothing changed. Tell Claude."
say "   [2/5] the ground: lab_k2.py $FROM"
mkdir -p "$SCR/new" && \cp "$KDIR/to/lab_k2.py" "$SCR/new/"
py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$SCR/new/lab_k2.py" "$SCR/c.pyc" >/dev/null || stop "!! [3/5] the new file does not compile here - nothing installed"
if [ -n "${WALK_CMD:-}" ]; then W="$($WALK_CMD new)"; WC="$($WALK_CMD old)"; else
  W="$(py "$KDIR/walk_s1673.py" "$SCR/new" "$LD")"; WC="$(py "$KDIR/walk_s1673.py" "$LD" "$LD")"; fi
allgreen "$W" || { echo "$W" | grep FAIL | head -5 | cut -c1-200; stop "!! [3/5] walk_s1673 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/5] the control (walk_s1673 on the live file) did not go red - nothing installed"
say "   [3/5] $(echo "$W" | grep '^RESULT' | tail -1) on the new file; control red"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }
take_lock "[4/5]" install
\cp -p "$F" "$F.bak_S1673_$FROM" && chmod 600 "$F.bak_S1673_$FROM" && [ "$(m8 "$F.bak_S1673_$FROM")" = "$FROM" ] || stop "!! [4/5] the backup did not read back - nothing placed"
CHANGED=1
swap_in "$KDIR/to/lab_k2.py" "$F" "$F" && [ "$(m5 "$F")" = "$(pin)" ] || restore "[4/5] lab_k2.py did not read back"
py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$F" "$SCR/c.pyc" >/dev/null || restore "[4/5] lab_k2.py does not compile in place"
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/5] forced red (rehearsal)"
say "   [4/5] placed and read back: lab_k2.py $(m8 "$F") (backup .bak_S1673_$FROM)"
if [ -n "${WALK_CMD:-}" ]; then REP="admissions (rehearsal)"; else REP="$(cd "$LD" && TZ=Asia/Kolkata timeout 120 "$RPY" -B lab_k2.py report 2>&1 | tail -3)"; fi
echo "$REP" | grep -qi "traceback\|error" && restore "[5/5] the report on the live lab.db: $(echo "$REP" | tail -1 | cut -c1-160)"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/5] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
say "   [5/5] the report runs on the live lab.db: $(echo "$REP" | tr '\n' ' ' | cut -c1-220)"
say "$KIT: INSTALLED (the next 15-minute pass uses it). Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
