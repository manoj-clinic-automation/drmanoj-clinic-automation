#!/bin/bash
# install_S1582_OT_BRANDS.sh -- S1582 (the parent, S765, 24-Dec-2026; his words 03:34-03:39 IST on /finance/ot: "they should be under one medicine only
#   because they are different brands only" . "where is the provision for adding that and selecting that brand?" . the IV fluids, cautery, sutures, Ioban,
#   IV cannula 18 and 22). ONE MEDICINE, MANY BRANDS AND SIZES.
#   /root/finance/ot_library.py 16dd9657 (S1575's) -> TO: brands per medicine, a line keeps its own brand, 'or' another medicine on a line, merge two
#   entries into one (two taps); at the first opening, once: the doubles merged (Themicaine ADR into Lox 2% ADR, Mikatax 500 into Amikacin 500, Periset
#   into Ondansetron, Bupivacaine vial into Anawin plain, Irrigation fluid 3 L into NS 3 L, Cautery into Cautery pencil, Ioban 22x17 into Ioban), the two
#   two-fluid lines split (DNS 1 L or RL 1 L; NS 1 L or RL 1 L), sutures listed apart, IV cannula 18 / 20 / 22, Piperacillin + tazobactam with his
#   brands. Every line kept on the brand it printed; his own edits kept.
#   /root/wa/casepack/casepack_page.html 0d265ff9 (S1580's) -> TO: S1578's and S1579's blocks in their v2 (the brand picker on a line, the same medicine
#   from two lists one row with the counts added, discharge prints the line's brand). clinic-finance restarted; the page is read from disk.
#   [1/5] kit sums  [2/5] the ground  [3/5] make_s1582.py remakes the page from the live bytes; walk_s1582 (the finance side, and the change on a copy of
#   today's finance.db) and walk_s1582p (the page) green, and RED on the live code (the controls)  [4/5] the library's tables kept aside, backups,
#   place, read back, compile  [5/5] clinic-finance restarted, the change made once, health, the doors, the log. Any red after [4/5] began: everything
#   put back, the tables too. DRY=1: [1]-[3] only.
#   --undo: bash /root/deploy/repo/deploy_kits/S1582_OT_BRANDS/install_S1582_OT_BRANDS.sh --undo   (the files back AND the library's tables as they
#   were before this kit -- any library edit made since is lost)
set -u
KIT="S1582_OT_BRANDS"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; CP="${CP:-$ROOT/wa/casepack}"; DB="${DB:-$FD/finance.db}"; KEEP="$FD/otl_tables_before_S1582.db"
SPY="${SPY:-$ROOT/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
FPORT="${FPORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; PPORT="${PPORT:-8099}"
FILES="$FD/ot_library.py:16dd9657 $CP/casepack_page.html:0d265ff9"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1582_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; TABLES=0; FINISHED=0; T0="$(date +%s)"
pin() { awk -v f="$(basename "$1")" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
src() { echo "$KDIR/to/$(basename "$1")"; }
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
tmpn() { echo "$(dirname "$1")/.$(basename "$1").s1582"; }
swap_in() { local t; t="$(tmpn "$1")"; \cp "$2" "$t" && chmod --reference="$3" "$t" && chown --reference="$3" "$t" && mv -f "$t" "$1"; }
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-900}" "$SPY" -W ignore -B "$@" 2>&1); }
tables_back() { local o; o="$(py "$KDIR/otl_tables_s1582.py" back "$DB" "$KEEP")"
  if echo "$o" | grep -q '^BACK '; then say "   the library's tables back as before ($(echo "$o" | grep '^BACK'))"; TABLES=0; return 0; fi
  say "   !! the library's tables NOT back: $(echo "$o" | tail -1 | cut -c1-120)"; return 1; }
put_back() { local r=0 e f p b
  for e in $FILES; do f="${e%:*}"; p="${e##*:}"; b="$f.bak_S1582_$p"; [ "$(m8 "$f")" = "$p" ] && continue
    if [ "$(m8 "$b")" = "$p" ] && swap_in "$f" "$b" "$b" && [ "$(m8 "$f")" = "$p" ]; then say "   $(basename "$f") back: $p"; else say "   !! $(basename "$f") NOT back: $(m8 "$f")"; r=1; fi; done
  [ "$TABLES" = 1 ] && { tables_back || r=1; }
  [ $r = 0 ] && CHANGED=0; return $r; }
