#!/bin/bash
# install_S1644_SLIP_BOOK_KEY.sh -- S1644 (the parent, S781, 26-Dec-2026; D3b, F-2365 / AF-50, the plan S774_D3B_SLIP_BOOK_KEY_PLAN):
#   a parchi is keyed by its BOOK. The OPD book began again at 18401 on 15-Dec; when it reaches 19378 (an old run's number) that
#   parchi would be refused today. Two files:
#   /root/finance/slip_log.py    b1b50354 -> TO_PINS  slip_book_log + slip.book_id + the index (series, book_id, slip_no); every
#                                                     lookup by number asks "in which book"; set_book opens a new book row
#   /root/finance/slip_lookup.py 6b83f0b3 -> TO_PINS  the day's books read from book_id
#   finance.db is copied whole first (finance.db.bak_S1644, read back); the migration runs once here, on his line, before the restart.
#   [1/6] kit sums  [2/6] the ground  [3/6] walk_s1644 green on a COPY of finance.db (the control red)  [4/6] the db copy, the files
#   placed, the migration, read back  [5/6] clinic-finance restarted, health, the log, the doors  [6/6] the books now.
#   Any red after [4/6]: the files put back (the new columns stay: the old code reads them as before; the old key comes back on
#   its own at the old code's first start while no number is in two books).   DRY=1: [1]-[3].
#   --undo: bash /root/deploy/repo/deploy_kits/S1644_SLIP_BOOK_KEY/install_S1644_SLIP_BOOK_KEY.sh --undo  (refused once a number
#   lives in two books: the old key could not hold them)
set -u
KIT="S1644_SLIP_BOOK_KEY"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; SB="${SB:-$ROOT/state_backup}"
SPY="${SPY:-$ROOT/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
FPORT="${FPORT:-8106}"; FSVC="${FSVC:-clinic-finance}"
NAMES="slip_log.py slip_lookup.py"
path_of() { echo "$FD/$1"; }
from_of() { case "$1" in slip_log.py) echo b1b50354;; slip_lookup.py) echo 6b83f0b3;; esac; }
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1644_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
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
swap_in() { local t="$(dirname "$3")/.$(basename "$3").s1644"; \cp "$1" "$t" && chmod --reference="$2" "$t" && chown --reference="$2" "$t" && mv -f "$t" "$3"; }
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-1200}" "$SPY" -W ignore -B "$@" 2>&1); }
put_back() { local ok=0 n f fr
  for n in $NAMES; do f="$(path_of "$n")"; fr="$(from_of "$n")"
    [ "$(m8 "$f")" = "$fr" ] && continue
    if [ "$(m8 "$f.bak_S1644_$fr")" = "$fr" ] && swap_in "$f.bak_S1644_$fr" "$f.bak_S1644_$fr" "$f" && [ "$(m8 "$f")" = "$fr" ]; then say "   $n back: $fr"
    else say "   !! $n NOT back: $(m8 "$f")"; ok=1; fi; done
  [ "$ok" = 0 ] && CHANGED=0; return $ok; }
