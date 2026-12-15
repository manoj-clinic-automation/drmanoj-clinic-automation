#!/bin/bash
# install_S1369_LAB_STAFF_GATE.sh -- S1369 (the parent, S715, 15-Dec-2026). Sukhveer and Ranjit reach their lab pages; their home tells the truth;
#   Meri attendance has its way back; Darpan's three (his word 16:45): cash line names its day, Home bar on three pages, no Daily Sale tile.
#   FILES, each made on this box from its LIVE bytes (make_s1369.py, pinned both ends):
#     /root/finance/ finance_app.py . slip_log.py . staff_home.py . aaj_kaam.py . aaj_seed.py    /root/staff_register/staff_register.py
#     /root/portal/tile_grants.json ('Daily Sale' out of darpan's list, version + 1; read by its time, no portal restart)
#   No table, no cron. clinic-finance and staff-register restarted.
#   [1/5] kit sums  [2/5] the ground  [3/5] made as built; walk 19/19 (control 5/19)  [4/5] backups, place, read back, compile  [5/5] restart, health, log.
#   DRY=1: [1]-[3].   --undo: bash /root/deploy/repo/deploy_kits/S1369_LAB_STAFF_GATE/install_S1369_LAB_STAFF_GATE.sh --undo
#   Off without undo: touch /root/finance/_off/S1369 (the lab gate) . /root/finance/_off/S1369_BAR (Darpan's bar)
set -u
KIT="S1369_LAB_STAFF_GATE"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; PD="${PD:-$ROOT/portal}"; RD="${RD:-$ROOT/staff_register}"
SPY="${SPY:-/usr/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
FPORT="${FPORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; RPORT="${RPORT:-8044}"; RSVC="${RSVC:-staff-register}"
FILES="$FD/finance_app.py:351e2ea5 $FD/slip_log.py:dbef0a06 $FD/staff_home.py:00290c83 $FD/aaj_kaam.py:9b89de66 $FD/aaj_seed.py:1f042447 $RD/staff_register.py:e83fc77d"
TG="$PD/tile_grants.json"; TGB="$TG.bak_S1369"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1369_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
pin() { awk -v f="$(basename "$1")" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" -u "$RSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
tmpn() { echo "$(dirname "$1")/.$(basename "$1").s1369"; }
swap_in() { local t; t="$(tmpn "$1")"; \cp "$2" "$t" && chmod --reference="$3" "$t" && chown --reference="$3" "$t" && mv -f "$t" "$1"; }
gr() { "$SPY" -B "$KDIR/grants_s1369.py" "$@" 2>&1; }
put_back() { local r=0 e f p b
  for e in $FILES; do f="${e%:*}"; p="${e##*:}"; b="$f.bak_S1369_$p"; [ "$(m8 "$f")" = "$p" ] && continue
    if [ "$(m8 "$b")" = "$p" ] && swap_in "$f" "$b" "$b" && [ "$(m8 "$f")" = "$p" ]; then say "   $(basename "$f") back: $p"; else say "   !! $(basename "$f") NOT back: $(m8 "$f")"; r=1; fi; done
  if [ "$(gr check "$TG")" = "done" ]; then
    if gr undo "$TG" "$SCR/tg.json" >/dev/null && swap_in "$TG" "$SCR/tg.json" "$TG" && [ "$(gr check "$TG")" = "not done" ]; then say "   tile_grants.json: Darpan's Daily Sale tile back"; else say "   !! tile_grants.json NOT back"; r=1; fi; fi
  [ $r = 0 ] && CHANGED=0; return $r; }
restarts() { "$SYSTEMCTL" restart "$FSVC" || true; "$SYSTEMCTL" restart "$RSVC" || true; }
healths() { echo "finance $(wait200 "$FPORT" /finance/healthz) . register $(wait200 "$RPORT" /register/login)"; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restarts; say "   restarted: $(healths). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restarts; fi
  release; rm -rf "${SCR:?}"; for e in $FILES; do rm -f "$(tmpn "${e%:*}")"; done; rm -f "$(tmpn "$TG")"
  find "$KDIR" -maxdepth 1 -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
on_sig() { say "!! interrupted"; exit 1; }
trap on_sig INT TERM HUP
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-600}" "$SPY" -W ignore -B "$@" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  same=1; for e in $FILES; do f="${e%:*}"; p="${e##*:}"; h="$(m5 "$f")"; [ "${h:0:8}" = "$p" ] || same=0
    [ "${h:0:8}" = "$p" ] || [ "$h" = "$(pin "$f")" ] || stop "!! --undo: $(basename "$f") is ${h:0:8}, neither S1369's nor the one before it - not undoing. Tell Claude."; done
  [ $same = 1 ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  take_lock "--undo:" undo; CHANGED=1; put_back || { restarts; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  restarts; H="$(healths)"; FINISHED=1; release
  echo "$H" | grep -qE "(finance|register) [^2]" && { say "!! --undo: files back but $H - tell Claude"; exit 1; }
  say "$KIT: UNDONE (the six files and Darpan's tile back; $H)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] KIT_ID.txt names another kit - nothing installed"
for e in $FILES; do [ -n "$(pin "${e%:*}")" ] || stop "!! [1/5] no pin for ${e%:*} - nothing installed"; done
say "   [1/5] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/5] $SPY is not there - STOP. Tell Claude."
G0="$(gr check "$TG")"; case "$G0" in done|"not done") :;; *) stop "!! [2/5] tile_grants.json could not be read - nothing installed. Tell Claude.";; esac
all=1; for e in $FILES; do [ "$(m5 "${e%:*}")" = "$(pin "${e%:*}")" ] || all=0; done
[ $all = 1 ] && [ "$G0" = "done" ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
for e in $FILES; do f="${e%:*}"; [ "$(m8 "$f")" = "${e##*:}" ] || stop "!! [2/5] $(basename "$f") is $(m8 "$f"), not ${e##*:} - it changed after this kit was built. Nothing changed. Tell Claude."; done
say "   [2/5] the ground: the six files at their pins; tile_grants.json read"
mkdir -p "$SCR/new" "$SCR/old" "$SCR/src" "$SCR/out"
\cp -p "$FD"/*.py "$FD"/*.json "$FD"/*.html "$SCR/old/" 2>/dev/null; \cp -p "$RD/staff_register.py" "$SCR/old/"; \cp -p "$SCR"/old/* "$SCR/new/"
for e in $FILES; do \cp -p "${e%:*}" "$SCR/src/"; done
py "$KDIR/make_s1369.py" "$SCR/src" "$SCR/out" >/dev/null
for e in $FILES; do f="$(basename "${e%:*}")"; [ "$(m5 "$SCR/out/$f")" = "$(pin "$f")" ] || stop "!! [3/5] $f could not be made as built - nothing installed"; \cp "$SCR/out/$f" "$SCR/new/$f"; done
if [ "$G0" = "not done" ]; then gr apply "$TG" "$SCR/tgnew.json" >/dev/null && [ "$(gr check "$SCR/tgnew.json")" = "done" ] || stop "!! [3/5] the new tile_grants.json could not be made - nothing installed"; fi
W="$(py "$KDIR/walk_s1369.py" "$SCR/new")"; WC="$(py "$KDIR/walk_s1369.py" "$SCR/old")"
r() { echo "$1" | grep -E '^RESULT ' | tail -1; }
[ "$(r "$W")" = "RESULT S1369 19/19" ] || { echo "$W" | grep -E "^FAIL|Error" | head -5 | cut -c1-200; stop "!! [3/5] the walk: $(r "$W") - nothing installed. Send a photo of this screen to Claude."; }
[ "$(r "$WC")" = "RESULT S1369 5/19" ] || stop "!! [3/5] the walk's control on today's files: $(r "$WC") (must be 5/19) - nothing installed. Send a photo of this screen to Claude."
say "   [3/5] made as built; walk 19/19 (control 5/19)"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/5]" install
for e in $FILES; do f="${e%:*}"; p="${e##*:}"; b="$f.bak_S1369_$p"; \cp -p "$f" "$b" && chmod 600 "$b" && [ "$(m8 "$b")" = "$p" ] || stop "!! [4/5] the $(basename "$f") backup did not read back - nothing placed"; done
\cp -p "$TG" "$TGB" && [ "$(m5 "$TGB")" = "$(m5 "$TG")" ] || stop "!! [4/5] the tile_grants.json backup did not read back - nothing placed"
CHANGED=1
for e in $FILES; do f="${e%:*}"; n="$(basename "$f")"; swap_in "$f" "$SCR/new/$n" "$f" && [ "$(m5 "$f")" = "$(pin "$n")" ] || restore "[4/5] $n did not read back"
  py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$f" "$SCR/c.pyc" >/dev/null || restore "[4/5] $n does not compile in place"; done
if [ "$G0" = "not done" ]; then swap_in "$TG" "$SCR/tgnew.json" "$TG" && [ "$(gr check "$TG")" = "done" ] || restore "[4/5] tile_grants.json did not read back"; fi
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/5] forced red (rehearsal)"
say "   [4/5] placed and read back: $(for e in $FILES; do printf '%s %s . ' "$(basename "${e%:*}")" "$(m8 "${e%:*}")"; done)tile_grants.json $(m8 "$TG") (backups .bak_S1369*)"
T0="$(date +%s)"; restarts; H="$(healths)"
echo "$H" | grep -qE "(finance|register) [^2]" && restore "[5/5] after the restart: $H"
sleep "${NAP:-3}"; bad=$(slog | grep -iE "Traceback|NOT mounted" | head -3)
[ -z "$bad" ] || restore "[5/5] the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/5] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
say "   [5/5] restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): $H . the log clean"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
