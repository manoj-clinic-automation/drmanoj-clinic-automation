#!/bin/bash
# install_S1361_SHAVEZ_LIST_TRIM.sh -- S1361 (the parent, S712, 15-Dec-2026; his 11:12 "Suggestions are ok"): Shavez's Aaj ka kaam trimmed and
#   true (two weekly ticks out, three lines off that another screen already shows, the cheque register opens a page, the month asks only the
#   Stock valuation); a morning entry filled after its own day reads "filled late" on the strip, the day page and his console.
#   FILES /root/finance: aaj_seed.py . aaj_duties.json . morning_entry.py . month_read.py . owner_console.py (made here from the live bytes).
#   With it, at the git pull: claude_code_briefs/DUTY_MAP.json v34 (shavez.month_reports only).  clinic-finance restarted.
#   DATA (audited): October X-rays with no photo not chased; the 08-10 Nov sale-report ask closed (his words).
#   [1/6] kit sums  [2/6] the ground  [3/6] make, walk 14/14 (control 4/14)  [4/6] backups, place, read back  [5/6] restart, health, log
#   [6/6] data.   DRY=1: [1]-[3].   --undo (files + data): bash /root/deploy/repo/deploy_kits/S1361_SHAVEZ_LIST_TRIM/install_S1361_SHAVEZ_LIST_TRIM.sh --undo
set -u
KIT="S1361_SHAVEZ_LIST_TRIM"; KDIR="$(cd "$(dirname "$0")" && pwd)"; DMAP="${DMAP:-$KDIR/../../claude_code_briefs/DUTY_MAP.json}"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; FDB="${FDB:-$FD/finance.db}"
SPY="${SPY:-/usr/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
FPORT="${FPORT:-8106}"; FSVC="${FSVC:-clinic-finance}"
FILES="aaj_seed.py:95eef21a aaj_duties.json:85b575a7 morning_entry.py:c2bb2e4b month_read.py:e71831f7 owner_console.py:43d22f84"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1361_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
pin() { awk -v f="to/finance/$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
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
bak() { echo "$FD/$1.bak_S1361_$2"; }
swap_in() { local t="$(dirname "$1")/.$(basename "$1").s1361"; \cp "$2" "$t" && chmod --reference="$3" "$t" && chown --reference="$3" "$t" && mv -f "$t" "$1"; }
put_back() { local r=0 e f p b
  for e in $FILES; do f="${e%%:*}"; p="${e#*:}"; b="$(bak "$f" "$p")"; [ "$(m8 "$FD/$f")" = "$p" ] && continue
    if [ "$(m8 "$b")" = "$p" ] && swap_in "$FD/$f" "$b" "$FD/$f" && [ "$(m8 "$FD/$f")" = "$p" ]; then say "   $f back: $p"; else say "   !! $f NOT back: $(m8 "$FD/$f")"; r=1; fi; done
  [ $r = 0 ] && CHANGED=0; return $r; }
restarts() { "$SYSTEMCTL" restart "$FSVC" || true; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restarts
  say "   restarted: finance $(wait200 "$FPORT" /finance/healthz). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restarts; fi
  release; rm -rf "${SCR:?}"; for e in $FILES; do rm -f "$FD/.${e%%:*}.s1361"; done
  find "$KDIR" -maxdepth 1 -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
on_sig() { say "!! interrupted"; exit 1; }
trap on_sig INT TERM HUP
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-600}" "$SPY" -W ignore -B "$@" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  same=1; for e in $FILES; do f="${e%%:*}"; p="${e#*:}"; h="$(m5 "$FD/$f")"; [ "${h:0:8}" = "$p" ] || same=0
    [ "${h:0:8}" = "$p" ] || [ "$h" = "$(pin "$f")" ] || stop "!! --undo: $f is ${h:0:8}, neither S1361's nor the one before it - not undoing. Tell Claude."; done
  [ $same = 1 ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  take_lock "--undo:" undo; say "   $(py "$KDIR/data_s1361.py" "$FDB" undo | tail -1)"; CHANGED=1; put_back || { restarts; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  restarts; h1="$(wait200 "$FPORT" /finance/healthz)"; FINISHED=1; release
  [ "$h1" = 200 ] || { say "!! --undo: files back but finance $h1 - tell Claude"; exit 1; }
  say "$KIT: UNDONE (the five files and the data back; finance $h1)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/6] KIT_ID.txt names another kit - nothing installed"
for e in $FILES; do [ -n "$(pin "${e%%:*}")" ] || stop "!! [1/6] no pin for ${e%%:*} - nothing installed"; done
[ "$(m5 "$DMAP")" = "$(pin DUTY_MAP.json)" ] || stop "!! [1/6] DUTY_MAP.json is $(m8 "$DMAP"), not this kit's v34 - was the repository pulled? Nothing installed. Tell Claude."
say "   [1/6] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/6] $SPY is not there - STOP. Tell Claude."
[ -s "$FDB" ] || stop "!! [2/6] finance.db is not there - STOP. Tell Claude."
all=1; for e in $FILES; do [ "$(m5 "$FD/${e%%:*}")" = "$(pin "${e%%:*}")" ] || all=0; done
[ $all = 1 ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
for e in $FILES; do f="${e%%:*}"; [ "$(m8 "$FD/$f")" = "${e#*:}" ] || stop "!! [2/6] $f is $(m8 "$FD/$f"), not ${e#*:} - it changed after this kit was built. Nothing changed. Tell Claude."; done
say "   [2/6] the ground: the five files at their pins; DUTY_MAP.json v34"
mkdir -p "$SCR/new" "$SCR/old"; \cp -p "$FD"/*.py "$FD"/*.json "$FD"/*.html "$SCR/old/" 2>/dev/null; \cp -p "$SCR"/old/* "$SCR/new/"
py "$KDIR/make_s1361.py" "$FD" "$SCR/new" >/dev/null
for e in $FILES; do f="${e%%:*}"; [ "$(m5 "$SCR/new/$f")" = "$(pin "$f")" ] || stop "!! [3/6] $f could not be made as built - nothing installed"; done
py -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro'%sys.argv[1],uri=True,timeout=30); d=sqlite3.connect(sys.argv[2]); s.backup(d)" "$FDB" "$SCR/w.db"; [ -s "$SCR/w.db" ] || stop "!! [3/6] no copy of finance.db - nothing installed"
W="$(py "$KDIR/walk_s1361.py" "$SCR/new" "$DMAP" "$SCR/w.db")"; WC="$(py "$KDIR/walk_s1361.py" "$SCR/old" "$DMAP" "$SCR/w.db")"; rm -f "$SCR/w.db"
r() { echo "$1" | grep -E '^RESULT ' | tail -1; }
[ "$(r "$W")" = "RESULT S1361 14/14" ] || { echo "$W" | grep -E "^FAIL|Error" | head -5 | cut -c1-200; stop "!! [3/6] the walk: $(r "$W") - nothing installed. Send a photo of this screen to Claude."; }
[ "$(r "$WC")" = "RESULT S1361 4/14" ] || stop "!! [3/6] the walk's control on today's files: $(r "$WC") (must be 4/14) - nothing installed"
say "   [3/6] made as built; walk 14/14 (control 4/14)"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/6]" install
for e in $FILES; do f="${e%%:*}"; p="${e#*:}"; b="$(bak "$f" "$p")"; \cp -p "$FD/$f" "$b" && chmod 600 "$b" && [ "$(m8 "$b")" = "$p" ] || stop "!! [4/6] the $f backup did not read back - nothing placed"; done
CHANGED=1
for e in $FILES; do f="${e%%:*}"; swap_in "$FD/$f" "$SCR/new/$f" "$FD/$f" && [ "$(m5 "$FD/$f")" = "$(pin "$f")" ] || restore "[4/6] $f did not read back"
  case "$f" in *.json) continue;; esac; py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$FD/$f" "$SCR/c.pyc" >/dev/null || restore "[4/6] $f does not compile in place"; done
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/6] forced red (rehearsal)"
say "   [4/6] placed and read back: $(for e in $FILES; do printf "%s %s . " "${e%%:*}" "$(m8 "$FD/${e%%:*}")"; done)(backups .bak_S1361_*)"
T0="$(date +%s)"; restarts
c1=$(wait200 "$FPORT" /finance/healthz)
[ "$c1" = 200 ] || restore "[5/6] finance $c1 after the restart"
sleep "${NAP:-3}"; bad=$(slog | grep -iE "Traceback|NOT mounted" | head -3)
[ -z "$bad" ] || restore "[5/6] the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/6] forced red (rehearsal)"
say "   [5/6] restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): finance $c1 . the log clean"
FINISHED=1; CHANGED=0
DS="$(py "$KDIR/data_s1361.py" "$FDB" do | tail -1)"; release
case "$DS" in "DATA S1361 ok"*) say "   [6/6] $DS";; *) say "   !! [6/6] the files are in and working, but the data step did not finish: $(echo "$DS" | cut -c1-160) - send a photo of this screen to Claude."; exit 1;; esac
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
