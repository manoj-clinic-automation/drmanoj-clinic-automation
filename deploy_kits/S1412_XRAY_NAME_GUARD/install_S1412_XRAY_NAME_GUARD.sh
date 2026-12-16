#!/bin/bash
# install_S1412_XRAY_NAME_GUARD.sh -- S1412 (the parent, S723, 16-Dec-2026; his 14:19, 'proceed' 14:22): an X-ray photo whose name is not the ID's patient is held, not
#   filed; the certain ones of 14 and 15-Dec moved to their own patients. /root/finance/records.py, check_screens.py (whole files), xray_name_guard.py (new). No cron.
#   [1/6] kit sums  [2/6] the ground  [3/6] walk 10/10 on a private copy  [4/6] backups, place, read back, compile  [5/6] restart, health, log  [6/6] the photos (audited).
#   DRY=1: [1]-[3].   --undo: the photos back, then the files.
set -u
KIT="S1412_XRAY_NAME_GUARD"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; PD="${PD:-$ROOT/portal}"
SPY="${SPY:-$ROOT/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
FPORT="${FPORT:-8106}"; FSVC="${FSVC:-clinic-finance}"
FILES="$FD/records.py:afeeef83 $FD/check_screens.py:c637d37f"; NEWF="$FD/xray_name_guard.py"; DB="${DB:-$FD/finance.db}"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1412_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
pin() { awk -v f="$(basename "$1")" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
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
tmpn() { echo "$(dirname "$1")/.$(basename "$1").s1412"; }
swap_in() { local t; t="$(tmpn "$1")"; \cp "$2" "$t" && chmod --reference="$3" "$t" && chown --reference="$3" "$t" && mv -f "$t" "$1"; }
put_back() { local r=0 e f p b
  for e in $FILES; do f="${e%:*}"; p="${e##*:}"; b="$f.bak_S1412_$p"; [ "$(m8 "$f")" = "$p" ] && continue
    if [ "$(m8 "$b")" = "$p" ] && swap_in "$f" "$b" "$b" && [ "$(m8 "$f")" = "$p" ]; then say "   $(basename "$f") back: $p"; else say "   !! $(basename "$f") NOT back: $(m8 "$f")"; r=1; fi; done
  if [ -f "$NEWF" ] && [ "$(m5 "$NEWF")" = "$(pin "$NEWF")" ]; then rm -f "$NEWF"; say "   xray_name_guard.py removed"; fi
  [ $r = 0 ] && CHANGED=0; return $r; }
restarts() { local x; for x in "$FSVC"; do "$SYSTEMCTL" restart "$x" || true; done; }
healths() { echo "finance $(wait200 "$FPORT" /finance/healthz)"; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restarts; say "   restarted: $(healths). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restarts; fi
  release; rm -rf "${SCR:?}"; for e in $FILES; do rm -f "$(tmpn "${e%:*}")"; done; rm -f "$(tmpn "$NEWF")"
  find "$KDIR" -maxdepth 1 -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
on_sig() { say "!! interrupted"; exit 1; }
trap on_sig INT TERM HUP
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-600}" "$SPY" -W ignore -B "$@" 2>&1); }

guard() { (cd / && PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata FINANCE_DB="$DB" timeout 300 "$SPY" -W ignore -B "$NEWF" "$@" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  same=1; for e in $FILES; do f="${e%:*}"; p="${e##*:}"; h="$(m5 "$f")"; [ "${h:0:8}" = "$p" ] || same=0
    [ "${h:0:8}" = "$p" ] || [ "$h" = "$(pin "$f")" ] || stop "!! --undo: $(basename "$f") is ${h:0:8}, neither S1412's nor the one before it - not undoing. Tell Claude."; done
  [ $same = 1 ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  take_lock "--undo:" undo
  if [ -f "$NEWF" ]; then B="$(guard --back | tail -1)"; case "$B" in "moved back:"*) say "   photos $B";; *) stop "!! --undo: the photos did not go back - nothing else undone. Tell Claude.";; esac; fi
  CHANGED=1; put_back || { restarts; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  restarts; H="$(healths)"; FINISHED=1; release
  echo "$H" | grep -qE "finance [^2]" && { say "!! --undo: files back but $H - tell Claude"; exit 1; }
  say "$KIT: UNDONE (the files back; $H)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/6] KIT_ID.txt names another kit - nothing installed"
for e in $FILES; do [ "$(m5 "$KDIR/$(basename "${e%:*}")")" = "$(pin "${e%:*}")" ] || stop "!! [1/6] $(basename "${e%:*}") is not as pinned - nothing installed"; done
[ "$(m5 "$KDIR/xray_name_guard.py")" = "$(pin "$NEWF")" ] || stop "!! [1/6] xray_name_guard.py is not as pinned - nothing installed"
say "   [1/6] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/6] $SPY is not there - STOP. Tell Claude."
all=1; for e in $FILES; do [ "$(m5 "${e%:*}")" = "$(pin "${e%:*}")" ] || all=0; done; [ "$(m5 "$NEWF")" = "$(pin "$NEWF")" ] || all=0
[ $all = 1 ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
for e in $FILES; do f="${e%:*}"; [ "$(m8 "$f")" = "${e##*:}" ] || stop "!! [2/6] $(basename "$f") is $(m8 "$f"), not ${e##*:} - it changed after this kit was built. Nothing changed. Tell Claude."; done
[ ! -e "$NEWF" ] || [ "$(m5 "$NEWF")" = "$(pin "$NEWF")" ] || stop "!! [2/6] another xray_name_guard.py is there - nothing changed. Tell Claude."
[ -f "$DB" ] || stop "!! [2/6] $DB is not there - nothing changed. Tell Claude."
say "   [2/6] the ground: the two files at their pins"
mkdir -p "$SCR/new" "$SCR/old"
for e in $FILES; do f="${e%:*}"; \cp -p "$f" "$SCR/old/"; \cp "$KDIR/$(basename "$f")" "$SCR/new/"; done; \cp "$KDIR/xray_name_guard.py" "$SCR/new/"
W="$(py "$KDIR/walk_s1412.py" "$SCR/old" "$SCR/new" "$FD" "$DB")"
r() { echo "$1" | grep -E '^RESULT ' | tail -1; }
[ "$(r "$W")" = "RESULT S1412 10/10" ] || { echo "$W" | grep -E "^FAIL|Error" | head -5 | cut -c1-200; stop "!! [3/6] the walk: $(r "$W") - nothing installed. Send a photo of this screen to Claude."; }
say "   [3/6] walk 10/10 . $(echo "$W" | grep -oE '[0-9]+ photos, [0-9]+ now held')"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/6]" install
for e in $FILES; do f="${e%:*}"; p="${e##*:}"; b="$f.bak_S1412_$p"; \cp -p "$f" "$b" && chmod 600 "$b" && [ "$(m8 "$b")" = "$p" ] || stop "!! [4/6] the $(basename "$f") backup did not read back - nothing placed"; done
CHANGED=1
swap_in "$NEWF" "$SCR/new/xray_name_guard.py" "$FD/records.py" && [ "$(m5 "$NEWF")" = "$(pin "$NEWF")" ] || restore "[4/6] xray_name_guard.py did not read back"
for e in $FILES; do f="${e%:*}"; n="$(basename "$f")"; swap_in "$f" "$SCR/new/$n" "$f" && [ "$(m5 "$f")" = "$(pin "$n")" ] || restore "[4/6] $n did not read back"
  case "$n" in *.py) :;; *) continue;; esac
  py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$f" "$SCR/c.pyc" >/dev/null || restore "[4/6] $n does not compile in place"; done
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/6] forced red (rehearsal)"
say "   [4/6] placed and read back: $(for e in $FILES; do printf '%s %s . ' "$(basename "${e%:*}")" "$(m8 "${e%:*}")"; done)(backups .bak_S1412_*)"
T0="$(date +%s)"; restarts; H="$(healths)"
echo "$H" | grep -qE "finance [^2]" && restore "[5/6] after the restart: $H"
sleep "${NAP:-3}"; bad=$(slog | grep -iE "Traceback|NOT mounted|NOT loaded" | head -3)
[ -z "$bad" ] || restore "[5/6] the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/6] forced red (rehearsal)"
FINISHED=1; CHANGED=0
say "   [5/6] restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): $H . the log clean"
M="$(guard --move --from 2026-12-14 --to 2026-12-15 | tail -1)"; release
case "$M" in "$KIT "*) say "   [6/6] 14 and 15-Dec: ${M#"$KIT "}";; *) say "   !! [6/6] the photos were not moved (the files are in and good) - tell Claude";; esac
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
