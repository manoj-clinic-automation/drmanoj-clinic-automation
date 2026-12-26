#!/bin/bash
# install_S1686_TAX_PAGE_V2.sh -- S1686 (the parent, S800, 26-Dec-2026; his FINAL 21:24 IST on mock-up v4, S799_TAX_PAGE_V2_PLAN):
#   his Income tax page (https://followup.dr-manoj.in/finance/packs/tax) rebuilt -- one header line (Portal, the pay links, Related
#   pages), ONE advance-tax table for the three persons, the 12-month accounts strip, Returns / Tax documents / People folded to one
#   line each, How it works at the end; a past year shows counts only (F-2495). Every door and the 10:00 run unchanged.
#   /root/finance/income_tax.py b829c4d2 (S1610's) -> TO alone; no table, no crontab change.
#   [1/5] kit sums  [2/5] the ground  [3/5] walk_s1686 green on the TO (the doors' code equal to the live file's; a live-shape read on a
#   copy of finance.db), RED on the live file  [4/5] backup, place, read back, compile  [5/5] clinic-finance restarted, health, the log,
#   the doors.  Any red after [4/5]: put back.  DRY=1: [1]-[3] only.
#   --undo: bash /root/deploy/repo/deploy_kits/S1686_TAX_PAGE_V2/install_S1686_TAX_PAGE_V2.sh --undo  (income_tax.py back; nothing else).
set -u
KIT="S1686_TAX_PAGE_V2"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"
SPY="${SPY:-$ROOT/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
FPORT="${FPORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; DB="${DB:-$FD/finance.db}"
G="$FD/income_tax.py"; GFROM=b829c4d2
REPO="${REPO:-/root/deploy/repo}"; DOOR="$FD/reception_phone_queue.py"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1686_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
GTO="$(awk '$2=="to/finance/income_tax.py"{print $1}' "$KDIR/TO_PINS.md5")"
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
swap_in() { local t="$(dirname "$3")/.$(basename "$3").s1686"; \cp "$1" "$t" && chmod --reference="$2" "$t" && chown --reference="$2" "$t" && mv -f "$t" "$3"; }
put_back() { if [ "$(m8 "$G")" != "$GFROM" ]; then
    if [ "$(m8 "$G.bak_S1686_$GFROM")" = "$GFROM" ] && swap_in "$G.bak_S1686_$GFROM" "$G.bak_S1686_$GFROM" "$G" && [ "$(m8 "$G")" = "$GFROM" ]; then say "   income_tax.py back: $GFROM"; CHANGED=0; return 0; fi
    say "   !! income_tax.py NOT back: $(m8 "$G")"; return 1; fi; CHANGED=0; return 0; }