restarts() { "$SYSTEMCTL" restart "$FSVC" || true; }
healths() { echo "finance $(wait200 "$FPORT" /finance/healthz)"; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restarts; say "   restarted: $(healths). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restarts; fi
  release; rm -rf "${SCR:?}"; for e in $FILES; do rm -f "$(tmpn "${e%:*}")"; done
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
on_sig() { say "!! interrupted"; exit 1; }
trap on_sig INT TERM HUP
allgreen() { echo "$1" | grep -E '^RESULT ' | tail -1 | awk '{split($3,a,"/"); exit !(a[1]==a[2] && a[2]>0)}'; }
layf() { mkdir -p "$1"; \cp -p "$FD"/*.py "$1/" 2>/dev/null; \cp -p "$FD"/*.html "$FD"/*.json "$1/" 2>/dev/null
  find "$1" -maxdepth 1 \( -iname '*config*' -o -iname '*secret*' -o -iname '*keys*' -o -name '*.db*' \) -type f -delete; }

if [ "${1:-}" = "--undo" ]; then
  same=1; for e in $FILES; do f="${e%:*}"; p="${e##*:}"; h="$(m5 "$f")"; [ "${h:0:8}" = "$p" ] || same=0
    [ "${h:0:8}" = "$p" ] || [ "$h" = "$(pin "$f")" ] || stop "!! --undo: $(basename "$f") is ${h:0:8}, neither S1582's nor the one before it - not undoing. Tell Claude."; done
  [ $same = 1 ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  for e in $FILES; do f="${e%:*}"; p="${e##*:}"; [ "$(m8 "$f.bak_S1582_$p")" = "$p" ] || stop "!! --undo: the backup of $(basename "$f") is not its FROM - not undoing. Tell Claude."; done
  [ -s "$KEEP" ] || stop "!! --undo: $KEEP is not there - not undoing. Tell Claude."
  take_lock "--undo:" undo; CHANGED=1; TABLES=1; T0="$(date +%s)"; put_back || { restarts; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  restarts; H="$(healths)"; FINISHED=1; release
  echo "$H" | grep -qE "finance [^2]" && { say "!! --undo: files back but $H - tell Claude"; exit 1; }
  say "$KIT: UNDONE (both files back; the library's tables as before S1582; $H)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] KIT_ID.txt names another kit - nothing installed"
for e in $FILES; do f="${e%:*}"; [ -n "$(pin "$f")" ] && [ "$(m5 "$(src "$f")")" = "$(pin "$f")" ] || stop "!! [1/5] the kit's $(basename "$f") is not as built - nothing installed"; done
say "   [1/5] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/5] $SPY is not there - STOP. Tell Claude."
"$SPY" -c 'import flask' >/dev/null 2>&1 || stop "!! [2/5] $SPY does not answer with flask - nothing changed. Tell Claude."
[ -s "$DB" ] || stop "!! [2/5] $DB is not there - STOP. Tell Claude."
all=1; for e in $FILES; do [ "$(m5 "${e%:*}")" = "$(pin "${e%:*}")" ] || all=0; done
[ $all = 1 ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
for e in $FILES; do f="${e%:*}"; h="$(m8 "$f")"; [ "$h" = "${e##*:}" ] || stop "!! [2/5] $f is $h, not ${e##*:} - it changed after this kit was built. Nothing changed. Tell Claude."; done
say "   [2/5] the ground: ot_library.py 16dd9657 . casepack_page.html 0d265ff9"
M="$(py "$KDIR/make_s1582.py" "$CP/casepack_page.html" "$KDIR/block_s1578_v1.html" "$KDIR/block_s1578_v2.html" "$KDIR/block_s1579_v1.html" "$KDIR/block_s1579_v2.html" "$SCR/remade.html")"
echo "$M" | grep -q '^MADE ' || { echo "$M" | tail -3; stop "!! [3/5] make_s1582.py refused the live page - nothing installed"; }
[ "$(m5 "$SCR/remade.html")" = "$(pin casepack_page.html)" ] || stop "!! [3/5] the page remade from the live bytes is not the kit's TO - nothing installed"
py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$(src ot_library.py)" "$SCR/c.pyc" >/dev/null || stop "!! [3/5] ot_library.py does not compile here - nothing installed"
layf "$SCR/fnew"; layf "$SCR/fref"; \cp "$KDIR/to/ot_library.py" "$SCR/fnew/"
"$SPY" -B -c 'import sqlite3,sys; a=sqlite3.connect("file:%s?mode=ro"%sys.argv[1],uri=True); b=sqlite3.connect(sys.argv[2]); a.backup(b)' "$DB" "$SCR/copy.db" || stop "!! [3/5] the database copy - nothing installed"
if [ -n "${WALK_CMD:-}" ]; then W="$($WALK_CMD f new)"; WC="$($WALK_CMD f old)"; P="$($WALK_CMD p new)"; PC="$($WALK_CMD p old)"; else
  W="$(py "$KDIR/walk_s1582.py" "$SCR/fnew" "$SCR/fref" "$SCR/wf" "$SCR/copy.db")"; rm -f "$SCR"/copy.db*
  WC="$(py "$KDIR/walk_s1582.py" "$SCR/fref" "$SCR/fref" "$SCR/wfc")"
  P="$(py "$KDIR/walk_s1582p.py" "$KDIR/to/casepack_page.html" "$CP/casepack_page.html" "$KDIR")"; PC="$(py "$KDIR/walk_s1582p.py" "$CP/casepack_page.html" "$CP/casepack_page.html" "$KDIR")"; fi
allgreen "$W" || { echo "$W" | grep -E "FAIL|HALF|Error" | head -8 | cut -c1-200; stop "!! [3/5] walk_s1582 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/5] the control (walk_s1582 on the live ot_library.py) did not go red - nothing installed"
allgreen "$P" || { echo "$P" | grep -E "FAIL" | head -6 | cut -c1-200; stop "!! [3/5] walk_s1582p is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$PC" && stop "!! [3/5] the control (walk_s1582p on the live page) did not go red - nothing installed"
say "   [3/5] $(echo "$W" | grep '^RESULT' | tail -1) . $(echo "$P" | grep '^RESULT' | tail -1); controls red; the page remade from the live bytes"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/5]" install
K="$(py "$KDIR/otl_tables_s1582.py" save "$DB" "$KEEP")"; echo "$K" | grep -q '^SAVED ' || stop "!! [4/5] the library's tables could not be kept aside - nothing placed"
for e in $FILES; do f="${e%:*}"; p="${e##*:}"; \cp -p "$f" "$f.bak_S1582_$p" && chmod 600 "$f.bak_S1582_$p" && [ "$(m8 "$f.bak_S1582_$p")" = "$p" ] || stop "!! [4/5] the $(basename "$f") backup did not read back - nothing placed"; done
CHANGED=1
for e in $FILES; do f="${e%:*}"; n="$(basename "$f")"; swap_in "$f" "$(src "$f")" "$f" && [ "$(m5 "$f")" = "$(pin "$f")" ] || restore "[4/5] $n did not read back"; done
py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$FD/ot_library.py" "$SCR/c.pyc" >/dev/null || restore "[4/5] ot_library.py does not compile in place"
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/5] forced red (rehearsal)"
say "   [4/5] the library's tables kept aside ($(echo "$K" | grep '^SAVED'), $KEEP); placed and read back: ot_library.py $(m8 "$FD/ot_library.py") . casepack_page.html $(m8 "$CP/casepack_page.html") (backups .bak_S1582_*)"
T0="$(date +%s)"; TABLES=1; restarts; H="$(healths)"
echo "$H" | grep -qE "finance [^2]" && restore "[5/5] after the restart: $H"
MD="$(py "$KDIR/otl_tables_s1582.py" made "$DB" "$KEEP" "$FD")"; echo "$MD" | grep -q '^MADE ' || restore "[5/5] the change was not made: $(echo "$MD" | tail -1 | cut -c1-140)"
sleep "${NAP:-3}"
slog | grep -q "ot_library mounted S1575" || restore "[5/5] the log does not say that ot_library.py is mounted"
bad=$(slog | grep -iE "Traceback|NOT mounted|NOT loaded" | head -3)
[ -z "$bad" ] || restore "[5/5] the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
for d in "$FPORT /finance/ot" "$FPORT /finance/ot/api/library" "$FPORT /finance/ot/api/state" "$FPORT /finance/aaj" "$FPORT /finance/cover" "$PPORT /portal/casepack"; do
  c="$(hz $d)"; case "$c" in 404|5??|000) restore "[5/5] the door ${d#* } answers $c";; esac; done
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/5] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
say "   [5/5] restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): $H . $(echo "$MD" | grep '^MADE') . the log clean . the doors answer"
say "   ON: https://followup.dr-manoj.in/finance/ot (his login) -- and the case pack: https://followup.dr-manoj.in/portal/casepack"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
