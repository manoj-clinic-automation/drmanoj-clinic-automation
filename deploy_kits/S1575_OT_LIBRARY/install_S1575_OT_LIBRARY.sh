#!/bin/bash
# install_S1575_OT_LIBRARY.sh -- S1575 (the parent, S765, 23-Dec-2026; D1636: his screens OK'd 21:1x IST, his word: build). THE OT ORDER-SET LIBRARY, kit 1.
#   NEW /root/finance/ot_library.py + ot_library_seed.py (his edit page /finance/ot, the Scan App's read door /finance/ot/api/library; tables otl_* in
#   finance.db, seeded once from his rulings page at the first opening) . /root/finance/aaj_kaam.py abb410b8 -> TO (one guarded block at the end mounts it)
#   . /root/portal/portal.py 3b9a5f4d -> TO (the 'OT library' tile in his Surgery folder, after S1563's). Nothing in the case pack changes.
#   [1/5] kit sums  [2/5] the ground  [3/5] make_s1575.py remakes both TOs from the live bytes; walk_s1575 (the finance side, a copy of the database) and
#   walk_s1575p (the portal, made-up logins) green, and RED on the live code (the controls)  [4/5] backup, place, read back, compile  [5/5] clinic-finance and
#   clinic-portal restarted, health, the doors, the log. Any red after [4/5] began: everything put back. DRY=1: [1]-[3] only.
#   --undo: bash /root/deploy/repo/deploy_kits/S1575_OT_LIBRARY/install_S1575_OT_LIBRARY.sh --undo   (the otl_* tables stay; nothing reads them then)
#   Off without an undo: touch /root/finance/_off/S1575 (every door 404).
set -u
KIT="S1575_OT_LIBRARY"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; PD="${PD:-$ROOT/portal}"; WD="${WD:-$ROOT/wa}"
SPY="${SPY:-$ROOT/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
FPORT="${FPORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; PPORT="${PPORT:-8099}"; PSVC="${PSVC:-clinic-portal}"
FILES="$FD/ot_library_seed.py:ABSENT $FD/ot_library.py:ABSENT $FD/aaj_kaam.py:abb410b8 $PD/portal.py:3b9a5f4d"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1575_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
pin() { awk -v f="$(basename "$1")" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
src() { echo "$KDIR/to/$(basename "$1")"; }
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" -u "$PSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
tmpn() { echo "$(dirname "$1")/.$(basename "$1").s1575"; }
swap_in() { local t; t="$(tmpn "$1")"; \cp "$2" "$t" && { if [ -f "$3" ]; then chmod --reference="$3" "$t" && chown --reference="$3" "$t"; else chmod --reference="$FD/aaj_kaam.py" "$t" && chown --reference="$FD/aaj_kaam.py" "$t"; fi; } && mv -f "$t" "$1"; }
put_back() { local r=0 e f p b x=""
  for e in $FILES; do x="$e $x"; done                          # the callers first (portal, aaj_kaam), then the new files
  for e in $x; do f="${e%:*}"; p="${e##*:}"; b="$f.bak_S1575_$p"; [ "$(m8 "$f")" = "$p" ] && continue
    if [ "$p" = ABSENT ]; then mv -f "$f" "$f.undone_S1575" && say "   $(basename "$f") taken away (kept as .undone_S1575)" || r=1; continue; fi
    if [ "$(m8 "$b")" = "$p" ] && swap_in "$f" "$b" "$b" && [ "$(m8 "$f")" = "$p" ]; then say "   $(basename "$f") back: $p"; else say "   !! $(basename "$f") NOT back: $(m8 "$f")"; r=1; fi; done
  [ $r = 0 ] && CHANGED=0; return $r; }
restarts() { "$SYSTEMCTL" restart "$FSVC" || true; "$SYSTEMCTL" restart "$PSVC" || true; }
healths() { echo "finance $(wait200 "$FPORT" /finance/healthz) . portal $(wait200 "$PPORT" /portal/health)"; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restarts; say "   restarted: $(healths). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restarts; fi
  release; rm -rf "${SCR:?}"; for e in $FILES; do rm -f "$(tmpn "${e%:*}")"; done
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
on_sig() { say "!! interrupted"; exit 1; }
trap on_sig INT TERM HUP
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-900}" "$SPY" -W ignore -B "$@" 2>&1); }
allgreen() { echo "$1" | grep -E '^RESULT ' | tail -1 | awk '{split($3,a,"/"); exit !(a[1]==a[2] && a[2]>0)}'; }
layf() { mkdir -p "$1"; \cp -p "$FD"/*.py "$1/" 2>/dev/null; \cp -p "$FD"/*.html "$FD"/*.json "$1/" 2>/dev/null
  find "$1" -maxdepth 1 \( -iname '*config*' -o -iname '*secret*' -o -iname '*keys*' -o -name '*.db*' \) -type f -delete; }
layp() { mkdir -p "$1/portal" "$1/wa"; \cp -p "$PD"/*.py "$PD"/*.html "$PD"/*.js "$PD/tile_grants.json" "$1/portal/" 2>/dev/null; \cp -p "$WD"/*.py "$1/wa/" 2>/dev/null
  find "$1" -maxdepth 2 \( -iname '*config*' -o -iname '*secret*' -o -name '*.db' -o -name 'clinic_users.json' \) -type f -delete; }

if [ "${1:-}" = "--undo" ]; then
  same=1; for e in $FILES; do f="${e%:*}"; p="${e##*:}"; h="$(m5 "$f")"; [ "${h:0:8}" = "$p" ] || same=0
    [ "${h:0:8}" = "$p" ] || [ "$h" = "$(pin "$f")" ] || stop "!! --undo: $(basename "$f") is ${h:0:8}, neither S1575's nor the one before it - not undoing. Tell Claude."; done
  [ $same = 1 ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  for e in $FILES; do f="${e%:*}"; p="${e##*:}"; [ "$p" = ABSENT ] && continue; [ "$(m8 "$f.bak_S1575_$p")" = "$p" ] || stop "!! --undo: the backup of $(basename "$f") is not its FROM - not undoing. Tell Claude."; done
  take_lock "--undo:" undo; CHANGED=1; T0="$(date +%s)"; put_back || { restarts; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  restarts; H="$(healths)"; FINISHED=1; release
  echo "$H" | grep -qE "(finance|portal) [^2]" && { say "!! --undo: files back but $H - tell Claude"; exit 1; }
  say "$KIT: UNDONE (the files back; $H; the otl_* tables stay, unread)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] KIT_ID.txt names another kit - nothing installed"
for e in $FILES; do f="${e%:*}"; [ -n "$(pin "$f")" ] && [ "$(m5 "$(src "$f")")" = "$(pin "$f")" ] || stop "!! [1/5] the kit's $(basename "$f") is not as built - nothing installed"; done
say "   [1/5] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/5] $SPY is not there - STOP. Tell Claude."
"$SPY" -c 'import flask' >/dev/null 2>&1 || stop "!! [2/5] $SPY does not answer with flask - nothing changed. Tell Claude."
all=1; for e in $FILES; do [ "$(m5 "${e%:*}")" = "$(pin "${e%:*}")" ] || all=0; done
[ $all = 1 ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
for e in $FILES; do f="${e%:*}"; h="$(m8 "$f")"; [ "$h" = "${e##*:}" ] || stop "!! [2/5] $f is $h, not ${e##*:} - it changed after this kit was built. Nothing changed. Tell Claude."; done
say "   [2/5] the ground: aaj_kaam.py abb410b8 . portal.py 3b9a5f4d . ot_library.py and its seed new"
mkdir -p "$SCR/remade"; M="$(py "$KDIR/make_s1575.py" "$FD/aaj_kaam.py" "$PD/portal.py" "$KDIR/block_aaj_s1575.py" "$KDIR/block_portal_s1575.py" "$SCR/remade")"
echo "$M" | grep -q '^MADE ' || { echo "$M" | tail -3; stop "!! [3/5] make_s1575.py refused the live files - nothing installed"; }
for n in aaj_kaam.py portal.py; do [ "$(m5 "$SCR/remade/$n")" = "$(pin "$n")" ] || stop "!! [3/5] $n remade from the live bytes is not the kit's TO - nothing installed"; done
for e in $FILES; do f="${e%:*}"; py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$(src "$f")" "$SCR/c.pyc" >/dev/null || stop "!! [3/5] $(basename "$f") does not compile here - nothing installed"; done
layf "$SCR/fnew"; layf "$SCR/fref"; \cp "$KDIR/to/ot_library.py" "$KDIR/to/ot_library_seed.py" "$KDIR/to/aaj_kaam.py" "$SCR/fnew/"
"$SPY" -B -c 'import sqlite3,sys; a=sqlite3.connect("file:%s?mode=ro"%sys.argv[1],uri=True); b=sqlite3.connect(sys.argv[2]); a.backup(b)' "$FD/finance.db" "$SCR/copy.db" || stop "!! [3/5] the database copy - nothing installed"
if [ -n "${WALK_CMD:-}" ]; then W="$($WALK_CMD f new)"; WC="$($WALK_CMD f old)"; else
  W="$(py "$KDIR/walk_s1575.py" "$SCR/fnew" "$SCR/fref" "$SCR/wf" "$SCR/copy.db")"; rm -f "$SCR"/copy.db*
  WC="$(py "$KDIR/walk_s1575.py" "$SCR/fref" "$SCR/fref" "$SCR/wfc")"; fi
allgreen "$W" || { echo "$W" | grep -E "FAIL|HALF|Error" | head -8 | cut -c1-200; stop "!! [3/5] walk_s1575 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/5] the control (walk_s1575 on the live code) did not go red - nothing installed"
layp "$SCR/pnew"; layp "$SCR/pref"; \cp "$KDIR/to/portal.py" "$SCR/pnew/portal/"
if [ -n "${WALK_CMD:-}" ]; then P="$($WALK_CMD p new)"; PC="$($WALK_CMD p old)"; else
  P="$(py "$KDIR/walk_s1575p.py" "$SCR/pnew" "$SCR/pref" "$SCR/wp")"; PC="$(py "$KDIR/walk_s1575p.py" "$SCR/pref" "$SCR/pref" "$SCR/wpc")"; fi
allgreen "$P" || { echo "$P" | grep -E "FAIL|HALF|Error" | head -6 | cut -c1-200; stop "!! [3/5] walk_s1575p is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$PC" && stop "!! [3/5] the control (walk_s1575p on the live portal) did not go red - nothing installed"
say "   [3/5] $(echo "$W" | grep '^RESULT' | tail -1) . $(echo "$P" | grep '^RESULT' | tail -1); controls red; both TOs remade from the live bytes"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/5]" install
for e in $FILES; do f="${e%:*}"; p="${e##*:}"; [ "$p" = ABSENT ] && continue; \cp -p "$f" "$f.bak_S1575_$p" && chmod 600 "$f.bak_S1575_$p" && [ "$(m8 "$f.bak_S1575_$p")" = "$p" ] || stop "!! [4/5] the $(basename "$f") backup did not read back - nothing placed"; done
CHANGED=1
for e in $FILES; do f="${e%:*}"; n="$(basename "$f")"; swap_in "$f" "$(src "$f")" "$f" && [ "$(m5 "$f")" = "$(pin "$f")" ] || restore "[4/5] $n did not read back"
  py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$f" "$SCR/c.pyc" >/dev/null || restore "[4/5] $n does not compile in place"; done
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/5] forced red (rehearsal)"
say "   [4/5] placed and read back: $(for e in $FILES; do printf '%s %s . ' "$(basename "${e%:*}")" "$(m8 "${e%:*}")"; done)(backups .bak_S1575_*)"
T0="$(date +%s)"; restarts; H="$(healths)"
echo "$H" | grep -qE "(finance|portal) [^2]" && restore "[5/5] after the restart: $H"
sleep "${NAP:-3}"
slog | grep -q "ot_library mounted S1575" || restore "[5/5] the log does not say that ot_library.py is mounted"
bad=$(slog | grep -iE "Traceback|NOT mounted|NOT loaded|portal S1575|portal\.py\", line" | head -3)
[ -z "$bad" ] || restore "[5/5] the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
for d in "$FPORT /finance/ot" "$FPORT /finance/ot/api/library" "$FPORT /finance/aaj" "$FPORT /finance/tasks" "$FPORT /finance/cover" "$PPORT /portal" "$PPORT /portal/login"; do
  c="$(hz $d)"; case "$c" in 404|5??|000) restore "[5/5] the door ${d#* } answers $c";; esac; done
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/5] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
say "   [5/5] restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): $H . the log clean . the doors answer"
say "   ON: https://followup.dr-manoj.in/finance/ot (his login) -- his portal: Surgery > OT library"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