restarts() { "$SYSTEMCTL" restart "$FSVC" || true; }
healths() { echo "finance $(wait200 "$FPORT" /finance/healthz)"; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restarts; say "   restarted: $(healths). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restarts; fi
  release; rm -rf "${SCR:?}"; rm -f "$FD/.income_tax.py.s1686"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
on_sig() { say "!! interrupted"; exit 1; }
trap on_sig INT TERM HUP
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-900}" "$SPY" -W ignore -B "$@" 2>&1); }
allgreen() { echo "$1" | grep -E '^RESULT ' | tail -1 | awk '{split($3,a,"/"); exit !(a[1]==a[2] && a[2]>0)}'; }
layf() { mkdir -p "$1"; \cp -p "$FD"/*.py "$1/" 2>/dev/null; \cp -p "$FD"/*.html "$FD"/*.json "$1/" 2>/dev/null
  find "$1" -maxdepth 1 \( -iname '*config*' -o -iname '*secret*' -o -iname '*keys*' -o -name '*.db*' \) -type f -delete; }

if [ "${1:-}" = "--undo" ]; then
  hg="$(m5 "$G")"
  [ "${hg:0:8}" = "$GFROM" ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  [ "$hg" = "$GTO" ] || stop "!! --undo: income_tax.py is ${hg:0:8}, neither S1686's nor the one before it - not undoing. Tell Claude."
  [ "$(m8 "$G.bak_S1686_$GFROM")" = "$GFROM" ] || stop "!! --undo: the backup is not $GFROM - not undoing. Tell Claude."
  take_lock "--undo:" undo; CHANGED=1; T0="$(date +%s)"; put_back || { restarts; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  restarts; H="$(healths)"; FINISHED=1; release
  echo "$H" | grep -qE "finance [^2]" && { say "!! --undo: the file back but $H - tell Claude"; exit 1; }
  say "$KIT: UNDONE (income_tax.py back: $GFROM; $H)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] KIT_ID.txt names another kit - nothing installed"
[ -n "$GTO" ] && [ "$(m5 "$KDIR/to/finance/income_tax.py")" = "$GTO" ] || stop "!! [1/5] the kit's file is not as built - nothing installed"
say "   [1/5] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/5] $SPY is not there - STOP. Tell Claude."
"$SPY" -c 'import flask' >/dev/null 2>&1 || stop "!! [2/5] $SPY does not answer with flask - nothing changed. Tell Claude."
[ "$(m5 "$G")" = "$GTO" ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
[ "$(m8 "$G")" = "$GFROM" ] || stop "!! [2/5] $G is $(m8 "$G"), not $GFROM - it changed after this kit was built. Nothing changed. Tell Claude."
say "   [2/5] the ground: income_tax.py $GFROM (S1610's)"
py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$KDIR/to/finance/income_tax.py" "$SCR/c.pyc" >/dev/null || stop "!! [3/5] income_tax.py does not compile here - nothing installed"
[ -s "$DB" ] || stop "!! [3/5] $DB is not there - STOP. Tell Claude."
[ -f "$DOOR" ] || stop "!! [3/5] $DOOR is not there - STOP. Tell Claude."
layf "$SCR/fnew"; layf "$SCR/fref"; \cp "$KDIR/to/finance/income_tax.py" "$SCR/fnew/"
py -c 'import sqlite3,sys; s=sqlite3.connect(sys.argv[1]); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()' "$DB" "$SCR/live_copy.db" >/dev/null || stop "!! [3/5] a copy of finance.db for the live-shape read could not be made - nothing installed"
if [ -n "${WALK_CMD:-}" ]; then W="$($WALK_CMD f new)"; WC="$($WALK_CMD f old)"; else
  W="$(py "$KDIR/walk_s1686.py" "$SCR/fnew" "$G" "$SCR/live_copy.db")"; WC="$(py "$KDIR/walk_s1686.py" "$SCR/fref" "$G")"; fi
rm -f "$SCR/live_copy.db"
allgreen "$W" || { echo "$W" | grep -E "FAIL" | head -6 | cut -c1-200; stop "!! [3/5] walk_s1686 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/5] the control (walk_s1686 on the live file) did not go red - nothing installed"
say "   [3/5] $(echo "$W" | grep '^RESULT' | tail -1) on the new file (made-up papers and database; the doors' code equal to the live file's; a live-shape read on a copy of finance.db); control red"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/5]" install
\cp -p "$G" "$G.bak_S1686_$GFROM" && chmod 600 "$G.bak_S1686_$GFROM" && [ "$(m8 "$G.bak_S1686_$GFROM")" = "$GFROM" ] || stop "!! [4/5] the backup did not read back - nothing placed"
CHANGED=1
swap_in "$KDIR/to/finance/income_tax.py" "$G" "$G" && [ "$(m5 "$G")" = "$GTO" ] || restore "[4/5] income_tax.py did not read back"
py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$G" "$SCR/c.pyc" >/dev/null || restore "[4/5] income_tax.py does not compile in place"
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/5] forced red (rehearsal)"
say "   [4/5] placed and read back: income_tax.py $(m8 "$G") (backup .bak_S1686_$GFROM)"
T0="$(date +%s)"; restarts; H="$(healths)"
echo "$H" | grep -qE "finance [^2]" && restore "[5/5] after the restart: $H"
sleep "${NAP:-3}"
bad=$(slog | grep -iE "Traceback|NOT mounted|NOT loaded" | head -3)
[ -z "$bad" ] || restore "[5/5] the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
for d in /finance/packs/tax /finance/packs/tax/api/state /finance/packs /finance/packs/gst /finance/packs/checklist /finance/aaj; do
  c="$(hz "$FPORT" "$d")"; case "$c" in 404|5??|000) restore "[5/5] the door $d answers $c";; esac; done
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/5] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
say "   [5/5] restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): $H . the log clean . the doors answer"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