restarts() { "$SYSTEMCTL" restart "$FSVC" || true; }
healths() { echo "finance $(wait200 "$FPORT" /finance/healthz)"; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restarts; say "   restarted: $(healths). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restarts; fi
  release; rm -rf "${SCR:?}"; for n in $NAMES; do f="$(path_of "$n")"; rm -f "$(dirname "$f")/.$n.s1644"; done
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
on_sig() { say "!! interrupted"; exit 1; }
trap on_sig INT TERM HUP
allgreen() { local r; r="$(echo "$1" | grep -E '^RESULT ' | tail -1)"; [ -n "$r" ] || return 1      # no RESULT line is never green
  echo "$r" | awk '{split($3,a,"/"); exit !(a[1]==a[2] && a[2]>0)}'; }
passed() { echo "$1" | grep -E '^RESULT ' | tail -1 | awk '{split($3,a,"/"); print a[1]+0}'; }

if [ "${1:-}" = "--undo" ]; then
  done_any=0; for n in $NAMES; do [ "$(m8 "$(path_of "$n")")" = "$(from_of "$n")" ] || done_any=1; done
  [ "$done_any" = 0 ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  for n in $NAMES; do f="$(path_of "$n")"; fr="$(from_of "$n")"
    [ "$(m8 "$f")" = "$fr" ] || [ "$(m8 "$f.bak_S1644_$fr")" = "$fr" ] || stop "!! --undo: the backup of $n is not $fr - not undoing. Tell Claude."; done
  DUP="$("$SPY" -c 'import sqlite3,sys; c=sqlite3.connect("file:%s?mode=ro" % sys.argv[1], uri=True); print(c.execute("SELECT COUNT(*) FROM (SELECT series, slip_no FROM slip WHERE state<>\x27void\x27 GROUP BY 1,2 HAVING COUNT(*)>1)").fetchone()[0])' "$FD/finance.db" 2>&1)"
  [ "$DUP" = 0 ] || stop "!! --undo refused: $DUP parchi number(s) now live in two books - the old key cannot hold them. Tell Claude."
  take_lock "--undo:" undo; CHANGED=1; T0="$(date +%s)"
  put_back || { restarts; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  restarts; HH="$(healths)"; FINISHED=1; release
  echo "$HH" | grep -qE "finance [^2]" && { say "!! --undo: put back but $HH - tell Claude"; exit 1; }
  say "$KIT: UNDONE (slip_log.py b1b50354 . slip_lookup.py 6b83f0b3 back; $HH)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/6] KIT_ID.txt names another kit - nothing installed"
for n in $NAMES; do [ -n "$(pin "$n")" ] && [ "$(m5 "$KDIR/to/$n")" = "$(pin "$n")" ] || stop "!! [1/6] to/$n is not as built - nothing installed"; done
say "   [1/6] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/6] $SPY is not there - STOP. Tell Claude."
all_in=1; for n in $NAMES; do [ "$(m5 "$(path_of "$n")")" = "$(pin "$n")" ] || all_in=0; done
[ "$all_in" = 1 ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
for n in $NAMES; do f="$(path_of "$n")"
  [ "$(m8 "$f")" = "$(from_of "$n")" ] || stop "!! [2/6] $f is $(m8 "$f"), not $(from_of "$n") - it changed after this kit was built. Nothing changed. Tell Claude."; done
[ -f "$FD/finance.db" ] || stop "!! [2/6] $FD/finance.db is not there - nothing installed"
say "   [2/6] the ground: slip_log.py b1b50354 . slip_lookup.py 6b83f0b3"
for n in $NAMES; do py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$KDIR/to/$n" "$SCR/c.pyc" >/dev/null || stop "!! [3/6] to/$n does not compile here - nothing installed"; done
mkdir -p "$SCR/new" "$SCR/live" "$SCR/f24new" "$SCR/f24old"
for n in $NAMES; do \cp "$KDIR/to/$n" "$SCR/new/"; \cp -p "$(path_of "$n")" "$SCR/live/"; done
"$SPY" -c 'import sqlite3,sys; s=sqlite3.connect("file:%s?mode=ro" % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close()' "$FD/finance.db" "$SCR/db.copy" || stop "!! [3/6] could not copy finance.db for the walk - nothing installed"
chmod 600 "$SCR/db.copy"
if [ -n "${WALK_CMD:-}" ]; then W="$($WALK_CMD new)"; WC="RESULT x 0/1"; else
  W="$(py "$KDIR/walk_s1644.py" "$SCR/new" "$SCR/live" "$SCR/db.copy")"; WC="$(py "$KDIR/walk_s1644.py" "$SCR/live" "$SCR/live" "$SCR/db.copy")"; fi
rm -f "$SCR/db.copy" "$SCR"/db.copy.walk*
allgreen "$W" || { echo "$W" | grep -E "FAIL" | head -6 | cut -c1-200; stop "!! [3/6] walk_s1644 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/6] the control (walk_s1644 on the live files) did not go red - nothing installed"
say "   [3/6] $(echo "$W" | grep '^RESULT' | tail -1) on a copy of finance.db; the live files as new: $(echo "$WC" | grep '^RESULT' | tail -1 | awk '{print $3}') (red)"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/6]" install
for n in $NAMES; do f="$(path_of "$n")"; fr="$(from_of "$n")"
  \cp -p "$f" "$f.bak_S1644_$fr" && chmod 600 "$f.bak_S1644_$fr" && [ "$(m8 "$f.bak_S1644_$fr")" = "$fr" ] || { [ "$CHANGED" = 1 ] && restore "[4/6] the backup of $n did not read back"; stop "!! [4/6] the backup of $n did not read back - nothing placed"; }; done
CHANGED=1
for n in $NAMES; do f="$(path_of "$n")"
  swap_in "$KDIR/to/$n" "$f" "$f" && [ "$(m5 "$f")" = "$(pin "$n")" ] || restore "[4/6] $n did not read back"
  py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$f" "$SCR/c.pyc" >/dev/null || restore "[4/6] $n does not compile in place"
  [ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$; done
"$SPY" -c 'import sqlite3,sys; s=sqlite3.connect("file:%s?mode=ro" % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); print(sqlite3.connect(sys.argv[2]).execute("PRAGMA integrity_check").fetchone()[0])' "$FD/finance.db" "$FD/finance.db.bak_S1644" 2>&1 | grep -qx ok || restore "[4/6] the copy of finance.db did not read back"
chmod 600 "$FD/finance.db.bak_S1644"
MIG="$(cd "$FD" && TZ=Asia/Kolkata "$SPY" -B -c '
import sqlite3, slip_log as SL
c = sqlite3.connect("finance.db", timeout=30); c.row_factory = sqlite3.Row
SL._schema_done = False; SL.ensure(c)
z = c.execute("SELECT COUNT(*) FROM slip WHERE book_id=0").fetchone()[0]
ix = sorted(r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type=\x27index\x27 AND tbl_name=\x27slip\x27"))
bk = [(r["series"], r["first_no"], r["last_no"], r["began_day"], r["ended_day"] or "in use") for r in c.execute("SELECT * FROM slip_book_log ORDER BY id")]
print("MIG", z, ",".join(ix)); [print("BOOK", *b) for b in bk]' 2>&1)"
echo "$MIG" | grep -q "^MIG 0 .*slip_live_no_book" || restore "[4/6] the migration did not finish: $(echo "$MIG" | tail -2 | cut -c1-160)"
echo "$MIG" | grep -q "slip_live_no," && restore "[4/6] the old key is still there after the migration"
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/6] forced red (rehearsal)"
say "   [4/6] placed and read back: slip_log.py $(m8 "$FD/slip_log.py") . slip_lookup.py $(m8 "$FD/slip_lookup.py"); finance.db copied whole (finance.db.bak_S1644); every slip has its book"
T0="$(date +%s)"; restarts; HH="$(healths)"
echo "$HH" | grep -qE "finance [^2]" && restore "[5/6] after the restart: $HH"
sleep "${NAP:-3}"
bad=$(slog | grep -iE "Traceback|NOT mounted|NOT loaded" | head -3)
[ -z "$bad" ] || restore "[5/6] the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
for d in /finance/slips /finance/slips/desk /finance/clinic/day /finance/health; do
  c="$(hz "$FPORT" "$d")"; case "$c" in 404|5??|000) restore "[5/6] the door $d answers $c";; esac; done
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/6] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
say "   [5/6] restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): $HH . the log clean . the doors answer"
say "   [6/6] the books now:"; echo "$MIG" | grep '^BOOK' | sed 's/^BOOK/     /'
say "   ON: https://followup.dr-manoj.in/finance/slips/desk"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
